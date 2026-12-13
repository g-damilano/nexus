"""Additional-agent file/in-process HTTP review; no sockets, VPN, or subprocesses."""
import asyncio
import json
import os
from unittest.mock import AsyncMock, patch

from aiohttp import CookieJar
from aiohttp.test_utils import make_mocked_request
from cryptography.fernet import Fernet
import pytest
from yarl import URL

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import BootstrapError, prepare_state
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from nexus.management.server import COOKIE, SESSION_HEADER, create_app

PASSWORD = "synthetic administrator test password"


def _configured_state(path):
    """Password-first fixture: a configured administrator before the app."""
    state = prepare_state(path)
    admin = AdminAuthentication(state.directory)
    if not admin.configured:
        admin.set_password(PASSWORD)
    return state


class LocalRequests:
    def __init__(self, state):
        self.app = create_app(state)
        self.app.freeze()
        self.cookie = ""
        self.csrf = ""

    async def request(self, method, path, raw=b"", extra_headers=(), **headers):
        values = {
            "Host": "127.0.0.1:8765",
            "Origin": "http://127.0.0.1:8765",
            "Content-Type": "application/json",
            "X-Nexus-CSRF": self.csrf,
            ATTESTATION_HEADER: FENCE_CONTRACT,  # ND-05 routing-scope attestation.
        }
        if self.cookie:
            values[SESSION_HEADER] = self.cookie
        values.update(headers)
        request = make_mocked_request(
            method, path, headers=[*values.items(), *extra_headers], app=self.app,
        )
        # Keep aiohttp Request.json/text and the application's JSON loader real.
        with patch.object(type(request), "read", AsyncMock(return_value=raw)):
            return await self.app._handle(request)

    async def login(self, password=PASSWORD):
        response = await self.request(
            "POST", "/api/login", json.dumps({"password": password}).encode(),
        )
        assert response.status == 200, response.text
        self.cookie = json.loads(response.text)["session"]
        self.csrf = json.loads(response.text)["csrf"]
        return response


def test_duplicate_login_password_is_rejected_without_consuming_capability(tmp_path):
    state = _configured_state(tmp_path / "state")
    admin = AdminAuthentication(state.directory)
    browser = LocalRequests(state)
    before = admin.load()

    async def scenario():
        raw = ('{"password":"wrong","password":' + json.dumps(PASSWORD) + "}").encode()
        response = await browser.request("POST", "/api/login", raw)
        assert response.status == 400, response.text
        # The duplicate-key body never reached the verifier: the store is
        # untouched and no session was issued.
        assert admin.load() == before

    asyncio.run(scenario())


def test_duplicate_membership_is_rejected_without_persisting_last_value(tmp_path):
    state = _configured_state(tmp_path / "state")
    region = state.profiles_path / "east"
    region.mkdir()
    (region / "safe.ovpn").write_text(
        "client\ndev tun\nproto udp\nremote vpn.example 1194\n"
        "<ca>\nsynthetic-review-ca\n</ca>\n",
        encoding="utf-8",
    )
    original = state.config_path.read_bytes()
    browser = LocalRequests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("GET", "/api/configuration")
        revision = json.loads(response.text)["revision"]
        raw = (
            '{"expected_revision":' + json.dumps(revision)
            + ',"service_id":"review","port":18080,'
            '"endpoint_ids":["east:missing"],"endpoint_ids":["east:safe"]}'
        ).encode()
        response = await browser.request("POST", "/api/services", raw)
        assert (response.status, state.config_path.read_bytes() == original) == (400, True)

    asyncio.run(scenario())


def test_concurrent_key_creation_never_overwrites_winning_key(tmp_path, monkeypatch):
    directory = tmp_path / "state"
    key_path = directory / "credential.key"
    winner = Fernet.generate_key() + b"\n"
    real_open = os.open
    raced = False

    def racing_open(path, flags, *args, **kwargs):
        nonlocal raced
        if str(path) == str(key_path) and not raced:
            raced = True
            assert flags & os.O_EXCL
            key_path.write_bytes(winner)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", racing_open)
    with pytest.raises(FileExistsError):
        prepare_state(directory)
    assert raced
    assert key_path.read_bytes() == winner
    assert not (directory / "instance-id").exists()


@pytest.mark.parametrize("filename", ["credential.key", "bootstrap-token", "configuration.json"])
def test_existing_hardlinked_state_rejected_before_target_modification(tmp_path, filename):
    state = prepare_state(tmp_path / "state")
    external = tmp_path / "outside"
    external.write_bytes(b"synthetic-outside-content")
    path = state.directory / filename
    if not path.exists():
        # Legacy inert reference: fresh instances no longer write it, but an
        # existing installation may still carry it; the rejection must not
        # depend on which state files a fresh instance happens to create.
        path.write_bytes(b"legacy-inert-synthetic\n")
    path.unlink()
    try:
        os.link(external, path)
    except OSError:
        pytest.skip("Hardlink support unavailable")
    with pytest.raises(BootstrapError, match="unlinked"):
        prepare_state(state.directory)
    assert external.read_bytes() == b"synthetic-outside-content"
    assert path.read_bytes() == external.read_bytes()


