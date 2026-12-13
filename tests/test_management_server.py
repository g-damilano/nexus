"""In-process aiohttp request dispatch only; no listening socket or live VPN."""
import asyncio
import json
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from nexus.management.server import SESSION_HEADER, create_app, main

PASSWORD = "synthetic administrator test password"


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
        # Body parsing itself is aiohttp's responsibility. Mock JSON only; test
        # real routes, middleware, cookie parsing, store and inventory together.
        with patch.object(type(request), "json", AsyncMock(return_value=body)):
            return await self.app._handle(request)

    async def login(self, state):
        """Authenticate through the real password-first flow.

        Before: a one-time bootstrap token was read from state.token_path
        and POSTed to /api/login, yielding a process-local session. After:
        no token is ever issued or accepted. A configured instance signs in
        with the administrator password the fixture set via
        AdminAuthentication.set_password; a fresh instance goes through the
        first-run screen equivalent (POST /api/admin/initialise) and uses
        the session the claim returns. Both sessions persist in instance
        state across restarts.
        """
        if AdminAuthentication(state.directory).configured:
            response = await self.request(
                "POST", "/api/login", {"password": PASSWORD})
        else:
            response = await self.request(
                "POST", "/api/admin/initialise",
                {"password": PASSWORD, "confirmation": PASSWORD})
        assert response.status == 200, response.text
        self.cookie = json.loads(response.text)["session"]
        self.csrf = json.loads(response.text)["csrf"]
        return response


def run(coro):
    return asyncio.run(coro)


def setup(tmp_path):
    state = prepare_state(tmp_path)
    auth = AdminAuthentication(tmp_path)
    if not auth.configured:
        # Password-first: the fixture plays the role of the first-run
        # screen that creates the administrator password. Idempotent, so a
        # restart against the same state keeps its persisted password and
        # sessions instead of silently resetting them.
        auth.set_password(PASSWORD)
    app = create_app(state)
    app.freeze()
    return state, Browser(app)


def test_minimal_public_health_and_shell_protected_apis(tmp_path):
    state, browser = setup(tmp_path)
    async def scenario():
        health = await browser.request("GET", "/health", origin=None)
        assert json.loads(health.text) == {"management": "available"}
        shell = await browser.request("GET", "/", origin=None)
        assert shell.status == 200
        assert "No services configured" not in shell.text  # dynamic, real API only
        assert "Sign in to Nexus" in shell.text
        assert "Loading sign-in options" in shell.text
        assert "Restart management" not in shell.text  # Mode-specific guidance is discovered, not assumed.
        assert state.key_path.read_text().strip() not in shell.text
        for path in ("/api/inventory", "/api/configuration", "/api/session", "/api/status"):
            assert (await browser.request("GET", path)).status == 401
        for method in ("POST", "PUT"):
            assert (await browser.request(method, "/api/services", {})).status == 401
    run(scenario())


def test_login_cookie_empty_state_inventory_and_logout(tmp_path):
    state, browser = setup(tmp_path)
    async def scenario():
        # Password-first: no bootstrap token file exists at any point, and
        # the legacy token shape is never accepted as a credential.
        assert not state.token_path.exists()
        assert not state.auth_path.exists()
        response = await browser.login(state)
        assert not response.cookies  # Loopback cookies leak across local ports.
        assert json.loads(response.text)["session"]
        assert state.key_path.read_text().strip() not in response.text
        assert not state.token_path.exists()
        inventory = await browser.request("GET", "/api/inventory")
        assert json.loads(inventory.text) == {"endpoints": [], "live_verification": "not_run"}
        config = json.loads((await browser.request("GET", "/api/configuration")).text)
        assert config["services"] == []
        assert config["runtime_applied"] is False
        assert (await browser.request("POST", "/api/login", {"token": "legacy-shape"})).status == 401
        assert (await browser.request("POST", "/api/login", {"password": "wrong-password"})).status == 401
        assert (await browser.request("POST", "/api/logout", {})).status == 200
        assert (await browser.request("GET", "/api/inventory")).status == 401
    run(scenario())


