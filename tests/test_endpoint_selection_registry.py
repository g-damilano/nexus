"""Integration checks for the VPN registry endpoint-selection boundary."""
from pathlib import Path

from nexus.utilities.vpn_registry import VPNRegistry


def test_registry_resolves_explicit_members_across_locations(tmp_path: Path):
    for region, profile in [("UK", "a"), ("UK", "b"), ("DE", "c")]:
        folder = tmp_path / region
        folder.mkdir(exist_ok=True)
        (folder / f"{profile}.ovpn").write_text("# synthetic inventory only\n")
    registry = VPNRegistry(regions_dir=tmp_path, dry_run=True)
    existing = registry.get_endpoints("*")
    assert {e.endpoint_id for e in existing} == {"UK:a", "UK:b", "DE:c"}
    for endpoint in existing:
        endpoint.current_score = {"UK:a": 1, "UK:b": 99, "DE:c": 2}[endpoint.endpoint_id]
    selected = registry.resolve_selected_endpoints(["UK:a", "DE:c", "UK:a"])
    assert [e.endpoint_id for e in selected.endpoints] == ["DE:c", "UK:a"]
    assert selected.missing_ids == ()
    assert registry.resolve_selected_endpoints([]).endpoints == ()
    assert registry.resolve_selected_endpoints(["UK:missing"]).missing_ids == ("UK:missing",)
    assert [e.endpoint_id for e in registry.get_endpoints("UK")] == ["UK:b", "UK:a"]
