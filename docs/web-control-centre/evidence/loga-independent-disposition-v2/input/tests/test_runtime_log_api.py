"""Actual protected dispatch and controlled runtime producer; no listening socket."""
import asyncio
import json
import time
from unittest.mock import patch
from uuid import uuid4

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.events import ManagementEvents
from nexus.management.server import Management, SESSION_HEADER, create_app
from nexus.observability.runtime_logs import RuntimeLogSource
from tests.test_management_server import Browser


PATH = "/api/runtime-logs"


def setup(tmp_path, source=None):
    state = prepare_state(tmp_path)
    ring = ManagementEvents()
    with patch("nexus.management.server.ManagementEvents", return_value=ring):
        app = create_app(state, runtime_log_source=source)
    app.freeze()
    return state, Browser(app), ring


def assert_protected(response):
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    assert "Access-Control-Allow-Origin" not in response.headers


def test_unconfigured_is_unavailable_not_healthy_empty(tmp_path):
    state, browser, ring = setup(tmp_path)

    async def scenario():
        assert (await browser.request("GET", PATH)).status == 401
        await browser.login(state)
        response = await browser.request("GET", PATH)
        assert response.status == 503
        assert json.loads(response.text) == {
            "error": "Runtime log source unavailable.",
            "state": "unavailable",
            "coverage": "connection_executor_attempt_failure_only",
        }
        assert_protected(response)
        assert ring.sequence == 0

    asyncio.run(scenario())


@pytest.mark.parametrize("headers,path,status", [
    ({SESSION_HEADER: ""}, PATH, 401),
    ({SESSION_HEADER: "untrusted-private-value"}, PATH, 401),
    ({SESSION_HEADER: "", "Cookie": "nexus_management_session=untrusted-private-value"}, PATH, 401),
    ({"Host": "localhost:8765"}, PATH, 403),
    ({"Host": "evil.invalid"}, PATH, 403),
    ({"Origin": "https://evil.invalid"}, PATH, 403),
    ({"Origin": "null"}, PATH, 403),
    ({"Sec-Fetch-Site": "cross-site"}, PATH, 403),
    ({"Forwarded": "untrusted-private-value"}, PATH, 403),
    ({"X-Forwarded-For": "untrusted-private-value"}, PATH, 403),
    ({"X-Forwarded-Host": "untrusted-private-value"}, PATH, 403),
    ({"X-Forwarded-Proto": "untrusted-private-value"}, PATH, 403),
    ({}, PATH + "?token=untrusted-private-value", 400),
])
def test_protection_precedes_source_read(tmp_path, headers, path, status, monkeypatch):
    source = RuntimeLogSource()
    state, browser, ring = setup(tmp_path, source)
    calls = []

    def forbidden(*args):
        calls.append(True)
        raise AssertionError("Source must not be read")

    monkeypatch.setattr(source, "snapshot", forbidden)

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", path, headers=headers)
        assert response.status == status
        assert "untrusted-private-value" not in response.text
        assert calls == [] and ring.sequence == 0
        assert_protected(response)

    asyncio.run(scenario())


def test_expiry_and_logout_prevent_source_read(tmp_path, monkeypatch):
    source = RuntimeLogSource()
    state, browser, ring = setup(tmp_path, source)
    calls = []
    snapshot = source.snapshot

    def observe(limit):
        calls.append(limit)
        return snapshot(limit)

    monkeypatch.setattr(source, "snapshot", observe)

    async def scenario():
        await browser.login(state)
        assert (await browser.request("GET", PATH, origin=None, csrf=False)).status == 200
        assert calls == [64]  # Existing GET policy, not a new CSRF exception.
        with patch("nexus.management.server.time.time", return_value=time.time() + 9 * 3600):
            assert (await browser.request("GET", PATH)).status == 401
        assert calls == [64]
        # A distinct fresh application/session proves logout separately from expiry.
        other_state, other, _ = setup(tmp_path / "other", source)
        await other.login(other_state)
        assert (await other.request("POST", "/api/logout", {})).status == 200
        assert (await other.request("GET", PATH)).status == 401
        assert calls == [64] and ring.sequence == 0

    asyncio.run(scenario())


def test_valid_session_cookie_cannot_replace_explicit_header(tmp_path, monkeypatch):
    source = RuntimeLogSource()
    state, browser, _ = setup(tmp_path, source)
    calls = []
    snapshot = source.snapshot

    def observe(limit):
        calls.append(limit)
        return snapshot(limit)

    monkeypatch.setattr(source, "snapshot", observe)

    async def scenario():
        await browser.login(state)
        valid_session = browser.cookie
        response = await browser.request("GET", PATH, cookie=False,
            headers={"Cookie": "nexus_management_session=" + valid_session})
        assert response.status == 401 and calls == []
        assert valid_session not in response.text
        assert_protected(response)
        # The same capability works only through the established explicit header.
        assert (await browser.request("GET", PATH)).status == 200
        assert calls == [64]

    asyncio.run(scenario())


