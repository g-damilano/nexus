"""Authenticated control -> canonical runtime, with fake transport/processes only.

Qualification claims below are synthetic contract fixtures, not acquired evidence.
"""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from nexus.management.runtime_adapter import RuntimeServiceAdapter
from nexus.management.server import create_app
from nexus.management.service_control import (
    ExecutionContext, ManagedServiceControl, QualificationProof,
)
from nexus.runtime import NexusRuntime
from nexus.runtime_config import ServiceConfig
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry

PASSWORD = "synthetic administrator test password"


@pytest.mark.asyncio
async def test_authenticated_commands_preserve_shared_runtime_and_configuration(tmp_path, monkeypatch):
    state = prepare_state(tmp_path / "state")
    AdminAuthentication(state.directory).set_password(PASSWORD)
    document = {
        "host": "127.0.0.1", "port_map": {"19080": "east", "19081": "east"},
        "services": {
            str(port): {"service_id": name, "desired_revision": 1,
                        "endpoint_ids": ["east:alpha"]}
            for port, name in ((19080, "a"), (19081, "b"))
        },
    }
    state.config_path.write_text(json.dumps(document))
    folder = state.profiles_path / "east"
    folder.mkdir()
    (folder / "alpha.ovpn").write_text(
        "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC CA\n</ca>\n")
    before = state.config_path.read_bytes()
    runtime = NexusRuntime(
        host="127.0.0.1", port_map={19080: "east", 19081: "east"},
        port_redistribution={}, dry_run=False,
        services={port: ServiceConfig(name, ("east:alpha",)) for port, name in ((19080, "a"), (19081, "b"))},
    )
    runtime.vpn_registry = VPNRegistry(
        regions_dir=state.profiles_path, port_region_map=runtime.port_map, dry_run=True)
    runtime.credentials_store.set_credentials("east:alpha", "synthetic", "synthetic")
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

    def factory(store, profiles):
        fingerprints = tuple(sorted(
            (r.endpoint_id, r.evidence_sha256) for r in ProfileInventory(runtime.vpn_registry).snapshot()))
        revision = store.snapshot()["revision"]
        return ManagedServiceControl(
            store, profiles, adapter=RuntimeServiceAdapter(runtime, revision),
            context_provider=lambda: ExecutionContext("synthetic-account", "synthetic-environment", True),
            qualification_provider=lambda intent: QualificationProof(
                intent.service_id, revision, intent.desired_revision, fingerprints,
                "synthetic-account", "synthetic-environment", 990.0, 1100.0,
                scope="live", checks=ManagedServiceControl.REQUIRED_CHECKS),
            clock=lambda: 1000.0,
        )

    app = create_app(state, control_factory=factory)
    app.freeze()
    session, csrf = "", ""

    async def request(method, path, body=None, extra_headers=None):
        raw = json.dumps(body).encode()
        payload = Mock()
        payload.readany = AsyncMock(side_effect=[raw, b""])
        headers = {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                   "Content-Type": "application/json", "X-Nexus-Session": session,
                   "X-Nexus-CSRF": csrf}
        headers.update(extra_headers or {})
        incoming = make_mocked_request(
            method, path, app=app, payload=payload, headers=headers,
        )
        response = await app._handle(incoming)
        try:
            value = json.loads(response.text)
        except ValueError:
            value = {"error": "non_json_response"}
        return response.status, value

    assert (await request("GET", "/api/service-control"))[0] == 401
    status, login = await request("POST", "/api/login", {"password": PASSWORD})
    assert status == 200
    session, csrf = login["session"], login["csrf"]

    async def command(name, action, route="action"):
        status, snapshot = await request("GET", "/api/service-control")
        assert status == 200
        return await request("POST", f"/api/service-control/{route}", {
            "service_id": name, "action": action,
            "expected_control_revision": snapshot["control_revision"],
            "expected_configuration_revision": snapshot["configuration_revision"],
        }, extra_headers={
            # ND-05 routing-scope attestation; plan/action are fenced operations.
            ATTESTATION_HEADER: FENCE_CONTRACT,
        })

    status, plan = await command("a", "start", "plan")
    assert status == 200 and plan["allowed"]
    assert spawned == []
    for name in ("a", "b"):
        status, result = await command(name, "start")
        assert status == 200
        current = next(s for s in result["services"] if s["service_id"] == name)
        assert current["runtime_applied"]
        assert current["observed"]["availability"] == "unknown"
        assert current["applied"]["endpoint_ids"] == ["east:alpha"]
    assert runtime.active_service_ids == {"a", "b"}
    assert len(spawned) == 1
    status, plan = await command("a", "reconnect", "plan")
    assert status == 200 and not plan["allowed"]
    assert plan["blocker"] == "shared_physical_reconnect_blocked"
    assert (await command("a", "stop"))[0] == 200
    assert runtime.active_service_ids == {"b"}
    assert terminated == []
    # Once exclusive, the same guarded HTTP path must complete a genuine
    # owner release/new-generation warmup (still fake VPN processes only).
    assert (await command("b", "reconnect"))[0] == 200
    assert runtime.active_service_ids == {"b"}
    assert len(terminated) == 1 and len(spawned) == 2
    assert (await command("b", "stop"))[0] == 200
    assert runtime.active_service_ids == set()
    assert len(terminated) == 2
    assert state.config_path.read_bytes() == before
    await app.cleanup()
