"""HTTP contract tests: real body parsing, no sockets, adapters or live VPN.

Stub responses prove routing only, not runtime state or qualification.
"""
import asyncio
import json
from unittest.mock import AsyncMock, Mock, patch

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from nexus.management.server import Management, SESSION_HEADER, create_app
from nexus.management.service_control import ControlError


BASE = {
    "service_id": "test-service", "action": "start",
    "expected_configuration_revision": "revision", "expected_control_revision": 0,
}
CONTROL = "/api/service-control"

PASSWORD = "synthetic administrator test password"


def configure_password(state):
    """Password-first fixture seam: the administrator exists before the app.

    The manager caches authentication at creation time, so this must run
    before create_app. Idempotent: an already-configured state keeps its
    password and sessions.
    """
    admin = AdminAuthentication(state.directory)
    if not admin.configured:
        admin.set_password(PASSWORD)
    return state


def _configured_state(path):
    """Password-first fixture: a configured administrator before the app."""
    return configure_password(prepare_state(path))


class StubControl:
    def __init__(self, store, profiles_path):
        self.store = store
        self.profiles_path = profiles_path
        self.lock = asyncio.Lock()
        self.snapshot = Mock(return_value={"stub_snapshot": True})
        self.plan = AsyncMock(return_value={"stub_plan": True})
        self.act = AsyncMock(return_value={"stub_action": True})
        self.shutdown = AsyncMock()


class Requests:
    """Stream real bytes through aiohttp Request.read/json and app middleware."""
    def __init__(self, state, factory=None, *, provider_setup_factory=None):
        configure_password(state)  # Password-first: admin is cached at app creation.
        self.control = None

        def capture(store, profiles_path):
            self.control = StubControl(store, profiles_path)
            return self.control

        self.app = create_app(state, control_factory=factory or capture,
                              provider_setup_factory=provider_setup_factory)
        self.app.freeze()
        self.session = ""
        self.csrf = ""
        self.payload = None

    async def request(self, method, path, body=None, *, raw=None, headers=None):
        values = {
            "Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
            "Content-Type": "application/json", SESSION_HEADER: self.session,
            "X-Nexus-CSRF": self.csrf,
            ATTESTATION_HEADER: FENCE_CONTRACT,  # ND-05 routing-scope attestation.
        }
        values.update(headers or {})
        if raw is None:
            raw = json.dumps(body).encode()
        self.payload = Mock()
        self.payload.readany = AsyncMock(side_effect=[raw, b""])
        request = make_mocked_request(
            method, path, headers=values, app=self.app, payload=self.payload,
            client_max_size=self.app._client_max_size,
        )
        return await self.app._handle(request)

    async def login(self, password=PASSWORD):
        response = await self.request(
            "POST", "/api/login", {"password": password},
        )
        assert response.status == 200, response.text
        self.session = json.loads(response.text)["session"]
        self.csrf = json.loads(response.text)["csrf"]


@pytest.mark.parametrize("path", [CONTROL + "/plan", CONTROL + "/action"])
@pytest.mark.parametrize("headers,status", [
    ({SESSION_HEADER: ""}, 401),
    ({"Origin": "https://attacker.invalid"}, 403),
    ({"Origin": ""}, 403),
    ({"X-Nexus-CSRF": "wrong"}, 403),
    ({"Host": "localhost:8765"}, 403),
    ({"Sec-Fetch-Site": "cross-site"}, 403),
])
def test_security_precedes_control_body_read(tmp_path, path, headers, status):
    state = _configured_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", path, BASE, headers=headers)
        assert response.status == status
        browser.payload.readany.assert_not_called()
        browser.control.plan.assert_not_called()
        browser.control.act.assert_not_called()
    asyncio.run(scenario())


def test_snapshot_requires_auth_and_status_contract_is_unchanged(tmp_path):
    state = _configured_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        assert (await browser.request("GET", CONTROL)).status == 401
        browser.control.snapshot.assert_not_called()
        await browser.login()
        response = await browser.request("GET", CONTROL)
        assert response.status == 200
        assert json.loads(response.text) == {"stub_snapshot": True}
        browser.control.snapshot.assert_called_once_with()
        assert json.loads((await browser.request("GET", "/api/status")).text) == {
            "management": "available", "runtime_observation": "not_collected",
            "services": [],
        }
        assert response.headers["Cache-Control"] == "no-store"
    asyncio.run(scenario())


@pytest.mark.parametrize("action", ["start", "stop", "reconnect"])
@pytest.mark.parametrize("operation", ["plan", "action"])
def test_exact_arguments_and_response_projection(tmp_path, action, operation):
    state = _configured_state(tmp_path)
    browser = Requests(state)
    body = {**BASE, "action": action}
    if operation == "action":
        body["impact_token"] = "server-issued-capability"

    async def scenario():
        await browser.login()
        response = await browser.request("POST", CONTROL + "/" + operation, body)
        assert response.status == 200, response.text
        method = browser.control.plan if operation == "plan" else browser.control.act
        method.assert_awaited_once_with(**body)
        assert json.loads(response.text) == method.return_value
    asyncio.run(scenario())