def test_wrong_csrf_rejects_logout_and_preserves_valid_session(tmp_path):
    state = _configured_state(tmp_path / "state")
    browser = LocalRequests(state)

    async def scenario():
        await browser.login()
        response = await browser.request(
            "POST", "/api/logout", b"{}", **{"X-Nexus-CSRF": "incorrect"},
        )
        assert response.status == 403
        assert (await browser.request("GET", "/api/session")).status == 200
        assert (await browser.request("POST", "/api/logout", b"{}")).status == 200
        assert (await browser.request("GET", "/api/session")).status == 401

    asyncio.run(scenario())


def test_session_capability_is_not_exposed_to_another_loopback_port(tmp_path):
    state = _configured_state(tmp_path / "state")
    browser = LocalRequests(state)

    async def scenario():
        response = await browser.login()
        # Browser cookie scope excludes ports. Both URLs are same-site, so
        # SameSite=Strict does not protect requests to the other local service.
        jar = CookieJar(unsafe=True)  # Permit literal-IP cookies as browsers do.
        jar.update_cookies(
            response.cookies, response_url=URL("http://127.0.0.1:8765/"),
        )
        sent_elsewhere = jar.filter_cookies(URL("http://127.0.0.1:8877/capture"))
        replay_status = 401
        if COOKIE in sent_elsewhere:
            other_process = LocalRequests(state)
            # Replay into the *same* manager, not a fresh unauthenticated app.
            other_process.app = browser.app
            other_process.cookie = sent_elsewhere[COOKIE].value
            replay_status = (await other_process.request("GET", "/api/session")).status
        assert (COOKIE in sent_elsewhere, replay_status) == (False, 401)

    asyncio.run(scenario())


@pytest.mark.parametrize("name", [
    "Host", "Origin", "Sec-Fetch-Site", SESSION_HEADER, "X-Nexus-CSRF",
])
@pytest.mark.parametrize("variant", ["identical", "mixed_case", "conflicting"])
def test_duplicate_security_header_rejected_before_logout(tmp_path, name, variant):
    state = _configured_state(tmp_path / "state")
    browser = LocalRequests(state)

    async def scenario():
        await browser.login()
        before = state.config_path.read_bytes(), state.key_path.read_bytes()
        valid = {
            "Host": "127.0.0.1:8765",
            "Origin": "http://127.0.0.1:8765",
            "Sec-Fetch-Site": "same-origin",
            SESSION_HEADER: browser.cookie,
            "X-Nexus-CSRF": browser.csrf,
        }
        response = await browser.request(
            "POST", "/api/logout", b"{}",
            extra_headers=[(
                name.swapcase() if variant == "mixed_case" else name,
                "invalid" if variant == "conflicting" else valid[name],
            )],
            **{"Sec-Fetch-Site": "same-origin"},
        )
        assert response.status == 400
        assert response.headers["Cache-Control"] == "no-store"
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert (await browser.request("GET", "/api/session")).status == 200
        assert (state.config_path.read_bytes(), state.key_path.read_bytes()) == before

    asyncio.run(scenario())


@pytest.mark.parametrize("name", [
    "Host", "Origin", "Sec-Fetch-Site", SESSION_HEADER, "X-Nexus-CSRF",
])
def test_duplicate_security_header_does_not_consume_login_password(tmp_path, name):
    state = _configured_state(tmp_path / "state")
    admin = AdminAuthentication(state.directory)
    browser = LocalRequests(state)

    async def scenario():
        before = admin.load()
        values = {
            "Host": "127.0.0.1:8765",
            "Origin": "http://127.0.0.1:8765",
            "Sec-Fetch-Site": "same-origin",
            SESSION_HEADER: "unused",
            "X-Nexus-CSRF": "",
        }
        response = await browser.request(
            "POST", "/api/login", json.dumps({"password": PASSWORD}).encode(),
            extra_headers=[(name.swapcase(), values[name])],
            **{"Sec-Fetch-Site": "same-origin", SESSION_HEADER: "unused"},
        )
        assert response.status == 400
        assert response.headers["Cache-Control"] == "no-store"
        assert admin.load() == before
        await browser.login()
        # The rejected attempt issued nothing; the real login issued one session.
        assert len(admin.load()["sessions"]) == 1

    asyncio.run(scenario())


@pytest.mark.parametrize("repeat_unrelated", [False, True])
def test_optional_security_headers_absent_and_unrelated_repeats_compatible(tmp_path, repeat_unrelated):
    state = prepare_state(tmp_path / "state")
    browser = LocalRequests(state)

    async def scenario():
        headers = [("Host", "127.0.0.1:8765")]
        if repeat_unrelated:
            headers += [("X-Example", "one"), ("x-example", "two")]
        request = make_mocked_request("GET", "/health", headers=headers, app=browser.app)
        response = await browser.app._handle(request)
        assert response.status == 200
        assert response.headers["Cache-Control"] == "no-store"

    asyncio.run(scenario())
