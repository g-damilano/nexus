"""Log-only continuity: preserve all stage04 cases/outcomes and exact additions."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--stage", required=True, type=Path)
args = cli.parse_args()
root = Path("G:/NexusQualification/integrate-ux-docker-v1")
parser_path = root / "docs/web-control-centre/evidence/ux-remediation/stage03/integration-final/collect.py"
spec = importlib.util.spec_from_file_location("qualified_population_parser", parser_path)
parser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parser)
parser.controls()
raw = (args.stage / "raw-full.log").read_bytes()
text = raw.decode("utf-8")
selected = parser.cases(text)
counts = dict(Counter(row["outcome"] for row in selected))
assert counts == {"PASSED": 2475, "FAILED": 1, "SKIPPED": 5}, counts
assert [r["nodeid"] for r in selected if r["outcome"] == "FAILED"] == [
    "tests/test_connection_executor.py::test_probe_egress_identity_binds_interface"]
assert "1 failed, 2475 passed, 5 skipped, 4 deselected" in text
assert re.search(r"collected 2485 items / 4 deselected / 2481 selected", text)
assert [s for s in text.splitlines() if s.startswith("Offline guard blocked events:")] == [
    "Offline guard blocked events: []"]
previous = json.loads((root / "docs/web-control-centre/evidence/ux-remediation/stage04/integration-final/population.json").read_text())
before = {parser.semantic(node) for node in previous["selected_nodeids"]}
after = {parser.semantic(row["nodeid"]) for row in selected}
assert len(before) == len(previous["selected_nodeids"]) == 2408
assert len(after) == len(selected) == 2481
assert not before - after
added = sorted(after - before)
additions = dict(Counter(node.partition("::")[0] for node in added))
assert len(added) == 73 and additions == {
    "tests/test_management_conflict_workspace.py": 32,
    "tests/test_management_ux_stage05_review.py": 13,
    "tests/test_management_owned_candidate_contract.py": 5,
    "tests/test_first_access_contract.py": 23,
}, additions
old_outcomes = {parser.semantic(r["nodeid"]): r["outcome"] for r in previous["selected_cases"]}
new_outcomes = {parser.semantic(r["nodeid"]): r["outcome"] for r in selected}
assert all(new_outcomes[node] == outcome for node, outcome in old_outcomes.items())
assert all(new_outcomes[node] == "PASSED" for node in added)
execution = json.loads((args.stage / "execution.json").read_text())
report = {
    "source_commit": execution["source_commit"], "collected": 2485, "selected": 2481,
    "deselected": 4, "counts": counts,
    "selected_nodeids": [r["nodeid"] for r in selected], "selected_cases": selected,
    "prior_semantic_cases_retained": 2408, "added": added, "additions_by_module": additions,
    "removed_semantic_cases": [], "all_prior_outcomes_preserved": True,
    "raw_log_sha256": hashlib.sha256(raw).hexdigest(),
    "timestamp_aliases": [{"literal": n, "population_only_alias": parser.semantic(n)}
        for n in previous["selected_nodeids"] + [r["nodeid"] for r in selected]
        if parser.semantic(n) != n],
    "parser_reuse": "Stage03 path-only parser/controls; parameter escapes unchanged, only two established collection-time timestamp aliases.",
    "guard_events": [], "outcome": "PASS_SCOPED_WITH_UNCHANGED_KNOWN_FAILURE",
}
with (args.stage / "population.json").open("x", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(report, indent=2) + "\n")
print(json.dumps({k: v for k, v in report.items()
    if k not in {"selected_nodeids", "selected_cases", "added", "timestamp_aliases"}}, indent=2))
