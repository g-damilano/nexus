"""Exact raw source and93-file installed viewer custody, no application execution."""
import argparse
import configparser
from hashlib import sha1, sha256
import json
from pathlib import Path
from zipfile import ZipFile


def verify(runtime, root, candidate, expected_source):
    source, installed = runtime / f"{candidate}-source", runtime / f"{candidate}-installed"
    proof_path = runtime / f"{candidate}-source-blob-proof.json"
    proof = json.loads(proof_path.read_bytes())
    assert proof["source_commit"] == expected_source and proof["raw_Git_prebuild_verified"]
    assert proof["archive_configs"] == {"core.autocrlf": "false", "core.eol": "lf"}
    assert {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()} == set(proof["files"])
    for name, row in proof["files"].items():
        raw = (source / name).read_bytes()
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"], name
        assert sha256(raw).hexdigest() == row["sha256"], name
    manifest_name = (f"source-manifest-{candidate}.json" if candidate in {"candidate4", "candidate5"}
                     else "source-manifest.json")
    manifest = json.loads((source /
        "docs/web-control-centre/evidence/management-events-ui-v1" / manifest_name).read_bytes())
    package = manifest["raw_LF_package_sha256"]
    assert len(package) == 93
    wheel = runtime / f"{candidate}-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert {p.relative_to(installed).as_posix() for p in (installed / "nexus").rglob("*")
            if p.is_file()} == set(package)
    with ZipFile(wheel) as archive:
        assert {n for n in archive.namelist() if n.startswith("nexus/")} == set(package)
        for name, expected in package.items():
            raw = (source / "src" / name).read_bytes()
            assert raw == (source / name).read_bytes() == (installed / name).read_bytes() == archive.read(name), name
            assert sha256(raw).hexdigest() == expected, name
            working = (root / "src" / name).read_bytes()
            assert working == (root / name).read_bytes() and working.replace(b"\r\n", b"\n") == raw
        entries = next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))
        parser = configparser.ConfigParser()
        parser.read_string(archive.read(entries).decode())
        assert dict(parser["console_scripts"]) == manifest["all5_console_entries"]
    parser = configparser.ConfigParser()
    parser.read(next(installed.glob("*.dist-info/entry_points.txt")))
    assert dict(parser["console_scripts"]) == manifest["all5_console_entries"]
    return dict(source_commit=expected_source, source=str(source), installed=str(installed),
        wheel=str(wheel), wheel_sha256=sha256(wheel.read_bytes()).hexdigest(),
        raw_source_files=len(proof["files"]), source_proof_sha256=sha256(proof_path.read_bytes()).hexdigest(),
        package_sha256=package, package_manifest_sha256=sha256(json.dumps(package, sort_keys=True,
        separators=(",", ":")).encode()).hexdigest(), source_root_wheel_installed_pairs=93,
        all5_console_entries=manifest["all5_console_entries"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--expected-source", required=True)
    args = parser.parse_args()
    assert args.candidate in {"candidate1", "candidate2", "candidate3", "candidate4", "candidate5"}
    print(json.dumps(verify(args.runtime.resolve(), args.root.resolve(),
                            args.candidate, args.expected_source), indent=2))