@pytest.mark.parametrize("host,origin,headers", [
    ("attacker.test:8765", "http://127.0.0.1:8765", {}),
    ("localhost:8765", "http://127.0.0.1:8765", {}),
    ("127.0.0.1:8765", "https://evil.example", {}),
    ("127.0.0.1:8765", "null", {}),
    ("127.0.0.1:8765", "http://127.0.0.1:8765", {"Sec-Fetch-Site": "cross-site"}),
    ("127.0.0.1:8765", "http://127.0.0.1:8765", {"X-Forwarded-For": "198.51.100.1"}),
])
def test_host_origin_rebinding_and_cross_site_rejected(tmp_path, host, origin, headers):
    state, browser = setup(tmp_path)
    response = run(browser.request("POST", "/api/login", {
        "password": "wrong-synthetic-password",
    }, host=host, origin=origin, headers=headers))
    assert response.status == 403
    # Password-first: the gate refuses before any credential check, and no
    # bootstrap token file exists to preserve or leak.
    assert not state.token_path.exists()


def test_mutations_need_origin_and_csrf_and_no_query_tokens(tmp_path):
    state, browser = setup(tmp_path)
    async def scenario():
        # The origin gate refuses the login mutation before any credential
        # handling; the body shape no longer carries a bootstrap token.
        no_origin = await browser.request("POST", "/api/login",
                                          {"password": "wrong-synthetic-password"},
                                          origin=None)
        assert no_origin.status == 403
        query = await browser.request("GET", "/?token=do-not-echo")
        assert query.status == 400
        assert "do-not-echo" not in query.text
        await browser.login(state)
        assert (await browser.request("POST", "/api/services", {}, csrf=False)).status == 403
        assert (await browser.request("POST", "/api/services", {}, origin=None)).status == 403
        assert (await browser.request("POST", "/api/logout", {}, csrf=False)).status == 403
        assert (await browser.request("GET", "/api/session")).status == 200
    run(scenario())


def test_real_inventory_and_guided_create_edit_revision_conflict(tmp_path):
    state, browser = setup(tmp_path)
    profiles = state.profiles_path / "eu"
    profiles.mkdir()
    (profiles / "safe.ovpn").write_text(
        "client\ndev tun\nproto udp\nremote vpn.example 1194\n<ca>\nsynthetic-static-test-ca\n</ca>\n"
    )
    (profiles / "blocked.ovpn").write_text("client\nup /some/script\n")
    async def scenario():
        await browser.login(state)
        records = json.loads((await browser.request("GET", "/api/inventory")).text)["endpoints"]
        assert {r["endpoint_id"]: r["status"] for r in records} == {
            "eu:blocked": "blocked", "eu:safe": "static_valid",
        }
        assert all(r["connectivity"] == "unverified" for r in records)
        assert all("profile" not in r and "key" not in r for r in records)
        config = json.loads((await browser.request("GET", "/api/configuration")).text)
        body = {
            "expected_revision": config["revision"], "service_id": "my-service",
            "port": 9011, "endpoint_ids": ["eu:safe"], "region": "*",
        }
        attest = {ATTESTATION_HEADER: FENCE_CONTRACT}  # ND-05 fence attestation.
        response = await browser.request("POST", "/api/services", body, headers=attest)
        assert response.status == 200, response.text
        created = json.loads(response.text)
        assert created["runtime_applied"] is False
        assert created["services"][0]["endpoint_ids"] == ["eu:safe"]
        assert created["services"][0]["desired_revision"] == 1
        body["expected_revision"] = created["revision"]
        body["port"] = 9012
        response = await browser.request("PUT", "/api/services", body, headers=attest)
        assert response.status == 200, response.text
        edited = json.loads(response.text)
        assert edited["services"][0]["port"] == 9012
        assert edited["services"][0]["desired_revision"] == 2
        assert (await browser.request("PUT", "/api/services", body, headers=attest)).status == 409
        body["expected_revision"] = edited["revision"]
        body["endpoint_ids"] = ["eu:blocked"]
        assert (await browser.request("PUT", "/api/services", body, headers=attest)).status == 400
        body["endpoint_ids"] = ["eu:missing"]
        assert (await browser.request("PUT", "/api/services", body, headers=attest)).status == 400
        body["endpoint_ids"] = []
        assert (await browser.request("PUT", "/api/services", body, headers=attest)).status == 400
        body["endpoint_ids"] = ["eu:safe"]
        body["port"] = 8765
        assert (await browser.request("PUT", "/api/services", body, headers=attest)).status == 400
        assert not (state.directory / "runtime.json").exists()
    run(scenario())


