"""Use the unchanged proof-aware installed create/edit and real zoom oracle."""
from pathlib import Path

source = Path("G:/NexusQualification/qualify-stage06-combined-ui.py").read_text()
old = "docs/web-control-centre/evidence/ux-remediation/stage06/candidate1-custody.json"
assert source.count(old) == 1
program = source.replace(old,
    "docs/web-control-centre/evidence/a01-candidate-v1/candidate1-custody.json")
program = program.replace("stage06", "a01").replace("Stage06", "A01")
exec(compile(program, "qualify-stage06-combined-ui::a01-bound", "exec"),
     {"__name__": "__main__"})
