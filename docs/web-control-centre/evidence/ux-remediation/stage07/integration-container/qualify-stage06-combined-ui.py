"""Reuse exact proof-aware Stage05 oracle on frozen Stage06 package."""
from pathlib import Path
import hashlib
import json

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
prior = json.loads((root / "docs/web-control-centre/evidence/ux-remediation/stage03/integration-container/qualification.json").read_text())
template_path = Path("G:/NexusQualification/qualify-stage03-combined-ui.py")
template = template_path.read_bytes()
assert hashlib.sha256(template).hexdigest() == prior["actual_ui_driver_sha256"]
helper = Path("G:/NexusQualification/management-stage05-container-ui.py")
published_helper = root / "docs/web-control-centre/evidence/ux-remediation/stage05/integration-container/management-stage05-container-ui.py"
assert helper.read_bytes() == published_helper.read_bytes()
program = template.decode()
old = 'helper = root / "scripts/management_container_ui_browser.py"'
assert program.count(old) == 1
program = program.replace(old, "helper = Path(" + repr(str(helper)) + ")")
custody = json.loads((root / "docs/web-control-centre/evidence/ux-remediation/stage06/candidate1-custody.json").read_text())
program = program.replace("6942e23f2a27c7d99889dfcdac2fe8dc1e15a0411bfd2a2d8333a2956dfe75ad",
    custody["package_sha256"]["nexus/management/static/app.js"])
program = program.replace("3c2195cb74b759e82c054ec07e1e68351466134ea986bff6308725b6474518e6",
    hashlib.sha256(helper.read_bytes()).hexdigest())
program = program.replace("stage03", "stage06").replace("Stage03", "Stage06")
exec(compile(program, str(template_path) + "::stage06-proof-bound", "exec"),
     {"__name__": "__main__"})
