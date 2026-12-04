"""Opt-in, volatile projection of one canonical executor retry log.

Not health, a durable audit, a management event source, or producer authentication.
Attach only after the existing application Logger has configured its backend.
"""
from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
from threading import Lock
from typing import Any

from loguru._datetime import datetime as LoguruDatetime
from loguru._handler import Message
from loguru._logger import Logger as LoguruLogger
from loguru._recattrs import RecordLevel


_MAX = (1 << 63) - 1
_MESSAGE = (
    "Executor retry attempt failed; this does not prove VPN outage, retry "
    "success, current health or live connectivity."
)


def _plain_fields(value: object) -> bool:
    # Bound inspection before lookup, preventing hostile key equality callbacks.
    return (type(value) is dict and len(value) <= 32
            and all(type(key) is str for key in value))


def _source_fields(record: object) -> tuple[dict[str, Any], datetime] | None:
    """Validate before Loguru can format; never reflect rejected record values."""
    if not _plain_fields(record):
        raise ValueError
    extra = record.get("extra")
    if not _plain_fields(extra):
        raise ValueError
    module = extra.get("module")
    level = record.get("level")
    text = record.get("message")
    if type(module) is not str or type(level) is not RecordLevel or type(text) is not str:
        raise ValueError
    level_name = level.name
    if type(level_name) is not str:
        raise ValueError
    if module != "ConnectionExecutor" or level_name != "ERROR" or text != "Executor attempt failed":
        return None
    if "exception" not in record or record["exception"] is not None:
        raise ValueError
    attempt = extra.get("attempt")
    dry_run = extra.get("dry_run")
    stamp = record.get("time")
    if type(attempt) is not int or not 1 <= attempt <= 2147483647 or type(dry_run) is not bool:
        raise ValueError
    if type(stamp) not in (datetime, LoguruDatetime) or type(stamp.tzinfo) is not timezone:
        raise ValueError
    # No user-defined tzinfo, datetime subclass or clock is invoked.
    utc = stamp.astimezone(timezone.utc)
    if not 1970 <= utc.year <= 9998:
        raise ValueError
    return extra, utc


def _project(message: object) -> dict[str, Any] | None:
    if type(message) is not Message:
        raise ValueError
    fields = _source_fields(message.record)
    if fields is None:
        return None
    extra, utc = fields
    attempt, dry_run = extra["attempt"], extra["dry_run"]
    return {
        "timestamp": utc.isoformat(timespec="microseconds").replace("+00:00", "Z"),
        "attempt": attempt,
        "dry_run": dry_run,
        "execution_context": "dry_run_test" if dry_run else "non_dry_run_not_live_proof",
        "severity": "error",
        "kind": "executor_attempt_failure",
        "message": _MESSAGE,
        "source": "connection_executor",
        "scope": "runtime_retry_log_only_not_health",
    }


class RuntimeLogSource:
    """Fixed256-row observer; explicit attach/close owns exactly one sink."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._lifecycle = Lock()
        self._rows: deque[dict[str, Any]] = deque(maxlen=256)
        self._backend: LoguruLogger | None = None
        self._handle: int | None = None
        self._attached = False
        self._generation = 0
        self._sequence = 0
        self._counts = dict(evicted=0, discarded_on_attach=0, rejected=0,
                            ignored=0, observer_failures=0)

    def _count(self, name: str, amount: int = 1) -> None:
        self._counts[name] = min(_MAX, self._counts[name] + amount)

    def attach(self, backend: LoguruLogger) -> None:
        """Subscribe to an existing configured backend, never configure it."""
        if type(backend) is not LoguruLogger:
            raise TypeError("Existing Loguru backend required")
        with self._lifecycle:
            with self._lock:
                if self._attached:
                    return
                if self._generation == _MAX:
                    raise RuntimeError("Attach generation exhausted")
                self._generation += 1
                generation = self._generation
                self._count("discarded_on_attach", len(self._rows))
                self._rows.clear()
                self._attached = True
            try:
                handle = backend.add(
                    lambda message: self._observe(message, generation),
                    level=0, format="", catch=False, enqueue=False,
                    backtrace=False, diagnose=False,
                    filter=lambda record: self._accept(record, generation),
                )
            except Exception:
                with self._lock:
                    self._attached = False
                raise
            self._backend, self._handle = backend, handle

    def close(self) -> None:
        """Detach only our handle; retain the last bounded window as detached."""
        with self._lifecycle:
            with self._lock:
                self._attached = False
            backend, handle = self._backend, self._handle
            self._backend, self._handle = None, None
            if backend is not None and handle is not None:
                # Do not hold our callback lock while acquiring Loguru locks.
                try:
                    backend.remove(handle)
                except ValueError:
                    pass  # Owner already removed this exact handle.

    def _accept(self, record: object, generation: int) -> bool:
        # Loguru runs this BEFORE exception/record formatting, outside its sink
        # lock. Never hold this lock while adding/removing a backend handler.
        with self._lock:
            if not self._attached or generation != self._generation:
                return False
            try:
                try:
                    fields = _source_fields(record)
                except ValueError:
                    self._count("rejected")
                    return False
                if fields is None:
                    self._count("ignored")
                    return False
                return True
            except Exception:
                self._count("observer_failures")
                return False

    def _observe(self, message: object, generation: int) -> None:
        with self._lock:
            if not self._attached or generation != self._generation:
                return
            try:
                try:
                    row = _project(message)
                except ValueError:
                    self._count("rejected")
                    return
                if row is None:
                    self._count("ignored")
                    return
                if self._sequence == _MAX:
                    self._count("rejected")
                    return
                sequence = self._sequence + 1
                row.update(sequence=sequence, attach_generation=generation)
                self._append(row)
                self._sequence = sequence
            except Exception:
                # Never ask Loguru's catch handler to print a raw failed record.
                self._count("observer_failures")

    def _append(self, row: dict[str, Any]) -> None:
        if len(self._rows) == 256:
            self._count("evicted")
        self._rows.append(row)

    def snapshot(self, limit: int = 64) -> dict[str, Any]:
        """Newest bounded copied rows and explicit process-local coverage gaps."""
        if type(limit) is not int or not 1 <= limit <= 64:
            raise ValueError("Snapshot limit must be an integer from 1 to 64")
        with self._lock:
            rows = list(self._rows)
            return {
                "rows": [dict(row) for row in rows[-limit:]],
                "coverage": "connection_executor_attempt_failure_only",
                "retention": "volatile_attach_window_not_continuous_or_durable_audit",
                "state": "attached" if self._attached else "detached",
                "attach_generation": self._generation,
                "capacity": 256,
                "snapshot_limit": limit,
                "truncated": max(0, len(rows) - limit),
                "oldest_sequence": rows[0]["sequence"] if rows else None,
                "latest_sequence": rows[-1]["sequence"] if rows else None,
                **self._counts,
            }
