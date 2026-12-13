"""Password-first first-run setup: no bootstrap token anywhere.

A fresh instance creates its administrator password in the browser first-run
screen (POST /api/admin/initialise) with no token issuance, no token
acceptance and no banner. Admission is local-only: direct loopback peer,
exact Host/Origin, non-cross-site, no Forwarded, no query, no repeated
headers. LAN fresh claims stay closed even in existing LAN mode; the Docker
relay only opens setup behind the explicit installer local-owner assertion.
Configured instances never reopen setup. No listening sockets anywhere.
"""
import asyncio
import json
import threading
import time
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.server import SESSION_HEADER, create_app

PASSWORD = "synthetic first-run test password"


class Browser:
    """In-process dispatch; per-request bytes keep aiohttp JSON parsing real."""

    def __init__(self, app):
        self.app = app
        app.freeze()
        self.raw, self.csrf = "", ""

    async def request(self, method, path, body=None, *, peer=None,
                      headers=None, raw_headers=None, disconnected=None,
                      csrf=True, session=True):
        values = {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                  "Content-Type": "application/json"}
        if session and self.raw:
            values[SESSION_HEADER] = self.raw
        if csrf and self.csrf:
            values["X-Nexus-CSRF"] = self.csrf
        if headers:
            values.update(headers)
        pairs = list(values.items()) + list(raw_headers or ())
        request = make_mocked_request(method, path, headers=pairs, app=self.app)
        if peer is not None:
            request = request.clone(remote=peer)
        if disconnected == "vanished":
            request._protocol.transport = None
        elif disconnected == "closed":
            request._protocol.transport.is_closing.return_value = True
        request._read_bytes = json.dumps(body).encode()
        return await self.app._handle(request)

    async def login(self, password=PASSWORD, remember=False):
        response = await self.request("POST", "/api/login",
                                      {"password": password, "remember": remember},
                                      session=False, csrf=False)
        assert response.status == 200, response.text
        value = json.loads(response.text)
        self.raw, self.csrf = value["session"], value["csrf"]
        return value


def fresh(tmp_path, **app_kwargs):
    state = prepare_state(tmp_path)
    return state, create_app(state, **app_kwargs)


# ---------------------------------------------------------------------------
# Fresh setup happy path: no token issued, no token accepted, no banner.
# ---------------------------------------------------------------------------

def test_fresh_instance_issues_no_token_files(tmp_path):
    state = prepare_state(tmp_path)
    assert not state.token_path.exists()
    assert not state.auth_path.exists()
    # prepare_state is idempotent: repeated fresh starts never issue tokens.
    prepare_state(tmp_path)
    assert not state.token_path.exists()
    assert not state.auth_path.exists()


@pytest.mark.asyncio
async def test_fresh_setup_creates_password_and_signs_in(tmp_path):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    # /api/auth reports the setup mode with no session and no CSRF.
    auth = await browser.request("GET", "/api/auth", session=False, csrf=False)
    assert auth.status == 200
    assert json.loads(auth.text)["mode"] == "setup"
    # First-run claim needs no prior session and no CSRF header.
    response = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False)
    assert response.status == 200, response.text
    value = json.loads(response.text)
    assert set(value) == {"authenticated", "csrf", "session"}
    browser.raw, browser.csrf = value["session"], value["csrf"]
    auth = AdminAuthentication(tmp_path)
    assert auth.verify(PASSWORD)
    assert not state.token_path.exists() and not state.auth_path.exists()
    # The returned session authenticates a protected route.
    gated = await browser.request("GET", "/api/session")
    assert gated.status == 200
    assert json.loads(gated.text)["csrf"] == browser.csrf
    # Setup never reopens; a second claim is a conflict.
    again = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD})
    assert again.status == 409
    # Mode flips to password.
    auth2 = await browser.request("GET", "/api/auth", session=False, csrf=False)
    assert json.loads(auth2.text)["mode"] == "password"


@pytest.mark.asyncio
async def test_fresh_setup_rejects_wrong_shapes_without_committing(tmp_path):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    cases = [
        {"password": "short", "confirmation": "short"},
        {"password": "x" * 257, "confirmation": "x" * 257},
        {"password": PASSWORD, "confirmation": PASSWORD + " mismatch"},
        {"password": "line\nbreak", "confirmation": "line\nbreak"},
        {"password": None, "confirmation": None},
        {"password": 12345678, "confirmation": 12345678},
        {"password": "nul\0value", "confirmation": "nul\0value"},
        {"remember": "yes", "password": PASSWORD, "confirmation": PASSWORD},
    ]
    for body in cases:
        response = await browser.request(
            "POST", "/api/admin/initialise", body, session=False, csrf=False)
        assert response.status == 400, (body, response.status)
    assert not AdminAuthentication(tmp_path).configured
    assert not state.token_path.exists()


