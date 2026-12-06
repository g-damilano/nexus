"""Build a source-free, first-install Debian server candidate without host changes.

Developer tooling only. Normal target command: sudo apt install ./<artifact>.deb.
No download/release/signature or real systemd-host qualification is implied.
"""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
from pathlib import PurePosixPath
import re
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
from nexus.management.service_packaging import _wheel
from scripts.management_compose_bundle import inspect_qualified_wheel, NATIVE95_WHEEL_SHA256

ASSETS = ROOT / "scripts/server-install-v1"
WHEEL_SOURCE_COMMIT = "518760cbba42de9afb60b826919973ebc48231a1"
DEPENDENCIES = (
    "python3 (>= 3.11), python3-venv, python3-loguru, python3-aiohttp, "
    "python3-httptools, python3-cryptography, systemd, systemd-sysv"
)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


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


def build(output, wheel, artifact, source_commit, *, port=8765):
    if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise ValueError("exact_source_commit_required")
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("management_port_rejected")
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError("fresh_output_required")
    # Reuse both qualified population/entry custody and canonical wheel/assets
    # validation. Reject the older93 population rather than silently changing it.
    proof = inspect_qualified_wheel(Path(wheel), Path(artifact))
    raw = Path(wheel).read_bytes()
    if digest(raw) != proof["wheel_sha256"] or digest(raw) != NATIVE95_WHEEL_SHA256:
        raise ValueError("retained95_wheel_required")
    # Install the exact qualified wheel's assets, not mutable/CRLF-materialized
    # workspace templates. Canonical protocol compatibility is still checked.
    wheel_name, wheel_assets = _wheel(raw, match_current_assets=False)
    release = digest(raw)
    prefix = f"opt/nexus/releases/{release}/"
    builder_files = {
        "scripts/package_linux_server.py": digest(Path(__file__).read_bytes()),
        **{"scripts/server-install-v1/" + name: digest((ASSETS / name).read_bytes())
           for name in ("preinst", "postinst", "prerm", "postrm", "nexus-server-status")},
    }
    builder_digest = digest(json.dumps({"files": builder_files, "port": port}, sort_keys=True).encode())
    version = "0.1.0+candidate." + builder_digest[:12]
    rendered = {
        name: content.replace(b"@RELEASE@", release.encode())
        for name, content in wheel_assets.items()
    }
    unit = rendered["nexus-management.service"]
    state_argument = b"--state-dir /var/lib/nexus-management"
    if unit.count(state_argument) != 1:
        raise ValueError("management_unit_boundary_rejected")
    unit = unit.replace(state_argument, state_argument + b" --port " + str(port).encode())
    helper = (ASSETS / "nexus-server-status").read_bytes()
    port_marker = b"PORT = 8765  # @MANAGEMENT_PORT@"
    if helper.count(port_marker) != 1:
        raise ValueError("management_helper_boundary_rejected")
    helper = helper.replace(port_marker, b"PORT = " + str(port).encode())
    data = {
        prefix + wheel_name: (raw, 0o644),
        "usr/lib/systemd/system/nexus-management.service": (
            unit + b"\n[Install]\nWantedBy=multi-user.target\n", 0o644),
        "usr/lib/sysusers.d/nexus.conf": (rendered["nexus.sysusers"], 0o644),
        "usr/bin/nexus-server-status": (helper, 0o755),
    }
    manifest = {
        "purpose": "nexus-direct-server-first-install-candidate-v1",
        "builder_base_commit": source_commit, "builder_files": builder_files,
        "wheel_source_commit": WHEEL_SOURCE_COMMIT, "wheel_sha256": release,
        "package_count": proof["package_count"], "version": version,
        "target": "Debian 12/13 amd64, running systemd",
        "management_port": port, "management_url": f"http://127.0.0.1:{port}/",
        "vpn_started": False, "upgrades_qualified": False,
        "publisher_authenticated": False,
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
        "scope": "Candidate artifact only; no host installation or service execution.",
    }
    (output / "package.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "wheel", "artifact"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    result = build(args.output, args.wheel, args.artifact, args.source_commit, port=args.port)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
