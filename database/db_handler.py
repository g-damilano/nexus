"""SQLite-backed DBHandler implementation for Nexus."""
from __future__ import annotations

import asyncio
import json
import sqlite3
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
        self.info = DBInfo(Path(path), schema_version=1)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.info.path, isolation_level=None)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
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

    async def write(self, record: Dict[str, Any]) -> None:
        payload = json.dumps(record)
        await asyncio.get_running_loop().run_in_executor(
            None, self._write_sync, record.get("kind", "unknown"), payload
        )

    def _write_sync(self, kind: str, payload: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO records(kind, payload) VALUES(?, ?)",
                (kind, payload),
            )

    async def batch_write(self, records: Iterable[Dict[str, Any]]) -> None:
        payloads = [(record.get("kind", "unknown"), json.dumps(record)) for record in records]
        await asyncio.get_running_loop().run_in_executor(None, self._batch_write_sync, payloads)

    def _batch_write_sync(self, payloads: Iterable[tuple[str, str]]) -> None:
        with self._connect() as conn:
            conn.executemany("INSERT INTO records(kind, payload) VALUES(?, ?)", payloads)

    async def read(self, limit: int = 100) -> list[Dict[str, Any]]:
        rows = await asyncio.get_running_loop().run_in_executor(None, self._read_sync, limit)
        return [json.loads(row["payload"]) for row in rows]

    def _read_sync(self, limit: int) -> list[sqlite3.Row]:
        with self._connect() as conn:
            cur = conn.execute("SELECT payload FROM records ORDER BY id DESC LIMIT ?", (limit,))
            return cur.fetchall()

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