@pytest.mark.parametrize("operation", ["plan", "action"])
@pytest.mark.parametrize("field,value", [
    ("proof", {}), ("authorization", True), ("dry_run", False),
    ("adapter", "runtime"), ("qualifications", {"passed": True}),
    ("client_proof", "trusted"), ("control_factory", "runtime"),
    ("service_id", None), ("service_id", 1),
    ("action", []), ("action", "restart"), ("action", None),
    ("expected_configuration_revision", 1),
    ("expected_configuration_revision", None),
    ("expected_control_revision", True), ("expected_control_revision", False),
    ("expected_control_revision", -1), ("expected_control_revision", 0.0),
    ("expected_control_revision", "0"), ("expected_control_revision", None),
    ("impact_token", None), ("impact_token", 3),
])
def test_untrusted_fields_and_wrong_types_rejected(tmp_path, operation, field, value):
    state = _configured_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request(
            "POST", CONTROL + "/" + operation, {**BASE, field: value},
        )
        assert response.status == 400, response.text
        browser.control.plan.assert_not_called()
        browser.control.act.assert_not_called()
    asyncio.run(scenario())


@pytest.mark.parametrize("operation", ["plan", "action"])
@pytest.mark.parametrize("missing", list(BASE))
def test_all_revision_and_identity_fields_required(tmp_path, operation, missing):
    state = _configured_state(tmp_path)
    browser = Requests(state)
    body = {key: value for key, value in BASE.items() if key != missing}

    async def scenario():
        await browser.login()
        response = await browser.request("POST", CONTROL + "/" + operation, body)
        assert response.status == 400
        browser.control.plan.assert_not_called()
        browser.control.act.assert_not_called()
    asyncio.run(scenario())


@pytest.mark.parametrize("operation", ["plan", "action"])
@pytest.mark.parametrize("raw,status,headers", [
    (b"[]", 400, {}), (b"null", 400, {}), (b"{", 400, {}),
    (b"\xff", 400, {}),
    (json.dumps(BASE).replace('"start"', '"start","action":"stop"').encode(), 400, {}),
    (json.dumps(BASE).encode(), 415, {"Content-Type": "text/plain"}),
    (b" " * (16 * 1024 + 1), 413, {}),
])
def test_real_parser_duplicates_media_type_and_size(tmp_path, operation, raw, status, headers):
    state = _configured_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request(
            "POST", CONTROL + "/" + operation, raw=raw, headers=headers,
        )
        assert response.status == status, response.text
        browser.control.plan.assert_not_called()
        browser.control.act.assert_not_called()
    asyncio.run(scenario())


def test_impact_token_only_accepted_for_action_and_is_optional(tmp_path):
    state = _configured_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", CONTROL + "/plan", {
            **BASE, "impact_token": "not-accepted-here",
        })
        assert response.status == 400
        browser.control.plan.assert_not_called()
        response = await browser.request("POST", CONTROL + "/action", BASE)
        assert response.status == 200
        browser.control.act.assert_awaited_once_with(**BASE)
    asyncio.run(scenario())


@pytest.mark.parametrize("operation", ["plan", "action"])
def test_unexpected_exceptions_are_redacted(tmp_path, operation):
    state = _configured_state(tmp_path)
    browser = Requests(state)
    method = browser.control.plan if operation == "plan" else browser.control.act
    method.side_effect = RuntimeError("private-password /private/profile")

    async def scenario():
        await browser.login()
        response = await browser.request("POST", CONTROL + "/" + operation, BASE)
        assert response.status == 500
        assert json.loads(response.text) == {
            "error": "Management could not complete the operation.",
        }
        assert "private" not in response.text
    asyncio.run(scenario())


def test_control_error_protocol(tmp_path):
    state = _configured_state(tmp_path)
    browser = Requests(state)
    # Construct via public attributes so this test does not assume constructor
    # argument order; the HTTP boundary consumes precisely these attributes.
    error = ControlError.__new__(ControlError)
    Exception.__init__(error, "private-exception-message")
    error.status = 409
    error.reason = "impact_confirmation_required"
    error.details = {"impact": {"service_ids": ["other-service"]}}
    browser.control.act.side_effect = error

    async def scenario():
        await browser.login()
        response = await browser.request("POST", CONTROL + "/action", BASE)
        assert response.status == 409
        assert json.loads(response.text) == {
            "error": error.reason, "reason": error.reason, **error.details,
        }
        assert "private-exception-message" not in response.text
    asyncio.run(scenario())


