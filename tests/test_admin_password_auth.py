"""Single-admin password access, persistence and revocation; no listening sockets."""
import asyncio
import json
import threading

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication, REMEMBER_SECONDS, SESSION_SECONDS
from nexus.management.bootstrap import BootstrapError, prepare_state
from nexus.management.server import create_app

PASSWORD = "synthetic administrator test password"


def configured(tmp_path):
    state = prepare_state(tmp_path)
    auth = AdminAuthentication(tmp_path)
    auth.set_password(PASSWORD)
    return state, auth


class Browser:
    def __init__(self, app):
        self.app = app
        app.freeze()
        self.raw, self.csrf = "", ""

    async def request(self, path, method="GET", body=None, csrf=True, disconnected=None):
        headers = {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                   "Content-Type": "application/json", "X-Nexus-Session": self.raw}
        if csrf:
            headers["X-Nexus-CSRF"] = self.csrf
        request = make_mocked_request(method, path, headers=headers, app=self.app)
        if disconnected == "vanished":
            request._protocol.transport = None
        elif disconnected == "closed":
            request._protocol.transport.is_closing.return_value = True
        # Per-request bytes keep aiohttp/application JSON parsing real and avoid
        # overlapping class patches leaking across concurrent/cancelled requests.
        request._read_bytes = json.dumps(body).encode()
        return await self.app._handle(request)

    async def login(self, remember=False):
        response = await self.request("/api/login", "POST", {"password": PASSWORD, "remember": remember})
        assert response.status == 200
        value = json.loads(response.text)
        self.raw, self.csrf = value["session"], value["csrf"]


def test_password_hash_and_no_bootstrap_reissue(tmp_path):
    state, auth = configured(tmp_path)
    critical = [path.read_bytes() for path in (state.key_path, state.identity_path, state.config_path)]
    assert auth.verify(PASSWORD)
    assert not auth.verify("wrong password")
    assert PASSWORD not in auth.path.read_text()
    assert not state.token_path.exists() and not state.auth_path.exists()
    prepare_state(tmp_path)
    assert not state.token_path.exists() and not state.auth_path.exists()
    assert critical == [path.read_bytes() for path in (state.key_path, state.identity_path, state.config_path)]


@pytest.mark.parametrize("password", ["", "short", "x" * 257, "password\nnewline", "nul\0value"])
def test_bad_password_does_not_change_existing_auth(tmp_path, password):
    _, auth = configured(tmp_path)
    before = auth.path.read_bytes()
    with pytest.raises(BootstrapError):
        auth.set_password(password)
    assert auth.path.read_bytes() == before


@pytest.mark.parametrize("failure", ["missing", "corrupt", "unsupported", "marker_missing"])
def test_required_password_never_downgrades_to_bootstrap(tmp_path, failure):
    state, auth = configured(tmp_path)
    if failure == "missing":
        auth.path.unlink()
    elif failure == "corrupt":
        auth.path.write_text("not JSON")
    elif failure == "unsupported":
        value = auth.load()
        value["version"] = 99
        auth.save(value)
    else:
        auth.marker.unlink()
    with pytest.raises(BootstrapError):
        prepare_state(tmp_path)
    assert not state.token_path.exists()
    assert not state.auth_path.exists()
    with pytest.raises(BootstrapError):
        create_app(state)
    # Explicit stopped-owner recovery can repair auth without rotating identity.
    identity, key = state.identity_path.read_bytes(), state.key_path.read_bytes()
    prepare_state(tmp_path, admin_recovery=True)
    auth.set_password(PASSWORD + " reset")
    assert auth.verify(PASSWORD + " reset")
    assert (state.identity_path.read_bytes(), state.key_path.read_bytes()) == (identity, key)


def test_session_expiry_restart_and_recovery_revocation(tmp_path):
    _, auth = configured(tmp_path)
    regular, _ = auth.issue(now=100)
    remembered, _ = auth.issue(True, now=100)
    restarted = AdminAuthentication(tmp_path)
    assert restarted.session(regular, now=101)[0] == 100 + SESSION_SECONDS
    assert restarted.session(remembered, now=101)[0] == 100 + REMEMBER_SECONDS
    assert regular not in auth.path.read_text() and remembered not in auth.path.read_text()
    assert restarted.session(regular, now=100 + SESSION_SECONDS) is None
    assert restarted.session(remembered, now=100 + REMEMBER_SECONDS) is None
    auth.set_password(PASSWORD + " changed")
    assert AdminAuthentication(tmp_path).session(remembered, now=101) is None


