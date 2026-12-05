"""Generate a local-only source-free Compose candidate; not a release publisher.

Producer uses Python. Consumer uses only bundled PowerShell and existing Docker.
Image acquisition, publisher authentication and protected token handoff are held.
"""
import argparse
import configparser
import hashlib
import ipaddress
import io
import json
from pathlib import Path
import re
import zipfile


WHEEL_SHA256 = "19d8ad49f6133366844806b8ddc9f8299e27203a7244a781ad714c770deff952"
NATIVE95_WHEEL_SHA256 = "302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33"
NATIVE95_IMAGE_ID = "sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect_qualified_wheel(wheel, artifact):
    """Read-only custody preflight, not image or installation qualification."""
    wheel_bytes = wheel.read_bytes()
    wheel_sha = digest(wheel_bytes)
    populations = {WHEEL_SHA256: 93, NATIVE95_WHEEL_SHA256: 95}
    if wheel_sha not in populations:
        raise ValueError("Current qualified wheel missing or mismatched.")
    count = populations[wheel_sha]
    proof = json.loads(artifact.read_bytes())
    expected = proof["package_sha256"]
    with zipfile.ZipFile(io.BytesIO(wheel_bytes)) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names):
            raise ValueError("Duplicate wheel member names rejected.")
        actual = {name: digest(archive.read(name)) for name in names
                  if name.startswith("nexus/") and not name.endswith("/")}
        if len(actual) != count or actual != expected:
            raise ValueError(f"Wheel package does not match the qualified{count} manifest.")
        entry_names = [name for name in names if name.endswith(".dist-info/entry_points.txt")]
        if len(entry_names) != 1:
            raise ValueError("Canonical installed entry metadata required.")
        entries = configparser.ConfigParser()
        entries.read_string(archive.read(entry_names[0]).decode())
        entry_map = dict(entries["console_scripts"])
        if (len(entry_map) != 5 or entry_map != proof["entries"]
                or entry_map.get("nexus-management") != "nexus.management.bootstrap:main"):
            raise ValueError("Canonical installed entry metadata required.")
    return {
        "wheel_sha256": wheel_sha, "package_sha256": actual,
        "console_scripts": entry_map, "package_count": count,
    }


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


def validate_network_subnet(value):
    """Explicit reviewed RFC1918 /28 only; never pick/scan/change daemon pools."""
    if not isinstance(value, str):
        raise ValueError("A canonical private IPv4 /28 subnet is required.")
    try:
        subnet = ipaddress.ip_network(value, strict=True)
    except ValueError:
        raise ValueError("A canonical private IPv4 /28 subnet is required.") from None
    if (subnet.version != 4 or subnet.prefixlen != 28 or str(subnet) != value
            or not any(subnet.subnet_of(ipaddress.ip_network(parent))
                       for parent in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))):
        raise ValueError("A canonical private IPv4 /28 subnet is required.")
    return value


def generate(output, wheel, artifact, image, instance, volume, port, source_commit, *, network_subnet=None):
    if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise ValueError("Exact source commit required.")
    contract = compose_contract(image, instance, volume, port)
    selected_subnet = validate_network_subnet(network_subnet) if network_subnet is not None else None
    inspected = inspect_qualified_wheel(wheel, artifact)
    if inspected["package_count"] == 95 and image != NATIVE95_IMAGE_ID:
        raise ValueError("95-member wheel custody verified; Docker image qualification pending.")
    if image == NATIVE95_IMAGE_ID and inspected["package_count"] != 95:
        raise ValueError("Qualified95 image requires the exact qualified95 wheel.")
    expected = inspected["package_sha256"]
    entry_map = inspected["console_scripts"]
    root = Path(__file__).resolve().parent
    files = {
        "compose.json": (json.dumps(contract, indent=2) + "\n").encode(),
        "Start-NexusManagementCandidate.ps1": (root / "Start-NexusManagementCandidate.ps1").read_bytes(),
        "Start-NexusComposeCandidate.ps1": (root / "Start-NexusComposeCandidate.ps1").read_bytes(),
        "Prepare-NexusComposePortCandidate.ps1": (root / "Prepare-NexusComposePortCandidate.ps1").read_bytes(),
    }
    manifest = {
        "schema": 1, "scope": "local-only candidate; publisher authentication HOLD",
        "source_commit": source_commit, "image_id": image, "wheel_sha256": inspected["wheel_sha256"],
        "package_sha256": expected, "console_scripts": entry_map,
        "instance": instance, "state_volume": volume, "port": port,
        "files": {name: digest(data) for name, data in files.items()},
    }
    if selected_subnet is not None:
        manifest["network_subnet"] = selected_subnet
    output.mkdir(parents=False, exist_ok=False)
    for name, data in files.items():
        (output / name).write_bytes(data)
    (output / "candidate.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (output / "README.txt").write_text(
        "LOCAL CANDIDATE ONLY: Windows64 PowerShell5.1, existing Docker Desktop Linux/amd64 on G:.\n"
        "The exact image must already exist locally. No download/build/pull or source checkout.\n"
        "If network_subnet is declared, it is an explicitly reviewed private /28 for this new network only.\n"
        "No automatic subnet allocation, global pool change or existing-network adoption is performed.\n"
        "Review: powershell.exe -NoProfile -File .\\Start-NexusComposeCandidate.ps1\n"
        "Check prerequisites before consent: add -CheckPrerequisites -EvidenceDirectory NEW_PRIVATE_G_DIRECTORY.\n"
        "This snapshot creates no Docker resources or authority; creation checks run again after explicit consent.\n"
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect-only", action="store_true",
                        help="Read-only qualified wheel/manifest check; no Docker or bundle writes.")
    for name in ("wheel", "artifact"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--output", type=Path)
    for name in ("image", "instance", "volume", "source-commit"):
        parser.add_argument("--" + name)
    parser.add_argument("--network-subnet", default=None)
    parser.add_argument("--port", type=int)
    args = vars(parser.parse_args(argv))
    if args.pop("inspect_only"):
        if any(args[name] is not None for name in (
                "output", "image", "instance", "volume", "source_commit", "network_subnet", "port")):
            parser.error("--inspect-only does not accept bundle creation options.")
        inspected = inspect_qualified_wheel(args["wheel"], args["artifact"])
        print(json.dumps({
            "status": "PASS_WHEEL_CUSTODY_ONLY",
            "wheel_sha256": inspected["wheel_sha256"],
            "package_count": inspected["package_count"],
            "console_scripts": inspected["console_scripts"],
            "image_qualified": False, "installation_qualified": False,
        }, indent=2))
        return
    for name in ("output", "image", "instance", "volume", "source_commit", "port"):
        if args[name] is None:
            parser.error("--" + name.replace("_", "-") + " is required for bundle creation.")
    generate(**args)


if __name__ == "__main__":
    main()
