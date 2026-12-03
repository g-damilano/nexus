"""Bind the unchanged proof-aware create/edit oracle to Stage07 raw assets."""
from pathlib import Path

source = Path("G:/NexusQualification/qualify-stage06-combined-ui.py").read_text()
program = source.replace("stage06", "stage07").replace("Stage06", "Stage07").replace(
    "candidate1-custody.json", "candidate2-custody.json")
exec(compile(program, "qualify-stage06-combined-ui.py::stage07-bound", "exec"),
     {"__name__": "__main__"})
