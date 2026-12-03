"""Immutable candidate2 package custody, isolated from changing stage05 assets."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import zipfile

ROOT = Path("G:/NexusQualification/ux-stage05-v1")
RUNTIME = Path("G:/NexusQualification/ux-stage05-runtime")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage05-v1/candidate2")
OUT = Path(__file__).parent
COMMIT = "db6c3a89aff000a2b1485217bd43d6e40cab40d9"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(), *args], cwd=ROOT)


def main():
    phase = sys.argv[1]
    assert phase in ("before", "after")
    PRIVATE.mkdir(exist_ok=True)
    assert git("show", "-s", "--format=%P", COMMIT).decode().strip() == "a80bb1a9eadd86748e3d51d9a7d0fc5a88a05eca"
    previous = json.loads((OUT.parent / "independent-baseline/custody-before.json").read_text())
    wheel = RUNTIME / "candidate2-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha(wheel.read_bytes()) == "4d8e8b7a5d2963bff02321276a9d0662bfbb7ae61c6245ae385a1322bc8f6031"
    package = {}
    with zipfile.ZipFile(wheel) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92 and set(names) == set(previous["package_sha256"])
        for name in names:
            raw = git("show", COMMIT + ":src/" + name)
            assert raw == git("show", COMMIT + ":" + name) == z.read(name)
            assert raw == (RUNTIME / "candidate2-source/src" / name).read_bytes()
            assert raw == (RUNTIME / "candidate2-source" / name).read_bytes()
            assert raw == (RUNTIME / "candidate2-installed" / name).read_bytes()
            package[name] = sha(raw)
            if phase == "before" and name.endswith(("/app.js", "/index.html")):
                dest = PRIVATE / Path(name).name
                assert not dest.exists()
                dest.write_bytes(raw)
        ename = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entry = z.read(ename)
        assert entry == (RUNTIME / "candidate2-installed" / ename).read_bytes()
        entries = dict(line.split(" = ", 1) for line in entry.decode().splitlines() if " = " in line)
        assert entries == tomllib.loads(git("show", COMMIT + ":pyproject.toml").decode())["project"]["scripts"]
        assert len(entries) == 5 and entries["nexus-management"] == "nexus.management.bootstrap:main"
    seams = {}
    for name, digest in previous["seams"].items():
        raw = (ROOT / "scripts" / name).read_bytes().replace(b"\r\n", b"\n")
        assert sha(raw) == digest
        seams[name] = digest
    result = dict(candidate=COMMIT, wheel_sha256=sha(wheel.read_bytes()), package_sha256=package,
                  entrypoints=entries, seams=seams,
                  scope="NONFINAL/PRE_METADATA;92 raw pairs and static assets, not whole final test-tree snapshot")
    if phase == "after":
        assert result == json.loads((OUT / "custody-before.json").read_text())
    dest = OUT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(str(dest), sha(dest.read_bytes()))


if __name__ == "__main__":
    main()
