"""Reuse the exact stage03 owned-lab driver with explicit stage04 bindings."""
from pathlib import Path
import hashlib
import json

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
prior = json.loads((root / "docs/web-control-centre/evidence/ux-remediation/stage03/"
                   "integration-container/qualification.json").read_text())
template_path = Path("G:/NexusQualification/qualify-stage03-combined-ui.py")
template = template_path.read_bytes()
assert hashlib.sha256(template).hexdigest() == prior["actual_ui_driver_sha256"]
helper = Path("G:/NexusQualification/management-stage04-container-ui.py")
helper_hash = hashlib.sha256(helper.read_bytes()).hexdigest()
program = template.decode()
old_helper = 'helper = root / "scripts/management_container_ui_browser.py"'
assert program.count(old_helper) == 1
assert program.count("6942e23f2a27c7d99889dfcdac2fe8dc1e15a0411bfd2a2d8333a2956dfe75ad") == 1
assert program.count("3c2195cb74b759e82c054ec07e1e68351466134ea986bff6308725b6474518e6") == 1
program = program.replace(old_helper, "helper = Path(" + repr(str(helper)) + ")")
program = program.replace("6942e23f2a27c7d99889dfcdac2fe8dc1e15a0411bfd2a2d8333a2956dfe75ad",
                          "19f4073ac111676c79543c95aef477adab415097d84c76ff8ef877f14c779c69")
program = program.replace("3c2195cb74b759e82c054ec07e1e68351466134ea986bff6308725b6474518e6",
                          helper_hash)
program = program.replace("stage03", "stage04").replace("Stage03", "Stage04")
exec(compile(program, str(template_path) + "::stage04-bound", "exec"),
     {"__name__": "__main__"})
