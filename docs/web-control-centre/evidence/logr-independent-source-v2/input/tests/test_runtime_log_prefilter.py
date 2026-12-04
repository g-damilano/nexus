"""Affected preformat boundary only; actual legacy handlers remain unchanged."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from uuid import uuid4

import pytest

from nexus.observability import runtime_logs as module
from nexus.observability.runtime_logs import RuntimeLogSource
from tests.test_runtime_log_source import Hostile, HostileTimezone, record


@pytest.fixture
def backend():
    from nexus.utilities.logger import _logger, get_logger
    get_logger("ConnectionExecutor")
    return _logger


def test_matching_exception_rejected_before_format(backend, capsys):
    from nexus.utilities.logger import get_logger
    facade = get_logger("ConnectionExecutor")
    counts = {"str": 0, "repr": 0}
    private = uuid4().hex

    class Sentinel(Exception):
        def __str__(self):
            counts["str"] += 1
            return private

        def __repr__(self):
            counts["repr"] += 1
            return private

    error = Sentinel()

    def emit():
        counts.update(str=0, repr=0)
        facade.error("Executor attempt failed", attempt=1, exception=error)
        backend.complete()
        return {**counts, "stderr_nonempty": bool(capsys.readouterr().err)}

    backend.complete()
    capsys.readouterr()
    baseline = emit()
    source = RuntimeLogSource()
    source.attach(backend)
    try:
        attached = emit()
        data = source.snapshot()
        assert attached == baseline
        assert data["rows"] == []
        assert data["rejected"] == 1
        assert data["ignored"] == data["observer_failures"] == 0
        assert private not in json.dumps(data)
    finally:
        source.close()


@pytest.mark.parametrize("variant", [
    "missing_exception", "attached_exception", "hostile_key", "extra_key",
    "extra_oversize", "record_oversize", "module", "message", "level",
    "attempt", "dry_run", "time", "timezone", "not_record",
])
def test_filter_rejects_before_any_reflection(backend, variant):
    source = RuntimeLogSource()
    source.attach(backend)
    try:
        data = record().record
        if variant == "missing_exception":
            del data["exception"]
        elif variant == "attached_exception":
            data["exception"] = Hostile()
        elif variant == "hostile_key":
            data[Hostile()] = 1
        elif variant == "extra_key":
            data["extra"] = {Hostile(): 1}
        elif variant == "extra_oversize":
            data["extra"] = {str(i): i for i in range(33)}
        elif variant == "record_oversize":
            data = {str(i): i for i in range(33)}
        elif variant in ("module", "attempt", "dry_run"):
            data["extra"][variant] = Hostile()
        elif variant in ("message", "level", "time"):
            data[variant] = Hostile()
        elif variant == "timezone":
            data["time"] = datetime(2026, 1, 1, tzinfo=HostileTimezone())
        elif variant == "not_record":
            data = Hostile()
        assert source._accept(data, 1) is False
        result = source.snapshot()
        assert result["rows"] == []
        assert result["rejected"] == 1
        assert result["ignored"] == result["observer_failures"] == 0
    finally:
        source.close()


def test_filter_does_not_mutate_or_double_count(backend):
    source = RuntimeLogSource()
    source.attach(backend)
    try:
        message = record()
        data = message.record
        before = dict(data)
        extra = dict(data["extra"])
        assert source._accept(data, 1) is True
        source._observe(message, 1)
        assert data == before
        assert data["extra"] == extra
        assert len(source.snapshot()["rows"]) == 1
        assert source.snapshot()["rejected"] == source.snapshot()["ignored"] == 0
        source.close()
        assert source._accept(data, 1) is False
        source.attach(backend)
        assert source._accept(data, 1) is False  # Old-generation callback.
        assert source.snapshot()["rows"] == []
    finally:
        source.close()


@pytest.mark.asyncio
async def test_filter_failure_contained_before_real_retry(backend, monkeypatch, capsys):
    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utils.policies import RetryPolicy
    executor = ConnectionExecutor()
    source = RuntimeLogSource()
    private = uuid4().hex

    def fail(record):
        raise RuntimeError(private)

    source.attach(backend)
    monkeypatch.setattr(module, "_source_fields", fail)
    calls = []

    async def work():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError(private)
        return 23

    capsys.readouterr()
    try:
        assert await executor.attempt_with_retry(
            work, retry_policy=RetryPolicy(attempts=2)) == 23
        backend.complete()
        assert capsys.readouterr().err == ""
        data = source.snapshot()
        assert calls == [1, 1]
        assert data["rows"] == []
        assert data["observer_failures"] == 2  # Failure and retry-success record.
        assert data["ignored"] == data["rejected"] == 0
        assert private not in json.dumps(data)
    finally:
        source.close()


def test_threaded_filter_delivery_attach_close_owns_only_its_handle(backend):
    from nexus.utilities.logger import get_logger
    facade = get_logger("ConnectionExecutor")
    seen = []
    own = backend.add(lambda message: seen.append(message.record["extra"]["attempt"]),
                      format="", catch=False)
    source = RuntimeLogSource()
    source.attach(backend)
    try:
        def emit(i):
            facade.error("Executor attempt failed", attempt=i + 1, error=Hostile())

        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(emit, i) for i in range(16)]
            source.close()
            source.attach(backend)
            for future in futures:
                future.result(timeout=10)
        emit(16)
        data = source.snapshot()
        assert sorted(seen) == list(range(1, 18))
        assert data["rows"][-1]["attempt"] == 17
        assert data["rejected"] == data["observer_failures"] == 0
        source.close()
        source.close()
        emit(17)
        assert seen[-1] == 18
        assert source.snapshot()["state"] == "detached"
        assert source.snapshot()["rows"] == data["rows"]
    finally:
        source.close()
        backend.remove(own)
