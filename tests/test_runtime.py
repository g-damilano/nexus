"""Tests for the Nexus runtime orchestration helpers."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
import types

import pytest
from aiohttp import ClientSession, web

from nexus.runtime import NexusRuntime
import nexus.runtime as nexus_runtime
from nexus.proxy.proxy_controller import ProxyController
import nexus.config as nexus_config
import nexus.utilities.vpn_registry as vpn_registry
from nexus.utilities.vpn_registry import EndpointInfo


def test_runtime_populates_vpn_registry_with_port_map():
    """Configured port mappings should be propagated to the VPN registry."""
    runtime = NexusRuntime(port_map={8080: "US-East", 8081: "EU-London"}, dry_run=True)

    assert runtime.vpn_registry.resolve_region_for_port(8080) == "US-East"
    assert runtime.vpn_registry.resolve_region_for_port(8081) == "EU-London"


def test_runtime_from_config_propagates_port_map(tmp_path: Path):
    config_path = tmp_path / "runtime.json"
    config_path.write_text(
        json.dumps(
            {
                "host": "0.0.0.0",
                "dry_run": True,
                "metrics_interval": 15,
                "port_map": {"8080": "US-East"},
                "credentials": {"entries": []},
            }
        ),
        encoding="utf-8",
    )

    runtime = NexusRuntime.from_config(config_path)

def test_runtime_port_map_normalises_region_aliases(tmp_path, monkeypatch) -> None:
    regions_dir = tmp_path / "regions"
    region_name = "US East"
    region_dir = regions_dir / region_name
    region_dir.mkdir(parents=True)
    (region_dir / "endpoint.ovpn").write_text("client\n", encoding="utf-8")

    monkeypatch.setattr(nexus_config, "REGIONS_DIR", regions_dir)
    monkeypatch.setattr(vpn_registry, "REGIONS_DIR", regions_dir)

    runtime = NexusRuntime(port_map={8080: "us-east"}, dry_run=True)

    assert runtime.vpn_registry.resolve_region_for_port(8080) == region_name


@pytest.mark.asyncio
async def test_warm_initial_connections_randomised_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime = NexusRuntime(port_map={1080: "demo"}, dry_run=False, enable_metrics_server=False)

    primary_path = tmp_path / "primary.ovpn"
    backup_path = tmp_path / "backup.ovpn"
    primary_path.write_text("client\n", encoding="utf-8")
    backup_path.write_text("client\n", encoding="utf-8")

    primary = EndpointInfo(
        endpoint_id="demo:primary",
        region="demo",
        ovpn_path=primary_path,
        hostname="primary",
        current_score=10.0,
    )
    backup = EndpointInfo(
        endpoint_id="demo:backup",
        region="demo",
        ovpn_path=backup_path,
        hostname="backup",
        current_score=9.0,
    )

    runtime.vpn_registry._endpoints = defaultdict(list, {"demo": [primary, backup]})
    runtime.vpn_registry._endpoint_index = {
        primary.endpoint_id: primary,
        backup.endpoint_id: backup,
    }
    runtime.vpn_registry.port_region_map = {1080: "demo"}

    sequence = [primary, primary, backup]

    def choice_stub(options):
        return sequence.pop(0)

    monkeypatch.setattr(nexus_runtime.random, "choice", choice_stub)

    calls: list[str] = []

    async def connect_stub(self, endpoint: EndpointInfo) -> None:
        calls.append(endpoint.endpoint_id)
        if endpoint is primary:
            raise RuntimeError("vpn failure")

    runtime.connection_executor.connect = types.MethodType(
        connect_stub,
        runtime.connection_executor,
    )

    dns_calls: list[str] = []
    leak_calls: list[str] = []
    latency_calls: list[str] = []

    async def dns_stub(self, endpoint: EndpointInfo) -> dict[str, object]:
        dns_calls.append(endpoint.endpoint_id)
        return {
            "success": True,
            "dhcp_dns_present": True,
            "validated_servers": [],
            "failure_reasons": [],
            "used_fallback": False,
            "steps": [],
            "skipped": False,
        }

    async def leak_stub(self, endpoint: EndpointInfo) -> dict[str, object]:
        leak_calls.append(endpoint.endpoint_id)
        return {"leak_detected": False, "indicators": []}

    async def latency_stub(self, endpoint: EndpointInfo) -> dict[str, object]:
        latency_calls.append(endpoint.endpoint_id)
        return {"latency_ms": 42.0, "success": True, "error": None}

    runtime.connection_executor.run_dns_diagnostics = types.MethodType(  # type: ignore[assignment]
        dns_stub,
        runtime.connection_executor,
    )
    runtime.connection_executor.run_leak_test = types.MethodType(  # type: ignore[assignment]
        leak_stub,
        runtime.connection_executor,
    )
    runtime.connection_executor.run_latency_test = types.MethodType(  # type: ignore[assignment]
        latency_stub,
        runtime.connection_executor,
    )

    await runtime._warm_initial_connections()

    assert calls == ["demo:primary", "demo:primary", "demo:backup"]
    assert dns_calls == ["demo:backup"]
    assert leak_calls == ["demo:backup"]
    assert latency_calls == ["demo:backup"]


@pytest.mark.asyncio
async def test_runtime_proxies_upstream_response(unused_tcp_port_factory, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    upstream_port = unused_tcp_port_factory()
    proxy_port = unused_tcp_port_factory()

    app = web.Application()

    async def handler(request: web.Request) -> web.Response:
        payload = await request.read()
        return web.Response(
            status=201,
            headers={
                "X-Upstream": request.headers.get("X-Test", ""),
                "X-Host-Seen": request.headers.get("Host", ""),
            },
            body=b"upstream-response:" + payload,
        )

    app.router.add_route("POST", "/echo", handler)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", upstream_port)
    await site.start()

    class _NoopDBHandler:
        def __init__(self) -> None:
            self.records = []

        async def write(self, payload) -> None:
            self.records.append(payload)

    runtime = NexusRuntime(
        host="127.0.0.1",
        port_map={proxy_port: "test-region"},
        dry_run=False,
        db_handler=_NoopDBHandler(),
    )
    ovpn_path = tmp_path / "test-endpoint.ovpn"
    ovpn_path.write_text("client\n", encoding="utf-8")
    endpoint = EndpointInfo(
        endpoint_id="test-region:endpoint",
        region="test-region",
        ovpn_path=ovpn_path,
        hostname=f"127.0.0.1:{upstream_port}",
    )
    runtime.vpn_registry._endpoints = defaultdict(list, {"test-region": [endpoint]})
    runtime.vpn_registry._endpoint_index = {endpoint.endpoint_id: endpoint}
    runtime.vpn_registry.port_region_map = {proxy_port: "test-region"}

    async def fake_connect(self, _endpoint: EndpointInfo) -> None:
        return None

    monkeypatch.setattr(
        runtime.connection_executor,
        "connect",
        types.MethodType(fake_connect, runtime.connection_executor),
    )

    await runtime.start()

    try:
        async with ClientSession() as session:
            target_host = f"127.0.0.1:{upstream_port}"

            async with session.post(
                f"http://{target_host}/echo",
                data=b"payload",
                headers={"Host": target_host, "X-Test": "proxy"},
            ) as direct_response:
                direct_body = await direct_response.read()
                direct_headers = dict(direct_response.headers)
                direct_status = direct_response.status

            async with session.post(
                f"http://{target_host}/echo",
                data=b"payload",
                headers={"Host": target_host, "X-Test": "proxy"},
                proxy=f"http://127.0.0.1:{proxy_port}",
            ) as proxied_response:
                proxied_body = await proxied_response.read()
                proxied_headers = dict(proxied_response.headers)
                proxied_status = proxied_response.status

            assert proxied_status == direct_status
            assert proxied_body == direct_body
            for header in ("X-Upstream", "X-Host-Seen", "Content-Length"):
                assert proxied_headers.get(header) == direct_headers.get(header)
    finally:
        await runtime.stop()
        await runner.cleanup()
