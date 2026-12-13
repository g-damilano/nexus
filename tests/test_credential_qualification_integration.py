"""Managed-profile onboarding -> acquisition -> canonical lifecycle, fake I/O only."""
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
from nexus.management.integration import QualificationRegistry, build_managed_control
from nexus.management.qualification import (
    ProbeCleanup, ProbeObservation, QualificationAcquirer, QualificationError,
)
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from nexus.management.server import create_app
from nexus.management.service_control import ServiceIntent


PASSWORD = "synthetic administrator test password"


def _configured_state(path):
    """Password-first fixture: a configured administrator before the app."""
    state = prepare_state(path)
    admin = AdminAuthentication(state.directory)
    if not admin.configured:
        admin.set_password(PASSWORD)
    return state


class Browser:
    def __init__(self, app):
        self.app = app
        app.freeze()
        self.session = self.csrf = ""

    async def request(self, method, path, body=None):
        payload = Mock()
        payload.readany = AsyncMock(side_effect=[json.dumps(body).encode(), b""])
        request = make_mocked_request(method, path, app=self.app, payload=payload, headers={
            "Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
            "Content-Type": "application/json", "X-Nexus-Session": self.session,
            "X-Nexus-CSRF": self.csrf, ATTESTATION_HEADER: FENCE_CONTRACT,
        })
        response = await self.app._handle(request)
        try:
            result = json.loads(response.text)
        except ValueError:
            result = {"error": "non_json_response"}
        return response.status, result

    async def login(self, password=PASSWORD):
        status, result = await self.request(
            "POST", "/api/login", {"password": password})
        assert status == 200
        self.session, self.csrf = result["session"], result["csrf"]

    async def action(self, action):
        status, value = await self.request("GET", "/api/service-control")
        assert status == 200
        return await self.request("POST", "/api/service-control/action", {
            "service_id": "managed-auth", "action": action,
            "expected_configuration_revision": value["configuration_revision"] or "",
            "expected_control_revision": value["control_revision"],
        })


@pytest.mark.asyncio
async def test_onboarding_acquisition_cleanup_and_input_invalidation(tmp_path, monkeypatch):
    import base64

    state = _configured_state(tmp_path / "state")
    # Explicit fake-I/O fixture; this file does not activate a runtime.
    state.config_path.write_text(json.dumps({
        "host": "127.0.0.1", "dry_run": False, "port_map": {}, "services": {},
    }))
    profile = (
        "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
        "auth-user-pass\n<ca>\nSYNTHETIC CA\n</ca>\n"
    )
    body = {"region": "east", "filename": "alpha.ovpn",
            "content_base64": base64.b64encode(profile.encode()).decode()}
    browser = Browser(create_app(state))
    await browser.login()
    assert (await browser.request("POST", "/api/profiles", body))[0] == 422
    assert not (state.profiles_path / "east/alpha.ovpn").exists()
    assert (await browser.request("POST", "/api/profiles", {
        **body, "credential_mode": "managed",
    }))[0] == 201
    status, inventory = await browser.request("GET", "/api/inventory")
    assert status == 200
    entry = inventory["endpoints"][0]
    assert entry["status"] == "static_valid"
    assert entry["credential_requirement"] == "managed_account"
    assert entry["account_state"] == "required"
    status, accounts = await browser.request("GET", "/api/accounts")
    assert status == 200
    assert (await browser.request("PUT", "/api/accounts", {
        "expected_revision": accounts["configuration_revision"],
        "endpoint_ids": ["east:alpha"], "username": "synthetic-managed-user",
        "password": "synthetic-managed-password",
    }))[0] == 200
    status, configuration = await browser.request("GET", "/api/configuration")
    assert status == 200
    assert (await browser.request("POST", "/api/services", {
        "expected_revision": configuration["revision"], "service_id": "managed-auth",
        "port": 19080, "endpoint_ids": ["east:alpha"], "region": "east",
    }))[0] == 200
    assert (await browser.action("start"))[0] == 409
    await browser.app.cleanup()

    state = _configured_state(state.directory)
    registry = QualificationRegistry()
    controls = []

    def factory(store, profiles):
        control = build_managed_control(
            store, profiles, key_path=state.key_path,
            environment_revision="synthetic-isolated-environment",
            qualification_registry=registry, authorization_provider=lambda: True,
        )
        controls.append(control)
        return control

    browser = Browser(create_app(state, control_factory=factory))
    await browser.login()
    control = controls[0]
    runtime = control.adapter.runtime
    calls = []

    class FakeProbe:
        """Trusted fake observations, not an acquired live qualification."""
        scope = "live"
        isolated = True
        mutate = False

        async def open(self, target, credentials):
            assert credentials == ("synthetic-managed-user", "synthetic-managed-password")
            calls.append("open")
            probe = self

            class Session:
                async def check(self, check):
                    calls.append(check)
                    if probe.mutate and check == "dns":
                        with (state.profiles_path / "east/alpha.ovpn").open("a") as handle:
                            handle.write("# changed during acquisition\n")
                    return ProbeObservation(
                        target=target, check=check, passed=True, checked_at=time.time(),
                        route_bound=True, scope="live",
                    )

                async def close(self):
                    calls.append("close")
                    return ProbeCleanup(target=target, complete=True)

            return Session()

    probe = FakeProbe()
    acquirer = QualificationAcquirer(
        control, AccountStore(control.store, state.key_path), registry, probe=probe)

    def arguments():
        value = control.snapshot()
        return {
            "service_id": "managed-auth",
            "expected_configuration_revision": value["configuration_revision"],
            "expected_control_revision": value["control_revision"],
        }

    assert (await browser.action("start"))[0] == 409
    await acquirer.acquire(**arguments())
    assert calls == ["open", "authentication", "tunnel", "dns", "traffic", "close"]
    assert not runtime.active_service_ids

    class Listener:
        def __init__(self, **kwargs):
            pass

        async def start(self):
            pass

        async def stop(self):
            pass

    async def spawn(endpoint, credentials):
        ready = asyncio.get_running_loop().create_future()
        ready.set_result(None)
        return SimpleNamespace(process=SimpleNamespace(returncode=None), ready=ready)

    async def terminate(endpoint_id, process):
        process.process.returncode = 0

    monkeypatch.setattr("nexus.runtime.ProxyListener", Listener)
    monkeypatch.setattr(runtime.connection_executor, "_spawn_openvpn", spawn)
    monkeypatch.setattr(runtime.connection_executor, "_terminate_connection", terminate)
    assert (await browser.action("start"))[0] == 200
    assert runtime.active_service_ids == {"managed-auth"}
    assert (await browser.action("stop"))[0] == 200
    probe.mutate = True
    with pytest.raises(QualificationError):
        await acquirer.acquire(**arguments())
    assert calls[-1] == "close"
    revision = control.snapshot()["configuration_revision"]
    intent = ServiceIntent("managed-auth", revision, 1, 19080, ("east:alpha",), "east")
    assert registry.lookup(intent) is None  # A failed recheck revokes the old proof.
    assert (await browser.action("start"))[0] == 409
    assert control.snapshot()["services"][0]["observed"]["availability"] == "unknown"
    await browser.app.cleanup()
