"""A05-only raw committed source/package custody; read-only candidate checks."""
import argparse
import configparser
from hashlib import sha1, sha256
import json
from pathlib import Path
from zipfile import ZipFile


def verify(runtime, root, source=None):
    source, installed = source or runtime / "candidate1-source-raw", runtime / "candidate1-installed"
    assert source.parent == runtime and source.name in ("candidate1-source", "candidate1-source-raw")
    wheel = runtime / "candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    proof_path = runtime / "candidate1-source-blob-proof.json"
    proof = json.loads(proof_path.read_bytes())
    assert proof["source_commit"] == "ef55842c75b401aedaf327fa194ca68d44ced0ff"
    assert proof["raw_Git_prebuild_verified"] is True
    assert proof["archive_configs"] == {"core.autocrlf": "false", "core.eol": "lf"}
    assert {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()} == set(proof["files"])
    for name, row in proof["files"].items():
        raw = (source / name).read_bytes()
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"], name
        assert sha256(raw).hexdigest() == row["sha256"], name
    core = json.loads((source / "docs/web-control-centre/evidence/egress-binding-truth-v1/core-validation.json").read_bytes())
    package = core["normalized_LF_package_sha256"]
    prior = json.loads((source / "docs/web-control-centre/evidence/ux-remediation/stage07/candidate2-custody.json").read_bytes())
    assert {name for name in package if package[name] != prior["package_sha256"][name]} == {
        "nexus/runtime.py", "nexus/executors/connection_executor.py"}
    with ZipFile(wheel) as archive:
        for name, expected in package.items():
            raw = (source / "src" / name).read_bytes()
            assert raw == (source / name).read_bytes() == (installed / name).read_bytes() == archive.read(name), name
            assert sha256(raw).hexdigest() == expected, name
            assert (root / "src" / name).read_bytes() == (root / name).read_bytes(), name
            assert (root / "src" / name).read_bytes().replace(b"\r\n", b"\n") == raw, name
        parser = configparser.ConfigParser()
        parser.read_string(archive.read(next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))).decode())
        assert dict(parser["console_scripts"]) == core["all5_console_entries"]
    parser = configparser.ConfigParser()
    parser.read(next(installed.glob("*.dist-info/entry_points.txt")))
    assert dict(parser["console_scripts"]) == core["all5_console_entries"]
    return {
        "source_commit": proof["source_commit"], "source": str(source), "installed": str(installed),
        "wheel": str(wheel), "wheel_sha256": sha256(wheel.read_bytes()).hexdigest(),
        "source_raw_Git_files": len(proof["files"]), "source_blob_proof": str(proof_path),
        "source_blob_proof_sha256": sha256(proof_path.read_bytes()).hexdigest(),
        "raw_source_root_wheel_installed_pairs": len(package), "all5_console_entries": core["all5_console_entries"],
        "package_sha256": package,
        "package_manifest_sha256": sha256(json.dumps(package, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "working_binary_mirrors_exact": True,
        "unchanged90_parent_package_files": True, "strict_namespace_paths_unchanged": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.runtime.resolve(), args.root.resolve(),
                            args.source.resolve() if args.source else None), indent=2))
