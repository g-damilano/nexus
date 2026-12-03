"""Reuse strict log-only continuity against the exact Stage05 population."""
from pathlib import Path

template = Path("G:/NexusQualification/collect-stage05-final-population.py").read_text()
program = template.replace("stage04/integration-final/population.json",
                           "stage05/integration-final/population.json")
program = program.replace('{"PASSED": 2475, "FAILED": 1, "SKIPPED": 5}',
                          '{"PASSED": 2493, "FAILED": 1, "SKIPPED": 5}')
program = program.replace("1 failed, 2475 passed", "1 failed, 2493 passed")
program = program.replace("collected 2485 items / 4 deselected / 2481 selected",
                          "collected 2503 items / 4 deselected / 2499 selected")
program = program.replace('== 2408', '== 2481').replace('== 2481\nassert not', '== 2499\nassert not')
program = program.replace('== 2481\nadded', '== 2499\nadded')
old = '''assert len(added) == 73 and additions == {
    "tests/test_management_conflict_workspace.py": 32,
    "tests/test_management_ux_stage05_review.py": 13,
    "tests/test_management_owned_candidate_contract.py": 5,
    "tests/test_first_access_contract.py": 23,
}, additions'''
assert program.count(old) == 1
program = program.replace(old, '''assert len(added) == 18 and additions == {
    "tests/test_management_library_workspace.py": 16,
    "tests/test_first_access_contract.py": 2,
}, additions''')
program = program.replace('"collected": 2485, "selected": 2481', '"collected": 2503, "selected": 2499')
program = program.replace('"prior_semantic_cases_retained": 2408', '"prior_semantic_cases_retained": 2481')
exec(compile(program, "collect-stage05-final-population.py::stage06-bound", "exec"),
     {"__name__": "__main__"})
