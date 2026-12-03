"""Freeze raw Stage07 Git source and execute the supported full population."""
from pathlib import Path

original = Path("G:/NexusQualification/run-stage05-final-full.py").read_text()
assert original.count("stage05") == 3
assert original.count("candidate5-custody.json") == 1
program = original.replace("stage05", "stage07").replace(
    "candidate5-custody.json", "candidate2-custody.json")
exec(compile(program, "run-stage05-final-full.py::stage07-bound", "exec"),
     {"__name__": "__main__"})
