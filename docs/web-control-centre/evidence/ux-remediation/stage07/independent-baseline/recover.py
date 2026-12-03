"""Recover only pinned468 Git objects; never read the author working tree."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = Path("G:/NexusQualification/ux-stage07-v1")
COMMIT = "4681c5fb735d1074554402190245174887d58490"
RUNTIME = Path("G:/NexusQualification/ux-stage06-runtime")
sha = lambda b: hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), "-c", "safe.directory=" + REPO.as_posix(),
                                   *args], stderr=subprocess.PIPE)


def write(name, raw):
    dest = ROOT / "frozen" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    assert not dest.exists()
    dest.write_bytes(raw)
    return sha(raw)


def main():
    phase = sys.argv[1]
    if phase == "helpers":
        name = "management_ux_stage03_review_browser.py"
        raw = git("show", COMMIT + ":scripts/" + name)
        dest = ROOT / "qualified/scripts" / name
        assert not dest.exists()
        dest.write_bytes(raw)
        (ROOT / "supplemental-harness.json").write_text(json.dumps(
            dict(commit=COMMIT, files={name: sha(raw)}), indent=2) + "\n")
        print(name, sha(raw))
        return
    if phase == "requirements":
        paths = ["AGENTS.md", "docs/web-control-centre/OPENCODE-GOAL.txt",
                 "docs/web-control-centre/OPENCODE-HANDOFF.md",
                 "docs/web-control-centre/design-system/README.md",
                 "docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md",
                 "docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json",
                 "docs/web-control-centre/round-17-runtime-diagnostics.md",
                 "docs/web-control-centre/round-18-durable-history.md",
                 "docs/web-control-centre/round-19-guided-history-recovery.md",
                 "docs/web-control-centre/round-20-archive-custody.md",
                 "docs/web-control-centre/ux-stage06-qualified-20261203.md"]
        hashes = {p: write(p, git("show", COMMIT + ":" + p)) for p in paths}
        (ROOT / "requirements-manifest.json").write_text(json.dumps(dict(commit=COMMIT, files=hashes), indent=2) + "\n")
        print("requirements frozen from " + COMMIT)
        return
    assert phase in ("before", "after")
    assert (ROOT / "oracle-freeze.md").is_file()
    wheel = RUNTIME / "candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha(wheel.read_bytes()) == "a81e88d03a54f4f79f2060f3093ec0e5f148f89db194e55c6e582e2148b4aae4"
    package = {}
    with zipfile.ZipFile(wheel) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92
        pertinent = {"nexus/management/" + n for n in (
            "diagnostics.py", "diagnostic_history.py", "history_recovery.py", "archive_custody.py",
            "server.py", "runtime_adapter.py", "static/app.js", "static/index.html")}
        for name in names:
            raw = git("show", COMMIT + ":src/" + name)
            assert raw == git("show", COMMIT + ":" + name) == z.read(name)
            assert raw == (RUNTIME / "candidate1-source/src" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-source" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-installed" / name).read_bytes()
            package[name] = sha(raw)
            if name in pertinent:
                if phase == "before":
                    write("src/" + name, raw)
                assert (ROOT / "frozen/src" / name).read_bytes() == raw
        ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        raw = z.read(ep)
        assert raw == (RUNTIME / "candidate1-installed" / ep).read_bytes()
        entries = dict(l.split(" = ", 1) for l in raw.decode().splitlines() if " = " in l)
        assert len(entries) == 5 and entries == tomllib.loads(git("show", COMMIT + ":pyproject.toml").decode())["project"]["scripts"]
    manifest = json.loads(git("show", COMMIT + ":docs/web-control-centre/evidence/ux-remediation/stage06/candidate1-custody.json"))
    assert manifest["package_sha256"] == package
    assert manifest["package_manifest_sha256"] == "48dc053ae213d462b872bdf73f9673d69587b81bf5702c75cae2b77ef148b31d"
    harness = {}
    for name in ("management_browser_smoke.py", "management_control_browser.py",
                 "management_diagnostics_browser.py", "management_history_browser.py",
                 "management_history_recovery_browser.py", "management_archive_custody_browser.py"):
        raw = git("show", COMMIT + ":scripts/" + name)
        if phase == "before":
            dest = ROOT / "qualified/scripts" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            assert not dest.exists()
            dest.write_bytes(raw)
        assert (ROOT / "qualified/scripts" / name).read_bytes() == raw
        harness[name] = sha(raw)
    record = dict(commit=COMMIT, wheel_sha256=sha(wheel.read_bytes()), package_sha256=package,
                  entrypoints=entries, harness_sha256=harness,
                  oracle_freeze_sha256=sha((ROOT / "oracle-freeze.md").read_bytes()),
                  package_manifest_sha256=manifest["package_manifest_sha256"])
    if phase == "after":
        assert record == json.loads((ROOT / "custody-before.json").read_text())
    dest = ROOT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_text(json.dumps(record, indent=2) + "\n")
    print(str(dest), sha(dest.read_bytes()))


if __name__ == "__main__":
    main()
