"""ND-08 public /status route integration slice (L61).

Oracle frozen before replay. In-process aiohttp request dispatch only, no
listening socket and no live VPN. Source requirements:

- DEPLOYMENT-SPECIFICATION.md Sec. 0.6 (lines 79-85): login-free sanitized
  status surface; Sec. 0.8 ND-08 (line 115) route mandate.
- Explicit public-status-observation-contract-20261211 v2 route delta; v1
  fixture API remains unchanged in the same mirrored projection module.
- Same public posture as /health: GET-only registration, no session, no
  caller input reaches the projection, sanitization by fixed vocabulary.
- Fail-closed: this surface collects no routing observations, so routing
  components project unavailable evidence and the overall state stays
  unknown. Absence of evidence never yields green.
- Non-GET conventions follow the existing middleware: same-origin 403
  before CSRF/session 403, then router 405 for a session-authenticated POST.
- Mirror parity: src/nexus and nexus copies are byte-identical; the
  packaged projection copy is byte-identical to the fixture seam.

Non-claims: no live status-page qualification, no seeded-fault live
qualification, no independent responder/monitor (separate deployment
authority), no register closure.
"""
import asyncio
import json
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.server import SESSION_HEADER, create_app

PASSWORD = "synthetic administrator test password"
from nexus.management.status_projection import (
    PUBLIC_CONTRACT, CORE_COMPONENTS, DNS_COMPONENT, DESIGN_SAME_PROCESS, EVIDENCE_STATES,
    FLAGS, STATES, project_status,
)

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]

# Canary hostile payloads: identical vocabulary to the fixture-seam family
# (tests/test_management_status_projection.py HOSTILE_CANARIES). Every string
# must be absent from the serialized public route response.
HOSTILE_CANARIES = (
    "203.0.113.77", "10.10.0.5", "client-192-0-2-44",
    "vpn-core-eu-west-profile", "internal-dns-01.corp.example",
    "user:jdoe-42", "password=hunter2-fixture", "token:abc123fixture",
    "GET /admin?secret=1 raw-log-line", "Traceback (most recent call last):",
    "db_password=fixture-secret", "bytes_downloaded=9182736455",
)

# Frozen expected payload for the server-fixed observations. Written literally
# as the oracle, not recomputed from the handler.
EXPECTED_STATUS = {
    "contract": "nexus.status-projection/2",
    "overall": "unknown",
    "design": "same_process_status_endpoint",
    "answerable": True,
    "components": [
        {"component": "management", "state": "operational", "evidence": "observed"},
        {"component": "routing_ingress", "state": "unknown", "evidence": "unavailable"},
        {"component": "routing_egress", "state": "unknown", "evidence": "unavailable"},
        {"component": "dns", "state": "unknown", "evidence": "unavailable"},
    ],
    "observation_scope": "passive_request_history_only",
    "request_path": {
        "state": "unknown", "evidence_kind": "unavailable", "last_observed_minute": None,
        "freshness": "unavailable", "binding": "unknown",
        "incidents": {"current": "unknown", "previous": "unknown"},
    },
    "flags": {flag: False for flag in (
        "qualified_live_status_page", "logged_out_browser_qualified",
        "seeded_fault_qualified", "configured_reachability_qualified",
        "detection_time_measured", "independent_monitor_deployed",
        "independent_agent_reviewed")},
}


class Browser:
    def __init__(self, app):
        self.app = app
        self.cookie = ""
        self.csrf = ""

    async def request(self, method, path, body=None, *, origin="http://127.0.0.1:8765",
                      host="127.0.0.1:8765", csrf=True, cookie=True, headers=None):
        values = {"Host": host, "Content-Type": "application/json"}
        if origin is not None:
            values["Origin"] = origin
        if csrf:
            values["X-Nexus-CSRF"] = self.csrf
        if cookie and self.cookie:
            values[SESSION_HEADER] = self.cookie
        values.update(headers or {})
        request = make_mocked_request(method, path, headers=values, app=self.app)
        with patch.object(type(request), "json", AsyncMock(return_value=body)):
            return await self.app._handle(request)

    async def login(self, password=PASSWORD):
        response = await self.request(
            "POST", "/api/login", {"password": password})
        assert response.status == 200
        self.cookie = json.loads(response.text)["session"]
        self.csrf = json.loads(response.text)["csrf"]


def run(coro):
    return asyncio.run(coro)


def setup(tmp_path):
    state = prepare_state(tmp_path)
    AdminAuthentication(state.directory).set_password(PASSWORD)
    app = create_app(state)
    app.freeze()
    return state, Browser(app)


def test_status_route_is_public_login_free_and_matches_frozen_oracle(tmp_path):
    state, browser = setup(tmp_path)

    async def scenario():
        # No cookie, no CSRF, no Origin: same posture as /health.
        response = await browser.request("GET", "/status", origin=None)
        assert response.status == 200
        assert response.content_type == "application/json"
        assert json.loads(response.text) == EXPECTED_STATUS
        assert response.headers["Cache-Control"] == "no-store"

    run(scenario())


