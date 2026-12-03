"""Read-only raw-Git/package proof for the single early A07 backend candidate."""
import argparse
import configparser
from hashlib import sha1, sha256
import json
from pathlib import Path
from zipfile import ZipFile


def verify(runtime, root, candidate="candidate1"):
    expected = {
        "candidate1": "ca232ca3b3ac746d3326d710ff2cffcd95047755",
        "candidate2": "954098bcf491e68b70cab5493152608186e69a1d",
    }
    assert candidate in expected
    source, installed = runtime / f"{candidate}-source", runtime / f"{candidate}-installed"
    wheel = runtime / f"{candidate}-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    proof_path = runtime / f"{candidate}-source-blob-proof.json"
    proof = json.loads(proof_path.read_bytes())
    assert proof["source_commit"] == expected[candidate]
    assert proof["raw_Git_prebuild_verified"] is True
    assert proof["archive_configs"] == {"core.autocrlf": "false", "core.eol": "lf"}
    assert {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()} == set(proof["files"])
    for name, row in proof["files"].items():
        raw = (source / name).read_bytes()
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"], name
        assert sha256(raw).hexdigest() == row["sha256"], name
    manifest = "repair-candidate2-source.json" if candidate == "candidate2" else "core-validation.json"
    core = json.loads((source /
        "docs/web-control-centre/evidence/management-events-core-v1" / manifest).read_bytes())
    package = core["raw_LF_package_sha256"]
    assert len(package) == 93
    assert {p.relative_to(installed).as_posix() for p in (installed / "nexus").rglob("*")
            if p.is_file()} == set(package)
    with ZipFile(wheel) as archive:
        assert {n for n in archive.namelist() if n.startswith("nexus/")} == set(package)
        for name, expected in package.items():
            raw = (source / "src" / name).read_bytes()
            assert raw == (source / name).read_bytes() == (installed / name).read_bytes() == archive.read(name), name
            assert sha256(raw).hexdigest() == expected, name
            working = (root / "src" / name).read_bytes()
            assert working == (root / name).read_bytes(), name
            assert working.replace(b"\r\n", b"\n") == raw, name
        parser = configparser.ConfigParser()
        parser.read_string(archive.read(next(n for n in archive.namelist()
            if n.endswith(".dist-info/entry_points.txt"))).decode())
        assert dict(parser["console_scripts"]) == core["all5_console_entries"]
    parser = configparser.ConfigParser()
    parser.read(next(installed.glob("*.dist-info/entry_points.txt")))
    assert dict(parser["console_scripts"]) == core["all5_console_entries"]
    return dict(source_commit=proof["source_commit"], source=str(source), installed=str(installed),
        wheel=str(wheel), wheel_sha256=sha256(wheel.read_bytes()).hexdigest(),
        raw_Git_source_files=len(proof["files"]), source_proof=str(proof_path),
        source_proof_sha256=sha256(proof_path.read_bytes()).hexdigest(),
        source_root_wheel_installed_pairs=len(package), all5_console_entries=core["all5_console_entries"],
        package_sha256=package, working_binary_mirrors_equal=True,
        package_manifest_sha256=sha256(json.dumps(package, sort_keys=True,
            separators=(",", ":")).encode()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--candidate", choices=("candidate1", "candidate2"), default="candidate1")
    args = parser.parse_args()
    print(json.dumps(verify(args.runtime.resolve(), args.root.resolve(), args.candidate), indent=2))
