from __future__ import annotations

import pytest

from nexus.runtime import NexusRuntime
from nexus.proxy.proxy_controller import ProxyController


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
