"""Candidate3 exact immutable artifact custody, no runtime or test execution."""
import configparser
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tomllib
from zipfile import ZipFile

OWN = Path(__file__).resolve().parent
RUNTIME = Path("G:/NexusQualification/workspace-economy-runtime-v2")
SOURCE = RUNTIME / "candidate3-source"
INSTALLED = RUNTIME / "candidate3-installed"
COMMIT = "a71bfa457f143054fa29b1ed4b7731f9fa48637f"
REPO = "G:/NexusQualification/workspace-economy-v2"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def tree(commit):
    raw = subprocess.check_output(["git", "-C", REPO, "-c", f"safe.directory={REPO}",
        "-c", "core.commitGraph=false", "-c", "core.autocrlf=false", "-c", "core.eol=lf",
        "archive", "--format=tar", commit, "src/nexus", "nexus", "pyproject.toml"])
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        return {m.name: archive.extractfile(m).read() for m in archive if m.isfile()}


def verify():
    original = OWN.parent / "replay_v2.py"
    assert sha(original.read_bytes()) == "d159d3a0914ee425fd9f6f731f436a3079ab9ea2a96fa647a9182642097a7bb3"
    old_packet = OWN.parent / "public-packet-v3"
    for name, expected in json.loads((old_packet / "packet-manifest.json").read_bytes()).items():
        assert sha((old_packet / name).read_bytes()) == expected
    assert sha((OWN.parent / "freeze-manifest.json").read_bytes()) == "757201b805b90a37956a45f1fd9f8fef3b8b43fa30ce261654667b48811616d5"
    proof_path = RUNTIME / "candidate3-source-proof.json"
    assert sha(proof_path.read_bytes()) == "a28e45cd437262b6d47e2847851cdfd132fe546f32679855c64a81dd88ac2555"
    proof = json.loads(proof_path.read_bytes())
    assert proof["source_commit"] == COMMIT
    assert proof["archive_configs"] == {"core.autocrlf": "false", "core.eol": "lf"}
    actual = {p.relative_to(SOURCE).as_posix() for p in SOURCE.rglob("*") if p.is_file()}
    assert actual == set(proof["files"]) and len(actual) == 2975
    for n, row in proof["files"].items():
        raw = (SOURCE / n).read_bytes()
        assert sha(raw) == row["sha256"], n
        assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"], n
    manifest_path = SOURCE / "docs/web-control-centre/evidence/workspace-economy-v1/package-candidate3.json"
    manifest = json.loads(manifest_path.read_bytes())
    package = manifest["package_sha256"]
    assert len(package) == 93
    map_hash = sha(json.dumps(package, sort_keys=True, separators=(",", ":")).encode())
    assert map_hash == "273966bcabb40d28e5427fe83fee1f3f6eb2ff55c4841923de709232b4e42750"
    current = tree(COMMIT)
    old = tree("5e6d5553d566608d47a3e92a05c8dcb29081a26f")
    changed = sorted(n for n in package if current["src/" + n] != old["src/" + n])
    assert changed == ["nexus/management/static/style.css"]
    n = changed[0]
    before = b"scroll-padding-block:var(--nx-space-3)}"
    after = b"scroll-padding-block:var(--nx-space-3);scroll-margin-block:var(--nx-space-2)}"
    assert old["src/" + n].count(before) == 1
    assert old["src/" + n].replace(before, after) == current["src/" + n]
    assert {p.relative_to(INSTALLED).as_posix() for p in (INSTALLED / "nexus").rglob("*") if p.is_file()} == set(package)
    wheel = RUNTIME / "candidate3-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    wheel_hash = sha(wheel.read_bytes())
    assert wheel_hash == "164ee9b9dca0a3e655c46ad727c2461be3a700bd94eb0f57ae7f9f0767bcb79d"
    with ZipFile(wheel) as archive:
        assert {n for n in archive.namelist() if n.startswith("nexus/")} == set(package)
        for n, expected in package.items():
            raw = current["src/" + n]
            assert raw == current[n] == (SOURCE / "src" / n).read_bytes() == (SOURCE / n).read_bytes()
            assert raw == archive.read(n) == (INSTALLED / n).read_bytes() and sha(raw) == expected, n
        parser = configparser.ConfigParser()
        parser.read_string(archive.read(next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))).decode())
        entries = dict(parser["console_scripts"])
    parser = configparser.ConfigParser()
    parser.read(next(INSTALLED.glob("*.dist-info/entry_points.txt")))
    assert dict(parser["console_scripts"]) == entries == manifest["all5_console_entries"]
    assert entries == tomllib.loads(current["pyproject.toml"].decode())["project"]["scripts"] and len(entries) == 5
    return dict(source=COMMIT, proof_sha256=sha(proof_path.read_bytes()), raw_files=2975,
        package93=package, canonical_map_sha256=map_hash, wheel_sha256=wheel_hash, entries5=entries,
        only_changed93=changed, root_source_wheel_install_equal=True, viewer="HOLD",
        original_replay_sha256=sha(original.read_bytes()), controls="historical12negative/17missing; NOT_RERUN")


if __name__ == "__main__":
    import sys
    dest = OWN / sys.argv[1]
    assert not dest.exists()
    dest.write_text(json.dumps(verify(), indent=2), encoding="utf-8")
    print(dest)