def test_auth_expiry_rate_limit_restart_and_redacted_errors(tmp_path):
    state, browser = setup(tmp_path)
    async def scenario():
        # Password-first rate bound: a credential-less or wrong password is
        # refused and charged; the bound guards the password verifier.
        for _ in range(4):
            assert (await browser.request("POST", "/api/login", {"token": "wrong"})).status == 401
        assert (await browser.request("POST", "/api/login",
                                      {"password": "wrong-synthetic-password"})).status == 401
        assert (await browser.request("POST", "/api/login",
                                      {"password": "wrong-synthetic-password"})).status == 429
        with patch("nexus.management.server.time.time", return_value=__import__("time").time() + 61):
            await browser.login(state)
        with patch("nexus.management.server.time.time", return_value=__import__("time").time() + 40000):
            assert (await browser.request("GET", "/api/inventory")).status == 401
    run(scenario())
    # Restart has no process-local session table to lose: password-first
    # device sessions persist in instance state, so the same cookie is still
    # accepted after restart. Before, bootstrap-token logins held
    # in-memory sessions and a restart refused the old cookie; password
    # sessions survive by design (admin store), so the assertion flips.
    state, restarted = setup(tmp_path)
    restarted.cookie = browser.cookie
    restarted.csrf = browser.csrf
    assert run(restarted.request("GET", "/api/inventory")).status == 200


def test_security_headers_and_generic_unexpected_errors(tmp_path):
    state, browser = setup(tmp_path)
    async def scenario():
        await browser.login(state)
        with patch("nexus.management.server.Management.inventory", side_effect=OSError("private-secret")):
            response = await browser.request("GET", "/api/inventory")
        assert response.status == 500
        assert "private-secret" not in response.text
        assert response.headers["Cache-Control"] == "no-store"
        assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
        assert response.headers["Referrer-Policy"] == "no-referrer"
        assert response.headers["X-Content-Type-Options"] == "nosniff"
    run(scenario())


def test_console_entrypoint_delegates_without_launching():
    with patch("nexus.management.bootstrap.main", return_value=0) as bootstrap:
        assert main(["--state-dir", "private"]) == 0
        bootstrap.assert_called_once_with(["--state-dir", "private"])


def test_service_identity_pattern_escapes_literal_hyphen():
    """Guard the Chromium HTML-pattern /v counterexample found in browser replay.

    Full valid/invalid pattern behavior was tested in the actual browser; this
    narrow source guard prevents reintroducing that specific unescaped literal.
    """
    from html.parser import HTMLParser
    from nexus.management.server import STATIC

    class Inputs(HTMLParser):
        pattern = None

        def handle_starttag(self, tag, attrs):
            fields = dict(attrs)
            if tag == "input" and fields.get("id") == "service-id":
                self.pattern = fields.get("pattern")

    parser = Inputs()
    parser.feed((STATIC / "index.html").read_text(encoding="utf-8"))
    assert parser.pattern and r"\-" in parser.pattern


def test_status_never_infers_availability_from_saved_applied_revision(tmp_path):
    state, browser = setup(tmp_path)
    state.config_path.write_text(json.dumps({
        "host": "127.0.0.1",
        "port_map": {"9010": "*"},
        "services": {"9010": {
            "service_id": "saved", "endpoint_ids": ["missing:profile"],
            "desired_revision": 2, "applied_revision": 1,
        }},
    }), encoding="utf-8")

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", "/api/status")
        assert response.status == 200
        result = json.loads(response.text)
        assert result["runtime_observation"] == "not_collected"
        service = result["services"][0]
        assert service["availability"] == "unknown"
        assert service["recorded_applied_revision"] == 1
        assert service["last_observation"] is None
        assert service["history"] == service["incidents"] == []
        assert service["observation_coverage"] == "not_collected"
        assert "available" not in service["availability"]

    run(scenario())


def test_canonical_visual_assets_are_public_but_no_private_files_are_served(tmp_path):
    from nexus.management.server import ASSETS, STATIC
    state, browser = setup(tmp_path)

    async def scenario():
        for filename, mime in ASSETS.items():
            response = await browser.request("GET", "/" + filename, origin=None)
            assert response.status == 200
            assert response.body == (STATIC / filename).read_bytes()
            assert response.content_type == mime
        denied = await browser.request("GET", "/credential.key", origin=None)
        assert denied.status == 401
        await browser.login(state)
        denied = await browser.request("GET", "/credential.key")
        assert denied.status == 404
        assert state.key_path.read_bytes().strip().decode() not in denied.text

    run(scenario())
