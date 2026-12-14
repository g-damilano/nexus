"""Build a source-free, first-install Debian server candidate for the CURRENT source wheel.

Additive to the retained `scripts/package_linux_server.py` (retained95-v1), which stays
byte-frozen and keeps its own pinned 93/95 wheel population. This module never imports,
wraps or mutates that builder's alternate retained-pin path; it refuses retained-pin
wheels even when presented with a well-formed v2 proof.

The v2 wheel proof is self-reported custody from the current-source wheel build worker.
It is NOT a cryptographic attestation, publisher signature or release qualification.
No download/release/signature, host installation, service execution, upgrade
qualification or live deployment is implied. Normal target command remains
`sudo apt install ./<artifact>.deb` after separate qualification.

The packaged status helper targets the password-first runtime being qualified:
the frozen v1 helper's human bootstrap-token print is replaced, by exact
single-marker match, with first-use administrator-password guidance. The v1
helper and maintainer scripts stay byte-frozen; only the rendered copy inside
the candidate changes, and the rendered bytes are bound by the manifest file
hash. The 945 human-token runtime is not ready for user deployment.

Developer tooling only.
"""
import argparse
import configparser
import gzip
import hashlib
import io
import json
from pathlib import Path
from pathlib import PurePosixPath
import re
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
from nexus.management.service_packaging import _wheel
# Read-only import of the retained pins so this builder can REFUSE them explicitly.
from scripts.management_compose_bundle import WHEEL_SHA256, NATIVE95_WHEEL_SHA256

ASSETS = ROOT / "scripts/server-install-v1"
RETAINED_PIN_WHEEL_SHA256 = frozenset({WHEEL_SHA256, NATIVE95_WHEEL_SHA256})
PURPOSE = "nexus-current-source-first-install-candidate-v2"
PROOF_SCOPE = ("self-reported current-source wheel build custody; not a cryptographic "
               "attestation, signature or installation qualification")
DEPENDENCIES = (
    "python3 (>= 3.11), python3-venv, python3-loguru, python3-aiohttp, "
    "python3-httptools, python3-cryptography, systemd, systemd-sysv"
)
STATE_ARGUMENT = b"--state-dir /var/lib/nexus-management"
PORT_MARKER = b"PORT = 8765  # @MANAGEMENT_PORT@"
# Exact single-marker match against the frozen v1 helper's human-token print;
# replaced only inside the rendered candidate copy, never in the frozen file.
HELPER_TOKEN_PRINT = ('print("One-time sign-in token: /var/lib/nexus-management/bootstrap-token '
                      '(private; expires in 15 minutes).")').encode()
HELPER_PASSWORD_FIRST_PRINT = ('print("Open the management URL to create your administrator '
                               'password on first use; later sign in with that '
                               'password.")').encode()
SHA64 = re.compile(r"[0-9a-f]{64}")
SHA40 = re.compile(r"[0-9a-f]{40}")
ENTRY_TARGETS = 6
MANAGEMENT_ENTRY = "nexus-management = nexus.management.bootstrap:main"
TOPOLOGY_ENTRY = "nexus-topology-preflight = nexus.management.topology_collector:main"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _pairs(items):
    value = {}
    for key, item in items:
        if key in value:
            raise ValueError("proof_json_rejected")
        value[key] = item
    return value


def _reject_constant(_value):
    raise ValueError("proof_json_rejected")


def inspect_current_wheel(wheel, artifact):
    """Strict read-only v2 custody check of a current-source wheel; never writes.

    Binds the actual wheel SHA, the proof's 40-hex source commit, the proof member
    map against EVERY nexus/ wheel member and exactly five console-script entry
    targets. Retained 93/95 pins are refused as an alternate path.
    """
    wheel_bytes = Path(wheel).read_bytes()
    proof_bytes = Path(artifact).read_bytes()
    return _inspect_current(wheel_bytes, proof_bytes)


