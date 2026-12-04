"""Explicit owner lifecycle, real aiohttp contexts/dispatch; no listening socket."""
import asyncio
import json
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.server import Management, create_app
from nexus.observability.runtime_logs import RuntimeLogSource
from tests.test_management_server import Browser
from tests.test_runtime_log_api import PATH, assert_protected


def setup_owner(tmp_path, **options):
    state = prepare_state(tmp_path)
    managers = []

    def construct(*args, **kwargs):
        manager = Management(*args, **kwargs)
        managers.append(manager)
        return manager

    with patch("nexus.management.server.Management", side_effect=construct):
        app = create_app(state, **options)
    manager, = managers
    manager.control.shutdown = AsyncMock()
    return state, Browser(app), manager


def test_owned_startup_retry_api_shutdown_and_idempotent_cleanup(tmp_path, monkeypatch):
    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utilities.logger import _logger
    from nexus.utils.policies import RetryPolicy

    executor = ConnectionExecutor(dry_run=True)  # Real configured canonical backend.
    state, browser, manager = setup_owner(tmp_path, runtime_log_backend=_logger)
    source = manager.runtime_log_source
    assert type(source) is RuntimeLogSource
    assert source._handle is None and source.snapshot()["state"] == "detached"
    assert source.snapshot()["attach_generation"] == 0
    close_calls = []
    close = source.close

    def observe_close():
        close_calls.append(True)
        close()

    monkeypatch.setattr(source, "close", observe_close)
    private = uuid4().hex
    shutdown_calls = []
    retry_calls = []
    legacy = []
    capture = _logger.add(lambda message: legacy.append(message.record["message"]),
                          format="", catch=False)

    async def retry():
        calls = []
        expected = object()

        async def work():
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError(private)
            return expected

        assert await executor.attempt_with_retry(
            work, endpoint=private, transaction_id=private,
            retry_policy=RetryPolicy(attempts=2, delay_seconds=0)) is expected
        assert calls == [1, 1]
        retry_calls.append(len(calls))

    async def shutdown():
        shutdown_calls.append(source.snapshot()["state"])
        await retry()  # Final real producer record must be observed before close.

    manager.control.shutdown = shutdown
    browser.app.freeze()

    async def scenario():
        await browser.login(state)
        before_start = json.loads((await browser.request("GET", PATH)).text)
        assert before_start["state"] == "detached" and before_start["rows"] == []
        await browser.app.startup()
        assert source.snapshot()["state"] == "attached"
        await retry()
        response = await browser.request("GET", PATH)
        assert response.status == 200
        assert_protected(response)
        page = json.loads(response.text)
        assert page == source.snapshot() and len(page["rows"]) == 1
        assert private not in response.text
        assert browser.cookie not in response.text and browser.csrf not in response.text
        assert state.key_path.read_text().strip() not in response.text
        row = page["rows"][0]
        assert row["attempt"] == 1 and row["dry_run"] is True
        assert row["execution_context"] == "dry_run_test"
        assert row["scope"] == "runtime_retry_log_only_not_health"
        await browser.app.cleanup()
        final = source.snapshot()
        assert final["state"] == "detached" and source._handle is None
        assert [row["sequence"] for row in final["rows"]] == [1, 2]
        assert shutdown_calls == ["attached"] and retry_calls == [2, 2]
        assert close_calls == [True]
        await browser.app.cleanup()
        assert shutdown_calls == ["attached"] and close_calls == [True]
        assert source.snapshot() == final
        old = len(legacy)
        executor.logger.info("Synthetic remaining-sink control")
        assert len(legacy) == old + 1
        assert manager.events.sequence == 0

    try:
        asyncio.run(scenario())
    finally:
        close()  # Test-owned emergency cleanup, not another app lifecycle call.
        _logger.remove(capture)


@pytest.mark.parametrize("borrowed", [False, True])
def test_default_and_borrowed_keep_original_cleanup_ownership(tmp_path, borrowed):
    from nexus.utilities.logger import _logger, get_logger
    get_logger("ConnectionExecutor")
    source = RuntimeLogSource() if borrowed else None
    if source is not None:
        source.attach(_logger)
    state, browser, manager = setup_owner(tmp_path, runtime_log_source=source)
    before = source._handle if source is not None else None
    browser.app.freeze()

    async def scenario():
        await browser.app.startup()
        await browser.login(state)
        response = await browser.request("GET", PATH)
        assert response.status == (200 if borrowed else 503)
        await browser.app.cleanup()
        manager.control.shutdown.assert_awaited_once_with()
        if borrowed:
            assert source._handle == before and source.snapshot()["state"] == "attached"
        else:
            assert manager.runtime_log_source is None

    try:
        asyncio.run(scenario())
    finally:
        if source is not None:
            source.close()


def test_both_arguments_rejected_before_manager_or_state_effects():
    with patch("nexus.management.server.Management") as manager:
        with pytest.raises(ValueError, match="^Choose a borrowed source or an owned backend, not both\\.$"):
            create_app(object(), runtime_log_source=object(), runtime_log_backend=object())
        manager.assert_not_called()


