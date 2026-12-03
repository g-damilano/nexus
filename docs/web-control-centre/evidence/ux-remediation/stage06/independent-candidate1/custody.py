import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = Path("G:/NexusQualification/ux-stage06-v1")
CORE = "e4039b50a3e82609f6e1128ab0380f511b0e1f8a"
COMMIT = "1704a97b55a1c6e983397dca83f9b41d877c500b"
BASE = "a2bf7131b14e4ef0156f4db7af5561e517b4713f"
RUNTIME = Path("G:/NexusQualification/ux-stage06-runtime")
SOURCE = RUNTIME / "candidate1-source"
INSTALLED = RUNTIME / "candidate1-installed"
WHEEL = RUNTIME / "candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl"
sha = lambda b: hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), "-c", "safe.directory=" + REPO.as_posix(), *args])


def main():
    phase = sys.argv[1]
    assert phase in ("before", "after")
    assert sha(WHEEL.read_bytes()) == "a81e88d03a54f4f79f2060f3093ec0e5f148f89db194e55c6e582e2148b4aae4"
    assert git("diff", "--name-only", CORE, COMMIT, "--", "src/nexus", "nexus") == b""
    changed = git("diff", "--name-only", BASE, CORE, "--", "src/nexus").decode().splitlines()
    assert changed == ["src/nexus/management/static/app.js", "src/nexus/management/static/index.html"]
    package = {}
    with zipfile.ZipFile(WHEEL) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92
        for name in names:
            raw = git("show", COMMIT + ":src/" + name)
            assert raw == git("show", CORE + ":src/" + name) == git("show", COMMIT + ":" + name)
            assert raw == (SOURCE / "src" / name).read_bytes() == (SOURCE / name).read_bytes()
            assert raw == z.read(name) == (INSTALLED / name).read_bytes()
            package[name] = sha(raw)
        ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entry = z.read(ep)
        assert entry == (INSTALLED / ep).read_bytes()
        entries = dict(l.split(" = ", 1) for l in entry.decode().splitlines() if " = " in l)
        assert len(entries) == 5 and entries == tomllib.loads(git("show", COMMIT + ":pyproject.toml").decode())["project"]["scripts"]
    declared = json.loads(git("show", COMMIT + ":docs/web-control-centre/evidence/ux-remediation/stage06/candidate1-custody.json"))
    assert declared["package_sha256"] == package
    assert declared["package_manifest_sha256"] == "48dc053ae213d462b872bdf73f9673d69587b81bf5702c75cae2b77ef148b31d"
    snapshots = [
        "src/nexus/management/static/app.js", "src/nexus/management/static/index.html",
        "src/nexus/management/accounts.py", "src/nexus/management/profile_library.py",
        "src/nexus/management/configuration.py", "src/nexus/management/server.py",
        "docs/web-control-centre/evidence/ux-remediation/stage06/producer-core-receipt.md",
        "docs/web-control-centre/evidence/ux-remediation/stage06/producer-affected-receipt-v1.md",
        "docs/web-control-centre/evidence/ux-remediation/stage06/candidate1-custody.json",
    ]
    hashes = {}
    for name in snapshots:
        raw = git("show", COMMIT + ":" + name)
        dest = ROOT / "frozen" / name
        if phase == "before":
            dest.parent.mkdir(parents=True, exist_ok=True)
            assert not dest.exists()
            dest.write_bytes(raw)
        assert dest.read_bytes() == raw
        hashes[name] = sha(raw)
    diff = git("diff", BASE, CORE, "--", "src/nexus/management/static/app.js", "src/nexus/management/static/index.html")
    if phase == "before":
        (ROOT / "frozen/diff.txt").write_bytes(diff)
    assert (ROOT / "frozen/diff.txt").read_bytes() == diff
    old = json.loads((ROOT.parent / "custody-before.json").read_text())
    for name, digest in old["harness_sha256"].items():
        assert sha((ROOT.parent / "qualified/scripts" / name).read_bytes()) == digest
    for name, digest in (("sampler.py", "f4c1647c74c8fb97fdfea96ae50dcd94d21a42a7396727067cc857ec20000a10"),
                         ("test_capacity.py", "29854760d7f546d944c77e04b63802da976fb7c3e62d9c627eda8e38fd4069a8")):
        assert sha((ROOT.parent / name).read_bytes()) == digest
    record = dict(core=CORE, commit=COMMIT, wheel_sha256=sha(WHEEL.read_bytes()), package_sha256=package,
                  package_manifest_sha256=declared["package_manifest_sha256"], entrypoints=entries,
                  frozen_sha256=hashes, diff_sha256=sha(diff),
                  original_harness_sha256=old["harness_sha256"], plan_sha256=sha((ROOT / "plan.md").read_bytes()))
    if phase == "after":
        assert record == json.loads((ROOT / "custody-before.json").read_text())
    dest = ROOT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_text(json.dumps(record, indent=2) + "\n")
    print(sha(dest.read_bytes()))


if __name__ == "__main__":
    main()
