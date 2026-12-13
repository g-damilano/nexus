"""ND-05 routing-scope qualification fence: frozen semantic oracles.

Fixture-only, in-process dispatch; no listening socket and no live VPN.
These tests are the authority for the fence contract; the prior routing-scope
fixture slice receipt does not define fence behavior. Oracles pinned here:

(a) unattested requests on ND-05 operations are refused (403 with a fixed
    routing_scope_* reason code) and reach neither handler nor event record;
(b) attested requests pass the fence and reach the handler;
(c) the fence sits behind session authentication (401) and CSRF (403);
(d) no bypass via missing, duplicate or wrong attestation; body-carried
    attestation is not an attestation;
(e) endpoints outside the fenced operation set are unaffected.

Only fixed reason-code vocabulary is asserted; caller-supplied text is never
echoed into the refusal body.
"""
import asyncio
import json
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import make_mocked_request

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.qualification_fence import (
    ATTESTATION_HEADER, FENCE_CONTRACT, check_operation, evaluate_attestation,
)
from nexus.management.server import SESSION_HEADER, create_app

PASSWORD = "synthetic administrator test password"

FENCED = (
    ("POST", "/api/service-control/plan"),
    ("POST", "/api/service-control/action"),
    ("POST", "/api/services"),
    ("PUT", "/api/services"),
)

# The control contract requires the configuration revision as a string.
PLAN_BODY = {
    "service_id": "unknown-service",
    "action": "stop",
    "expected_configuration_revision": "0",
    "expected_control_revision": 0,
}
SERVICES_BODY = {"expected_revision": 0, "service_id": "s", "port": 9011, "endpoint_ids": []}


class Browser:
    """Minimal dispatch helper mirroring tests/test_management_server.py."""

    def __init__(self, app):
        self.app = app
        self.cookie = ""
        self.csrf = ""

    async def request(self, method, path, body=None, *, csrf=True, cookie=True, headers=None):
        values = {
            "Host": "127.0.0.1:8765",
            "Content-Type": "application/json",
            "Origin": "http://127.0.0.1:8765",
        }
        if csrf:
            values["X-Nexus-CSRF"] = self.csrf
        if cookie and self.cookie:
            values[SESSION_HEADER] = self.cookie
        values.update(headers or {})
        return await self.raw_request(method, path, body, pairs=list(values.items()))

    async def raw_request(self, method, path, body, pairs):
        # Pair-list headers preserve duplicate lines that a merged dict cannot.
        request = make_mocked_request(method, path, headers=pairs, app=self.app)
        with patch.object(type(request), "json", AsyncMock(return_value=body)):
            return await self.app._handle(request)

    async def login(self, password=PASSWORD):
        response = await self.request(
            "POST", "/api/login", {"password": password})
        assert response.status == 200
        payload = json.loads(response.text)
        self.cookie = payload["session"]
        self.csrf = payload["csrf"]


def run(coro):
    return asyncio.run(coro)


def setup(tmp_path):
    state = prepare_state(tmp_path)
    AdminAuthentication(state.directory).set_password(PASSWORD)
    app = create_app(state)
    app.freeze()
    return state, app, Browser(app)


def assert_refusal(response, reason):
    assert response.status == 403
    assert response.headers["Content-Type"].startswith("application/json")
    body = json.loads(response.text)
    assert set(body) == {"error", "reason"}
    assert body["reason"] == reason


def test_pure_evaluation_vocabulary():
    assert FENCE_CONTRACT == "nexus.routing-scope/1"
    assert evaluate_attestation([]) == "routing_scope_attestation_missing"
    assert evaluate_attestation([FENCE_CONTRACT]) is None
    assert evaluate_attestation(["nexus.routing-scope/0"]) == "routing_scope_attestation_invalid"
    assert evaluate_attestation([""]) == "routing_scope_attestation_invalid"
    assert evaluate_attestation([FENCE_CONTRACT, FENCE_CONTRACT]) == "routing_scope_attestation_ambiguous"
    # Membership lives in the pure function so unfenced endpoints are testable.
    assert check_operation("GET", "/api/services", []) is None
    assert check_operation("DELETE", "/api/services", []) is None
    assert check_operation("GET", "/api/service-control/plan", []) is None
    refusal = check_operation("POST", "/api/services", [])
    assert refusal is not None and refusal.reason == "routing_scope_attestation_missing"


