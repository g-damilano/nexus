"""Offline one-source contract; no connection/tunnel/probe is ever started."""
from datetime import datetime, timedelta, timezone, tzinfo
from concurrent.futures import ThreadPoolExecutor
import json
from uuid import uuid4

import pytest
from loguru._handler import Message
from loguru._recattrs import RecordLevel

from nexus.observability import runtime_logs as module
from nexus.observability.runtime_logs import RuntimeLogSource


@pytest.fixture
def backend():
    # safe_pytest establishes fresh G: library/state/log cwd BEFORE imports.
    from nexus.utilities.logger import _logger, get_logger
    get_logger("ConnectionExecutor")  # Already configured backend, unchanged.
    return _logger


def record(**changes):
    message = Message("")
    message.record = {
        "extra": {"module": "ConnectionExecutor", "attempt": 1, "dry_run": True},
        "level": RecordLevel("ERROR", 40, ""),
        "message": "Executor attempt failed",
        "time": datetime(2026, 12, 4, tzinfo=timezone.utc),
        "exception": None,
    }
    message.record.update(changes)
    return message


def send(source, message):
    source._observe(message, source.snapshot()["attach_generation"])


@pytest.mark.asyncio
@pytest.mark.parametrize("dry_run", [True, False])
async def test_real_retry_projection_and_legacy_noninterference(backend, dry_run):
    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utils.policies import RetryPolicy
    from nexus.utils.structured_error import build_structured_error

    # Canaries exist only in this process/private test outputs, not public evidence.
    private = {name: name + uuid4().hex for name in (
        "credential", "PEM", "body", "URI", "transaction", "endpoint",
        "error", "account", "key", "token", "ciphertext", "profile_path",
    )}
    structured = build_structured_error(
        endpoint=private["endpoint"], status_code=None, message=private["credential"],
        retry_count=0, transaction_id=private["transaction"],
        origin_module="ConnectionExecutor", extra=private,
    )
    general = RuntimeError(private["error"])
    executor = ConnectionExecutor(dry_run=dry_run)
    policy = RetryPolicy(attempts=3, delay_seconds=0)
    source = RuntimeLogSource()
    seen = []
    capture = backend.add(lambda m: seen.append(m.record.copy()), format="", catch=False)
    try:
        async def run():
            calls = []
            expected = object()

            async def work():
                calls.append(len(calls) + 1)
                if len(calls) == 1:
                    raise structured
                if len(calls) == 2:
                    raise general
                return expected

            result = await executor.attempt_with_retry(
                work, transaction_id=private["transaction"],
                endpoint=private["endpoint"], retry_policy=policy,
            )
            assert result is expected
            assert calls == [1, 2, 3]

        await run()  # Detached control: exact same retry behavior, no observation.
        assert source.snapshot()["rows"] == []
        source.attach(backend)
        source.attach(backend)
        await run()
        data = source.snapshot()
        assert [r["attempt"] for r in data["rows"]] == [1, 2]
        assert [r["sequence"] for r in data["rows"]] == [1, 2]
        assert data["observer_failures"] == data["rejected"] == 0
        for row in data["rows"]:
            assert row["dry_run"] is dry_run
            assert row["execution_context"] == (
                "dry_run_test" if dry_run else "non_dry_run_not_live_proof"
            )
            assert row["timestamp"].endswith("Z")
            assert datetime.fromisoformat(row["timestamp"]) <= datetime.now(timezone.utc)
            assert set(row) == {
                "timestamp", "attempt", "dry_run", "execution_context", "severity",
                "kind", "message", "source", "scope", "sequence", "attach_generation",
            }
        assert all(value not in json.dumps(data) for value in private.values())
        # Legacy facade still delivers original fields; observer never rewrites them.
        failures = [r for r in seen if r["message"] == "Executor attempt failed"]
        assert len(failures) == 4
        assert [r["extra"]["error"] for r in failures] == [
            private["credential"], private["error"],
            private["credential"], private["error"],
        ]
        assert all(r["extra"]["endpoint"] == private["endpoint"] for r in failures)
        source.close()
        source.close()
        assert source.snapshot()["state"] == "detached"
        old = len(seen)
        await run()
        assert len(seen) == old + 3  # Our close did not remove the legacy capture.
        assert source.snapshot()["rows"] == data["rows"]
        source.attach(backend)
        fresh = source.snapshot()
        assert fresh["rows"] == []
        assert fresh["attach_generation"] == 2
        assert fresh["discarded_on_attach"] == 2
        await run()
        assert [r["sequence"] for r in source.snapshot()["rows"]] == [3, 4]
    finally:
        source.close()
        backend.remove(capture)


