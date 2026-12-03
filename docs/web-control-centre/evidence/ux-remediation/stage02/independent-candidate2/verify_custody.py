"""Read-only immutable Git object / wheel custody. Never imports Nexus."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path("G:/NexusQualification/ux-stage02-v1")
SOURCE = Path("G:/NexusQualification/ux-stage02-runtime/candidate2-source")
INSTALLED = Path("G:/NexusQualification/ux-stage02-runtime/candidate2-installed")
WHEEL = Path("G:/NexusQualification/ux-stage02-runtime/candidate2-artifacts/nexus_router-0.1.0-py3-none-any.whl")
COMMIT = "96d46e83d53169b6dd3ce602a66800034837be66"
OUT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def committed(path):
    return subprocess.check_output(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "show", f"{COMMIT}:{path}"],
        cwd=ROOT,
    )


def verify():
    custody_path = "docs/web-control-centre/evidence/ux-remediation/stage02/producer-custody.json"
    receipt_path = "docs/web-control-centre/evidence/ux-remediation/stage02/producer-receipt.md"
    custody = json.loads(committed(custody_path))
    receipt = committed(receipt_path)
    assert b"candidate2" in receipt
    assert digest(WHEEL.read_bytes()) == "f38e6601575b73cc9ba8be593591d9b4e0035faf4990086eaa91d1f83814daff"
    manifest = {}
    with zipfile.ZipFile(WHEEL) as archive:
        assert archive.testzip() is None
        names = [n for n in archive.namelist() if n.startswith("nexus/") and not n.endswith("/")]
        assert len(names) == 92 and set(names) == set(custody["package_sha256"])
        for name in sorted(names):
            data = committed("src/" + name)
            assert committed(name) == data, ("committed mirror", name)
            assert (SOURCE / "src" / name).read_bytes() == data, ("artifact source", name)
            assert (SOURCE / name).read_bytes() == data, ("artifact mirror", name)
            assert archive.read(name) == data, ("wheel", name)
            assert (INSTALLED / name).read_bytes() == data, ("installed", name)
            manifest[name] = digest(data)
            assert manifest[name] == custody["package_sha256"][name]
        entry_name = next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entries = archive.read(entry_name)
        assert b"nexus-management = nexus.management.server:main" in entries
        assert (INSTALLED / entry_name).read_bytes() == entries
    canonical = {}
    for name in ("tokens.css", "components.css", "nexus-mark.svg", "icons.svg"):
        data = committed("docs/web-control-centre/design-system/" + name)
        assert data == (INSTALLED / "nexus/management/static" / name).read_bytes(), name
        assert data == (SOURCE / "docs/web-control-centre/design-system" / name).read_bytes(), name
        canonical[name] = digest(data)
    manifest_sha = digest(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode())
    assert manifest_sha == "fe65493a57998ca4dfec39ae2ffd1f5cccb6581c735356dc623555eb12da13ab"
    harnesses = {}
    for name in (
        "scripts/management_ux_stage02_review_browser.py",
        "scripts/management_diagnostics_browser.py",
        "scripts/management_control_browser.py",
        "scripts/management_browser_smoke.py",
        "tests/test_management_ux_stage02_review.py",
        "tests/test_management_ux_stage02_capacity_counterexamples.py",
    ):
        data = (ROOT / name).read_bytes()
        harnesses[name] = digest(data)
        if name in (
            "scripts/management_diagnostics_browser.py",
            "scripts/management_control_browser.py",
            "scripts/management_browser_smoke.py",
        ):
            assert data.replace(b"\r\n", b"\n") == committed(name), ("committed shared harness", name)
    assert harnesses["scripts/management_ux_stage02_review_browser.py"] == "92ed27c719e4db9cd2e10ececbb9e09744e28d543a72f4b3cc04520fd208eaa4"
    assert harnesses["tests/test_management_ux_stage02_capacity_counterexamples.py"] == "4465c7127fa0691513d7ac34b6d456185ed9132eced96f3a228a9f535af0b0ac"
    assert harnesses["tests/test_management_ux_stage02_review.py"] == "36e95d5da2ba430a91c1b4885c2a5c9acd608344c245732c991740eee023efc9"
    return {
        "source_commit": COMMIT,
        "artifact_source_scope": "2745 archive plus two normalized assets, not a complete 96d46 source/tests snapshot",
        "committed_source_root_artifact_source_root_wheel_installed_pairs": 92,
        "canonical_assets": canonical,
        "wheel_sha256": digest(WHEEL.read_bytes()),
        "manifest_sorted_compact_sha256": manifest_sha,
        "package_sha256": manifest,
        "working_harness_and_dependency_sha256": harnesses,
        "committed_producer_custody_sha256": digest(committed(custody_path)),
        "committed_producer_receipt_sha256": digest(receipt),
        "entrypoint": entries.decode(),
        "git_access": "Read-only git show immutable commit objects; no status/index/ref/checkout/fetch/write",
        "result": "PASS",
    }


if __name__ == "__main__":
    import sys
    destination = OUT / sys.argv[1]
    assert not destination.exists(), destination
    destination.write_text(json.dumps(verify(), indent=2), encoding="utf-8")
    print(destination)
