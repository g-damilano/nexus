"""Read-only combined raw/source/root/wheel/install/package/actual-entry custody."""
import configparser
from hashlib import sha1, sha256
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def verify():
    source, installed = ROOT / "source", ROOT / "installed"
    proof_path = ROOT / "raw-source-proof.json"
    proof = json.loads(proof_path.read_bytes())
    assert {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()} == set(proof["files"])
    for path, row in proof["files"].items():
        raw = (source / path).read_bytes()
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"], path
        assert sha256(raw).hexdigest() == row["sha256"]
    manifest = json.loads((ROOT / "package-manifest.json").read_bytes())
    package, entries5 = manifest["package_sha256"], manifest["actual5_console_declarations"]
    assert len(package) == 93 and len(entries5) == 5
    wheel = ROOT / "artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert {p.relative_to(installed).as_posix() for p in (installed / "nexus").rglob("*") if p.is_file()} == set(package)
    with ZipFile(wheel) as z:
        assert {n for n in z.namelist() if n.startswith("nexus/")} == set(package)
        for path, h in package.items():
            raw = (source / "src" / path).read_bytes()
            assert raw == (source / path).read_bytes() == z.read(path) == (installed / path).read_bytes()
            assert sha256(raw).hexdigest() == h
        entry_path = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        parser = configparser.ConfigParser()
        parser.read_string(z.read(entry_path).decode())
        assert dict(parser["console_scripts"]) == entries5
        metadata = z.read(entry_path)
    parser = configparser.ConfigParser()
    installed_entry = next(installed.glob("*.dist-info/entry_points.txt"))
    parser.read(installed_entry)
    assert dict(parser["console_scripts"]) == entries5 and installed_entry.read_bytes() == metadata
    return dict(product_source=proof["source_commit"], raw_source_files=len(proof["files"]),
        raw_source_proof_sha256=sha256(proof_path.read_bytes()).hexdigest(),
        archive_sha256=proof["archive_sha256"], source_root_wheel_install_pairs=93,
        package_sha256=package, actual5_console_entries=entries5,
        actual_wheel_install_entry_metadata_sha256=sha256(metadata).hexdigest(),
        wheel_sha256=sha256(wheel.read_bytes()).hexdigest(),
        canonical_package93_map_sha256=sha256(json.dumps(package,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
        classification="Selective combined producer installed artifact; not old owner wheel or independent acceptance")


if __name__ == "__main__":
    print(json.dumps(verify(),indent=2))
