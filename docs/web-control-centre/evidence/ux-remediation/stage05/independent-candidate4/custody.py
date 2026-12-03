"""Final exact-object/installed custody, no changing application worktree reads."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import zipfile

ROOT = Path("G:/NexusQualification/ux-stage05-v1")
RUN = Path("G:/NexusQualification/ux-stage05-runtime")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage05-v1/candidate4")
OUT = Path(__file__).parent
COMMIT = "73ec6d5974832dcd9fd9c31f40b375db53c7c707"
sha = lambda b: hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(), *args], cwd=ROOT)


def main():
    phase = sys.argv[1]
    assert phase in ("before", "after")
    PRIVATE.mkdir(exist_ok=True)
    baseline = json.loads((OUT.parent / "independent-baseline/custody-before.json").read_text())
    wheel = RUN / "candidate4-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha(wheel.read_bytes()) == "b2f0e97f9874f3b1ac14bc48092a4749416ec93e93c51d8209d7099114b429b5"
    assert git("show", "-s", "--format=%P", COMMIT).decode().strip() == "db6c3a89aff000a2b1485217bd43d6e40cab40d9"
    pairs = {}
    with zipfile.ZipFile(wheel) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92 and set(names) == set(baseline["package_sha256"])
        for name in names:
            raw = git("show", COMMIT + ":src/" + name)
            assert raw == git("show", COMMIT + ":" + name) == z.read(name)
            assert raw == (RUN / "candidate4-source/src" / name).read_bytes()
            assert raw == (RUN / "candidate4-source" / name).read_bytes()
            assert raw == (RUN / "candidate4-installed" / name).read_bytes()
            pairs[name] = sha(raw)
            if phase == "before" and name.endswith(("/app.js", "/index.html", "/configuration.py", "/server.py")):
                p = PRIVATE / Path(name).name
                assert not p.exists()
                p.write_bytes(raw)
        ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entry = z.read(ep)
        assert entry == (RUN / "candidate4-installed" / ep).read_bytes()
        entries = dict(line.split(" = ", 1) for line in entry.decode().splitlines() if " = " in line)
        assert len(entries) == 5 and entries == tomllib.loads(git("show", COMMIT + ":pyproject.toml").decode())["project"]["scripts"]
    declared = json.loads(git("show", COMMIT + ":docs/web-control-centre/evidence/ux-remediation/stage05/candidate4-custody.json"))
    assert declared["package_sha256"] == pairs
    assert declared["package_manifest_sha256"] == "a63804d2ecc4e5637df2072247d54cbc75b8c99ccbc3e613ab3c44e803c4409a"
    seams = {}
    for name, digest in baseline["seams"].items():
        seams[name] = sha((ROOT / "scripts" / name).read_bytes().replace(b"\r\n", b"\n"))
        assert seams[name] == digest
    result = dict(commit=COMMIT, wheel_sha256=sha(wheel.read_bytes()), package_sha256=pairs,
                  entrypoints=entries, declared_manifest_sha256=declared["package_manifest_sha256"], seams=seams)
    if phase == "after":
        assert result == json.loads((OUT / "custody-before.json").read_text())
    dest = OUT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(str(dest), sha(dest.read_bytes()))


if __name__ == "__main__":
    main()
