"""Additional-agent counterexamples; synthetic inputs, no listeners or tunnels."""
import pytest

from nexus.proxy.proxy_controller import ProxyController
from nexus.runtime import NexusRuntime


@pytest.mark.parametrize("services", [[], "", False, 0])
@pytest.mark.parametrize("constructor", [ProxyController, NexusRuntime])
def test_direct_constructor_rejects_malformed_falsey_services(constructor, services):
    # A misshaped explicit section must not silently enable regional fallback.
    with pytest.raises(ValueError, match="services must be a mapping"):
        constructor(services=services, dry_run=True)


def test_legacy_redistribution_registry_does_not_require_service_inventory():
    # Same legacy registry contract as test_wrap_transaction_redistributes_port.
    class MappingRegistry:
        def resolve_region_for_port(self, port):
            return {8081: "us", 8082: "uk"}.get(port)

    proxy = ProxyController(
        vpn_registry=MappingRegistry(),
        port_redistribution={9000: [8081, 8082]},
        redistribution_selector=max,
        dry_run=True,
    )
    assert proxy._resolve_route_port(9000) == 8082
