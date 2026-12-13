"""Account HTTP -> exact factory -> canonical lifecycle, with fake VPN I/O.

All credentials and positive proof assertions are synthetic contract fixtures.
No acquired authentication, tunnel, DNS or traffic evidence is claimed.
"""
import asyncio
import json
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.accounts import AccountStore
from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.integration import QualificationRegistry, build_managed_control
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from nexus.management.server import create_app
from nexus.management.service_control import ManagedServiceControl, QualificationProof, ServiceIntent


PASSWORD = "synthetic administrator test password"


def _configured_state(path):
    """Password-first fixture: a configured administrator before the app."""
    state = prepare_state(path)
    admin = AdminAuthentication(state.directory)
    if not admin.configured:
        admin.set_password(PASSWORD)
    return state


class Browser:
    """In-process authenticated HTTP dispatch; never binds a listening socket."""

    def __init__(self, app):
        self.app = app
        app.freeze()
        self.session = self.csrf = ""

    async def request(self, method, path, body=None):
        payload = Mock()
        payload.readany = AsyncMock(side_effect=[json.dumps(body).encode(), b""])
        incoming = make_mocked_request(
            method, path, app=self.app, payload=payload,
            headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                     "Content-Type": "application/json", "X-Nexus-Session": self.session,
                     "X-Nexus-CSRF": self.csrf, ATTESTATION_HEADER: FENCE_CONTRACT},
        )
        response = await self.app._handle(incoming)
        try:
            value = json.loads(response.text)
        except ValueError:
            value = {"error": "non_json_response"}
        return response.status, value

    async def login(self, password=PASSWORD):
        status, value = await self.request(
            "POST", "/api/login", {"password": password})
        assert status == 200
        self.session, self.csrf = value["session"], value["csrf"]

    async def command(self, action):
        status, value = await self.request("GET", "/api/service-control")
        assert status == 200
        return await self.request("POST", "/api/service-control/action", {
            "service_id": "account-service", "action": action,
            "expected_configuration_revision": value["configuration_revision"] or "",
            "expected_control_revision": value["control_revision"],
        })


@pytest.mark.asyncio
async def test_saved_accounts_require_explicit_binding_and_rotation_preserves_retained_stop(tmp_path, monkeypatch):
    state = _configured_state(tmp_path / "state")
    state.config_path.write_text(json.dumps({
        "host": "127.0.0.1", "dry_run": False, "port_map": {"19080": "east"},
        "port_redistribution": {},
        "services": {"19080": {"service_id": "account-service",
                              "desired_revision": 1, "endpoint_ids": ["east:alpha"]}},
    }))
    folder = state.profiles_path / "east"
    folder.mkdir()
    (folder / "alpha.ovpn").write_text(
        "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC CA\n</ca>\n")
    key_before = state.key_path.read_bytes()
    browser = Browser(create_app(state))
    await browser.login()
    status, before = await browser.request("GET", "/api/accounts")
    assert status == 200
    status, saved = await browser.request("PUT", "/api/accounts", {
        "expected_revision": before["configuration_revision"],
        "endpoint_ids": ["east:alpha"], "username": "synthetic-user",
        "password": "synthetic-password-old",
    })
    assert status == 200
    assert state.key_path.read_bytes() == key_before
    assert "synthetic-password-old" not in state.config_path.read_text()
    assert "synthetic-user" not in json.dumps(saved)
    assert (await browser.request("GET", "/api/service-control"))[1]["runtime_binding"] == "unavailable"
    assert (await browser.command("start"))[0] == 409
    await browser.app.cleanup()

    # A new trusted embedding binds the exact newly saved configuration and key.
    state = _configured_state(state.directory)
    registry = QualificationRegistry()
    captured = {}

    def factory(store, profiles):
        control = build_managed_control(
            store, profiles, key_path=state.key_path,
            environment_revision="synthetic-environment",
            qualification_registry=registry, authorization_provider=lambda: True,
        )
        captured["control"] = control
        return control

    browser = Browser(create_app(state, control_factory=factory))
    await browser.login()
    control = captured["control"]
    runtime = control.adapter.runtime
    assert runtime.credentials_store.get_credentials("east:alpha") == (
        "synthetic-user", "synthetic-password-old")
    assert not runtime.active_service_ids
    spawned, terminated = [], []

    class Listener:
        def __init__(self, **kwargs):
            pass

        async def start(self):
            pass

        async def stop(self):
            pass

    monkeypatch.setattr("nexus.runtime.ProxyListener", Listener)

    async def spawn(endpoint, credentials):
        assert credentials == ("synthetic-user", "synthetic-password-old")
        ready = asyncio.get_running_loop().create_future()
        ready.set_result(None)
        process = SimpleNamespace(process=SimpleNamespace(returncode=None), ready=ready)
        spawned.append(process)
        return process

    async def terminate(endpoint_id, process):
        process.process.returncode = 0
        terminated.append(process)

    monkeypatch.setattr(runtime.connection_executor, "_spawn_openvpn", spawn)
    monkeypatch.setattr(runtime.connection_executor, "_terminate_connection", terminate)
    # Trusted authorization alone does not manufacture qualification.
    assert (await browser.command("start"))[0] == 409
    assert spawned == []
    snapshot = control.store.snapshot()
    intent = ServiceIntent("account-service", snapshot["revision"], 1, 19080, ("east:alpha",), "east")
    accounts = AccountStore(control.store, state.key_path)
    now = time.time()
    registry.record(QualificationProof(
        intent.service_id, intent.configuration_revision, intent.desired_revision,
        control.adapter.profile_fingerprints(intent), accounts.snapshot()["account_revision"],
        "synthetic-environment", now - 1, now + 60,
        scope="live", checks=ManagedServiceControl.REQUIRED_CHECKS,
    ))
    assert (await browser.command("start"))[0] == 200
    assert runtime.active_service_ids == {"account-service"}
    assert len(spawned) == 1
    status, current = await browser.request("GET", "/api/accounts")
    assert status == 200
    status, rotated = await browser.request("PUT", "/api/accounts", {
        "expected_revision": current["configuration_revision"],
        "endpoint_ids": ["east:alpha"], "username": "synthetic-user",
        "password": "synthetic-password-new",
    })
    assert status == 200
    assert rotated["account_revision"] != current["account_revision"]
    assert runtime.credentials_store.get_credentials("east:alpha") == (
        "synthetic-user", "synthetic-password-old")
    assert (await browser.command("reconnect"))[0] == 409
    assert len(spawned) == 1 and not terminated
    assert (await browser.command("stop"))[0] == 200
    assert not runtime.active_service_ids and len(terminated) == 1
    assert accounts.load_credentials().get_credentials("east:alpha") == (
        "synthetic-user", "synthetic-password-new")
    assert state.key_path.read_bytes() == key_before
    assert control.snapshot()["services"][0]["observed"]["availability"] == "unknown"
    await browser.app.cleanup()