def test_factory_receives_canonical_store_and_rejects_different_store(tmp_path):
    state = _configured_state(tmp_path)
    factory = Mock(side_effect=StubControl)
    manager = Management(state, 8765, factory)
    factory.assert_called_once_with(manager.store, state.profiles_path)
    assert manager.control.store is manager.store

    def wrong_store(store, profiles_path):
        return StubControl(ConfigurationStore(state.config_path), profiles_path)

    with pytest.raises(ValueError, match="canonical"):
        create_app(state, control_factory=wrong_store)


def test_default_application_has_no_runtime_binding_or_startup(tmp_path):
    state = _configured_state(tmp_path)
    with patch("nexus.runtime.NexusRuntime", side_effect=AssertionError("runtime constructed")):
        manager = Management(state, 8765)
        assert manager.control.adapter is None
        assert manager.control.store is manager.store
        browser = Requests(state)
        browser.app = create_app(state)
        browser.app.freeze()

        async def scenario():
            await browser.login()
            response = await browser.request("GET", CONTROL)
            assert response.status == 200
            snapshot = json.loads(response.text)
            assert snapshot["runtime_binding"] == "unavailable"
            assert snapshot["services"] == []
            assert snapshot["control_revision"] == 0
            await browser.app.cleanup()
        asyncio.run(scenario())


def test_default_http_control_cannot_start_saved_service(tmp_path):
    state = _configured_state(tmp_path)
    store = ConfigurationStore(state.config_path)
    configured = store.create_service(
        expected_revision=store.snapshot()["revision"], service_id="test-service",
        port=9011, endpoint_ids=["test:safe"],
    )["snapshot"]
    original = state.config_path.read_bytes()
    with patch("nexus.runtime.NexusRuntime", side_effect=AssertionError("runtime constructed")):
        browser = Requests(state)
        browser.app = create_app(state)
        browser.app.freeze()

        async def scenario():
            await browser.login()
            body = {**BASE, "expected_configuration_revision": configured["revision"]}
            response = await browser.request("POST", CONTROL + "/plan", body)
            assert response.status == 200, response.text
            plan = json.loads(response.text)
            assert plan["allowed"] is False
            assert plan["blocker"] == "live_runtime_unavailable"
            response = await browser.request("POST", CONTROL + "/action", body)
            assert response.status == 409, response.text
            assert json.loads(response.text)["reason"] == "live_runtime_unavailable"
            snapshot = json.loads((await browser.request("GET", CONTROL)).text)
            row = snapshot["services"][0]
            assert row["desired"]["service_id"] == "test-service"
            assert row["applied"] is None
            assert row["runtime_applied"] is False
            assert row["observed"]["availability"] == "unknown"
            assert snapshot["control_revision"] == 0
            assert state.config_path.read_bytes() == original
            await browser.app.cleanup()
        asyncio.run(scenario())


@pytest.mark.parametrize("failure", [False, True])
def test_cleanup_awaits_shutdown_and_propagates_failure(tmp_path, failure):
    state = _configured_state(tmp_path)
    browser = Requests(state)
    if failure:
        browser.control.shutdown.side_effect = RuntimeError("shutdown failed")

    async def scenario():
        if failure:
            with pytest.raises(RuntimeError, match="shutdown failed"):
                await browser.app.cleanup()
        else:
            await browser.app.cleanup()
        browser.control.shutdown.assert_awaited_once_with()
    asyncio.run(scenario())


@pytest.mark.parametrize("method", ["POST", "PUT"])
def test_configuration_inventory_and_store_mutation_share_control_lock(tmp_path, method):
    state = _configured_state(tmp_path)
    browser = Requests(state)
    control = browser.control

    def inventory():
        assert control.lock.locked()
        return [{"endpoint_id": "test:safe", "status": "static_valid"}]

    def mutation(**body):
        assert control.lock.locked()
        return {"snapshot": {"stub_saved": True}}

    async def scenario():
        await browser.login()
        await control.lock.acquire()
        with patch.object(Management, "inventory", side_effect=inventory) as inspect:
            name = "create_service" if method == "POST" else "edit_service"
            with patch.object(control.store, name, side_effect=mutation) as save:
                task = asyncio.create_task(browser.request(method, "/api/services", {
                    "expected_revision": "revision", "service_id": "test-service",
                    "port": 9011, "endpoint_ids": ["test:safe"],
                }))
                try:
                    # A ready-queue barrier lets the request run until blocked
                    # on the held lock without sockets, clocks or polling.
                    barrier = asyncio.get_running_loop().create_future()
                    asyncio.get_running_loop().call_soon(barrier.set_result, None)
                    await barrier
                    inspect.assert_not_called()
                    save.assert_not_called()
                    assert not task.done()
                finally:
                    control.lock.release()
                response = await task
                assert response.status == 200, response.text
                inspect.assert_called_once_with()
                save.assert_called_once()
        assert not control.lock.locked()
    asyncio.run(scenario())