def test_status_route_is_fail_closed_and_never_green(tmp_path):
    _, browser = setup(tmp_path)

    async def scenario():
        payload = json.loads((await browser.request("GET", "/status", origin=None)).text)
        # Overall stays unknown: routing evidence is absent on this surface.
        assert payload["contract"] == PUBLIC_CONTRACT
        assert payload["overall"] == "unknown"
        assert payload["answerable"] is True
        assert payload["observation_scope"] == "passive_request_history_only"
        assert "fixture_only" not in payload
        assert payload["flags"] == {flag: False for flag in FLAGS}
        by_name = {entry["component"]: entry for entry in payload["components"]}
        assert set(by_name) == set(CORE_COMPONENTS) | {DNS_COMPONENT}
        # Unavailable probes project unknown; they never become green.
        for name in ("routing_ingress", "routing_egress"):
            assert by_name[name]["state"] == "unknown"
            assert by_name[name]["evidence"] == "unavailable"
        assert by_name[DNS_COMPONENT] == {
            "component": DNS_COMPONENT, "state": "unknown", "evidence": "unavailable"}
        # The management component is only the serving process's own observed
        # state; it cannot make the overall result green on this surface.
        assert by_name["management"] == {
            "component": "management", "state": "operational", "evidence": "observed"}
        # Vocabulary containment. Component state may additionally be the
        # seam-defined "unconfigured" DNS outcome (projection module lines
        # 135-138), which is outside the five overall STATES.
        for entry in payload["components"]:
            assert entry["state"] in STATES or entry["state"] == "unconfigured"
            assert entry["evidence"] in EVIDENCE_STATES
        assert payload["design"] == DESIGN_SAME_PROCESS

    run(scenario())


def test_status_route_response_contains_no_hostile_canaries(tmp_path):
    _, browser = setup(tmp_path)

    async def scenario():
        text = (await browser.request("GET", "/status", origin=None)).text
        for canary in HOSTILE_CANARIES:
            assert canary not in text, f"canary leaked: {canary!r}"
        # No identifier-shaped or secret-shaped keys in the serialized body.
        payload = json.loads(text)
        assert set(payload) == {
            "contract", "overall", "design", "answerable", "components",
            "observation_scope", "request_path", "flags"}
        for entry in payload["components"]:
            assert set(entry) == {"component", "state", "evidence"}
        assert set(payload["request_path"]) == {
            "state", "evidence_kind", "last_observed_minute", "freshness", "binding", "incidents"}
        assert set(payload["request_path"]["incidents"]) == {"current", "previous"}

    run(scenario())


def test_status_route_rejects_query_parameters_like_every_other_route(tmp_path):
    _, browser = setup(tmp_path)

    async def scenario():
        response = await browser.request("GET", "/status?probe=1", origin=None)
        assert response.status == 400

    run(scenario())


def test_status_route_is_read_only_get_head_and_preserves_non_get_conventions(tmp_path):
    state, browser = setup(tmp_path)

    async def scenario():
        head = await browser.request("HEAD", "/status", origin=None)
        assert head.status == 200
        # Non-GET without same-origin: 403 before any session gate.
        no_origin = await browser.request("POST", "/status", {}, origin=None, csrf=False)
        assert no_origin.status == 403
        assert "same-origin" in no_origin.text
        # Non-GET with origin but no session/CSRF: existing CSRF gate 403.
        no_session = await browser.request("POST", "/status", {}, csrf=False)
        assert no_session.status == 403
        assert "Reload the page" in no_session.text
        # Authenticated non-GET passes the middleware, then the GET-only
        # router registration yields 405 Method Not Allowed.
        await browser.login()
        allowed = await browser.request("POST", "/status", {})
        assert allowed.status == 405
        # PUT carries the same origin and (post-login) CSRF, so the routing
        # layer rejects the unregistered method with 405 as well.
        put = await browser.request("PUT", "/status", {})
        assert put.status == 405

    run(scenario())


def test_existing_health_and_session_gated_apis_are_unchanged(tmp_path):
    state, browser = setup(tmp_path)

    async def scenario():
        health = await browser.request("GET", "/health", origin=None)
        assert health.status == 200
        assert json.loads(health.text) == {"management": "available"}
        # The internal /api/status remains session-gated and distinct from
        # the public /status surface.
        internal = await browser.request("GET", "/api/status", origin=None)
        assert internal.status == 401
        for path in ("/api/inventory", "/api/configuration", "/api/session"):
            assert (await browser.request("GET", path, origin=None)).status == 401
        # Public route remains reachable without a session and leaks no secret.
        await browser.login()
        status = await browser.request("GET", "/status", origin=None, cookie=False)
        assert status.status == 200
        assert PASSWORD not in status.text and browser.cookie not in status.text

    run(scenario())


def test_packaged_projection_copy_matches_fixture_seam_and_mirror_byte_for_byte():
    packaged = ROOT / "src/nexus/management/status_projection.py"
    fixture = ROOT / "scripts/management_status_projection.py"
    mirror = ROOT / "nexus/management/status_projection.py"
    assert packaged.read_bytes() == fixture.read_bytes()
    assert packaged.read_bytes() == mirror.read_bytes()


def test_status_route_server_slice_files_are_mirror_parity(tmp_path):
    server_src = ROOT / "src/nexus/management/server.py"
    server_mirror = ROOT / "nexus/management/server.py"
    assert server_src.read_bytes() == server_mirror.read_bytes()
    # The route registration and public membership are explicit source facts.
    source = server_src.read_text(encoding="utf-8")
    assert 'app.router.add_get("/status", status)' in source
    assert '"/status"' in source  # public set membership (explicit addition)
