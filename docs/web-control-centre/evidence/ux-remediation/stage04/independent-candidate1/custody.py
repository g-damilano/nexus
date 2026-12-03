"""Exact candidate custody; no production/worktree writes or imports."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import zipfile

ROOT = Path("G:/NexusQualification/ux-stage04-v1")
RUNTIME = Path("G:/NexusQualification/ux-stage04-runtime")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage04-c914a/candidate1")
COMMIT = "a1e54f022bcb4df8aa3362ca4a7af644dccfbeb1"
OUT = Path(__file__).parent


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(
        ["git", "-c", "safe.directory=" + ROOT.as_posix(), *args], cwd=ROOT
    )


def main():
    phase = sys.argv[1]
    assert phase in ("before", "after")
    PRIVATE.mkdir(exist_ok=True)
    assert git("show", "-s", "--format=%P", COMMIT).decode().strip() == "09b7d0fee0dbb645a7b744c7fe170c814234fdef"
    baseline = json.loads((OUT.parent / "independent-baseline/custody-before.json").read_text())
    wheel = RUNTIME / "candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert digest(wheel.read_bytes()) == "6cb25fe6671035ddc48fa1ce89c5c689aed2c9f01f591527a65f20c93c55584a"
    package = {}
    with zipfile.ZipFile(wheel) as archive:
        names = sorted(n for n in archive.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92 and set(names) == set(baseline["package_sha256"])
        for name in names:
            raw = git("show", COMMIT + ":src/" + name)
            assert raw == git("show", COMMIT + ":" + name)
            assert raw == archive.read(name)
            assert raw == (RUNTIME / "candidate1-source/src" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-source" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-installed" / name).read_bytes()
            package[name] = digest(raw)
            if name.endswith(("/app.js", "/index.html")):
                dest = PRIVATE / Path(name).name
                if phase == "before":
                    assert not dest.exists()
                    dest.write_bytes(raw)
                else:
                    assert dest.read_bytes() == raw
        entry_name = next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entry = archive.read(entry_name)
        assert entry == (RUNTIME / "candidate1-installed" / entry_name).read_bytes()
        config = tomllib.loads(git("show", COMMIT + ":pyproject.toml").decode())
        expected = config["project"]["scripts"]
        actual = dict(line.split(" = ", 1) for line in entry.decode().splitlines() if " = " in line)
        assert actual == expected and len(actual) == 5
    seams = {}
    for name, expected_hash in baseline["seams"].items():
        raw = (ROOT / "scripts" / name).read_bytes().replace(b"\r\n", b"\n")
        assert digest(raw) == expected_hash
        seams[name] = digest(raw)
    capacity = {}
    for name, expected_hash in [
        ("scripts/management_ux_stage04_review_browser.py", "0de34bec538a7aa79c7a8c6298ee029bade2e73bc3852eb01f101d5f91128258"),
        ("tests/test_management_ux_stage04_review.py", "a7cb51022975a4ae9c947a006a88a4b16953409240c6422aeceb97d529d07f88"),
    ]:
        capacity[name] = digest((ROOT / name).read_bytes())
        if phase == "before":
            assert capacity[name] == expected_hash
            (PRIVATE / Path(name).name).write_bytes((ROOT / name).read_bytes())
    result = dict(commit=COMMIT, phase=phase, wheel_sha256=digest(wheel.read_bytes()),
                  package_sha256=package, entrypoints=actual, entrypoints_sha256=digest(entry),
                  seams=seams, capacity=capacity,
                  canonical_assets={n: h for n, h in package.items() if n.startswith("nexus/management/static/")},
                  scope="92 Git src/root, frozen build src/root, wheel and installed pairs; not an entire final test-tree build snapshot")
    dest = OUT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode("utf-8"))
    print(str(dest), digest(dest.read_bytes()))


if __name__ == "__main__":
    main()
