"""One exact-Git A01 full replay with all cache outside frozen source."""
from pathlib import Path

original = Path("G:/NexusQualification/run-stage05-final-full.py").read_text()
old = "docs/web-control-centre/evidence/ux-remediation/stage05/candidate5-custody.json"
assert original.count(old) == 1 and original.count("stage05") == 3
program = original.replace(old,
    "docs/web-control-centre/evidence/a01-candidate-v1/candidate1-custody.json")
program = program.replace("stage05", "a01")
needle = '"tests", "-o", "addopts=", "-v", "-ra", "--tb=short"]'
assert program.count(needle) == 1
program = program.replace(needle,
    '"tests", "-o", "addopts=", "-v", "-ra", "--tb=short", "-o", '
    '"cache_dir=" + str(stage / "pytest-cache")]')
exec(compile(program, "run-stage05-final-full::a01-bound-cache-isolated", "exec"),
     {"__name__": "__main__"})
