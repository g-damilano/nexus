from __future__ import annotations

import pytest

from nexus.runtime import NexusRuntime
from nexus.proxy.proxy_controller import ProxyController
import nexus.config as nexus_config
import nexus.utilities.vpn_registry as vpn_registry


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
