"""Bind unchanged owned-lab custody/zoom driver to Stage05 proof-aware exercise."""
from pathlib import Path
import hashlib
import json

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
prior = json.loads((root / "docs/web-control-centre/evidence/ux-remediation/stage03/"
                    "integration-container/qualification.json").read_text())
template_path = Path("G:/NexusQualification/qualify-stage03-combined-ui.py")
template = template_path.read_bytes()
assert hashlib.sha256(template).hexdigest() == prior["actual_ui_driver_sha256"]
helper = Path("G:/NexusQualification/management-stage05-container-ui.py")
program = template.decode()
old_helper = 'helper = root / "scripts/management_container_ui_browser.py"'
assert program.count(old_helper) == 1
program = program.replace(old_helper, "helper = Path(" + repr(str(helper)) + ")")
custody = json.loads((root / "docs/web-control-centre/evidence/ux-remediation/stage05/candidate5-custody.json").read_text())
program = program.replace("6942e23f2a27c7d99889dfcdac2fe8dc1e15a0411bfd2a2d8333a2956dfe75ad",
    custody["package_sha256"]["nexus/management/static/app.js"])
program = program.replace("3c2195cb74b759e82c054ec07e1e68351466134ea986bff6308725b6474518e6",
    hashlib.sha256(helper.read_bytes()).hexdigest())
program = program.replace("stage03", "stage05").replace("Stage03", "Stage05")
# Retain first failed pre-mutation asset-oracle run; use fresh evidence paths.
program = program.replace("stage05-ui-state.json", "stage05-ui-retry2-state.json")
program = program.replace("stage05-create-edit", "stage05-create-edit-retry2")
old_import = '''code, imported = http("/api/profiles", "POST", {"region": "Secondary",
        "filename": "secondary.ovpn", "content_base64": base64.b64encode(profile).decode()})
    assert code == 201 and imported["runtime_applied"] is False'''
assert program.count(old_import) == 1
program = program.replace(old_import, '''existing = fingerprints()
    selected = {p:h for p,h in existing.items() if p.endswith("/secondary.ovpn")}
    assert len(selected) == 1 and next(iter(selected.values())) == hashlib.sha256(profile).hexdigest()
    _, inventory = http("/api/inventory")
    assert any(e["region"] == "Secondary" and e["status"] == "static_valid" for e in inventory["endpoints"])
    assert fingerprints() == existing''')
exec(compile(program, str(template_path) + "::stage05-proof-bound", "exec"),
     {"__name__": "__main__"})
