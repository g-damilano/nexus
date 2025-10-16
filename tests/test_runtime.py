from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import types

import pytest
from aiohttp import ClientSession, web

from nexus.runtime import NexusRuntime
from nexus.proxy.proxy_controller import ProxyController
import nexus.config as nexus_config
import nexus.utilities.vpn_registry as vpn_registry
from nexus.utilities.vpn_registry import EndpointInfo


@pytest.mark.asyncio
async def test_runtime_port_map_applies_to_transactions() -> None:
    runtime = NexusRuntime(port_map={8080: "US-East"}, dry_run=True)

    assert runtime.vpn_registry.resolve_region_for_port(8080) == "US-East"

    controller = ProxyController(
        vpn_registry=runtime.vpn_registry,
        connection_executor=runtime.connection_executor,
        transaction_tracer=runtime.transaction_tracer,
        connection_tracer_factory=runtime._connection_tracer_for_region,
        dry_run=True,
    )

    raw_request = {
        "method": "GET",
        "path": "/",
        "headers": {},
        "body": b"",
        "protocol": "http",
    }

    transaction = await controller.wrap_transaction(raw_request, port=8080)

    assert transaction["region"] == "US-East"
    assert transaction["region"] != "default"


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
