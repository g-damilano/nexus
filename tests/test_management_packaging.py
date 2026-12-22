"""Release-input declarations, not a Docker build or clean-install claim."""
from pathlib import Path
import tomllib

from nexus.management.server import ASSETS


ROOT = Path(__file__).resolve().parents[1]


def test_package_data_is_exact_public_asset_allowlist():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assets = project["tool"]["setuptools"]["package-data"]["nexus.management"]
    public = {"static/index.html", *(f"static/{name}" for name in ASSETS)}
    service_names = {"nexus-management.service", "nexus-probe.service", "nexus-probe.socket",
                     "nexus.sysusers", "probe-policy.disabled.json", "service-contract.json"}
    assert {name for name in assets if name.startswith("static/")} == public
    assert set(assets) == public | {f"service_assets/{name}" for name in service_names}
    assert service_names.isdisjoint(ASSETS)  # Packaged service files are NOT new HTTP assets.
    assert all("*" not in name for name in assets)


def test_container_context_does_not_wildcard_static_private_files():
    lines = (ROOT / "docker/management.Dockerfile.dockerignore").read_text().splitlines()
    assert "**" in lines
    assert "!src/nexus/management/static/*" not in lines
    for name in ("index.html", *ASSETS):
        assert f"!src/nexus/management/static/{name}" in lines
    for name in ("nexus-management.service", "nexus-probe.service", "nexus-probe.socket",
                 "nexus.sysusers", "probe-policy.disabled.json", "service-contract.json"):
        assert f"!src/nexus/management/service_assets/{name}" in lines
    assert not any(line.startswith("!regions") or line.endswith(".key") for line in lines)


def test_management_image_retains_no_vpn_or_container_control_authority():
    source = (ROOT / "docker/management.Dockerfile").read_text()
    compose = (ROOT / "docker/compose.management.yaml").read_text()
    assert "COPY . " not in source
    assert 'USER 10001:10001' in source
    assert 'ENTRYPOINT ["nexus-management"]' in source
    assert "privileged: true" not in compose
    assert "docker.sock" not in compose
    assert "cap_drop: [ALL]" in compose
    assert "read_only: true" in compose
    assert "/dev/net/tun" not in compose


def test_provider_catalog_is_declared_package_data():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assets = project["tool"]["setuptools"]["package-data"]["nexus.providers"]
    assert "catalog.json" in assets
