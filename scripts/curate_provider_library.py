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
import shlex
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from cryptography import x509
from nexus.providers.library import safe_component


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def public_profile(raw):
    """Conservative public-data gate, not an OpenVPN compatibility validator."""
    if not raw or len(raw) > 128 * 1024:
        raise ValueError("profile_size_rejected")
    text = raw.decode("utf-8")
    if "PRIVATE KEY" in text or "\0" in text:
        raise ValueError("private_material_rejected")
    block = None
    content = []
    seen = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line in {"<ca>", "<crl-verify>"} and block is None:
            name = line[1:-1]
            if name in seen:
                raise ValueError("duplicate_public_block")
            block = name
            content = []
            seen.add(name)
            continue
        if block is not None and line == f"</{block}>":
            body = "\n".join(content).strip()
            marker = "CERTIFICATE" if block == "ca" else "X509 CRL"
            pieces = re.findall(
                rf"-----BEGIN {marker}-----.*?-----END {marker}-----", body, re.S)
            if not pieces or re.sub(r"\s+", "", body) != re.sub(r"\s+", "", "".join(pieces)):
                raise ValueError("invalid_public_block")
            for piece in pieces:
                try:
                    if block == "ca":
                        x509.load_pem_x509_certificate(piece.encode("ascii"))
                    else:
                        x509.load_pem_x509_crl(piece.encode("ascii"))
                except (ValueError, UnicodeError):
                    raise ValueError("invalid_public_certificate_or_crl") from None
            block = None
            continue
        if block is not None:
            if line.startswith("<"):
                raise ValueError("inline_material_rejected")
            content.append(line)
            continue
        if line.startswith("<"):
            raise ValueError("inline_material_rejected")
        option, *args = shlex.split(line)
        option = option.removeprefix("--")
        flags = {"client", "nobind", "persist-key", "persist-tun", "tls-client",
                 "disable-occ", "remote-random", "auth-nocache", "pull", "route-nopull",
                 "mute-replay-warnings", "auth-user-pass"}
        if option in flags and not args:
            continue
        if option == "dev" and args in (["tun"], ["tap"]):
            continue
        protocols = {"udp", "udp4", "udp6", "tcp-client", "tcp4-client", "tcp6-client"}
        if option == "proto" and len(args) == 1 and args[0] in protocols:
            continue
        if (option == "remote" and 1 <= len(args) <= 3
                and re.fullmatch(r"[A-Za-z0-9_.:-]+", args[0])
                and (len(args) < 2 or (args[1].isascii() and args[1].isdigit()
                                      and len(args[1]) <= 5 and 1 <= int(args[1]) <= 65535))
                and (len(args) < 3 or args[2] in protocols)):
            continue
        if option == "remote-cert-tls" and args == ["server"]:
            continue
        if option == "compress" and (not args or args in [
                ["stub"], ["stub-v2"], ["lzo"], ["lz4"], ["lz4-v2"]]):
            continue  # Data admission only, not runtime compression approval.
        if (option == "resolv-retry" and len(args) == 1
                and (args[0] == "infinite" or (args[0].isascii() and args[0].isdigit()
                                              and len(args[0]) <= 10))):
            continue
        if (option in {"port", "verb", "mute", "tun-mtu", "mssfix", "reneg-sec"}
                and len(args) == 1 and args[0].isascii() and args[0].isdigit()
                and len(args[0]) <= 10 and int(args[0]) <= 2147483647
                and (option != "port" or 1 <= int(args[0]) <= 65535)
                and (option != "verb" or int(args[0]) <= 11)):
            continue
        if option in {"tls-version-min", "tls-version-max"} and args in [
                ["1.0"], ["1.1"], ["1.2"], ["1.3"]]:
            continue
        ciphers = {"AES-128-CBC", "AES-192-CBC", "AES-256-CBC",
                   "AES-128-GCM", "AES-256-GCM", "CHACHA20-POLY1305"}
        if (option in {"cipher", "data-ciphers", "data-ciphers-fallback"}
                and len(args) == 1 and all(value.upper() in ciphers for value in args[0].split(":"))):
            continue
        if option == "auth" and len(args) == 1 and args[0].upper() in {"SHA1", "SHA256", "SHA384", "SHA512"}:
            continue
        raise ValueError("unreviewed_directive_or_arguments")
    if block is not None or "ca" not in seen:
        raise ValueError("inline_ca_required")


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
