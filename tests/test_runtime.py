"""Tests for the Nexus runtime orchestration helpers."""
from __future__ import annotations

from pathlib import Path

import json

from nexus.runtime import NexusRuntime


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

    assert runtime.vpn_registry.resolve_region_for_port(8080) == "US-East"
    assert runtime.vpn_registry.resolve_region_for_port(9000) is None