def test_unattested_fenced_operations_refused_without_side_effects(tmp_path):
    state, app, browser = setup(tmp_path)

    async def scenario():
        await browser.login()
        before = json.loads((await browser.request("GET", "/api/events")).text)
        for method, path in FENCED:
            body = PLAN_BODY if path.endswith("/plan") else SERVICES_BODY
            response = await browser.request(method, path, body)
            assert_refusal(response, "routing_scope_attestation_missing")
        # No handler ran and no event entered the ring: the page is unchanged.
        after = json.loads((await browser.request("GET", "/api/events")).text)
        assert after == before
        assert after["latest_sequence"] == before["latest_sequence"]

    run(scenario())


def test_wrong_attestation_value_refused_and_body_is_not_attestation(tmp_path):
    state, app, browser = setup(tmp_path)

    async def scenario():
        await browser.login()
        for value in ("nexus.routing-scope/0", "nexus.routing-scope/2", "", "nexus.routing-scope/1 "):
            response = await browser.request(
                "POST", "/api/service-control/plan", PLAN_BODY,
                headers={ATTESTATION_HEADER: value})
            assert_refusal(response, "routing_scope_attestation_invalid")
        # A contract value carried in the body does not attest the request.
        body = dict(PLAN_BODY)
        body["routing_scope_attestation"] = FENCE_CONTRACT
        response = await browser.request("POST", "/api/service-control/plan", body)
        assert_refusal(response, "routing_scope_attestation_missing")

    run(scenario())


def test_duplicate_attestation_headers_refused(tmp_path):
    state, app, browser = setup(tmp_path)

    async def scenario():
        await browser.login()
        base = [
            ("Host", "127.0.0.1:8765"),
            ("Content-Type", "application/json"),
            ("Origin", "http://127.0.0.1:8765"),
            ("X-Nexus-CSRF", browser.csrf),
            (SESSION_HEADER, browser.cookie),
        ]
        # Two identical contract lines are ambiguous even when both are valid.
        response = await browser.raw_request(
            "POST", "/api/service-control/action", PLAN_BODY,
            base + [(ATTESTATION_HEADER, FENCE_CONTRACT), (ATTESTATION_HEADER, FENCE_CONTRACT)])
        assert_refusal(response, "routing_scope_attestation_ambiguous")
        # A duplicate carrying a differing value is equally refused.
        response = await browser.raw_request(
            "PUT", "/api/services", SERVICES_BODY,
            base + [(ATTESTATION_HEADER, FENCE_CONTRACT), (ATTESTATION_HEADER, "nexus.routing-scope/0")])
        assert_refusal(response, "routing_scope_attestation_ambiguous")

    run(scenario())


def test_attested_request_reaches_handler(tmp_path):
    state, app, browser = setup(tmp_path)

    async def scenario():
        await browser.login()
        # Fence passes; the control handler runs and rejects an unmanaged service.
        # Any non-fence status proves the handler was reached.
        response = await browser.request(
            "POST", "/api/service-control/plan", PLAN_BODY,
            headers={ATTESTATION_HEADER: FENCE_CONTRACT})
        assert response.status == 409
        assert json.loads(response.text)["reason"] == "service_not_managed"
        # Same for the services boundary: fence passes, handler validation answers.
        response = await browser.request(
            "POST", "/api/services", {},
            headers={ATTESTATION_HEADER: FENCE_CONTRACT})
        assert response.status == 400
        assert "routing_scope" not in response.text

    run(scenario())


def test_authentication_and_csrf_precede_fence(tmp_path):
    state, app, browser = setup(tmp_path)

    async def scenario():
        # No session: session-auth 401 fires before the fence could apply.
        anonymous = await Browser(app).request(
            "POST", "/api/service-control/plan", PLAN_BODY, cookie=False)
        assert anonymous.status == 401
        await browser.login()
        # CSRF failure fires before the fence, with the fixed CSRF refusal.
        no_csrf = await browser.request(
            "POST", "/api/services", SERVICES_BODY, csrf=False)
        assert no_csrf.status == 403
        assert no_csrf.text == "Reload the page before saving."

    run(scenario())


def test_unfenced_endpoints_unaffected(tmp_path):
    state, app, browser = setup(tmp_path)

    async def scenario():
        await browser.login()
        assert (await browser.request("GET", "/api/configuration")).status == 200
        assert (await browser.request("GET", "/api/service-control")).status == 200
        assert (await browser.request("GET", "/api/events")).status == 200
        assert (await browser.request("POST", "/api/logout", {})).status == 200

    run(scenario())