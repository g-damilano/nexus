"""SQLite-backed DBHandler implementation for Nexus."""
from __future__ import annotations

import asyncio
import base64
import json
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Optional


@dataclass(slots=True)
class DBInfo:
    """Database connection metadata and schema versioning."""

    path: Path
    schema_version: int


class DBHandler:
    """Persist tracer records to SQLite using a minimal schema."""

    def __init__(self, path: Path | str = ":memory:") -> None:
        path = Path(path) if not isinstance(path, Path) else path
        self.info = DBInfo(path, schema_version=1)
        self._write_lock = threading.Lock()
        self._persistent_conn: Optional[sqlite3.Connection] = None
        if str(path) == ":memory:":
            self._dsn = f"file:nexus-traces-{id(self)}?mode=memory&cache=shared"
            self._use_uri = True
            self._persistent_conn = sqlite3.connect(
                self._dsn,
                isolation_level=None,
                uri=True,
                check_same_thread=False,
            )
            self._persistent_conn.row_factory = sqlite3.Row
            self._ensure_schema(self._persistent_conn)
        else:
            self._dsn = str(path)
            self._use_uri = False
            self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        if self._persistent_conn is not None:
            return self._persistent_conn
        conn = sqlite3.connect(self._dsn, isolation_level=None, uri=self._use_uri)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self, conn: Optional[sqlite3.Connection] = None) -> None:
        if conn is None:
            conn = self._connect()
            try:
                self._initialise_schema(conn)
            finally:
                if conn is not self._persistent_conn:
                    conn.close()
        else:
            self._initialise_schema(conn)

    def _initialise_schema(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "INSERT OR IGNORE INTO meta(key, value) VALUES('schema_version', ?)",
            (str(self.info.schema_version),),
        )

    # ------------------------------------------------------------------
    # Serialisation helpers
    _BYTES_KEY = "__nexus_serialized_bytes__"

    @classmethod
    def _encode_for_json(cls, value: Any) -> Any:
        if isinstance(value, (bytes, bytearray, memoryview)):
            raw = bytes(value)
            encoded = base64.b64encode(raw).decode("ascii")
            return {cls._BYTES_KEY: encoded}
        if isinstance(value, dict):
            return {str(key): cls._encode_for_json(val) for key, val in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [cls._encode_for_json(item) for item in value]
        return value

    @classmethod
    def _decode_from_json(cls, value: Any) -> Any:
        if isinstance(value, dict):
            if value.keys() == {cls._BYTES_KEY}:
                data = value[cls._BYTES_KEY]
                if not isinstance(data, str):
                    return data
                return base64.b64decode(data.encode("ascii"))
            return {key: cls._decode_from_json(val) for key, val in value.items()}
        if isinstance(value, list):
            return [cls._decode_from_json(item) for item in value]
        return value

    @classmethod
    def _serialise_record(cls, record: Dict[str, Any]) -> str:
        safe_record = cls._encode_for_json(record)
        return json.dumps(safe_record)

    @classmethod
    def _deserialise_record(cls, payload: str) -> Dict[str, Any]:
        raw: Dict[str, Any] = json.loads(payload)
        return cls._decode_from_json(raw)

    async def write(self, record: Dict[str, Any]) -> None:
        payload = self._serialise_record(record)
        await asyncio.get_running_loop().run_in_executor(
            None, self._write_sync, record.get("kind", "unknown"), payload
        )

    def _write_sync(self, kind: str, payload: str) -> None:
        conn = self._connect()
        try:
            if conn is self._persistent_conn:
                with self._write_lock:
                    conn.execute(
                        "INSERT INTO records(kind, payload) VALUES(?, ?)",
                        (kind, payload),
                    )
            else:
                conn.execute(
                    "INSERT INTO records(kind, payload) VALUES(?, ?)",
                    (kind, payload),
                )
        finally:
            if conn is not self._persistent_conn:
                conn.close()

    async def batch_write(self, records: Iterable[Dict[str, Any]]) -> None:
        payloads = [
            (record.get("kind", "unknown"), self._serialise_record(record))
            for record in records
        ]
        await asyncio.get_running_loop().run_in_executor(None, self._batch_write_sync, payloads)

    def _batch_write_sync(self, payloads: Iterable[tuple[str, str]]) -> None:
        conn = self._connect()
        try:
            if conn is self._persistent_conn:
                with self._write_lock:
                    conn.executemany("INSERT INTO records(kind, payload) VALUES(?, ?)", payloads)
            else:
                conn.executemany("INSERT INTO records(kind, payload) VALUES(?, ?)", payloads)
        finally:
            if conn is not self._persistent_conn:
                conn.close()

    async def read(self, limit: int = 100) -> list[Dict[str, Any]]:
        rows = await asyncio.get_running_loop().run_in_executor(None, self._read_sync, limit)
        return [self._deserialise_record(row["payload"]) for row in rows]

    def _read_sync(self, limit: int) -> list[sqlite3.Row]:
        conn = self._connect()
        try:
            cur = conn.execute("SELECT payload FROM records ORDER BY id DESC LIMIT ?", (limit,))
            rows = cur.fetchall()
            return rows
        finally:
            if conn is not self._persistent_conn:
                conn.close()

    async def migrate(self, target_version: int) -> None:
        self.info.schema_version = target_version


class DBMapper:
    """Map in-memory tracer structures to DB payloads."""

    def map_transaction_attempt(self, attempt: Dict[str, Any]) -> Dict[str, Any]:
        return {"kind": "transaction_attempt", **attempt}

    def map_metrics(self, result: Dict[str, Any]) -> Dict[str, Any]:
        return {"kind": "transaction_result", **result}

    def map_connection_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        return {"kind": "connection_event", **event}
