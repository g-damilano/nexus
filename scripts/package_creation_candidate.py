"""Developer-only local source bundler. Not an installation/download path.

Reads committed base bytes plus explicitly staged creation-source overlays.
Creates only a NEW G: output directory and source ZIP; no Docker/HTTP.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile


FILES = {
    **{n: "scripts/creation-v1/" + n for n in (
        "CreateNexus.ps1", "CreationLibrary.ps1", "CreationNative.cs",
        "CreationChecks.ps1", "LaunchCreate.vbs")},
    **{n: "scripts/first-access-v1/" + n for n in (
        "FirstAccess.ps1", "NativeFirstAccess.cs", "New-FirstAccessCandidate.ps1", "LaunchFirstAccess.vbs")},
    **{n: "scripts/" + n for n in (
        "Manage-NexusManagementCandidate.ps1", "Start-NexusManagementCandidate.ps1")},
    **{n: "docs/web-control-centre/design-system/" + n for n in ("tokens.css", "nexus-mark.svg")},
}


def package(repo: Path, output: Path, staged: bool) -> dict:
    if output.drive.upper() != "G:" or output.exists():
        raise ValueError("fresh_g_output_required")
    # Reject reparse ancestors, including junctions, before any output.
    at = output.parent
    while True:
        if not at.is_dir() or at.lstat().st_file_attributes & 0x400:
            raise ValueError("existing_nonreparse_parent_required")
        if at == at.parent:
            break
        at = at.parent
    git = ["git", "-c", "safe.directory=" + repo.as_posix(), "-C", str(repo)]

    def read(*args: str) -> bytes:
        return subprocess.run(git + list(args), capture_output=True, check=True).stdout

    base = read("rev-parse", "HEAD").decode().strip()
    payload = {}
    manifest = {"purpose": "nexus-local-creation-candidate-v1", "base": base, "files": {},
                "trust": "Local exact Git bytes only; unsigned, not publisher authentication"}
    for name, path in FILES.items():
        revision = ":" + path if staged and path.startswith("scripts/creation-v1/") else base + ":" + path
        data = read("show", revision)
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        expected = read("rev-parse", revision).decode().strip()
        if blob != expected:
            raise ValueError("git_blob_mismatch")
        payload[name] = data
        manifest["files"][name] = {"path": path, "blob": blob, "sha256": hashlib.sha256(data).hexdigest()}
    payload["source-manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    output.mkdir()
    directory = output / "Create Nexus"
    directory.mkdir()
    for name, data in payload.items():
        (directory / name).write_bytes(data)
    archive = output / "Create Nexus source.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in payload.items():
            info = zipfile.ZipInfo("Create Nexus/" + name, (2026, 12, 3, 0, 0, 0))
            z.writestr(info, data)
    # Actual ZIP/dir bytes, not merely a promised source list.
    with zipfile.ZipFile(archive) as z:
        for name, data in payload.items():
            assert z.read("Create Nexus/" + name) == data == (directory / name).read_bytes()
    return {"base": base, "directory": str(directory), "archive": str(archive),
            "zip_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            "manifest_sha256": hashlib.sha256(payload["source-manifest.json"]).hexdigest(),
            "source": manifest["files"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--staged-creation-source", action="store_true")
    args = parser.parse_args()
    print(json.dumps(package(args.repo, args.output, args.staged_creation_source), indent=2))
