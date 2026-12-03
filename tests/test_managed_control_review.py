"""Independent counterexamples; synthetic runtime and files, never live operations.

These assertions describe the required fail-closed boundary. They intentionally
fail until canonical binding/impact discovery covers the counterexamples.
"""
import json
from types import SimpleNamespace

import pytest

from nexus.management.configuration import ConfigurationStore
from nexus.management.runtime_adapter import RuntimeServiceAdapter
from nexus.management.service_control import (
    ExecutionContext, ManagedServiceControl, QualificationProof,
)
from nexus.runtime_config import ServiceConfig
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


@pytest.fixture
def review(tmp_path):
    profiles = tmp_path / "approved"
    (profiles / "east").mkdir(parents=True)
    content = (
        "client\ndev tun\nproto udp\nremote approved.invalid 1194\n"
        "<ca>\nSYNTHETIC CA\n</ca>\n"
    )
    (profiles / "east/alpha.ovpn").write_text(content)
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({
        "host": "127.0.0.1",
        "port_map": {"19080": "east", "19081": "east"},
        "port_redistribution": {"19081": [19080]},
        "services": {
            str(port): {"service_id": name, "desired_revision": 1,
                        "endpoint_ids": ["east:alpha"]}
            for port, name in ((19080, "a"), (19081, "b"))
        },
    }))
    store = ConfigurationStore(path)
    revision = store.snapshot()["revision"]
    active, calls = set(), []
    runtime = SimpleNamespace(
        dry_run=False,
        connection_executor=SimpleNamespace(dry_run=False),
        services={port: ServiceConfig(name, ("east:alpha",), desired_revision=1)
                  for port, name in ((19080, "a"), (19081, "b"))},
        port_map={19080: "east", 19081: "east"},
        port_redistribution={19081: (19080,)},
        active_service_ids=active,
        vpn_registry=VPNRegistry(regions_dir=profiles, dry_run=True),
    )

    authority = []

    def bind_service_control(token):
        assert token is not None and not authority
        authority.append(token)

    async def start(name, **kwargs):
        assert kwargs == {"authority": authority[0]}
        # Record which bytes the bound runtime would consume, without executing.
        endpoint = runtime.vpn_registry.resolve_selected_endpoints(["east:alpha"]).endpoints[0]
        calls.append(("start", name, endpoint.ovpn_path.read_bytes()))
        active.add(name)

    async def stop(name, **kwargs):
        assert kwargs == {"authority": authority[0]}
        calls.append(("stop", name))
        active.discard(name)

    runtime.start_service, runtime.stop_service = start, stop
    runtime.bind_service_control = bind_service_control
    adapter = RuntimeServiceAdapter(runtime, revision)
    record = ProfileInventory(VPNRegistry(regions_dir=profiles)).snapshot()[0]

    def proof(intent):
        return QualificationProof(
            intent.service_id, revision, 1,
            (("east:alpha", record.evidence_sha256),),
            "account", "environment", 990.0, 1100.0,
            scope="live",
            checks=ManagedServiceControl.REQUIRED_CHECKS,
        )

    control = ManagedServiceControl(
        store, profiles, adapter=adapter, qualification_provider=proof,
        context_provider=lambda: ExecutionContext("account", "environment", True),
        clock=lambda: 1000.0,
    )

    def args(action="start"):
        state = control.snapshot()
        return dict(service_id="a", action=action,
                    expected_configuration_revision=state["configuration_revision"],
                    expected_control_revision=state["control_revision"])

    return SimpleNamespace(control=control, runtime=runtime, adapter=adapter,
                           profiles=profiles, active=active, calls=calls, args=args,
                           tmp_path=tmp_path, content=content)


@pytest.mark.asyncio
async def test_proof_for_one_library_cannot_authorize_same_ids_in_another(review):
    r = review
    other = r.tmp_path / "other-library"
    (other / "east").mkdir(parents=True)
    (other / "east/alpha.ovpn").write_text(
        r.content.replace("approved.invalid", "different.invalid")
    )
    r.runtime.vpn_registry = VPNRegistry(regions_dir=other, dry_run=True)
    # All service metadata/revisions match; only actual execution files differ.
    plan = await r.control.plan(**r.args())
    assert not plan["allowed"], (
        "A proof over approved-library bytes authorized a runtime using different "
        "profile bytes with the same endpoint IDs"
    )
    assert r.calls == []


@pytest.mark.asyncio
async def test_runtime_reported_dependent_must_not_disappear_from_stop_impact(review):
    r = review
    # A canonical runtime peer may already be active when the manager is bound.
    r.active.add("b")
    await r.control.act(**r.args())
    assert r.adapter.routing_dependents("a") == ("b",)
    try:
        plan = await r.control.plan(**r.args("stop"))
        assert (not plan["allowed"] or (
            plan["impact"]["routing_dependents"] == ["b"]
            and plan["impact"]["requires_acknowledgement"]
        )), "The manager discarded the canonical adapter's active dependent"
    finally:
        await r.control.shutdown()


@pytest.mark.asyncio
async def test_untracked_active_shared_peer_prevents_physical_reconnect(review):
    r = review
    r.active.add("b")
    await r.control.act(**r.args())
    try:
        plan = await r.control.plan(**r.args("reconnect"))
        assert not plan["allowed"], (
            "Reconnect was allowed despite an active canonical-runtime peer "
            "sharing the endpoint outside the manager's process-local ledger"
        )
    finally:
        await r.control.shutdown()