def test_failed_atomic_write_preserves_existing_sessions(tmp_path, monkeypatch):
    _, auth = configured(tmp_path)
    raw, _ = auth.issue()
    before = auth.path.read_bytes()
    from pathlib import Path
    original = Path.replace
    def fail(path, target):
        if target == auth.path:
            raise OSError("synthetic interrupted write")
        return original(path, target)
    with monkeypatch.context() as context:
        context.setattr(Path, "replace", fail)
        with pytest.raises(OSError):
            auth.revoke(raw)
    assert auth.path.read_bytes() == before
    assert auth.session(raw)
    assert not list(tmp_path.glob("*.pending"))


def test_marker_precedes_password_write_failure(tmp_path, monkeypatch):
    state = prepare_state(tmp_path)
    auth = AdminAuthentication(tmp_path)
    monkeypatch.setattr(auth, "save", lambda _: (_ for _ in ()).throw(OSError("synthetic write failure")))
    with pytest.raises(OSError):
        auth.set_password(PASSWORD)
    assert auth.marker.exists() and not auth.path.exists()
    with pytest.raises(BootstrapError):
        prepare_state(state.directory)


def test_http_multiple_devices_restart_logout_and_csrf_revocation(tmp_path):
    state, auth = configured(tmp_path)
    async def scenario():
        first, second = Browser(create_app(state)), Browser(create_app(state))
        assert json.loads((await first.request("/api/auth")).text)["mode"] == "password"
        assert (await first.request("/api/configuration")).status == 401
        assert (await first.request("/api/login", "POST", {"token": "legacy bootstrap"})).status == 401
        assert (await first.request("/api/login", "POST", {"password": PASSWORD, "remember": "yes"})).status == 400
        await first.login(True)
        await second.login()
        assert auth.session(first.raw) and auth.session(second.raw)
        # Real new server application instance, same state and browser capability.
        prepare_state(tmp_path)
        resumed = Browser(create_app(state))
        resumed.raw, resumed.csrf = first.raw, first.csrf
        assert (await resumed.request("/api/configuration")).status == 200
        assert (await resumed.request("/api/sessions/revoke-others", "POST", {}, csrf=False)).status == 403
        assert auth.session(second.raw)
        assert (await resumed.request("/api/sessions/revoke-others", "POST", {})).status == 200
        assert auth.session(first.raw) and auth.session(second.raw) is None
        assert (await second.request("/api/configuration")).status == 401
        assert (await resumed.request("/api/logout", "POST", {})).status == 200
        assert AdminAuthentication(tmp_path).session(first.raw) is None
        await resumed.login()  # No restart, token retrieval or other-device revocation.
        assert (await resumed.request("/api/configuration")).status == 200
    asyncio.run(scenario())


def test_bad_login_rate_limit_before_hashing(tmp_path, monkeypatch):
    state, _ = configured(tmp_path)
    calls = []
    def reject(self, password):
        calls.append(password)
        return False
    monkeypatch.setattr(AdminAuthentication, "verify", reject)
    async def scenario():
        browser = Browser(create_app(state))
        for _ in range(5):
            assert (await browser.request("/api/login", "POST", {"password": "wrong password"})).status == 401
        assert (await browser.request("/api/login", "POST", {"password": PASSWORD})).status == 429
    asyncio.run(scenario())
    assert len(calls) == 5


def test_password_work_concurrency_is_bounded(tmp_path, monkeypatch):
    state, _ = configured(tmp_path)
    release = threading.Event()
    calls = []
    async def scenario():
        loop = asyncio.get_running_loop()
        both_started = asyncio.Event()
        def verify(self, password):
            calls.append(password)
            if len(calls) == 2:
                loop.call_soon_threadsafe(both_started.set)
            assert release.wait(5)
            return True
        monkeypatch.setattr(AdminAuthentication, "verify", verify)
        browser = Browser(create_app(state))
        requests = [asyncio.create_task(browser.request("/api/login", "POST", {"password": PASSWORD}))
                    for _ in range(2)]
        try:
            await asyncio.wait_for(both_started.wait(), timeout=5)
            assert (await browser.request("/api/login", "POST", {"password": PASSWORD})).status == 429
        finally:
            release.set()
        assert all(response.status == 200 for response in await asyncio.gather(*requests))
    asyncio.run(scenario())
    assert len(calls) == 2


def test_session_capacity_never_silently_evicts_devices(tmp_path, monkeypatch):
    _, auth = configured(tmp_path)
    monkeypatch.setattr("nexus.management.admin_auth.MAX_SESSIONS", 2)
    first, _ = auth.issue()
    second, _ = auth.issue()
    with pytest.raises(BootstrapError):
        auth.issue()
    assert auth.session(first) and auth.session(second)