@pytest.mark.asyncio
@pytest.mark.parametrize("error_kind", ["general", "structured", "cancel"])
async def test_real_terminal_identity_and_cancellation(backend, error_kind):
    import asyncio
    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utils.policies import RetryPolicy
    from nexus.utils.structured_error import build_structured_error
    error = {
        "general": RuntimeError("synthetic terminal"),
        "structured": build_structured_error(
            endpoint=None, status_code=None, message="synthetic terminal",
            retry_count=0, transaction_id=None, origin_module="ConnectionExecutor",
        ),
        "cancel": asyncio.CancelledError(),
    }[error_kind]
    source = RuntimeLogSource()
    executor = ConnectionExecutor()
    calls = []

    async def work():
        calls.append(1)
        raise error

    source.attach(backend)
    try:
        with pytest.raises(type(error)) as caught:
            await executor.attempt_with_retry(work, retry_policy=RetryPolicy(attempts=2))
        assert caught.value is error
        assert len(calls) == (1 if error_kind == "cancel" else 2)
        assert [r["attempt"] for r in source.snapshot()["rows"]] == (
            [] if error_kind == "cancel" else [1, 2]
        )
    finally:
        source.close()


class Hostile:
    def __str__(self):
        raise AssertionError("str invoked")

    def __repr__(self):
        raise AssertionError("repr invoked")

    def __eq__(self, other):
        raise AssertionError("eq invoked")

    def __hash__(self):
        return hash("module")


class HostileTimezone(tzinfo):
    def utcoffset(self, dt):
        raise AssertionError("timezone callback invoked")


@pytest.mark.parametrize("field,value", [
    ("attempt", True), ("attempt", 0), ("attempt", -1), ("attempt", 2147483648),
    ("attempt", 1.0), ("attempt", "1"), ("attempt", Hostile()),
    ("dry_run", None), ("dry_run", 0), ("dry_run", "false"), ("dry_run", Hostile()),
    ("module", Hostile()), ("module", "x" * 100000),
])
def test_extra_closed_types_and_foreign(backend, field, value):
    source = RuntimeLogSource()
    source.attach(backend)
    try:
        message = record()
        message.record["extra"][field] = value
        send(source, message)
        result = source.snapshot()
        assert result["rows"] == []
        assert result["rejected"] + result["ignored"] == 1
        assert result["observer_failures"] == 0
    finally:
        source.close()


@pytest.mark.parametrize("changes", [
    {"level": Hostile()}, {"message": Hostile()}, {"message": "x" * 100000},
    {"message": "Executor succeeded after retries"},
    {"level": RecordLevel("INFO", 20, "")},
    {"level": RecordLevel(Hostile(), 40, "")},
    {"extra": None}, {"extra": {str(i): i for i in range(33)}},
    {"extra": {Hostile(): 1}},
    {"time": 1.0}, {"time": Hostile()},
    {"time": datetime(2026, 1, 1)},
    {"time": datetime(1969, 12, 31, tzinfo=timezone.utc)},
    {"time": datetime(9999, 1, 1, tzinfo=timezone.utc)},
    {"time": datetime(2026, 1, 1, tzinfo=HostileTimezone())},
])
def test_record_negatives_without_reflection(backend, changes):
    source = RuntimeLogSource()
    source.attach(backend)
    try:
        send(source, record(**changes))
        data = source.snapshot()
        assert data["rows"] == []
        assert data["rejected"] + data["ignored"] == 1
        assert data["observer_failures"] == 0
    finally:
        source.close()


def test_untrusted_container_and_unknown_context(backend):
    source = RuntimeLogSource()
    source.attach(backend)
    try:
        send(source, Hostile())
        message = record()
        del message.record["extra"]["dry_run"]
        send(source, message)
        message = record()
        message.record = {str(i): i for i in range(33)}
        send(source, message)
        message = record()
        message.record[Hostile()] = 1
        send(source, message)
        assert source.snapshot()["rejected"] == 4
        assert source.snapshot()["observer_failures"] == 0
    finally:
        source.close()


