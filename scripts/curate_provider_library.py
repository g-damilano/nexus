"""Create a fresh, versioned public OpenVPN data collection from a pinned ZIP.

Developer curation only. No downloads, runtime imports, credentials, deletion,
profile rewriting or release publication. Review upstream redistribution terms.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from nexus.providers.library import safe_component
from nexus.providers.public_data import public_profile


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def curate(archive_bytes, output, *, provider, name, version, repository, commit):
    if (not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", provider)
            or not re.fullmatch(r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}\.[1-9][0-9]*", version)
            or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository)
            or not re.fullmatch(r"[0-9a-f]{40}", commit)
            or not isinstance(name, str) or not 1 <= len(name) <= 80):
        raise ValueError("invalid_collection_identity")
    if len(archive_bytes) > 32 * 1024 * 1024:
        raise ValueError("archive_too_large")
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError("fresh_output_required")
    prepared = []
    aliases = set()
    total = 0
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        if len(archive.infolist()) > 20000:
            raise ValueError("archive_entry_limit")
        for member in archive.infolist():
            # ZipInfo.filename is normalized on Windows even while reading.
            # Validate the original member spelling before interpreting paths.
            original = member.orig_filename
            parts = original.split("/")
            if not original.endswith(".ovpn"):
                continue
            if (len(parts) != 4 or parts[1] != "regions" or "\\" in original
                    or any(part in {"", "..", "."} for part in parts)
                    or PurePosixPath(original).is_absolute()
                    or ((member.external_attr >> 16) & 0o170000) == 0o120000
                    or member.file_size > 128 * 1024):
                raise ValueError("unsafe_profile_member")
            region, filename = parts[2:]
            if not safe_component(region, 80) or not safe_component(filename, 128):
                raise ValueError("unsafe_profile_name")
            relative = f"openvpn/{region}/{filename}"
            if relative.casefold() in aliases:
                raise ValueError("duplicate_profile_member")
            aliases.add(relative.casefold())
            total += member.file_size
            if total > 64 * 1024 * 1024 or len(prepared) >= 10000:
                raise ValueError("collection_limit")
            raw = archive.read(member)
            public_profile(raw)
            prepared.append((relative, region, filename, raw))
    if not prepared:
        raise ValueError("empty_profile_collection")
    # Entire envelope/data gate precedes publication; no extractall or overwrite.
    output.mkdir(parents=True)
    rows = []
    for relative, region, filename, raw in sorted(prepared):
        path = output / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        rows.append({"path": relative, "region": region, "filename": filename,
                     "sha256": digest(raw)})
    manifest = {
        "schema": 1, "provider_id": provider, "name": name, "version": version,
        "format": "openvpn", "profile_count": len(rows),
        "source": {"repository": repository, "commit": commit,
                   "archive_sha256": digest(archive_bytes)},
        "redistribution_terms": "review_required; no_Nexus_relicensing_or_permission_asserted",
        "compatibility": "qualification_required", "live_verification": "not_run",
        "profiles": rows,
    }
    with (output / "manifest.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, indent=2)
        stream.write("\n")
    return manifest


def build_data_archive(root, output):
    """Build an offline data-only release candidate, not an application wheel.

    Validate every manifest/profile before creating output. No installation,
    release publication, update activation or credential handling.
    """
    from nexus.providers.library import ProviderLibrary

    root, output = Path(root), Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError("fresh_output_required")
    library = ProviderLibrary(root)
    index_bytes = library._read("index.json", 64 * 1024)
    index = json.loads(index_bytes)
    if not index.get("providers"):
        raise ValueError("no_distributable_collections")
    files = {"index.json": index_bytes, "README.md": library._read("README.md", 64 * 1024)}
    for entry in index["providers"]:
        identity = entry["id"]
        manifest = library.manifest(identity)
        raw_manifest = library._read(identity + "/manifest.json", 4 * 1024 * 1024)
        if digest(raw_manifest) != entry["manifest_sha256"]:
            raise ValueError("collection_changed_during_export")
        files[identity + "/manifest.json"] = raw_manifest
        for row in manifest["profiles"]:
            raw = library.profile(identity, row["path"], expected_version=manifest["version"])
            public_profile(raw)
            files[identity + "/" + row["path"]] = raw
    if library._read("index.json", 64 * 1024) != index_bytes:
        raise ValueError("index_changed_during_export")
    with output.open("xb") as stream:
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, raw in sorted(files.items()):
                archive.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), raw,
                                 compress_type=zipfile.ZIP_DEFLATED)
    return {"library_version": index["library_version"], "files": len(files),
            "sha256": digest(output.read_bytes()), "release_published": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("archive", "output", "provider", "name", "version", "repository", "commit"):
        parser.add_argument("--" + field, required=True)
    args = vars(parser.parse_args())
    archive = Path(args.pop("archive")).read_bytes()
    result = curate(archive, **args)
    print(json.dumps({key: result[key] for key in ("provider_id", "version", "profile_count", "compatibility")}))


if __name__ == "__main__":
    main()
