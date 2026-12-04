"""Read-only raw Git/package/entrypoint custody for isolated A02 artifacts."""
import argparse
import configparser
from hashlib import sha1, sha256
import json
from pathlib import Path
from zipfile import ZipFile


def verify(source, installed, wheel, proof, root, manifest_name="package-candidate1.json"):
    evidence = json.loads(proof.read_bytes())
    assert evidence["archive_configs"] == {"core.autocrlf": "false", "core.eol": "lf"}
    assert {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()} == set(evidence["files"])
    for name, row in evidence["files"].items():
        raw = (source / name).read_bytes()
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"], name
        assert sha256(raw).hexdigest() == row["sha256"], name
    assert manifest_name in {"package-candidate1.json", "package-candidate2.json", "package-candidate3.json", "package-candidate4.json", "package-candidate5.json", "package-candidate6.json"}
    manifest = json.loads((source / "docs/web-control-centre/evidence/workspace-economy-v1" / manifest_name).read_bytes())
    package = manifest["package_sha256"]
    assert len(package) == 93
    assert {p.relative_to(installed).as_posix() for p in (installed / "nexus").rglob("*") if p.is_file()} == set(package)
    with ZipFile(wheel) as archive:
        assert {n for n in archive.namelist() if n.startswith("nexus/")} == set(package)
        for name, expected in package.items():
            raw = (source / "src" / name).read_bytes()
            assert raw == (source / name).read_bytes() == archive.read(name) == (installed / name).read_bytes(), name
            assert sha256(raw).hexdigest() == expected
            assert (root / "src" / name).read_bytes() == (root / name).read_bytes()
            assert (root / name).read_bytes().replace(b"\r\n", b"\n") == raw
        entries = next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))
        parser = configparser.ConfigParser()
        parser.read_string(archive.read(entries).decode())
        assert dict(parser["console_scripts"]) == manifest["all5_console_entries"]
    parser = configparser.ConfigParser()
    parser.read(next(installed.glob("*.dist-info/entry_points.txt")))
    assert dict(parser["console_scripts"]) == manifest["all5_console_entries"]
    return dict(source_commit=evidence["source_commit"], raw_source_files=len(evidence["files"]),
        source_proof_sha256=sha256(proof.read_bytes()).hexdigest(),
        wheel_sha256=sha256(wheel.read_bytes()).hexdigest(), package_sha256=package,
        all5_console_entries=manifest["all5_console_entries"], source_root_wheel_install93_equal=True,
        inherited_viewer_qualification="HOLD_UNACCEPTED_PROTOTYPE", publication="LOCAL_ONLY")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "installed", "wheel", "proof", "root"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--manifest-name", default="package-candidate1.json")
    args = parser.parse_args()
    print(json.dumps(verify(**vars(args)), indent=2))
