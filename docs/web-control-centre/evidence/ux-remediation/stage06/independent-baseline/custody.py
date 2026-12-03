"""Immutable Stage05 baseline and qualified harness snapshots for Stage06 review."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import zipfile

REPO = Path("G:/NexusQualification/ux-stage06-v1")
ROOT = Path("G:/NexusQualification/ux-stage06-independent-v1")
A0 = "a2bf7131b14e4ef0156f4db7af5561e517b4713f"
INSTALLED = Path("G:/NexusQualification/ux-stage05-runtime/candidate5-installed")
SOURCE = Path("G:/NexusQualification/ux-stage05-runtime/candidate5-source")
WHEEL = Path("G:/NexusQualification/ux-stage05-runtime/candidate5-artifacts/nexus_router-0.1.0-py3-none-any.whl")
sha = lambda b: hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-c", "safe.directory=" + REPO.as_posix(), *args], cwd=REPO)


def main():
    phase = sys.argv[1]
    assert phase in ("before", "after")
    assert sha(WHEEL.read_bytes()) == "4cbb57d4323fc25132ac5fdcf60507eec37ef7be8fcd1702ba3bf4ff38416a64"
    pairs = {}
    with zipfile.ZipFile(WHEEL) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92
        for name in names:
            raw = git("show", A0 + ":src/" + name)
            assert raw == git("show", A0 + ":" + name) == z.read(name) == (INSTALLED / name).read_bytes()
            assert raw == (SOURCE / "src" / name).read_bytes() == (SOURCE / name).read_bytes()
            pairs[name] = sha(raw)
            if phase == "before" and (name.endswith(("/app.js", "/index.html", "/accounts.py", "/server.py", "/profile_import.py"))):
                p = ROOT / "immutable" / name
                p.parent.mkdir(parents=True, exist_ok=True)
                assert not p.exists()
                p.write_bytes(raw)
        ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entry = z.read(ep)
        assert entry == (INSTALLED / ep).read_bytes()
        entries = dict(line.split(" = ", 1) for line in entry.decode().splitlines() if " = " in line)
        assert len(entries) == 5 and entries == tomllib.loads(git("show", A0 + ":pyproject.toml").decode())["project"]["scripts"]
    declared = json.loads(git("show", A0 + ":docs/web-control-centre/evidence/ux-remediation/stage05/candidate5-custody.json"))
    assert declared["package_sha256"] == pairs and declared["package_manifest_sha256"] == "1fd21357e0b608c8a6d6906362e367977ae60c7e00f0c4cecce8971252c8ec69"
    harness = {}
    for name in ("management_browser_smoke.py", "management_control_browser.py", "management_diagnostics_browser.py",
                 "management_accounts_browser.py", "management_ux_stage03_review_browser.py",
                 "management_ux_stage04_review_browser.py", "management_ux_stage05_review_browser.py"):
        raw = git("show", A0 + ":scripts/" + name)
        dest = ROOT / "qualified/scripts" / name
        if phase == "before":
            dest.parent.mkdir(parents=True, exist_ok=True)
            assert not dest.exists()
            dest.write_bytes(raw)
        assert dest.read_bytes() == raw
        harness[name] = sha(raw)
    for name in ("docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json",
                 "docs/web-control-centre/ux-stage05-qualified-20261203.md"):
        raw = git("show", A0 + ":" + name)
        dest = ROOT / "immutable" / Path(name).name
        if phase == "before":
            assert not dest.exists()
            dest.write_bytes(raw)
        assert dest.read_bytes() == raw
    result = dict(baseline=A0, wheel_sha256=sha(WHEEL.read_bytes()), package_sha256=pairs,
                  entrypoints=entries, harness_sha256=harness,
                  preparation_sha256=sha((ROOT / "independent-preparation.md").read_bytes()))
    if phase == "after":
        assert result == json.loads((ROOT / "custody-before.json").read_text())
    dest = ROOT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(str(dest), sha(dest.read_bytes()))


if __name__ == "__main__":
    main()
