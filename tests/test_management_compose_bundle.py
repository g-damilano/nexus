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


def wheel_fixture(tmp_path, monkeypatch, wrong_entry=False, *, count=93):
    """Synthetic population tests artifact enforcement, not installed behavior."""
    wheel = tmp_path / "fixture.whl"
    package = {"nexus/fixture%02d.py" % n: b"# synthetic\n" for n in range(count)}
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
    pin = "NATIVE95_WHEEL_SHA256" if count == 95 else "WHEEL_SHA256"
    monkeypatch.setattr(module, pin, hashlib.sha256(wheel.read_bytes()).hexdigest())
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


@pytest.mark.parametrize("count", [93, 95])
def test_read_only_artifact_inspection(count, tmp_path, monkeypatch, capsys):
    wheel, proof = wheel_fixture(tmp_path, monkeypatch, count=count)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    inspected = module.inspect_qualified_wheel(wheel, proof)
    assert inspected["package_count"] == count
    assert inspected["package_sha256"] == json.loads(proof.read_bytes())["package_sha256"]
    module.main(["--inspect-only", "--wheel", str(wheel), "--artifact", str(proof)])
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "PASS_WHEEL_CUSTODY_ONLY"
    assert result["wheel_sha256"] == hashlib.sha256(wheel.read_bytes()).hexdigest()
    assert result["package_count"] == count
    assert len(result["console_scripts"]) == 5
    assert result["image_qualified"] is result["installation_qualified"] is False
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before


def test_native95_cannot_relabel_an_old_docker_image(tmp_path, monkeypatch):
    wheel, proof = wheel_fixture(tmp_path, monkeypatch, count=95)
    output = tmp_path / "unqualified"
    with pytest.raises(ValueError, match="Docker image qualification pending"):
        generate(output, wheel, proof, IMAGE, "nexus-fixture", "nexus-state", 18898, "a"*40)
    assert not output.exists()


@pytest.mark.parametrize("mutation", ["missing", "changed", "extra"])
def test_package_manifest_mismatch_creates_nothing(mutation, tmp_path, monkeypatch):
    wheel, proof = wheel_fixture(tmp_path, monkeypatch, count=95)
    data = json.loads(proof.read_bytes())
    if mutation == "missing":
        data["package_sha256"].pop("nexus/fixture00.py")
    elif mutation == "changed":
        data["package_sha256"]["nexus/fixture00.py"] = "0"*64
    else:
        data["package_sha256"]["nexus/extra.py"] = "0"*64
    proof.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="qualified95 manifest"):
        module.inspect_qualified_wheel(wheel, proof)
    assert {p.name for p in tmp_path.iterdir()} == {"fixture.whl", "proof.json"}


def test_duplicate_archive_names_rejected(tmp_path, monkeypatch):
    wheel, proof = wheel_fixture(tmp_path, monkeypatch)
    with pytest.warns(UserWarning, match="Duplicate name"):
        with zipfile.ZipFile(wheel, "a") as archive:
            archive.writestr("nexus/fixture00.py", b"# duplicate\n")
    monkeypatch.setattr(module, "WHEEL_SHA256", hashlib.sha256(wheel.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="Duplicate wheel member"):
        module.inspect_qualified_wheel(wheel, proof)


@pytest.mark.parametrize("option,value", [
    ("--output", "uncreated"), ("--image", IMAGE), ("--port", "18898"),
    ("--network-subnet", "10.254.253.0/28"),
])
def test_inspection_refuses_creation_options_before_input_access(option, value, tmp_path):
    with pytest.raises(SystemExit) as error:
        module.main(["--inspect-only", "--wheel", str(tmp_path/"absent.whl"),
                     "--artifact", str(tmp_path/"absent.json"), option, value])
    assert error.value.code == 2
    assert list(tmp_path.iterdir()) == []


def test_creation_cli_still_requires_complete_explicit_plan(tmp_path):
    with pytest.raises(SystemExit) as error:
        module.main(["--wheel", str(tmp_path/"absent.whl"), "--artifact", str(tmp_path/"absent.json")])
    assert error.value.code == 2
    assert list(tmp_path.iterdir()) == []


def test_qualified95_image_and_wheel_bundle(tmp_path, monkeypatch):
    wheel, proof = wheel_fixture(tmp_path, monkeypatch, count=95)
    manifest = generate(tmp_path/"bundle", wheel, proof, module.NATIVE95_IMAGE_ID,
                        "nexus-latest", "nexus-latest-state", 18898, "a"*40)
    assert manifest["wheel_sha256"] == hashlib.sha256(wheel.read_bytes()).hexdigest()
    assert len(manifest["package_sha256"]) == 95
    assert manifest["image_id"] == module.NATIVE95_IMAGE_ID


def test_old_wheel_cannot_describe_new_image(tmp_path, monkeypatch):
    wheel, proof = wheel_fixture(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="requires the exact qualified95"):
        generate(tmp_path/"bundle", wheel, proof, module.NATIVE95_IMAGE_ID,
                 "nexus-latest", "nexus-state", 18898, "a"*40)
    assert not (tmp_path/"bundle").exists()
