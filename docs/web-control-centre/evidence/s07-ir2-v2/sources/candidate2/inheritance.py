"""Source-bind unchanged old boundary populations; execute NONE of those suites."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
APP = "c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4"
BASE = "4681c5fb735d1074554402190245174887d58490"
REPO = "G:/NexusQualification/ux-stage07-v1"
paths = (
    "scripts/management_diagnostics_browser.py", "scripts/management_history_browser.py",
    "scripts/management_history_recovery_browser.py", "scripts/management_archive_custody_browser.py",
    "scripts/management_history_process.py", "tests/test_history_process.py", "tests/test_history_process_review.py",
    "docs/web-control-centre/round-21-process-custody.md",
)


def git(*args):
    return subprocess.check_output(["git", "-C", REPO, "-c", "safe.directory=" + REPO, *args], stderr=subprocess.PIPE)


proof = json.loads((ROOT / "frozen/docs/web-control-centre/evidence/ux-remediation/stage07/producer/candidate2-source-blob-proof.json").read_text())
data = {}
for name in paths:
    raw = git("show", APP + ":" + name)
    assert raw == git("show", BASE + ":" + name)
    assert hashlib.sha256(raw).hexdigest() == proof["files"][name]["sha256"]
    data[name] = dict(sha256=hashlib.sha256(raw).hexdigest(), git_blob=proof["files"][name]["git_blob"])
record = dict(unchanged_boundaries=data,
              execution="NOT newly executed. Original6 process and original15 archive/recovery scopes retain their original authorship/cohorts; producer canonical2 affected15 is reported separately from independent small matrix.",
              actual_restart="Current independent foreign-restart task is fresh server/runtime objects in one Python process, not an OS-process crash.",
              inherited_coverage="Raw-identical backend and original script protocol assertions preserve unmodified inode/custody/uncertain-removal/process boundaries; not a new claim of independent full15/6 replay.")
dest = ROOT / "inherited-boundaries.json"
assert not dest.exists()
dest.write_text(json.dumps(record, indent=2) + "\n")
print(hashlib.sha256(dest.read_bytes()).hexdigest())
