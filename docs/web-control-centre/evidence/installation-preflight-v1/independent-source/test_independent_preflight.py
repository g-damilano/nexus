"""Offline source witnesses: no entrypoint, daemon, network, or private inputs."""
import hashlib
import importlib.util
import json
from pathlib import Path
import zipfile

import pytest

ROOT = Path(__file__).parent
SOURCE = ROOT / "source"


@pytest.fixture
def producer():
    spec = importlib.util.spec_from_file_location(
        "reviewed_producer", SOURCE / "management_compose_bundle.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_wheel(tmp_path, monkeypatch, producer):
    wheel = tmp_path / "synthetic.whl"
    package = {f"nexus/fake{n}.py": b"# synthetic\n" for n in range(95)}
    entries = {"nexus-management": "nexus.management.bootstrap:main",
               **{f"fake{n}": "fake:main" for n in range(4)}}
    with zipfile.ZipFile(wheel, "w") as archive:
        for name, data in package.items():
            archive.writestr(name, data)
        archive.writestr("fake.dist-info/entry_points.txt", "[console_scripts]\n" +
                        "\n".join(f"{k}={v}" for k, v in entries.items()))
    monkeypatch.setattr(producer, "NATIVE95_WHEEL_SHA256",
                        hashlib.sha256(wheel.read_bytes()).hexdigest())
    proof = tmp_path / "synthetic-proof.json"
    proof.write_text(json.dumps({
        "package_sha256": {k: hashlib.sha256(v).hexdigest() for k, v in package.items()},
        "entries": entries,
    }))
    # Generator's unchanged adjacent helper read uses an inert reviewer fixture.
    helper = tmp_path / "producer"
    helper.mkdir()
    for name in ("Start-NexusComposeCandidate.ps1", "Start-NexusManagementCandidate.ps1"):
        (helper / name).write_bytes((SOURCE / name).read_bytes())
    (helper / "Prepare-NexusComposePortCandidate.ps1").write_bytes(b"# inert fixture\n")
    monkeypatch.setattr(producer, "__file__", str(helper / "management_compose_bundle.py"))
    return wheel, proof


def test_generated_readme_exposes_preconsent_without_authority(tmp_path, monkeypatch, producer):
    wheel, proof = fake_wheel(tmp_path, monkeypatch, producer)
    output = tmp_path / "bundle"
    manifest = producer.generate(output, wheel, proof, producer.NATIVE95_IMAGE_ID,
                                 "nexus-review", "nexus-review-state", 18898, "a" * 40)
    readme = (output / "README.txt").read_text()
    assert "-CheckPrerequisites -EvidenceDirectory NEW_PRIVATE_G_DIRECTORY" in readme
    assert "snapshot creates no Docker resources or authority" in readme
    assert "creation checks run again after explicit consent" in readme
    assert "Ordinary protected-token retrieval remains HOLD" in readme
    assert "NOT publisher authentication" in readme
    assert {p.name for p in output.iterdir()} == {
        "compose.json", "candidate.json", "README.txt",
        "Start-NexusManagementCandidate.ps1", "Start-NexusComposeCandidate.ps1",
        "Prepare-NexusComposePortCandidate.ps1",
    }
    for name in ("Start-NexusManagementCandidate.ps1", "Start-NexusComposeCandidate.ps1"):
        assert (output / name).read_bytes() == (SOURCE / name).read_bytes()
        assert manifest["files"][name] == hashlib.sha256((SOURCE / name).read_bytes()).hexdigest()
    assert len(manifest["package_sha256"]) == 95
    assert manifest["image_id"] == producer.NATIVE95_IMAGE_ID


def test_new_mode_does_not_add_auto_restart_or_publication(tmp_path, monkeypatch, producer):
    wheel, proof = fake_wheel(tmp_path, monkeypatch, producer)
    output = tmp_path / "bundle"
    producer.generate(output, wheel, proof, producer.NATIVE95_IMAGE_ID,
                      "nexus-review", "nexus-review-state", 18898, "a" * 40)
    contract = json.loads((output / "compose.json").read_bytes())
    service = contract["services"]["management"]
    assert service["pull_policy"] == "never"
    assert "restart" not in service
    assert service["ports"] == [
        {"target": 8766, "published": "18898", "host_ip": "127.0.0.1", "protocol": "tcp"}
    ]
    assert service["cap_drop"] == ["ALL"]
    assert service["read_only"] is True
    assert not {"privileged", "devices", "cap_add"} & service.keys()


def test_reviewed_source_still_matches_frozen_hashes():
    hashes = json.loads((ROOT / "source-hashes.json").read_text(encoding="utf-8-sig"))
    repo = Path("G:/NexusQualification/integrate-ux-docker-v1")
    for row in hashes:
        assert hashlib.sha256((repo / row["path"]).read_bytes()).hexdigest() == row["sha256"]
