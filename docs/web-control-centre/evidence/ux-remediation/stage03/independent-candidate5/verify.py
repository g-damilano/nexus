"""Read-only immutable candidate5 source/wheel/installed custody; no Nexus import."""
import hashlib
import json
from pathlib import Path
import subprocess
import tomllib
import zipfile

ROOT = Path("G:/NexusQualification/ux-stage03-v1")
RUNTIME = Path("G:/NexusQualification/ux-stage03-runtime")
COMMIT = "ca37105942d70417f7f9653f885757679f57355b"
OUT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def committed(path):
    return subprocess.check_output([
        "git", "-c", f"safe.directory={ROOT.as_posix()}", "show", f"{COMMIT}:{path}"], cwd=ROOT)


def verify():
    source, installed = RUNTIME / "candidate5-source", RUNTIME / "candidate5-installed"
    wheel = RUNTIME / "candidate5-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert digest(wheel.read_bytes()) == "5007302b6f8e91c5d9acc3af0a7c347799a2f6f265536c175b37f2dc32afbc1b"
    prefix = "docs/web-control-centre/evidence/ux-remediation/stage03/"
    custody = json.loads(committed(prefix + "candidate5-custody.json"))
    receipt = committed(prefix + "producer-receipt.md")
    manifest = {}
    with zipfile.ZipFile(wheel) as archive:
        assert archive.testzip() is None
        names = [n for n in archive.namelist() if n.startswith("nexus/") and not n.endswith("/")]
        assert len(names) == 92 and set(names) == set(custody["package_sha256"])
        for name in sorted(names):
            raw = committed("src/" + name)
            assert committed(name) == raw == (source / "src" / name).read_bytes()
            assert (source / name).read_bytes() == raw == archive.read(name) == (installed / name).read_bytes()
            manifest[name] = digest(raw)
            assert manifest[name] == custody["package_sha256"][name]
        entry_name = next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entries = archive.read(entry_name)
        assert entries == (installed / entry_name).read_bytes()
        parsed = dict(line.split(" = ", 1) for line in entries.decode().splitlines() if " = " in line)
        assert parsed == tomllib.loads(committed("pyproject.toml").decode())["project"]["scripts"]
        assert parsed["nexus-management"] == "nexus.management.bootstrap:main"
    canonical = {}
    for name in ("tokens.css", "components.css", "nexus-mark.svg", "icons.svg"):
        raw = committed("docs/web-control-centre/design-system/" + name)
        assert raw == (installed / "nexus/management/static" / name).read_bytes()
        canonical[name] = digest(raw)
    sha = digest(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode())
    assert sha == "148567999b0b4673d11226d612df4723bc2ef57d195568705be80fa2999a3aa4"
    seams = {}
    for name in ("management_control_browser.py", "management_diagnostics_browser.py", "management_browser_smoke.py"):
        raw = committed("scripts/" + name)
        working = (ROOT / "scripts" / name).read_bytes()
        assert working.replace(b"\r\n", b"\n") == raw
        seams[name] = {"working": digest(working), "committed": digest(raw)}
    owned = {name: digest((ROOT / name).read_bytes()) for name in (
        "scripts/management_ux_stage03_review_browser.py", "tests/test_management_ux_stage03_review.py")}
    return dict(result="PASS", commit=COMMIT, package_files=92, package_sha256=manifest,
                manifest_sha256=sha, canonical=canonical, wheel_sha256=digest(wheel.read_bytes()),
                entrypoints=parsed, entrypoints_sha256=digest(entries), shared_seams=seams,
                owned=owned, committed_receipt_sha256=digest(receipt),
                source_snapshot_limit="Build snapshot is not full later producer/reviewer tree; package bytes individually match committed source.")


if __name__ == "__main__":
    import sys
    destination = OUT / sys.argv[1]
    assert not destination.exists()
    destination.write_text(json.dumps(verify(), indent=2), encoding="utf-8")
    print(destination)
