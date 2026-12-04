"""Bounded runtime snapshot download through canonical protected offline dispatch."""
import asyncio
import json
from uuid import uuid4

import pytest

from nexus.observability.runtime_logs import RuntimeLogSource
from tests.test_runtime_log_api import PATH, assert_protected, setup


EXPORT = PATH + "/export"
ATTACHMENT = 'attachment; filename="nexus-runtime-retry-logs.json"'


def assert_download(response):
    assert response.status == 200
    assert response.content_type == "application/json"
    assert response.headers["Content-Disposition"] == ATTACHMENT
    assert_protected(response)


def test_real_retry_export_matches_get_without_secret_or_feedback(tmp_path):
    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utilities.logger import _logger
    from nexus.utils.policies import RetryPolicy

    executor = ConnectionExecutor(dry_run=True)
    source = RuntimeLogSource()
    state, browser, ring = setup(tmp_path, source)
    source.attach(_logger)
    handle = source._handle
    private = uuid4().hex
    calls = []
    expected = object()

    async def work():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError(private)
        return expected

    async def scenario():
        await browser.login(state)
        assert await executor.attempt_with_retry(
            work, endpoint=private, transaction_id=private,
            retry_policy=RetryPolicy(attempts=2, delay_seconds=0)) is expected
        assert calls == [1, 1]
        before = source.snapshot()
        ordinary = await browser.request("GET", PATH)
        exported = await browser.request("GET", EXPORT)
        assert ordinary.status == 200 and "Content-Disposition" not in ordinary.headers
        assert_download(exported)
        assert ordinary.body == exported.body
        page = json.loads(exported.text)
        assert page == before and page["state"] == "attached"
        assert page["coverage"] == "connection_executor_attempt_failure_only"
        assert page["retention"] == "volatile_attach_window_not_continuous_or_durable_audit"
        assert page["snapshot_limit"] == 64
        row, = page["rows"]
        assert row["attempt"] == 1 and row["dry_run"] is True
        assert row["execution_context"] == "dry_run_test"
        assert row["scope"] == "runtime_retry_log_only_not_health"
        assert set(row) == {
            "timestamp", "attempt", "dry_run", "execution_context", "severity",
            "kind", "message", "source", "scope", "sequence", "attach_generation",
        }
        assert all(value not in exported.text for value in (
            private, browser.cookie, browser.csrf, state.key_path.read_text().strip()))
        assert source.snapshot() == before and source._handle == handle
        assert ring.sequence == 0
        # Still borrowed: unchanged application cleanup does not own this handle.
        await browser.app.cleanup()
        assert source._handle == handle and source.snapshot() == before

    try:
        asyncio.run(scenario())
    finally:
        source.close()


def test_export_is_one_bounded_page_with_actual_loss_metadata(tmp_path):
    from nexus.utilities.logger import _logger, get_logger
    facade = get_logger("ConnectionExecutor")
    source = RuntimeLogSource()
    source.attach(_logger)
    try:
        for attempt in range(1, 271):
            facade.error("Executor attempt failed", attempt=attempt, dry_run=True)
        state, browser, ring = setup(tmp_path, source)

        async def scenario():
            await browser.login(state)
            before = source.snapshot()
            ordinary = await browser.request("GET", PATH)
            exported = await browser.request("GET", EXPORT)
            assert_download(exported)
            assert ordinary.body == exported.body and "Content-Disposition" not in ordinary.headers
            page = json.loads(exported.text)
            assert page == before and len(page["rows"]) == 64
            assert [row["attempt"] for row in page["rows"]] == list(range(207, 271))
            assert page["capacity"] == 256 and page["snapshot_limit"] == 64
            assert page["evicted"] == 14 and page["truncated"] == 192
            assert page["oldest_sequence"] == 15 and page["latest_sequence"] == 270
            assert page["retention"] == "volatile_attach_window_not_continuous_or_durable_audit"
            assert source.snapshot() == before and ring.sequence == 0

        asyncio.run(scenario())
    finally:
        source.close()


@pytest.mark.parametrize("failing_source", [False, True])
def test_export_unavailable_503_is_not_a_download(tmp_path, monkeypatch, failing_source):
    source = RuntimeLogSource() if failing_source else None
    state, browser, ring = setup(tmp_path, source)
    private = uuid4().hex
    calls = []

    if source is not None:
        def fail(limit):
            calls.append(limit)
            raise RuntimeError(private)
        monkeypatch.setattr(source, "snapshot", fail)

    async def scenario():
        await browser.login(state)
        ordinary = await browser.request("GET", PATH)
        exported = await browser.request("GET", EXPORT)
        assert ordinary.status == exported.status == 503
        assert "Content-Disposition" not in ordinary.headers
        assert "Content-Disposition" not in exported.headers
        assert ordinary.body == exported.body
        assert json.loads(exported.text) == {
            "error": "Runtime log source unavailable.",
            "state": "unavailable",
            "coverage": "connection_executor_attempt_failure_only",
        }
        assert private not in exported.text
        assert_protected(exported)
        assert calls == ([64, 64] if failing_source else [])
        assert ring.sequence == 0
        if source is not None:
            assert source._handle is None and source._generation == 0

    asyncio.run(scenario())


@pytest.mark.parametrize("suffix,options,status", [
    ("", {"cookie": False}, 401),
    ("", {"origin": "https://invalid.example"}, 403),
    ("?token=not-a-capability", {}, 400),
    ("", {"headers": {"Forwarded": "not-a-capability"}}, 403),
])
def test_export_protection_precedes_source_call(tmp_path, monkeypatch, suffix, options, status):
    source = RuntimeLogSource()
    state, browser, ring = setup(tmp_path, source)
    calls = []

    def forbidden(*args):
        calls.append(True)
        raise AssertionError("Source must not be read")

    monkeypatch.setattr(source, "snapshot", forbidden)

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", EXPORT + suffix, **options)
        assert response.status == status
        assert "Content-Disposition" not in response.headers
        assert "not-a-capability" not in response.text
        assert_protected(response)
        assert calls == [] and ring.sequence == 0
        assert source._handle is None and source._generation == 0

    asyncio.run(scenario())


def test_detached_empty_export_is_honest_and_never_attaches(tmp_path):
    source = RuntimeLogSource()
    state, browser, ring = setup(tmp_path, source)

    async def scenario():
        await browser.login(state)
        before = source.snapshot()
        exported = await browser.request("GET", EXPORT)
        ordinary = await browser.request("GET", PATH)
        assert_download(exported)
        assert ordinary.body == exported.body and "Content-Disposition" not in ordinary.headers
        page = json.loads(exported.text)
        assert page == before and page["state"] == "detached" and page["rows"] == []
        assert page["attach_generation"] == 0
        assert source._handle is None and source.snapshot() == before
        assert ring.sequence == 0

    asyncio.run(scenario())