def test_invalid_backend_fails_only_at_startup_without_reflection(tmp_path):
    class Untrusted:
        def __str__(self):
            raise AssertionError("No str callback")

        def __repr__(self):
            raise AssertionError("No repr callback")

    _, browser, manager = setup_owner(tmp_path, runtime_log_backend=Untrusted())
    source = manager.runtime_log_source
    assert source._handle is None
    browser.app.freeze()

    async def scenario():
        with pytest.raises(TypeError, match="^Existing Loguru backend required$"):
            await browser.app.startup()
        assert source._handle is None and source.snapshot()["state"] == "detached"
        await browser.app.cleanup()
        manager.control.shutdown.assert_not_awaited()

    asyncio.run(scenario())


def test_ordinary_attach_failure_closes_partial_handle_and_preserves_identity(tmp_path, monkeypatch):
    from nexus.utilities.logger import _logger, get_logger
    get_logger("ConnectionExecutor")
    _, browser, manager = setup_owner(tmp_path, runtime_log_backend=_logger)
    source = manager.runtime_log_source
    attach, close = source.attach, source.close
    calls = []
    failure = RuntimeError("Synthetic attach failure")

    def fail(backend):
        attach(backend)
        assert source._handle is not None
        calls.append("attach")
        raise failure

    def observe_close():
        calls.append("close")
        close()

    monkeypatch.setattr(source, "attach", fail)
    monkeypatch.setattr(source, "close", observe_close)
    browser.app.freeze()

    async def scenario():
        with pytest.raises(RuntimeError) as caught:
            await browser.app.startup()
        assert caught.value is failure
        assert calls == ["attach", "close"] and source._handle is None
        assert source.snapshot()["state"] == "detached"
        await browser.app.cleanup()
        assert calls == ["attach", "close"]
        manager.control.shutdown.assert_not_awaited()

    asyncio.run(scenario())


def test_downstream_startup_failure_standard_cleanup_detaches(tmp_path):
    from nexus.utilities.logger import _logger, get_logger
    get_logger("ConnectionExecutor")
    _, browser, manager = setup_owner(tmp_path, runtime_log_backend=_logger)
    source = manager.runtime_log_source
    failure = RuntimeError("Synthetic downstream startup failure")
    reached = []

    async def later(application):
        reached.append(source.snapshot()["state"])
        raise failure

    browser.app.on_startup.append(later)
    browser.app.freeze()

    async def scenario():
        with pytest.raises(RuntimeError) as caught:
            await browser.app.startup()
        assert caught.value is failure and reached == ["attached"]
        assert source._handle is not None  # Explicit standard cleanup required.
        await browser.app.cleanup()
        assert source._handle is None and source.snapshot()["state"] == "detached"
        manager.control.shutdown.assert_awaited_once_with()
        await browser.app.cleanup()
        manager.control.shutdown.assert_awaited_once_with()

    asyncio.run(scenario())


@pytest.mark.parametrize("cancel", [False, True])
def test_shutdown_failure_or_cancellation_always_detaches_original_identity(tmp_path, cancel):
    from nexus.utilities.logger import _logger, get_logger
    get_logger("ConnectionExecutor")
    _, browser, manager = setup_owner(tmp_path, runtime_log_backend=_logger)
    source = manager.runtime_log_source
    failure = asyncio.CancelledError() if cancel else RuntimeError("Synthetic shutdown failure")
    manager.control.shutdown.side_effect = failure
    browser.app.freeze()

    async def scenario():
        await browser.app.startup()
        assert source._handle is not None
        with pytest.raises(type(failure)) as caught:
            await browser.app.cleanup()
        assert caught.value is failure
        assert source._handle is None and source.snapshot()["state"] == "detached"
        manager.control.shutdown.assert_awaited_once_with()
        await browser.app.cleanup()
        manager.control.shutdown.assert_awaited_once_with()

    asyncio.run(scenario())


def test_reads_auth_rejects_and_logout_do_not_change_owned_subscription(tmp_path):
    from nexus.utilities.logger import _logger, get_logger
    get_logger("ConnectionExecutor")
    state, browser, manager = setup_owner(tmp_path, runtime_log_backend=_logger)
    source = manager.runtime_log_source
    browser.app.freeze()

    async def scenario():
        await browser.app.startup()
        handle = source._handle
        before = source.snapshot()
        try:
            assert (await browser.request("GET", PATH)).status == 401
            await browser.login(state)
            assert (await browser.request("GET", PATH)).status == 200
            assert (await browser.request("GET", PATH, origin="https://invalid.example")).status == 403
            assert (await browser.request("POST", "/api/logout", {})).status == 200
            assert (await browser.request("GET", PATH)).status == 401
            assert source._handle == handle and source.snapshot() == before
            manager.control.shutdown.assert_not_awaited()
        finally:
            await browser.app.cleanup()
        assert source._handle is None
        manager.control.shutdown.assert_awaited_once_with()

    asyncio.run(scenario())