def test_cancelled_request_keeps_hash_admission_until_worker_finishes(tmp_path, monkeypatch):
    from aiohttp.web_request import Request
    original_json_handler = Request.json
    state, _ = configured(tmp_path)
    release = threading.Event()
    calls = []
    async def scenario():
        loop = asyncio.get_running_loop()
        started, finished = asyncio.Event(), asyncio.Event()
        completed = []
        def verify(self, password):
            calls.append(password)
            if len(calls) == 2:
                loop.call_soon_threadsafe(started.set)
            assert release.wait(5)
            completed.append(True)
            if len(completed) == 2:
                loop.call_soon_threadsafe(finished.set)
            return True
        monkeypatch.setattr(AdminAuthentication, "verify", verify)
        browser = Browser(create_app(state))
        first, second = [asyncio.create_task(browser.request("/api/login", "POST", {"password": PASSWORD}))
                         for _ in range(2)]
        try:
            await asyncio.wait_for(started.wait(), timeout=5)
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            assert (await browser.request("/api/login", "POST", {"password": PASSWORD})).status == 429
            assert len(calls) == 2
        finally:
            release.set()
        assert (await second).status == 200
        await asyncio.wait_for(finished.wait(), timeout=5)
    asyncio.run(scenario())
    assert Request.json is original_json_handler


def test_local_recovery_refuses_running_instance(tmp_path, capsys):
    configured(tmp_path)
    from nexus.management.bootstrap import instance_lock
    from nexus.management.admin_auth import main
    with instance_lock(tmp_path):
        assert main(["--state-dir", str(tmp_path), "--stdin"]) == 1
    assert "not configured" in capsys.readouterr().err


def test_create_only_setup_refuses_existing_administrator_before_input(tmp_path, capsys):
    _, auth = configured(tmp_path)
    before = auth.path.read_bytes()
    from nexus.management.admin_auth import main
    assert main(["--state-dir", str(tmp_path), "--stdin", "--create-only"]) == 1
    assert auth.path.read_bytes() == before
    assert "not configured" in capsys.readouterr().err


def test_web_initialisation_requires_owner_confirmation_and_preserves_existing_admin(tmp_path):
    state = prepare_state(tmp_path)
    async def scenario():
        owner = Browser(create_app(state))
        body = {"password": PASSWORD, "confirmation": PASSWORD, "remember": True}
        assert (await owner.request("/api/admin/initialise", "POST", body)).status == 401
        response = await owner.request("/api/login", "POST",
                                       {"token": state.token_path.read_text().strip()})
        assert response.status == 200
        value = json.loads(response.text)
        owner.raw, owner.csrf = value["session"], value["csrf"]
        bootstrap_capability = owner.raw
        assert (await owner.request("/api/admin/initialise", "POST", body, csrf=False)).status == 403
        mismatch = await owner.request("/api/admin/initialise", "POST",
                                       {**body, "confirmation": "different synthetic password"})
        assert mismatch.status == 400
        assert not AdminAuthentication(tmp_path).configured
        response = await owner.request("/api/admin/initialise", "POST", body)
        assert response.status == 200
        value = json.loads(response.text)
        owner.raw, owner.csrf = value["session"], value["csrf"]
        assert owner.raw != bootstrap_capability
        assert AdminAuthentication(tmp_path).verify(PASSWORD)
        assert json.loads((await owner.request("/api/auth")).text)["mode"] == "password"
        assert (await owner.request("/api/configuration")).status == 200
        before = AdminAuthentication(tmp_path).path.read_bytes()
        assert (await owner.request("/api/admin/initialise", "POST", body)).status == 409
        assert AdminAuthentication(tmp_path).path.read_bytes() == before
        prepare_state(tmp_path)
        resumed = Browser(create_app(state))
        resumed.raw, resumed.csrf = owner.raw, owner.csrf
        assert (await resumed.request("/api/configuration")).status == 200
    asyncio.run(scenario())