@pytest.mark.asyncio
async def test_oversize_utf8_password_rejected(tmp_path):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    password = "é" * 600  # 1200 UTF-8 bytes, over the 1024 bound.
    response = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": password, "confirmation": password},
        session=False, csrf=False)
    assert response.status == 400
    assert not AdminAuthentication(tmp_path).configured


# ---------------------------------------------------------------------------
# Admission: fresh setup is local-only and never inferable from relays.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@pytest.mark.parametrize("peer", ["192.168.1.50", "10.0.0.8"])
async def test_non_loopback_peer_cannot_claim_fresh_setup(tmp_path, peer):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    response = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False, peer=peer)
    assert response.status == 403
    assert not AdminAuthentication(tmp_path).configured


@pytest.mark.asyncio
async def test_lan_mode_never_opens_fresh_setup(tmp_path):
    state, app = fresh(tmp_path, insecure_lan_address="192.168.1.16",
                        insecure_lan_network="192.168.1.0/24")
    browser = Browser(app)
    response = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False)
    assert response.status == 403
    assert "LAN" in response.text
    assert not AdminAuthentication(tmp_path).configured


@pytest.mark.asyncio
@pytest.mark.parametrize("override", [
    {"headers": {"Host": "evil.example:8765"}},
    {"headers": {"Origin": "http://evil.example"}},
    {"headers": {"Sec-Fetch-Site": "cross-site"}},
    {"raw_headers": [("Forwarded", "for=1.2.3.4")]},
    {"raw_headers": [("X-Forwarded-For", "1.2.3.4")]},
    {"raw_headers": [("Host", "127.0.0.1:8765")]},          # repeated Host
    {"raw_headers": [("Origin", "http://127.0.0.1:8765")]},  # repeated Origin
])
async def test_fresh_setup_keeps_every_shared_admission_gate(tmp_path, override):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    response = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False, **override)
    assert response.status in (400, 403), override
    assert not AdminAuthentication(tmp_path).configured


@pytest.mark.asyncio
async def test_fresh_setup_rejects_query_string(tmp_path):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    response = await browser.request(
        "POST", "/api/admin/initialise?x=1",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False)
    assert response.status == 400
    assert not AdminAuthentication(tmp_path).configured


# ---------------------------------------------------------------------------
# Docker relay policy: setup closed by default, open only with the explicit
# installer local-owner assertion; never inferred from the loopback peer.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_container_relay_without_assertion_closes_fresh_setup(tmp_path):
    state, app = fresh(tmp_path, container_relay=True)
    browser = Browser(app)
    response = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False)
    assert response.status == 403
    assert not AdminAuthentication(tmp_path).configured


@pytest.mark.asyncio
async def test_container_relay_with_assertion_allows_fresh_setup(tmp_path):
    state, app = fresh(tmp_path, container_relay=True, container_first_setup=True)
    browser = Browser(app)
    response = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False)
    assert response.status == 200, response.text
    assert AdminAuthentication(tmp_path).verify(PASSWORD)


def test_container_flags_are_strict_and_composable(tmp_path):
    state = prepare_state(tmp_path)
    with pytest.raises(ValueError):
        create_app(state, container_first_setup=True)  # relay required
    with pytest.raises(ValueError):
        create_app(state, container_relay="yes")
    with pytest.raises(ValueError):
        create_app(state, container_first_setup=1)


@pytest.mark.asyncio
async def test_configured_container_instance_keeps_password_login(tmp_path):
    auth = AdminAuthentication(tmp_path)
    auth.set_password(PASSWORD)
    state = prepare_state(tmp_path)
    app = create_app(state, container_relay=True)  # no assertion
    browser = Browser(app)
    await browser.login()
    assert (await browser.request("GET", "/api/inventory")).status == 200


# ---------------------------------------------------------------------------
# Legacy token files: never read, never accepted, removed on commit.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_legacy_token_file_is_inert_and_removed_on_commit(tmp_path):
    state = prepare_state(tmp_path)
    state.token_path.write_text("legacy-synthetic-token\n")
    state.auth_path.write_text(json.dumps({
        "verifier": "0" * 64, "expires_at": 9999999999.0}))
    app = create_app(state)
    browser = Browser(app)
    # Login with the legacy token value is refused: no token acceptance.
    response = await browser.request("POST", "/api/login",
                                     {"token": "legacy-synthetic-token"},
                                     session=False, csrf=False)
    assert response.status == 401
    assert not AdminAuthentication(tmp_path).configured
    # First-run commit removes the legacy files.
    result = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False)
    assert result.status == 200
    assert not state.token_path.exists()
    assert not state.auth_path.exists()


@pytest.mark.asyncio
async def test_unconfigured_login_is_refused_without_token(tmp_path):
    state = prepare_state(tmp_path)
    app = create_app(state)
    browser = Browser(app)
    response = await browser.request("POST", "/api/login", {"password": PASSWORD},
                                     session=False, csrf=False)
    assert response.status == 401
    assert "first-run" in response.text.lower() or "setup" in response.text.lower()


