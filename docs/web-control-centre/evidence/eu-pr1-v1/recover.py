"""Immutable requirements/design/reviewed-core recovery; no UI candidate reads."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
DESIGN = "7ec1d787f461b6544750b001ac1c639f6335f762"
CORE = "954098bcf491e68b70cab5493152608186e69a1d"
paths = {
    "docs/web-control-centre/OPENCODE-GOAL.txt": DESIGN,
    "docs/web-control-centre/design-system/README.md": DESIGN,
    "docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md": DESIGN,
    "docs/web-control-centre/design-system/UX-VERIFICATION-AUDIT-20261203.md": DESIGN,
    "docs/web-control-centre/design-system/tokens.css": DESIGN,
    "docs/web-control-centre/design-system/components.css": DESIGN,
    "docs/web-control-centre/design-system/icons.svg": DESIGN,
    "docs/web-control-centre/design-system/nexus-mark.svg": DESIGN,
    "docs/web-control-centre/management-events-core-contract-v1.md": CORE,
    "src/nexus/management/events.py": CORE,
    "src/nexus/management/server.py": CORE,
    "scripts/safe_pytest.py": CORE,
}
records = {}
for path, commit in paths.items():
    raw = subprocess.check_output(["git", "-C", "G:/NexusQualification/ux-stage07-v1",
        "-c", "safe.directory=G:/NexusQualification/ux-stage07-v1", "show",
        commit + ":" + path], stderr=subprocess.PIPE)
    target = ROOT / "frozen" / path
    assert not target.exists(), path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    records[path] = dict(commit=commit, sha256=hashlib.sha256(raw).hexdigest())
target = ROOT / "prerequisites.json"
assert not target.exists()
target.write_text(json.dumps(dict(files=records, UI_candidate_inspected=False,
                                  product_or_browser_execution=False), indent=2) + "\n")
print(hashlib.sha256(target.read_bytes()).hexdigest())