@pytest.mark.parametrize("cancel_kind", ["request", "logout"])
def test_web_initialisation_single_flight_and_cancel_before_commit(tmp_path, monkeypatch, cancel_kind):
    state = prepare_state(tmp_path)
    release = threading.Event()
    calls = []
    original = AdminAuthentication.prepare_password
    async def scenario():
        loop = asyncio.get_running_loop()
        started = asyncio.Event()
        def prepare(password):
            calls.append(True)
            if len(calls) == 1:
                loop.call_soon_threadsafe(started.set)
                assert release.wait(5)
            return original(password)
        monkeypatch.setattr(AdminAuthentication, "prepare_password", staticmethod(prepare))
        owner = Browser(create_app(state))
        response = await owner.request("/api/login", "POST", {"token": state.token_path.read_text().strip()})
        value = json.loads(response.text)
        owner.raw, owner.csrf = value["session"], value["csrf"]
        body = {"password": PASSWORD, "confirmation": PASSWORD}
        before_tasks = asyncio.all_tasks()
        outer = asyncio.create_task(owner.request("/api/admin/initialise", "POST", body))
        try:
            await asyncio.wait_for(started.wait(), 5)
            assert (await owner.request("/api/admin/initialise", "POST", body)).status == 409
            assert len(calls) == 1
            worker_jobs = asyncio.all_tasks() - before_tasks - {outer}
            assert worker_jobs
            if cancel_kind == "request":
                outer.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await outer
            else:
                assert (await owner.request("/api/logout", "POST", {})).status == 200
        finally:
            release.set()
        await asyncio.gather(*worker_jobs, return_exceptions=True)
        assert not AdminAuthentication(tmp_path).configured
        if cancel_kind == "request":
            assert json.loads((await owner.request("/api/session")).text)["setup_required"] is True
            assert (await owner.request("/api/admin/initialise", "POST", body)).status == 200
            assert AdminAuthentication(tmp_path).verify(PASSWORD)
        else:
            assert (await outer).status == 401
            assert (await owner.request("/api/session")).status == 401
    asyncio.run(scenario())


def test_web_initialisation_failed_commit_does_not_restore_bootstrap(tmp_path, monkeypatch):
    state = prepare_state(tmp_path)
    async def scenario():
        owner = Browser(create_app(state))
        response = await owner.request("/api/login", "POST", {"token": state.token_path.read_text().strip()})
        value = json.loads(response.text)
        owner.raw, owner.csrf = value["session"], value["csrf"]
        monkeypatch.setattr(AdminAuthentication, "save",
                            lambda *_: (_ for _ in ()).throw(OSError("synthetic uncertain write")))
        response = await owner.request("/api/admin/initialise", "POST",
                                       {"password": PASSWORD, "confirmation": PASSWORD})
        assert response.status == 500
        assert (tmp_path / "admin-password-required").exists()
        assert not (tmp_path / "admin-auth.json").exists()
        assert (await owner.request("/api/configuration")).status != 200
        assert (await owner.request("/api/login", "POST", {"token": owner.raw})).status != 200
        with pytest.raises(BootstrapError):
            prepare_state(tmp_path)
        assert not state.token_path.exists() and not state.auth_path.exists()
    asyncio.run(scenario())


def test_web_initialisation_lost_response_uses_normal_password_login(tmp_path, monkeypatch):
    state = prepare_state(tmp_path)
    async def scenario():
        owner = Browser(create_app(state))
        response = await owner.request("/api/login", "POST", {"token": state.token_path.read_text().strip()})
        value = json.loads(response.text)
        owner.raw, owner.csrf = value["session"], value["csrf"]
        from nexus.management import server
        original = server.web.json_response
        def lose_setup_response(data, *args, **kwargs):
            if data.get("setup_required") is False and "session" in data:
                raise ConnectionResetError("synthetic response loss after commit")
            return original(data, *args, **kwargs)
        with monkeypatch.context() as context:
            context.setattr(server.web, "json_response", lose_setup_response)
            response = await owner.request("/api/admin/initialise", "POST",
                                           {"password": PASSWORD, "confirmation": PASSWORD})
            assert response.status == 500
        assert AdminAuthentication(tmp_path).verify(PASSWORD)
        assert json.loads((await owner.request("/api/auth")).text)["mode"] == "password"
        await owner.login()
        before = AdminAuthentication(tmp_path).path.read_bytes()
        assert (await owner.request("/api/admin/initialise", "POST",
                {"password": PASSWORD + " overwrite", "confirmation": PASSWORD + " overwrite"})).status == 409
        assert AdminAuthentication(tmp_path).path.read_bytes() == before
        assert (await owner.request("/api/configuration")).status == 200
    asyncio.run(scenario())


@pytest.mark.parametrize("disconnected", ["vanished", "closed"])
def test_web_initialisation_disconnected_transport_never_commits(tmp_path, disconnected):
    state = prepare_state(tmp_path)
    async def scenario():
        owner = Browser(create_app(state))
        response = await owner.request("/api/login", "POST", {"token": state.token_path.read_text().strip()})
        value = json.loads(response.text)
        owner.raw, owner.csrf = value["session"], value["csrf"]
        body = {"password": PASSWORD, "confirmation": PASSWORD}
        assert (await owner.request("/api/admin/initialise", "POST", body, disconnected=disconnected)).status == 409
        assert not AdminAuthentication(tmp_path).configured
        assert (await owner.request("/api/session")).status == 200
        assert (await owner.request("/api/admin/initialise", "POST", body)).status == 200
    asyncio.run(scenario())