# ---------------------------------------------------------------------------
# Concurrency, cancellation and lost responses keep the commit atomic.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_second_concurrent_claim_conflicts(tmp_path):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    gate = threading.Event()
    entered = threading.Event()
    original = AdminAuthentication.prepare_password

    def blocked(password):
        entered.set()
        assert gate.wait(10)
        return original(password)

    with patch.object(AdminAuthentication, "prepare_password",
                      staticmethod(blocked)):
        task = asyncio.create_task(browser.request(
            "POST", "/api/admin/initialise",
            {"password": PASSWORD, "confirmation": PASSWORD},
            session=False, csrf=False))
        assert await asyncio.to_thread(entered.wait, 10)
        second = await browser.request(
            "POST", "/api/admin/initialise",
            {"password": "other-password-1", "confirmation": "other-password-1"},
            session=False, csrf=False)
        assert second.status == 409
        gate.set()
        first = await task
        assert first.status == 200
    assert AdminAuthentication(tmp_path).verify(PASSWORD)


@pytest.mark.asyncio
async def test_cancel_before_commit_leaves_setup_unclaimed(tmp_path):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    gate = threading.Event()
    entered = threading.Event()
    original = AdminAuthentication.prepare_password

    def blocked(password):
        entered.set()
        assert gate.wait(10)
        return original(password)

    with patch.object(AdminAuthentication, "prepare_password",
                      staticmethod(blocked)):
        task = asyncio.create_task(browser.request(
            "POST", "/api/admin/initialise",
            {"password": PASSWORD, "confirmation": PASSWORD},
            session=False, csrf=False))
        assert await asyncio.to_thread(entered.wait, 10)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        gate.set()
    assert not AdminAuthentication(tmp_path).configured
    # The cancelled worker drains without committing; retry the fresh claim
    # until the in-progress job clears. A completed-setup conflict would fail
    # here immediately, which is exactly the regression this guards.
    deadline = time.monotonic() + 15
    while True:
        result = await browser.request(
            "POST", "/api/admin/initialise",
            {"password": PASSWORD, "confirmation": PASSWORD},
            session=False, csrf=False)
        if result.status != 409:
            break
        assert "in progress" in result.text, result.text
        assert time.monotonic() < deadline, "cancelled job never drained"
        await asyncio.sleep(0.05)
    assert result.status == 200
    assert AdminAuthentication(tmp_path).verify(PASSWORD)


@pytest.mark.asyncio
@pytest.mark.parametrize("disconnected", ["vanished", "closed"])
async def test_lost_transport_conflicts_before_commit(tmp_path, disconnected):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    response = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False, disconnected=disconnected)
    assert response.status == 409
    assert not AdminAuthentication(tmp_path).configured
    # The instance is still fresh and claimable.
    result = await browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD},
        session=False, csrf=False)
    assert result.status == 200


@pytest.mark.asyncio
async def test_response_lost_after_commit_keeps_password_usable(tmp_path):
    state, app = fresh(tmp_path)
    browser = Browser(app)
    real = web.json_response
    calls = {"n": 0}

    def lose_first(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise OSError("synthetic lost response")
        return real(*args, **kwargs)

    with patch.object(web, "json_response", side_effect=lose_first):
        response = await browser.request(
            "POST", "/api/admin/initialise",
            {"password": PASSWORD, "confirmation": PASSWORD},
            session=False, csrf=False)
    assert response.status == 500
    # The commit survived: the password is configured and usable.
    assert AdminAuthentication(tmp_path).verify(PASSWORD)
    fresh_browser = Browser(create_app(prepare_state(tmp_path)))
    await fresh_browser.login()
    assert (await fresh_browser.request("GET", "/api/session")).status == 200
    # And setup never reopens.
    reopen = await fresh_browser.request(
        "POST", "/api/admin/initialise",
        {"password": PASSWORD, "confirmation": PASSWORD})
    assert reopen.status == 409


# ---------------------------------------------------------------------------
# Configured mode keeps the existing password auth and CSRF contract.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_configured_mode_requires_session_and_csrf(tmp_path):
    AdminAuthentication(tmp_path).set_password(PASSWORD)
    state = prepare_state(tmp_path)
    app = create_app(state)
    browser = Browser(app)
    await browser.login()
    # Wrong password is refused and charged to the rate bound.
    response = await browser.request("POST", "/api/login",
                                     {"password": "wrong-password-1"},
                                     session=False, csrf=False)
    assert response.status == 401
    # Mutations need the session CSRF; the fresh-setup exemption never applies.
    no_csrf = await browser.request("POST", "/api/logout", {}, csrf=False)
    assert no_csrf.status == 403
    assert (await browser.request("GET", "/api/inventory")).status == 200