def test_private_canaries_in_all_excluded_record_fields(backend):
    from nexus.utilities.logger import get_logger
    private = {name: name + uuid4().hex for name in (
        "credential", "PEM", "body", "URI", "transaction_id", "endpoint", "error",
        "account", "key", "token", "ciphertext", "profile_path", "revision",
    )}
    source = RuntimeLogSource()
    source.attach(backend)
    try:
        get_logger("ConnectionExecutor").error(
            "Executor attempt failed", attempt=1, **private)
        data = source.snapshot()
        assert len(data["rows"]) == 1
        assert all(value not in json.dumps(data) for value in private.values())
        message = record()
        message.record.update(exception=None, file=Hostile(), function=Hostile())
        message.record["extra"].update(private)
        send(source, message)
        assert len(source.snapshot()["rows"]) == 2
        assert all(value not in json.dumps(source.snapshot()) for value in private.values())
    finally:
        source.close()


def test_ring_copy_retention_and_thread_safety(backend):
    source = RuntimeLogSource()
    assert source.snapshot()["state"] == "detached"
    assert source.snapshot()["attach_generation"] == 0
    source.attach(backend)
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: send(source, record()), range(270)))
        data = source.snapshot()
        assert len(data["rows"]) == 64
        assert data["evicted"] == 14
        assert data["truncated"] == 192
        assert data["oldest_sequence"] == 15
        assert data["latest_sequence"] == 270
        assert [r["sequence"] for r in data["rows"]] == list(range(207, 271))
        data["rows"][0]["message"] = "changed copy"
        data["rows"].clear()
        assert len(source.snapshot()["rows"]) == 64
        send(source, record(time=datetime(
            2026, 12, 4, 1, tzinfo=timezone(timedelta(hours=1)))))
        assert source.snapshot(1)["rows"][0]["timestamp"] == "2026-12-04T00:00:00.000000Z"
        source.close()
        before = source.snapshot()
        send(source, record())
        assert source.snapshot() == before
        source.attach(backend)
        assert source.snapshot()["discarded_on_attach"] == 256
        assert source.snapshot()["rows"] == []
    finally:
        source.close()


@pytest.mark.parametrize("limit", [0, 65, True, "1", Hostile()])
def test_snapshot_bounds(limit):
    with pytest.raises(ValueError):
        RuntimeLogSource().snapshot(limit)


@pytest.mark.asyncio
@pytest.mark.parametrize("broken", ["projection", "append"])
async def test_observer_failure_during_real_retry_no_raw_fallback(
    backend, monkeypatch, capsys, broken,
):
    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utils.policies import RetryPolicy
    executor = ConnectionExecutor()
    source = RuntimeLogSource()
    source.attach(backend)
    raw = "private-observer-" + uuid4().hex

    def fail(*args):
        raise RuntimeError(raw)

    if broken == "projection":
        monkeypatch.setattr(module, "_project", fail)
    else:
        monkeypatch.setattr(source, "_append", fail)
    calls = []

    async def work():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError(raw)
        return 17

    capsys.readouterr()
    try:
        assert await executor.attempt_with_retry(
            work, retry_policy=RetryPolicy(attempts=2)) == 17
        backend.complete()
        assert capsys.readouterr().err == ""
        assert len(calls) == 2
        data = source.snapshot()
        assert data["rows"] == []
        assert data["observer_failures"] >= 1
        assert raw not in json.dumps(data)
    finally:
        source.close()


def test_real_logger_threaded_delivery_and_ignored_fields(backend):
    from nexus.utilities.logger import get_logger
    logger = get_logger("ConnectionExecutor")
    source = RuntimeLogSource()
    source.attach(backend)
    try:
        def emit(i):
            logger.error("Executor attempt failed", attempt=i + 1,
                         error=Hostile(), body=Hostile(), profile=Hostile())
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(emit, range(8)))
        data = source.snapshot()
        assert len(data["rows"]) == 8
        assert sorted(r["attempt"] for r in data["rows"]) == list(range(1, 9))
        assert [r["sequence"] for r in data["rows"]] == list(range(1, 9))
        assert data["observer_failures"] == data["rejected"] == 0
    finally:
        source.close()
