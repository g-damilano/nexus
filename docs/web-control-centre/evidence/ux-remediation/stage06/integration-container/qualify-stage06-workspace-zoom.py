"""Exact-owned Stage06 focused editor/import/accounts zoom binding."""
from pathlib import Path

template = Path("G:/NexusQualification/qualify-stage05-workspace-zoom.py").read_text()
assert template.count("stage02-combined-963aeb90ad1c") == 1
assert template.count('str(root / "scripts/management_workspace_zoom.py")') == 1
program = template.replace("stage02-combined-963aeb90ad1c", "stage02-combined-2e4996cd5025")
program = program.replace("stage05", "stage06").replace("Stage05", "Stage06").replace("18791", "18793")
program = program.replace("candidate5-custody.json", "candidate1-custody.json")
program = program.replace('str(root / "scripts/management_workspace_zoom.py")',
    '"G:/NexusQualification/management-stage06-workspace-zoom.py"')
program = program.replace('stage06-workspace-zoom', 'stage06-workspace-zoom-retry2')
program = program.replace('management-stage06-workspace-zoom-retry2.py', 'management-stage06-workspace-zoom.py')
program = program.replace('stage06-workspace-private.log', 'stage06-workspace-retry2-private.log')
exec(compile(program, "qualify-stage05-workspace-zoom.py::stage06-accounts", "exec"),
     {"__name__": "__main__"})
