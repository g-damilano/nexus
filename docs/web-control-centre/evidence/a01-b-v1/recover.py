"""Pinned A01 prerequisite/source recovery. No working-tree or application writes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = "G:/NexusQualification/ux-stage07-v1"
APP = "c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4"
AUDIT = "8ce023481e83b3cf6a7c324f2f4d7e7a65be2004"
RUNTIME = Path("G:/NexusQualification/ux-stage07-runtime")
sha = lambda b: hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-C", REPO, "-c", "safe.directory=" + REPO, *args], stderr=subprocess.PIPE)


def save(path, raw):
    target = ROOT / "frozen" / path
    assert not target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)


def main():
    phase = sys.argv[1]
    if phase == "requirements":
        names = ("AGENTS.md", "docs/web-control-centre/OPENCODE-GOAL.txt",
                 "docs/web-control-centre/design-system/README.md",
                 "docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md")
        hashes = {}
        for path in names:
            raw = git("show", APP + ":" + path)
            save(path, raw)
            hashes[path] = sha(raw)
        path = "docs/web-control-centre/design-system/UX-VERIFICATION-AUDIT-20261203.md"
        raw = git("show", AUDIT + ":" + path)
        save(path, raw)
        hashes[path] = sha(raw)
        (ROOT / "requirements-manifest.json").write_text(json.dumps(dict(application=APP, audit=AUDIT, files=hashes), indent=2) + "\n")
        print("Pinned prerequisites recovered")
        return
    assert phase in ("before", "after")
    assert (ROOT / "oracle-freeze.md").is_file()
    wheel = RUNTIME / "candidate2-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha(wheel.read_bytes()) == "fdbcc1546440a78d846b463f6671e6bc934fae8f17ce2f457897db2a035fac5c"
    files = {}
    with zipfile.ZipFile(wheel) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92
        for name in names:
            raw = git("show", APP + ":src/" + name)
            assert raw == git("show", APP + ":" + name) == z.read(name)
            assert raw == (RUNTIME / "candidate2-source/src" / name).read_bytes()
            assert raw == (RUNTIME / "candidate2-source" / name).read_bytes()
            assert raw == (RUNTIME / "candidate2-installed" / name).read_bytes()
            files[name] = sha(raw)
            if phase == "before" and name in {"nexus/management/static/app.js", "nexus/management/static/index.html",
                                             "nexus/management/service_control.py", "nexus/management/server.py"}:
                save("src/" + name, raw)
        ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        raw = z.read(ep)
        assert raw == (RUNTIME / "candidate2-installed" / ep).read_bytes()
        entries = dict(l.split(" = ", 1) for l in raw.decode().splitlines() if " = " in l)
        assert len(entries) == 5
    scripts = ("management_browser_smoke.py", "management_control_browser.py", "management_diagnostics_browser.py",
               "management_composition_browser.py", "management_ux_stage02_review_browser.py",
               "management_ux_stage03_review_browser.py")
    hashes = {}
    for name in scripts:
        raw = git("show", APP + ":scripts/" + name)
        target = ROOT / "qualified/scripts" / name
        if phase == "before":
            assert not target.exists()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        assert target.read_bytes() == raw
        hashes[name] = sha(raw)
    record = dict(application=APP, wheel_sha256=sha(wheel.read_bytes()), package_sha256=files,
                  entrypoints=entries, qualified_scripts_sha256=hashes,
                  oracle_freeze_sha256=sha((ROOT / "oracle-freeze.md").read_bytes()))
    if phase == "after":
        assert record == json.loads((ROOT / "custody-before.json").read_text())
    target = ROOT / ("custody-" + phase + ".json")
    assert not target.exists()
    target.write_text(json.dumps(record, indent=2) + "\n")
    print(sha(target.read_bytes()))


if __name__ == "__main__":
    main()
