"""Reuse the raw-Git full runner with the Stage06 immutable package manifest."""
from pathlib import Path

original = Path("G:/NexusQualification/run-stage05-final-full.py").read_text()
assert original.count("stage05") == 3
assert original.count("candidate5-custody.json") == 1
program = original.replace("stage05", "stage06").replace(
    "candidate5-custody.json", "candidate1-custody.json")
exec(compile(program, "run-stage05-final-full.py::stage06-bound", "exec"),
     {"__name__": "__main__"})