def _inspect_current(wheel_bytes, proof_bytes):
    """Single-read core so callers can validate and package the same exact bytes."""
    wheel_sha = digest(wheel_bytes)
    if wheel_sha in RETAINED_PIN_WHEEL_SHA256:
        raise ValueError("retained_pin_wheel_not_current_source")
    try:
        proof = json.loads(proof_bytes.decode("utf-8"), object_pairs_hook=_pairs,
                           parse_constant=_reject_constant)
    except (ValueError, UnicodeError):
        raise ValueError("proof_json_rejected") from None
    if type(proof) is not dict:
        raise ValueError("proof_json_rejected")
    pinned_sha = proof.get("wheel_sha256")
    if type(pinned_sha) is not str or SHA64.fullmatch(pinned_sha) is None:
        raise ValueError("proof_wheel_sha256_required")
    source_commit = proof.get("source_commit")
    if type(source_commit) is not str or SHA40.fullmatch(source_commit) is None:
        raise ValueError("proof_source_commit_required")
    expected = proof.get("package_sha256")
    if (type(expected) is not dict or not expected or not all(
            type(name) is str and name.startswith("nexus/")
            and type(value) is str and SHA64.fullmatch(value) is not None
            for name, value in expected.items())):
        raise ValueError("proof_package_map_required")
    entries = proof.get("entries")
    if (type(entries) is not dict or not entries or not all(
            type(name) is str and type(value) is str
            for name, value in entries.items())):
        raise ValueError("proof_entries_required")
    if pinned_sha != wheel_sha:
        raise ValueError("proof_wheel_sha256_mismatch")
    try:
        with zipfile.ZipFile(io.BytesIO(wheel_bytes)) as archive:
            names = archive.namelist()
            if len(set(names)) != len(names):
                raise ValueError("duplicate_wheel_member_name")
            actual = {name: digest(archive.read(name)) for name in names
                      if name.startswith("nexus/") and not name.endswith("/")}
            if actual != expected:
                raise ValueError("wheel_proof_member_map_mismatch")
            entry_names = [name for name in names if name.endswith(".dist-info/entry_points.txt")]
            if len(entry_names) != 1:
                raise ValueError("wheel_entry_metadata_required")
            parsed = configparser.ConfigParser()
            parsed.read_string(archive.read(entry_names[0]).decode("utf-8"))
            entry_map = dict(parsed["console_scripts"])
            if (len(entry_map) != ENTRY_TARGETS or entry_map != entries
                    or entry_map.get("nexus-management") != "nexus.management.bootstrap:main"
                    or entry_map.get("nexus-topology-preflight") != "nexus.management.topology_collector:main"):
                raise ValueError("wheel_proof_entry_mismatch")
    except zipfile.BadZipFile:
        raise ValueError("wheel_zip_rejected") from None
    return {
        "wheel_sha256": wheel_sha,
        "proof_sha256": digest(proof_bytes),
        "source_commit": source_commit,
        "package_sha256": actual,
        "console_scripts": entry_map,
        "package_count": len(actual),
    }


def tar_members(files):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        directories = set()
        for name in files:
            if (not re.fullmatch(r"[A-Za-z0-9_./+-]+", name)
                    or name.startswith("/") or ".." in name.split("/")):
                raise ValueError("unsafe_package_member")
            directories.update(str(parent) for parent in PurePosixPath(name).parents if str(parent) != ".")
        # dpkg's unpacker, unlike a general tar extractor, requires explicit
        # parent directory records before files in a previously absent prefix.
        for name in sorted(directories, key=lambda value: (value.count("/"), value)):
            info = tarfile.TarInfo("./" + name + "/")
            info.type, info.mode = tarfile.DIRTYPE, 0o755
            info.uid = info.gid = info.mtime = 0
            archive.addfile(info)
        for name, (raw, mode) in sorted(files.items()):
            info = tarfile.TarInfo("./" + name)
            info.size, info.mode = len(raw), mode
            info.uid = info.gid = info.mtime = 0
            archive.addfile(info, io.BytesIO(raw))
    return gzip.compress(output.getvalue(), mtime=0)


def deb_archive(control, data):
    output = bytearray(b"!<arch>\n")
    for name, raw in (
        ("debian-binary", b"2.0\n"), ("control.tar.gz", control), ("data.tar.gz", data),
    ):
        header = f"{name + '/':<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(raw):<10}`\n"
        if len(header) != 60:
            raise ValueError("invalid_ar_header")
        output.extend(header.encode("ascii"))
        output.extend(raw)
        if len(raw) % 2:
            output.extend(b"\n")
    return bytes(output)


