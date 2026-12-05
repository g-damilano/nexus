"""Pure artifact contract tests; no Docker, subprocess, browser or credentials."""
import json
from pathlib import Path
import hashlib
import zipfile

import pytest

from scripts.management_compose_bundle import compose_contract, generate, validate_network_subnet
from scripts import management_compose_bundle as module


IMAGE = "sha256:" + "a" * 64


def test_source_free_compose_contract():
    value = compose_contract(IMAGE, "nexus-bundle", "nexus-bundle-state", 18841)
    service = value["services"]["management"]
    assert service["image"] == IMAGE and service["pull_policy"] == "never"
    assert "build" not in service and "restart" not in service
    assert service["user"] == "10001:10001" and service["read_only"] is True
    assert service["cap_drop"] == ["ALL"]
    assert service["security_opt"] == ["no-new-privileges:true"]
    assert service["volumes"] == [{"type": "volume", "source": "state",
                                 "target": "/var/lib/nexus", "read_only": False}]
    assert value["volumes"]["state"] == {"external": True, "name": "nexus-bundle-state"}
    assert value["networks"]["management"] == {"external": True, "name": "nexus-bundle-network"}
    assert service["ports"] == [{"target": 8766, "published": "18841", "host_ip": "127.0.0.1", "protocol": "tcp"}]
    assert not set(service) & {"privileged", "devices", "cap_add", "build", "volumes_from"}
    assert service["labels"]["nexus.bundle.image"] == IMAGE
    assert service["labels"]["nexus.qualification.session"].endswith(":?session required}")


@pytest.mark.parametrize("field,value", [
    ("image", "nexus:latest"), ("image", "sha256:" + "A" * 64),
    ("instance", "../nexus"), ("volume", ""), ("volume", "/host/state"),
    ("port", 80), ("port", 65536), ("port", True),
])
def test_invalid_contract_refuses(field, value):
    args = dict(image=IMAGE, instance="nexus-bundle", volume="nexus-state", port=18841)
    args[field] = value
    with pytest.raises(ValueError):
        compose_contract(**args)


def test_mismatched_wheel_creates_nothing(tmp_path):
    wheel = tmp_path / "wrong.whl"
    wheel.write_bytes(b"not the qualified wheel")
    out = tmp_path / "bundle"
    with pytest.raises(ValueError, match="wheel missing or mismatched"):
        generate(out, wheel, tmp_path / "absent.json", IMAGE, "nexus-bundle",
                 "nexus-state", 18841, "a" * 40)
    assert not out.exists()


def test_entry_reuses_canonical_guards_without_token_handoff():
    entry = (Path(__file__).parents[1] / "scripts/Start-NexusComposeCandidate.ps1").read_text()
    assert ". (Join-Path $bundle 'Start-NexusManagementCandidate.ps1')" in entry
    assert "Invoke-NexusManagementCandidate" in entry
    assert "'--no-build', '--pull', 'never', '--no-recreate'" in entry
    assert "'compose', 'version', '--short'" in entry
    assert "Get-FileHash" in entry
    assert "finally { $env:NEXUS_BUNDLE_SESSION = $old }" in entry
    assert entry.index(".port-preparation-incomplete") < entry.index("Get-Content")
    assert not any(word in entry for word in ("bootstrap-token", "Set-Clipboard", "docker.sock"))


def wheel_fixture(tmp_path, monkeypatch, wrong_entry=False):
    """Synthetic93 population tests artifact enforcement, not installed behavior."""
    wheel = tmp_path / "fixture.whl"
    package = {"nexus/fixture%02d.py" % n: b"# synthetic\n" for n in range(93)}
    entries = {"nexus-management": "nexus.management.bootstrap:main",
               **{"fixture%d" % n: "fixture:main" for n in range(4)}}
    expected_entries = dict(entries)
    if wrong_entry:
        entries["fixture0"] = "wrong:main"
    with zipfile.ZipFile(wheel, "w") as archive:
        for name, data in package.items():
            archive.writestr(name, data)
        archive.writestr("fixture.dist-info/entry_points.txt", "[console_scripts]\n" +
                         "\n".join(f"{k} = {v}" for k, v in entries.items()))
    monkeypatch.setattr(module, "WHEEL_SHA256", hashlib.sha256(wheel.read_bytes()).hexdigest())
    proof = tmp_path / "proof.json"
    proof.write_text(json.dumps({
        "package_sha256": {k: hashlib.sha256(v).hexdigest() for k, v in package.items()},
        "entries": expected_entries,
    }))
    return wheel, proof