def test_exact_type_only_no_duck_or_subclass_callbacks(tmp_path):
    state = prepare_state(tmp_path)
    calls = []

    class Duck:
        def snapshot(self, *args):
            calls.append(True)
            raise AssertionError

    class Derived(RuntimeLogSource):
        pass

    for value in (Duck(), Derived(), False, {}, object()):
        with pytest.raises(TypeError, match="qualified RuntimeLogSource"):
            create_app(state, runtime_log_source=value)
        with pytest.raises(TypeError, match="qualified RuntimeLogSource"):
            Management(state, 8765, runtime_log_source=value)
    assert calls == []


def test_source_failure_fixed_503_without_raw_exception_or_events(tmp_path, monkeypatch):
    source = RuntimeLogSource()
    state, browser, ring = setup(tmp_path, source)
    secret = uuid4().hex

    def failure(limit):
        assert limit == 64
        raise RuntimeError(secret)

    monkeypatch.setattr(source, "snapshot", failure)

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", PATH)
        assert response.status == 503 and secret not in response.text
        assert json.loads(response.text)["state"] == "unavailable"
        assert_protected(response)
        assert ring.sequence == 0

    asyncio.run(scenario())


def test_real_retry_to_authenticated_snapshot_no_control_or_secret_flow(tmp_path, monkeypatch):
    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utilities.logger import _logger
    from nexus.utils.policies import RetryPolicy

    executor = ConnectionExecutor(dry_run=True)
    source = RuntimeLogSource()
    state, browser, ring = setup(tmp_path, source)
    secret = uuid4().hex
    calls = []
    result = object()

    async def work():
        calls.append(len(calls) + 1)
        if len(calls) == 1:
            raise RuntimeError(secret)
        return result

    async def scenario():
        await browser.login(state)
        token, csrf = browser.cookie, browser.csrf
        detached = json.loads((await browser.request("GET", PATH)).text)
        assert detached["state"] == "detached" and detached["rows"] == []
        assert source._handle is None  # Construction/read never attach.
        source.attach(_logger)
        before_handle = source._handle
        try:
            assert await executor.attempt_with_retry(
                work, endpoint=secret, transaction_id=secret,
                retry_policy=RetryPolicy(attempts=2, delay_seconds=0),
            ) is result
            assert calls == [1, 2]
            before = source.snapshot()
            # Retained runtime evidence does not depend on desired config reads.
            def no_config(*args, **kwargs):
                raise AssertionError("Read must not consult configuration")
            monkeypatch.setattr("nexus.management.configuration.ConfigurationStore.snapshot", no_config)
            response = await browser.request("GET", PATH)
            assert response.status == 200
            page = json.loads(response.text)
            assert page == before and page["state"] == "attached"
            assert page["coverage"] == "connection_executor_attempt_failure_only"
            assert len(page["rows"]) == 1
            row = page["rows"][0]
            assert row["attempt"] == 1 and row["dry_run"] is True
            assert row["execution_context"] == "dry_run_test"
            assert row["scope"] == "runtime_retry_log_only_not_health"
            assert set(row) == {
                "timestamp", "attempt", "dry_run", "execution_context", "severity",
                "kind", "message", "source", "scope", "sequence", "attach_generation",
            }
            for value in (secret, token, csrf, state.key_path.read_text().strip()):
                assert value not in response.text
            assert_protected(response)
            assert ring.sequence == 0 and source.snapshot() == before
            assert source._handle == before_handle
            # Cleanup still owns control shutdown, not the borrowed log source.
            await browser.app.cleanup()
            assert source._handle == before_handle and source.snapshot() == before
        finally:
            source.close()
        retained = json.loads((await browser.request("GET", PATH)).text)
        assert retained["state"] == "detached" and retained["rows"] == before["rows"]

    asyncio.run(scenario())


def test_fixed_bounded_page_and_loss_metadata_no_read_feedback(tmp_path):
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
            for _ in range(2):
                response = await browser.request("GET", PATH)
                page = json.loads(response.text)
                assert response.status == 200 and page == before
                assert len(page["rows"]) == 64
                assert [row["attempt"] for row in page["rows"]] == list(range(207, 271))
                assert page["capacity"] == 256 and page["evicted"] == 14
                assert page["truncated"] == 192
                assert "not_continuous_or_durable_audit" in page["retention"]
            assert source.snapshot() == before and ring.sequence == 0

        asyncio.run(scenario())
    finally:
        source.close()
