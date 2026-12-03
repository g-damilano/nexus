"""Stage04 log-only continuity; reuse the qualified path-only stage03 parser."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw-log", type=Path, required=True)
    cli.add_argument("--baseline", type=Path, required=True)
    cli.add_argument("--parser", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    spec = importlib.util.spec_from_file_location("qualified_population_parser", args.parser)
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    parser.controls()
    raw = args.raw_log.read_bytes()
    text = raw.decode("utf-8")
    selected = parser.cases(text)
    counts = dict(Counter(row["outcome"] for row in selected))
    assert counts == {"PASSED": 2402, "FAILED": 1, "SKIPPED": 5}
    assert [r["nodeid"] for r in selected if r["outcome"] == "FAILED"] == [
        "tests/test_connection_executor.py::test_probe_egress_identity_binds_interface"]
    assert "1 failed, 2402 passed, 5 skipped, 4 deselected" in text
    assert re.search(r"collected 2412 items / 4 deselected / 2408 selected", text)
    assert [s for s in text.splitlines() if s.startswith("Offline guard blocked events:")] == [
        "Offline guard blocked events: []"]
    previous = json.loads(args.baseline.read_text(encoding="utf-8"))
    before = {parser.semantic(node) for node in previous["selected_nodeids"]}
    after = {parser.semantic(row["nodeid"]) for row in selected}
    assert len(before) == len(previous["selected_nodeids"]) == 2341
    assert len(after) == len(selected) == 2408
    assert not before - after
    added = sorted(after - before)
    additions = dict(Counter(node.partition("::")[0] for node in added))
    assert len(added) == 67 and additions == {
        "tests/test_management_endpoint_workspace.py": 34,
        "tests/test_management_ux_stage04_review.py": 28,
        "tests/test_management_launch_candidate_contract.py": 5,
    }
    old_outcomes = {parser.semantic(r["nodeid"]):r["outcome"] for r in previous["selected_cases"]}
    new_outcomes = {parser.semantic(r["nodeid"]):r["outcome"] for r in selected}
    assert all(new_outcomes[node] == outcome for node, outcome in old_outcomes.items())
    assert all(new_outcomes[node] == "PASSED" for node in added)
    report = {"source_commit": "839642739e0160d926ac09ce71938f2c775b69d4",
        "collected": 2412, "selected": 2408, "deselected": 4, "counts": counts,
        "selected_nodeids": [row["nodeid"] for row in selected], "selected_cases": selected,
        "prior_semantic_cases_retained": 2341, "added": added,
        "additions_by_module": additions, "removed_semantic_cases": [],
        "all_prior_outcomes_preserved": True,
        "raw_log_sha256": hashlib.sha256(raw).hexdigest(),
        "timestamp_aliases": [{"literal": node, "population_only_alias": parser.semantic(node)}
            for node in previous["selected_nodeids"] + [r["nodeid"] for r in selected]
            if parser.semantic(node) != node],
        "parser_reuse": "Stage03 path-only parser and controls; parameter escapes preserved. Only two established collection-time freshness IDs receive population-only aliases. No full test rerun.",
        "guard_events": [], "outcome": "PASS_SCOPED_WITH_UNCHANGED_KNOWN_FAILURE"}
    with args.output.open("x", encoding="utf-8", newline="\n") as file:
        file.write(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key:value for key,value in report.items()
                      if key not in {"selected_nodeids", "selected_cases", "added", "timestamp_aliases"}}, indent=2))
