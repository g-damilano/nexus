"""Bind the existing exact-Git full runner to the A05 package manifest."""
from pathlib import Path

original = Path("G:/NexusQualification/run-stage05-final-full.py").read_text()
assert original.count("stage05") == 3
old = "docs/web-control-centre/evidence/ux-remediation/stage05/candidate5-custody.json"
assert original.count(old) == 1
program = original.replace(old,
    "docs/web-control-centre/evidence/egress-binding-truth-v1/candidate1-custody.json")
program = program.replace("stage05", "egress-truth")
exec(compile(program, "run-stage05-final-full::egress-truth-bound", "exec"),
     {"__name__": "__main__"})