def build_current(output, wheel, artifact, source_commit, port):
    """Fresh first-install candidate for the current-source wheel; no host writes.

    The version binds wheel SHA + proof source commit + builder helper/maintainer
    bytes + management port, so neither a changed wheel nor a changed port can
    reuse a prior candidate version. Not an upgrade qualification.
    """
    if type(source_commit) is not str or SHA40.fullmatch(source_commit) is None:
        raise ValueError("exact_source_commit_required")
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("management_port_rejected")
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError("fresh_output_required")
    # Read each input exactly once and validate/package those exact bytes, so no
    # proof/TOCTOU window exists between custody checks and the packaged artifact.
    wheel_bytes = Path(wheel).read_bytes()
    proof_bytes = Path(artifact).read_bytes()
    proof = _inspect_current(wheel_bytes, proof_bytes)
    # Consistency, not merely two independently valid 40-hex commits.
    if source_commit != proof["source_commit"]:
        raise ValueError("source_commit_proof_mismatch")
    # Reuse the canonical wheel/assets validator for duplicates, unsafe names,
    # oversize, RECORD and asset custody; no arbitrary wheel path is accepted.
    wheel_name, wheel_assets = _wheel(wheel_bytes, match_current_assets=False)
    release = proof["wheel_sha256"]
    prefix = f"opt/nexus/releases/{release}/"
    builder_files = {
        "scripts/package_linux_server_current.py": digest(Path(__file__).read_bytes()),
        **{"scripts/server-install-v1/" + name: digest((ASSETS / name).read_bytes())
           for name in ("preinst", "postinst", "prerm", "postrm", "nexus-server-status")},
    }
    version = "0.1.0+candidate." + digest(json.dumps({
        "purpose": PURPOSE,
        "wheel_sha256": release,
        "wheel_source_commit": proof["source_commit"],
        "builder_files": builder_files,
        "management_port": port,
    }, sort_keys=True).encode())[:12]
    rendered = {
        name: content.replace(b"@RELEASE@", release.encode())
        for name, content in wheel_assets.items()
    }
    unit = rendered["nexus-management.service"]
    if unit.count(STATE_ARGUMENT) != 1:
        raise ValueError("management_unit_boundary_rejected")
    unit = unit.replace(STATE_ARGUMENT, STATE_ARGUMENT + b" --port " + str(port).encode())
    helper = (ASSETS / "nexus-server-status").read_bytes()
    if helper.count(PORT_MARKER) != 1:
        raise ValueError("management_helper_boundary_rejected")
    helper = helper.replace(PORT_MARKER, b"PORT = " + str(port).encode())
    # Password-first rendering: the frozen v1 human-token print must match
    # exactly once or the build is refused, never silently wrong.
    if helper.count(HELPER_TOKEN_PRINT) != 1:
        raise ValueError("management_helper_token_print_boundary_rejected")
    helper = helper.replace(HELPER_TOKEN_PRINT, HELPER_PASSWORD_FIRST_PRINT)
    data = {
        prefix + wheel_name: (wheel_bytes, 0o644),
        "usr/lib/systemd/system/nexus-management.service": (
            unit + b"\n[Install]\nWantedBy=multi-user.target\n", 0o644),
        "usr/lib/sysusers.d/nexus.conf": (rendered["nexus.sysusers"], 0o644),
        "usr/bin/nexus-server-status": (helper, 0o755),
    }
    manifest = {
        "purpose": PURPOSE,
        "builder_base_commit": source_commit,
        "builder_files": builder_files,
        "wheel_source_commit": proof["source_commit"],
        "wheel_sha256": release,
        "wheel_filename": wheel_name,
        "package_count": proof["package_count"],
        "proof_sha256": proof["proof_sha256"],
        "proof_scope": PROOF_SCOPE,
        "version": version,
        "target": "Debian 12/13 amd64, running systemd",
        "management_port": port,
        "management_url": f"http://127.0.0.1:{port}/",
        "vpn_started": False,
        "upgrades_qualified": False,
        "publisher_authenticated": False,
        "runtime_target": ("Password-first administrator setup (being qualified); status helper "
                           "renders first-use password guidance; the 945 human bootstrap-token "
                           "runtime is not ready for user deployment"),
        "files": {name: {"sha256": digest(content), "mode": oct(mode)}
                  for name, (content, mode) in sorted(data.items())},
    }
    data[prefix + "installation.json"] = (
        (json.dumps(manifest, indent=2) + "\n").encode(), 0o644)
    control = {
        "control": ((
            "Package: nexus-server\n"
            f"Version: {version}\nArchitecture: all\n"
            "Maintainer: Nexus Developers\n"
            f"Depends: {DEPENDENCIES}\n"
            "Description: Protected Nexus management server (first-install candidate)\n"
            " No VPN is started; existing state and unqualified upgrades are refused.\n"
        ).encode(), 0o644),
    }
    for name in ("preinst", "postinst", "prerm", "postrm"):
        script = (ASSETS / name).read_bytes()
        script = script.replace(b"@RELEASE@", release.encode()).replace(b"@WHEEL@", wheel_name.encode())
        control[name] = (script, 0o755)
    control["md5sums"] = (("".join(
        hashlib.md5(content).hexdigest() + "  " + name + "\n"
        for name, (content, _) in sorted(data.items())
    )).encode(), 0o644)
    package = deb_archive(tar_members(control), tar_members(data))
    output.mkdir()
    filename = f"nexus-server_{version}_all.deb"
    (output / filename).write_bytes(package)
    result = {
        "package": filename, "sha256": digest(package), "bytes": len(package),
        "manifest": manifest,
        "install_command": "sudo apt install ./" + filename,
        "scope": ("Candidate artifact only; no host installation or service execution. "
                  "Wheel proof is self-reported custody, not attestation."),
    }
    (output / "package.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "wheel", "artifact"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--port", type=int, required=True,
                        help="Explicit management port; no silent default is introduced.")
    args = parser.parse_args()
    result = build_current(args.output, args.wheel, args.artifact, args.source_commit, args.port)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()