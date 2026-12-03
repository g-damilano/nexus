import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = Path("G:/NexusQualification/deployment-mount-preflight-v1")
COMMIT = "eabd6602fae55438873309178ef85b2d1416a747"
PACKAGE = Path("G:/NexusQualification/creation-candidate-private-v1/frozen-package-v2")
sha = lambda b: hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), "-c", "safe.directory=" + REPO.as_posix(), *args],
                                   stderr=subprocess.PIPE)


def save(name, raw):
    p = ROOT / "frozen" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    assert not p.exists()
    p.write_bytes(raw)
    return dict(sha256=sha(raw), bytes=len(raw))


def main():
    archive = PACKAGE / "Create Nexus source.zip"
    assert sha(archive.read_bytes()) == "d54e020376292328525f2916a1b421ec4503aace325fff96fc091098b654d37a"
    assert git("show", "-s", "--format=%P", COMMIT).decode().strip().startswith("2dd")
    paths = git("diff-tree", "--no-commit-id", "--name-only", "-r", COMMIT).decode().splitlines()
    manifest = {name: save(name, git("show", COMMIT + ":" + name)) for name in paths}
    bundle = {}
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            assert not info.filename.startswith(("/", "\\")) and ".." not in Path(info.filename).parts
            raw = z.read(info)
            assert raw == (PACKAGE / info.filename).read_bytes()
            save("bundle/" + info.filename, raw)
            bundle[info.filename] = dict(sha256=sha(raw), bytes=len(raw))
    # Old oracle/source manifests remain read-only, hashes bind recovery order.
    old = Path("G:/NexusQualification/first-access-startup-independent-v1")
    originals = {
        "review": sha((old / "review.json").read_bytes()),
        "source_manifest": sha((old / "source-manifest.json").read_bytes()),
        "original653": sha((old / "original-startup-allocation-fault.ps1").read_bytes()),
    }
    assert originals["original653"] == "653539bf3a620cfa491c9f7176bb364a5afd4242db57e252e6aaa4f75bb67d5a"
    data = dict(commit=COMMIT, parent=git("show", "-s", "--format=%P", COMMIT).decode().strip(),
                git_files=manifest, bundle=bundle, zip_sha256=sha(archive.read_bytes()),
                original_independent=originals, freeze_sha256=sha((ROOT / "requirements-freeze.md").read_bytes()))
    (ROOT / "source-manifest.json").write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps(dict(commit=COMMIT, git_file_count=len(manifest), bundle_paths=list(bundle)), indent=2))


if __name__ == "__main__":
    main()
