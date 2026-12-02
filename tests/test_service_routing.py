"""Synthetic runtime/proxy integration checks; never establish a VPN."""
from collections import defaultdict
from unittest.mock import AsyncMock
import json
from types import SimpleNamespace

import pytest

from nexus.proxy.proxy_controller import ProxyController
from nexus.proxy.proxy_listener import ProxyListener
from aiohttp import web
from nexus.runtime import NexusRuntime
from nexus.runtime_config import ServiceConfig
from nexus.utilities.vpn_registry import EndpointInfo, VPNRegistry


def inventory(tmp_path):
    registry = VPNRegistry(port_region_map={18080: "east", 18081: "east"}, dry_run=True)
    endpoints = [
        EndpointInfo(endpoint_id="east:a", region="east", ovpn_path=tmp_path / "a.ovpn", hostname="a.invalid", current_score=1),
        EndpointInfo(endpoint_id="east:b", region="east", ovpn_path=tmp_path / "b.ovpn", hostname="b.invalid", current_score=100),
        EndpointInfo(endpoint_id="west:c", region="west", ovpn_path=tmp_path / "c.ovpn", hostname="c.invalid", current_score=2),
    ]
    registry._endpoint_index = {e.endpoint_id: e for e in endpoints}
    registry._endpoints = defaultdict(list)
    for endpoint in endpoints:
        registry._endpoints[endpoint.region].append(endpoint)
    return registry


def service(name, ids):
    return ServiceConfig(service_id=name, endpoint_ids=ids)


def test_same_region_services_use_disjoint_membership(tmp_path):
    registry = inventory(tmp_path)
    proxy = ProxyController(
        vpn_registry=registry,
        services={18080: service("a", ("east:a",)), 18081: service("b", ("east:b",))},
        port_redistribution={},
    )
    first = proxy._connection_controller_for_transaction(
        {"proxy_port_route": 18080, "ingress_port": 18080, "region": "west"}
    )
    second = proxy._connection_controller_for_transaction(
        {"proxy_port_route": 18081, "ingress_port": 18081}
    )
    assert first is not second
    assert first.select_endpoint({}, 1).endpoint_id == "east:a"
    assert second.select_endpoint({}, 1).endpoint_id == "east:b"
    assert proxy.status()["details"]["port_map"]["18080"]["endpoint_count"] == 1


def test_dispatch_rejects_incompatible_redistribution(tmp_path):
    proxy = ProxyController(
        vpn_registry=inventory(tmp_path),
        services={18080: service("a", ("east:a",)), 18081: service("b", ("east:b",))},
        ingress_port=18080,
        port_redistribution={},
    )
    with pytest.raises(ValueError, match="Route"):
        proxy._connection_controller_for_transaction(
            {"proxy_port_route": 18081, "ingress_port": 18081}
        )


def test_compatible_subset_redistribution(tmp_path):
    proxy = ProxyController(
        vpn_registry=inventory(tmp_path),
        services={
            18080: service("mixed", ("east:a", "west:c")),
            18081: service("west", ("west:c",)),
        },
        port_redistribution={18080: [18081]},
        ingress_port=18080,
    )
    assert proxy._resolve_route_port(18080) == 18081
    controller = proxy._connection_controller_for_transaction(
        {"ingress_port": 18080, "proxy_port_route": 18081, "region": "*"}
    )
    assert controller.select_endpoint({}, 1).endpoint_id == "west:c"


@pytest.mark.asyncio
async def test_bound_listener_rejects_wrong_ingress(tmp_path):
    proxy = ProxyController(
        vpn_registry=inventory(tmp_path), ingress_port=18080,
        services={18080: service("a", ("east:a",))},
        port_redistribution={},
    )
    with pytest.raises(ValueError, match="bound listener"):
        await proxy.wrap_transaction({"protocol": "http"}, port=18081)