def test_generated_bundle_is_complete_without_checkout(tmp_path, monkeypatch):
    wheel, proof = wheel_fixture(tmp_path, monkeypatch)
    output = tmp_path / "bundle"
    manifest = generate(output, wheel, proof, IMAGE, "nexus-fixture", "nexus-fixture-state", 18841, "a"*40)
    assert {p.name for p in output.iterdir()} == {
        "compose.json", "candidate.json", "README.txt",
        "Start-NexusManagementCandidate.ps1", "Start-NexusComposeCandidate.ps1",
        "Prepare-NexusComposePortCandidate.ps1"}
    assert all(hashlib.sha256((output / k).read_bytes()).hexdigest() == v
               for k, v in manifest["files"].items())
    assert len(manifest["package_sha256"]) == 93
    assert len(manifest["console_scripts"]) == 5
    assert "network_subnet" not in manifest
    assert "Prepare-NexusComposePortCandidate.ps1" in manifest["files"]
    assert "Port conflict:" in (output / "README.txt").read_text()
    before = (output / "candidate.json").read_bytes()
    with pytest.raises(FileExistsError):
        generate(output, wheel, proof, IMAGE, "nexus-fixture", "nexus-fixture-state", 18841, "a"*40)
    assert (output / "candidate.json").read_bytes() == before


def test_all_console_entries_must_match(tmp_path, monkeypatch):
    wheel, proof = wheel_fixture(tmp_path, monkeypatch, wrong_entry=True)
    with pytest.raises(ValueError, match="entry metadata"):
        generate(tmp_path/"bundle", wheel, proof, IMAGE, "nexus-fixture", "nexus-state", 18841, "a"*40)
    assert not (tmp_path/"bundle").exists()


@pytest.mark.parametrize("value", [
    "10.254.253.0/28", "172.31.250.240/28", "192.168.250.16/28",
])
def test_explicit_private_subnet_is_canonical(value):
    assert validate_network_subnet(value) == value


@pytest.mark.parametrize("value", [
    "", None, True, "10.254.253.1/28", "10.254.253.0/24", "10.254.253.0/28\n",
    "010.254.253.0/28", "10.254.253.0/28\0", "8.8.8.0/28", "100.64.0.0/28",
    "169.254.0.0/28", "172.15.0.0/28", "192.0.2.0/28", "::/28",
])
def test_invalid_subnet_is_not_an_implicit_allocation(value):
    with pytest.raises(ValueError):
        validate_network_subnet(value)


def test_explicit_subnet_is_manifest_bound_without_changing_compose_security(tmp_path, monkeypatch):
    wheel, proof = wheel_fixture(tmp_path, monkeypatch)
    manifest = generate(tmp_path/"bundle", wheel, proof, IMAGE, "nexus-fixture", "nexus-state",
                        18898, "a"*40, network_subnet="10.254.253.0/28")
    assert manifest["network_subnet"] == "10.254.253.0/28"
    assert json.loads((tmp_path/"bundle/compose.json").read_bytes()) == compose_contract(
        IMAGE, "nexus-fixture", "nexus-state", 18898)


def test_invalid_explicit_subnet_creates_no_bundle_before_wheel_access(tmp_path):
    with pytest.raises(ValueError, match="canonical private"):
        generate(tmp_path/"bundle", tmp_path/"absent.whl", tmp_path/"absent.json", IMAGE,
                 "nexus-fixture", "nexus-state", 18898, "a"*40, network_subnet="8.8.8.0/28")
    assert not (tmp_path/"bundle").exists()
