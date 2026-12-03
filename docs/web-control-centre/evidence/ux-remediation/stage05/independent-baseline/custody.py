"""A0 raw object/package custody; no app worktree reads."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import zipfile

ROOT = Path("G:/NexusQualification/ux-stage05-v1")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage05-v1")
OUT = Path(__file__).parent
A0 = "a80bb1a9eadd86748e3d51d9a7d0fc5a88a05eca"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(), *args], cwd=ROOT)


def main():
    phase = sys.argv[1]
    assert phase in ("before", "after")
    PRIVATE.mkdir(exist_ok=True)
    wheel = Path("G:/NexusQualification/ux-stage04-runtime/candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl")
    installed = Path("G:/NexusQualification/ux-stage04-runtime/candidate1-installed")
    assert sha(wheel.read_bytes()) == "6cb25fe6671035ddc48fa1ce89c5c689aed2c9f01f591527a65f20c93c55584a"
    pairs = {}
    with zipfile.ZipFile(wheel) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92
        for name in names:
            raw = git("show", A0 + ":src/" + name)
            assert raw == git("show", A0 + ":" + name) == z.read(name) == (installed / name).read_bytes()
            pairs[name] = sha(raw)
            if phase == "before" and name.endswith(("/app.js", "/index.html", "/configuration.py", "/server.py")):
                dest = PRIVATE / Path(name).name
                assert not dest.exists()
                dest.write_bytes(raw)
        ename = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entry = z.read(ename)
        assert entry == (installed / ename).read_bytes()
        entries = dict(line.split(" = ", 1) for line in entry.decode().splitlines() if " = " in line)
        assert entries == tomllib.loads(git("show", A0 + ":pyproject.toml").decode())["project"]["scripts"]
        assert len(entries) == 5 and entries["nexus-management"] == "nexus.management.bootstrap:main"
    previous = json.loads((ROOT / "docs/web-control-centre/evidence/ux-remediation/stage04/independent-baseline/custody-before.json").read_text())
    seams = {}
    for name, digest in previous["seams"].items():
        raw = (ROOT / "scripts" / name).read_bytes().replace(b"\r\n", b"\n")
        assert sha(raw) == digest
        seams[name] = digest
    result = dict(baseline=A0, wheel_sha256=sha(wheel.read_bytes()), package_sha256=pairs,
                  entrypoints=entries, seams=seams,
                  requirements_freeze_sha256=sha((OUT.parent / "independent-preparation.md").read_bytes()))
    if phase == "after":
        assert result == json.loads((OUT / "custody-before.json").read_text())
    dest = OUT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(str(dest), sha(dest.read_bytes()))


if __name__ == "__main__":
    main()
