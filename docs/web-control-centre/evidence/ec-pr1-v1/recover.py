"""Immutable public prerequisite recovery only; no candidate/worktree reads."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
PINS = ("7ec1d787f461b6544750b001ac1c639f6335f762", "4b0183c39d9dc1e8c6d40e62aa6d8a039cd51bb6")
paths = (
    "docs/web-control-centre/OPENCODE-GOAL.txt",
    "docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md",
    "docs/web-control-centre/design-system/UX-VERIFICATION-AUDIT-20261203.md",
    "src/nexus/management/server.py",
    "src/nexus/management/bootstrap.py",
    "src/nexus/management/diagnostic_history.py",
    "src/nexus/management/history_recovery.py",
    "src/nexus/management/service_control.py",
    "tests/test_management_server.py",
    "tests/test_management_security_review.py",
    "tests/test_management_service_control_http.py",
    "scripts/safe_pytest.py",
)
records = {}
for path in paths:
    versions = [subprocess.check_output(["git", "-C", "G:/NexusQualification/ux-stage07-v1", "-c",
        "safe.directory=G:/NexusQualification/ux-stage07-v1", "show", pin + ":" + path],
        stderr=subprocess.PIPE) for pin in PINS]
    assert versions[0] == versions[1], "prerequisite changed between named immutable pins: " + path
    target = ROOT / "frozen" / path
    assert not target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(versions[0])
    records[path] = dict(sha256=hashlib.sha256(versions[0]).hexdigest(), identical_at_both_pins=True)
target = ROOT / "prerequisites.json"
assert not target.exists()
target.write_text(json.dumps(dict(pins=PINS, files=records, candidate_inspected=False), indent=2) + "\n")
print(hashlib.sha256(target.read_bytes()).hexdigest())
