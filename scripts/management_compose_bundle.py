"""Generate a local-only source-free Compose candidate; not a release publisher.

Producer uses Python. Consumer uses only bundled PowerShell and existing Docker.
Image acquisition, publisher authentication and protected token handoff are held.
"""
import argparse
import configparser
import hashlib
import json
from pathlib import Path
import re
import zipfile


WHEEL_SHA256 = "19d8ad49f6133366844806b8ddc9f8299e27203a7244a781ad714c770deff952"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def compose_contract(image, instance, volume, port):
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise ValueError("An immutable local image ID is required.")
    if not re.fullmatch(r"nexus-[a-z0-9][a-z0-9-]{0,55}", instance):
        raise ValueError("A deliberate fresh instance name is required.")
    if not re.fullmatch(r"nexus-[a-z0-9][a-z0-9_.-]{0,70}", volume):
        raise ValueError("An explicit named state volume is required.")
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("An explicit unprivileged management port is required.")
    return {
        "name": instance,
        "services": {"management": {
            "image": image, "pull_policy": "never",
            "container_name": instance + "-management",
            "labels": {
                "nexus.qualification.session": "${NEXUS_BUNDLE_SESSION:?session required}",
                "nexus.bundle.image": image,
            },
            "command": ["--container-gateway", "--port", str(port)],
            "user": "10001:10001", "read_only": True, "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges:true"],
            "pids_limit": 128, "mem_limit": "512m", "cpus": 1,
            "tmpfs": ["/tmp:rw,noexec,nosuid,size=32m"],
            "ports": [{"target": 8766, "published": str(port), "host_ip": "127.0.0.1", "protocol": "tcp"}],
            "volumes": [{"type": "volume", "source": "state", "target": "/var/lib/nexus", "read_only": False}],
            "networks": ["management"],
        }},
        "volumes": {"state": {"external": True, "name": volume}},
        "networks": {"management": {"external": True, "name": instance + "-network"}},
    }


def generate(output, wheel, artifact, image, instance, volume, port, source_commit):
    if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise ValueError("Exact source commit required.")
    contract = compose_contract(image, instance, volume, port)
    wheel_bytes = wheel.read_bytes()
    if digest(wheel_bytes) != WHEEL_SHA256:
        raise ValueError("Current qualified wheel missing or mismatched.")
    proof = json.loads(artifact.read_bytes())
    expected = proof["package_sha256"]
    with zipfile.ZipFile(wheel) as archive:
        actual = {name: digest(archive.read(name)) for name in archive.namelist()
                  if name.startswith("nexus/") and not name.endswith("/")}
        if len(actual) != 93 or actual != expected:
            raise ValueError("Wheel package does not match the qualified93 manifest.")
        entry_name, = [name for name in archive.namelist() if name.endswith(".dist-info/entry_points.txt")]
        entries = configparser.ConfigParser()
        entries.read_string(archive.read(entry_name).decode())
        entry_map = dict(entries["console_scripts"])
        if (len(entry_map) != 5 or entry_map != proof["entries"]
                or entry_map["nexus-management"] != "nexus.management.bootstrap:main"):
            raise ValueError("Canonical installed entry metadata required.")
    root = Path(__file__).resolve().parent
    files = {
        "compose.json": (json.dumps(contract, indent=2) + "\n").encode(),
        "Start-NexusManagementCandidate.ps1": (root / "Start-NexusManagementCandidate.ps1").read_bytes(),
        "Start-NexusComposeCandidate.ps1": (root / "Start-NexusComposeCandidate.ps1").read_bytes(),
        "Prepare-NexusComposePortCandidate.ps1": (root / "Prepare-NexusComposePortCandidate.ps1").read_bytes(),
    }
    manifest = {
        "schema": 1, "scope": "local-only candidate; publisher authentication HOLD",
        "source_commit": source_commit, "image_id": image, "wheel_sha256": WHEEL_SHA256,
        "package_sha256": expected, "console_scripts": entry_map,
        "instance": instance, "state_volume": volume, "port": port,
        "files": {name: digest(data) for name, data in files.items()},
    }
    output.mkdir(parents=False, exist_ok=False)
    for name, data in files.items():
        (output / name).write_bytes(data)
    (output / "candidate.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (output / "README.txt").write_text(
        "LOCAL CANDIDATE ONLY: Windows64 PowerShell5.1, existing Docker Desktop Linux/amd64 on G:.\n"
        "The exact image must already exist locally. No download/build/pull or source checkout.\n"
        "Review: powershell.exe -NoProfile -File .\\Start-NexusComposeCandidate.ps1\n"
        "Port conflict: run Prepare-NexusComposePortCandidate.ps1 -Port CHOSEN_PORT -OutputDirectory NEW_DIRECTORY.\n"
        "This prepares only a fresh derived bundle; then review and explicitly approve its normal launch.\n"
        "Consent: same command with -ApproveCreation and -EvidenceDirectory NEW_PRIVATE_G_DIRECTORY.\n"
        "Creates only this candidate's fresh named state/container/network and loopback management.\n"
        "Existing names/evidence refuse retry; preserve resources and request exact-owned review.\n"
        "No automatic reset/adoption/update/removal. No live VPN or proxy publication.\n"
        "Health returns a token-free URL; login still needs the canonical private container file.\n"
        "Ordinary protected-token retrieval remains HOLD; never paste tokens into URLs or shell argv.\n"
        "candidate.json checksums are local custody, NOT publisher authentication/signatures.\n",
        encoding="utf-8",
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "wheel", "artifact"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("image", "instance", "volume", "source-commit"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--port", type=int, required=True)
    args = vars(parser.parse_args())
    generate(**args)
