import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = Path("G:/NexusQualification/ux-stage07-v1")
APP = "c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4"
COMMIT = "12ce3e89b28d4df3687388fe1bed7c3845852523"
CUSTODY = "62ac9dd0ca4f1592d4c81f39f87004e248ba83cb"
BASE = "4681c5fb735d1074554402190245174887d58490"
RUNTIME = Path("G:/NexusQualification/ux-stage07-runtime")
SOURCE = RUNTIME / "candidate2-source"
INSTALLED = RUNTIME / "candidate2-installed"
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def git(*args, input=None):
    return subprocess.check_output(["git", "-C", str(REPO), "-c", "safe.directory=" + REPO.as_posix(), *args],
                                   input=input, stderr=subprocess.PIPE)


def main():
    phase = sys.argv[1]
    assert phase in ("before", "after", "after-final")
    wheel = RUNTIME / "candidate2-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha(wheel.read_bytes()) == "fdbcc1546440a78d846b463f6671e6bc934fae8f17ce2f457897db2a035fac5c"
    assert not git("diff", "--name-only", APP, COMMIT, "--", "src/nexus", "nexus")
    assert not git("diff", "--name-only", APP, CUSTODY, "--", "src/nexus", "nexus")
    changed = git("diff", "--name-only", BASE, APP, "--", "src/nexus").decode().splitlines()
    assert changed == ["src/nexus/management/static/app.js", "src/nexus/management/static/index.html"]
    declared_path = "docs/web-control-centre/evidence/ux-remediation/stage07/candidate2-custody.json"
    declared = json.loads(git("show", COMMIT + ":" + declared_path))
    files = {}
    with zipfile.ZipFile(wheel) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92
        for name in names:
            raw = git("show", APP + ":src/" + name)
            assert raw == git("show", APP + ":" + name) == z.read(name)
            assert raw == (SOURCE / "src" / name).read_bytes() == (SOURCE / name).read_bytes() == (INSTALLED / name).read_bytes()
            if "src/" + name not in changed:
                assert raw == git("show", BASE + ":src/" + name)
            files[name] = sha(raw)
        ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        raw = z.read(ep)
        assert raw == (INSTALLED / ep).read_bytes()
        entries = dict(l.split(" = ", 1) for l in raw.decode().splitlines() if " = " in l)
        assert len(entries) == 5 and entries == tomllib.loads(git("show", APP + ":pyproject.toml").decode())["project"]["scripts"]
    assert declared["package_sha256"] == files
    assert declared["package_manifest_sha256"] == "dc43dbe89ed662025d6571f374a5b192d8b395943ba965cb1b49340b94981de9"
    paths = [
        declared_path,
        "docs/web-control-centre/evidence/ux-remediation/stage07/producer-core-receipt.md",
        "docs/web-control-centre/evidence/ux-remediation/stage07/producer-candidate2-receipt.md",
        "docs/web-control-centre/evidence/ux-remediation/stage07/producer-affected-receipt-v1.md",
        "docs/web-control-centre/evidence/ux-remediation/stage07/producer/candidate2-source-blob-proof.json",
        "src/nexus/management/static/app.js", "src/nexus/management/static/index.html",
    ]
    snapshot = {}
    for path in paths:
        raw = git("show", COMMIT + ":" + path)
        dest = ROOT / "frozen" / path
        if phase == "before":
            dest.parent.mkdir(parents=True, exist_ok=True)
            assert not dest.exists()
            dest.write_bytes(raw)
        assert dest.read_bytes() == raw
        snapshot[path] = sha(raw)
    proof_path = paths[4]
    assert snapshot[proof_path] == "98a586b79f76d4416211baf41923b5e8e1228a3213ac600333a46458a1c82786"
    if phase == "before":
        diff = git("diff", BASE, APP, "--", "src/nexus/management/static/app.js", "src/nexus/management/static/index.html")
        (ROOT / "frozen/diff.txt").write_bytes(diff)
    baseline = json.loads((ROOT.parent / "custody-before.json").read_text())
    for name, digest in baseline["harness_sha256"].items():
        assert sha((ROOT.parent / "qualified/scripts" / name).read_bytes()) == digest
    helper = json.loads((ROOT.parent / "supplemental-harness.json").read_text())
    for name, digest in helper["files"].items():
        assert sha((ROOT.parent / "qualified/scripts" / name).read_bytes()) == digest
    record = dict(application=APP, evidence=COMMIT, custody_commit=CUSTODY,
                  wheel_sha256=sha(wheel.read_bytes()), package_sha256=files, entrypoints=entries,
                  package_manifest_sha256=declared["package_manifest_sha256"], frozen_sha256=snapshot,
                  plan_sha256=sha((ROOT / "plan.md").read_bytes()))
    if phase in ("after", "after-final"):
        assert record == json.loads((ROOT / "custody-before.json").read_text())
    dest = ROOT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_text(json.dumps(record, indent=2) + "\n")
    print(sha(dest.read_bytes()))


if __name__ == "__main__":
    main()
