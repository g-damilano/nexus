"""Read-only bounded package custody. No application execution."""
import configparser
import hashlib
import io
import json
import subprocess
import tarfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
REPO = "G:/NexusQualification/workspace-economy-v2"
RUNTIME = Path("G:/NexusQualification/workspace-economy-runtime-v2")
CANDIDATE = RUNTIME / "candidate2-source"
INSTALL = RUNTIME / "candidate2-installed-retry1"
BASE = Path("G:/NexusQualification/management-events-ui-runtime")


def git(*args):
    return subprocess.check_output(["git", "-C", REPO, "-c", f"safe.directory={REPO}",
                                   "-c", "core.commitGraph=false", *args])


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def tree(commit):
    raw = git("archive", "--format=tar", commit, "src/nexus", "nexus", "pyproject.toml")
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        return {m.name: archive.extractfile(m).read() for m in archive if m.isfile()}


def main():
    baseline = tree("a17a98878955d559cace9d6c516d1fabe74d7a3f")
    candidate = tree("5e6d5553d566608d47a3e92a05c8dcb29081a26f")
    manifest = json.loads((CANDIDATE / "docs/web-control-centre/evidence/workspace-economy-v1/package-candidate2.json").read_bytes())
    names = set(manifest["package_sha256"])
    assert len(names) == 93
    changed = sorted(n for n in names if baseline["src/" + n] != candidate["src/" + n])
    assert changed == ["nexus/management/static/app.js", "nexus/management/static/index.html",
                       "nexus/management/static/style.css"]
    output = {"scope": "read-only package bytes, no viewer qualification", "viewer": "HOLD",
              "changed93": changed, "arms": {}}
    for label, source, installed, wheel, tree_data in [
        ("NO_CHANGE", None, BASE / "candidate5-installed",
         BASE / "candidate5-artifacts/nexus_router-0.1.0-py3-none-any.whl", baseline),
        ("candidate", CANDIDATE, INSTALL,
         RUNTIME / "candidate2-artifacts/nexus_router-0.1.0-py3-none-any.whl", candidate),
    ]:
        assert {p.relative_to(installed).as_posix() for p in (installed / "nexus").rglob("*") if p.is_file()} == names
        hashes = {}
        with ZipFile(wheel) as archive:
            assert {n for n in archive.namelist() if n.startswith("nexus/")} == names
            for n in sorted(names):
                raw = tree_data["src/" + n]
                assert tree_data[n] == raw == (installed / n).read_bytes() == archive.read(n), n
                if source:
                    assert (source / n).read_bytes() == (source / "src" / n).read_bytes() == raw
                    assert digest(raw) == manifest["package_sha256"][n]
                hashes[n] = digest(raw)
            entry = next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))
            parser = configparser.ConfigParser()
            parser.read_string(archive.read(entry).decode())
            entries = dict(parser["console_scripts"])
        parser = configparser.ConfigParser()
        parser.read(next(installed.glob("*.dist-info/entry_points.txt")))
        assert dict(parser["console_scripts"]) == entries == manifest["all5_console_entries"]
        assert len(entries) == 5
        wheel_hash = digest(wheel.read_bytes())
        if source:
            assert wheel_hash == "3d6e5ceca19ac36fd62a693a9cb57cae8ed9377be374bdee7731f3c9b676936d"
        output["arms"][label] = dict(installed=str(installed), wheel=str(wheel),
            wheel_sha256=wheel_hash, package93=hashes, entries5=entries, equal=True)
    proof = json.loads((RUNTIME / "candidate2-source-proof.json").read_bytes())
    assert proof["source_commit"] == "5e6d5553d566608d47a3e92a05c8dcb29081a26f"
    files = {p.relative_to(CANDIDATE).as_posix() for p in CANDIDATE.rglob("*") if p.is_file()}
    assert files == set(proof["files"])
    for n, row in proof["files"].items():
        raw = (CANDIDATE / n).read_bytes()
        assert digest(raw) == row["sha256"], n
        assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"], n
    output["candidate_raw_files_verified"] = len(files)
    output["proof_sha256"] = digest((RUNTIME / "candidate2-source-proof.json").read_bytes())
    return output


if __name__ == "__main__":
    import sys
    dest = ROOT / sys.argv[1]
    if dest.exists():
        raise RuntimeError("No overwrite")
    dest.write_text(json.dumps(main(), indent=2), encoding="utf-8")
    print(dest)