@pytest.mark.asyncio
async def test_warmup_uses_each_saved_scope_only(tmp_path):
    runtime = NexusRuntime(
        port_map={18080: "east", 18081: "east"},
        port_redistribution={}, dry_run=False,
        services={
            18080: service("a", ("east:a",)),
            18081: service("mixed", ("west:c",)),
        },
    )
    runtime.vpn_registry = inventory(tmp_path)
    runtime.connection_executor.connect = AsyncMock()
    runtime.connection_executor.run_dns_diagnostics = AsyncMock(return_value={"success": False})
    runtime.connection_executor.run_leak_test = AsyncMock(return_value={"skipped": True})
    runtime.connection_executor.run_latency_test = AsyncMock(return_value={"skipped": True})
    await runtime._warm_initial_connections()
    assert [
        call.args[0].endpoint_id
        for call in runtime.connection_executor.connect.await_args_list
    ] == ["east:a", "west:c"]


@pytest.mark.asyncio
async def test_missing_selected_warmup_does_not_fallback(tmp_path):
    runtime = NexusRuntime(
        port_map={18080: "east"}, dry_run=False,
        services={18080: service("missing", ("east:removed",))},
    )
    runtime.vpn_registry = inventory(tmp_path)
    runtime.connection_executor.connect = AsyncMock()
    await runtime._warm_initial_connections()
    runtime.connection_executor.connect.assert_not_awaited()


@pytest.mark.asyncio
async def test_saved_intent_reaches_started_runtime(tmp_path, monkeypatch):
    path = tmp_path / "runtime.json"
    path.write_text(json.dumps({
        "port_map": {"18080": "east"},
        "services": {"18080": service("saved", ("east:a",)).to_dict()},
        "dry_run": True,
    }), encoding="utf-8")
    runtime = NexusRuntime.from_config(path)
    runtime.vpn_registry = inventory(tmp_path)
    monkeypatch.setattr("nexus.runtime.ProxyListener.start", AsyncMock())
    monkeypatch.setattr("nexus.runtime.ProxyListener.stop", AsyncMock())
    await runtime.start()
    try:
        proxy = next(iter(runtime.controllers))
        controller = proxy._connection_controller_for_transaction(
            {"ingress_port": 18080, "proxy_port_route": 18080}
        )
        assert controller.select_endpoint({}, 1).endpoint_id == "east:a"
        assert runtime.services[18080].service_id == "saved"
        assert runtime.services[18080].applied_revision is None
    finally:
        await runtime.stop()


@pytest.mark.asyncio
async def test_empty_draft_cannot_start_listener(monkeypatch):
    start = AsyncMock()
    monkeypatch.setattr("nexus.runtime.ProxyListener.start", start)
    runtime = NexusRuntime(
        port_map={18080: "east"}, services={18080: service("draft", ())},
    )
    with pytest.raises(ValueError, match="empty"):
        await runtime.start()
    start.assert_not_awaited()
    assert list(runtime.listeners) == []


@pytest.mark.asyncio
async def test_explicit_connect_fails_before_opening_direct_socket(tmp_path, monkeypatch):
    proxy = ProxyController(
        vpn_registry=inventory(tmp_path),
        services={18080: service("selected", ("east:a",))},
    )
    open_socket = AsyncMock()
    monkeypatch.setattr("nexus.proxy.proxy_listener.asyncio.open_connection", open_socket)
    listener = ProxyListener(port=18080, controller=proxy)
    with pytest.raises(web.HTTPServiceUnavailable, match="VPN-bound CONNECT"):
        await listener._handle_connect(SimpleNamespace(raw_path="example.invalid:443"))
    open_socket.assert_not_awaited()


def test_connect_scope_also_covers_explicit_redistribution_target(tmp_path):
    proxy = ProxyController(
        vpn_registry=inventory(tmp_path),
        services={18081: service("selected", ("east:a",))},
        port_redistribution={18080: [18081]},
    )
    assert proxy.requires_scoped_connect(18080)
    assert not proxy.requires_scoped_connect(9999)
