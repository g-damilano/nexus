"""Read-only Git/raw-artifact custody for the Stage07 status candidate.

Materialization creates only absent owned paths. It does not normalize existing
files or modify a candidate, Git configuration, commit graphs or source code.
"""
import argparse
import configparser
from hashlib import sha1, sha256
import json
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile


def digest(data):
    return sha256(data).hexdigest()


def git(root, *args):
    return subprocess.check_output([
        "git", "-c", f"safe.directory={root.as_posix()}",
        "-c", "core.commitGraph=false", "-c", "core.autocrlf=false",
        "-c", "core.eol=lf", *args,
    ], cwd=root)


def tree(root, commit):
    entries = {}
    for row in git(root, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not row:
            continue
        metadata, name = row.split(b"\t", 1)
        mode, kind, blob = metadata.decode("ascii").split()
        assert kind == "blob" and mode in ("100644", "100755"), metadata
        path = name.decode("utf-8")
        assert not Path(path).is_absolute() and ".." not in Path(path).parts
        entries[path] = {"mode": mode, "git_blob": blob}
    assert entries, "Empty source tree"
    return entries


def source_proof(root, commit, source):
    expected = tree(root, commit)
    actual = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
    assert actual == set(expected), "Source path population differs from Git tree"
    for name, row in expected.items():
        data = (source / name).read_bytes()
        blob = sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        assert blob == row["git_blob"], f"Raw Git blob mismatch: {name}"
        row.update(sha256=digest(data), bytes=len(data))
    return expected


def materialize(root, commit, runtime):
    source = runtime / "candidate2-source"
    build = runtime / "candidate2-build-source"
    archive = runtime / "candidate2-c340-raw-lf.zip"
    proof = runtime / "candidate2-source-blob-proof.json"
    assert all(not p.exists() for p in (source, build, archive, proof)), "Preserve existing artifacts"
    assert git(root, "rev-parse", commit).decode().strip() == commit
    git(root, "archive", "--format=zip", f"--output={archive}", commit)
    names = tree(root, commit)
    with ZipFile(archive) as zipped:
        assert {n for n in zipped.namelist() if not n.endswith("/")} == set(names)
        zipped.extractall(source)
    rows = source_proof(root, commit, source)
    proof.write_text(json.dumps({
        "source_commit": commit, "archive_sha256": digest(archive.read_bytes()),
        "archive_git_config": {"core.autocrlf": "false", "core.eol": "lf"},
        "verified_before_build": True, "file_count": len(rows), "files": rows,
    }, indent=2) + "\n", encoding="utf-8", newline="\n")
    shutil.copytree(source, build)
    # The build copy must also start from exact raw Git bytes, before packaging.
    assert source_proof(root, commit, build) == rows
    return {"source": str(source), "build": str(build), "files": len(rows),
            "source_blob_proof_sha256": digest(proof.read_bytes())}


def verify(root, commit, runtime):
    source = runtime / "candidate2-source"
    installed = runtime / "candidate2-installed"
    wheel = runtime / "candidate2-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    rows = source_proof(root, commit, source)
    retained = json.loads((runtime / "candidate2-source-blob-proof.json").read_bytes())
    assert rows == retained["files"] and retained["verified_before_build"] is True
    baseline = json.loads((root / "docs/web-control-centre/evidence/ux-remediation/stage06/candidate1-custody.json").read_bytes())
    package = {}
    with ZipFile(wheel) as zipped:
        for name in baseline["package_sha256"]:
            data = (source / "src" / name).read_bytes()
            assert digest(data) == rows["src/" + name]["sha256"]
            assert data == (source / name).read_bytes() == zipped.read(name) == (installed / name).read_bytes(), name
            assert (root / "src" / name).read_bytes() == (root / name).read_bytes(), name
            assert (root / "src" / name).read_bytes().replace(b"\r\n", b"\n") == data, name
            package[name] = digest(data)
        metadata = next(n for n in zipped.namelist() if n.endswith(".dist-info/entry_points.txt"))
        parser = configparser.ConfigParser()
        parser.read_string(zipped.read(metadata).decode("utf-8"))
        assert dict(parser["console_scripts"]) == baseline["console_entries"]
    parser = configparser.ConfigParser()
    parser.read(next(installed.glob("*.dist-info/entry_points.txt")))
    assert dict(parser["console_scripts"]) == baseline["console_entries"]
    changed = [name for name, value in package.items() if baseline["package_sha256"][name] != value]
    assert changed == ["nexus/management/static/app.js", "nexus/management/static/index.html"], changed
    old = json.loads((root / "docs/web-control-centre/evidence/ux-remediation/stage07/candidate1-custody.json").read_bytes())
    for name, value in package.items():
        assert value == old["normalized_LF_package_sha256"][name], name
    assert digest(Path(old["wheel"]).read_bytes()) == old["wheel_sha256"], "Candidate1 wheel changed"
    for name, value in old["package_sha256"].items():
        for location in (Path(old["source"]) / "src", Path(old["source"]), Path(old["installed"])):
            assert digest((location / name).read_bytes()) == value, "Candidate1 package changed"
    source1 = json.loads(Path(old["source_manifest"]).read_bytes())
    assert digest(Path(old["source_manifest"]).read_bytes()) == old["source_manifest_sha256"]
    for name, value in source1.items():
        assert digest((Path(old["source"]) / name).read_bytes()) == value, "Candidate1 source changed"
    return {
        "source_commit": commit, "source": str(source), "installed": str(installed),
        "wheel": str(wheel), "wheel_sha256": digest(wheel.read_bytes()),
        "raw_git_verified_source_files": len(rows),
        "source_blob_proof": str(runtime / "candidate2-source-blob-proof.json"),
        "source_blob_proof_sha256": digest((runtime / "candidate2-source-blob-proof.json").read_bytes()),
        "raw_source_root_wheel_installed_pairs": len(package),
        "console_entries": baseline["console_entries"], "package_sha256": package,
        "package_manifest_sha256": digest(json.dumps(package, sort_keys=True, separators=(",", ":")).encode()),
        "raw_unchanged_from_stage06": len(package) - len(changed),
        "changed_from_stage06": changed, "normalized_semantics_equal_candidate1": True,
        "working_binary_mirrors": True, "candidate1_source_package_wheel_preserved": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("materialize", "verify"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    action = materialize if args.operation == "materialize" else verify
    print(json.dumps(action(args.root.resolve(), args.commit, args.runtime.resolve()), indent=2))
