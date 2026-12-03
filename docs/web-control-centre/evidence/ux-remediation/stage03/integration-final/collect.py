"""Reparse the retained stage03 regression log, never rerun tests."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


def cases(text):
    rows = []
    for match in re.finditer(
        r"^(?:(?:\.\.[/\\])+source[/\\])?(tests[/\\].*?) "
        r"(PASSED|FAILED|SKIPPED|XFAIL|XPASS)(?:\s|$)", text, re.M
    ):
        path, separator, parameter = match.group(1).partition("::")
        rows.append({"nodeid": path.replace("\\", "/") + separator + parameter,
                     "outcome": match.group(2)})
    if len(rows) != len({row["nodeid"] for row in rows}):
        raise ValueError("Duplicate test result.")
    return rows


def semantic(nodeid):
    return re.sub(
        r"^(tests/test_management_integration.py::"
        r"test_proof_context_and_freshness_remain_checked"
        r"\[(?:checked_at|expires_at)-)\d+\.\d+(-qualification_stale\])$",
        r"\1<COLLECTION_TIME>\2", nodeid)


def controls():
    escaped = r"test_one[auth-user-pass\n..\outside]"
    assert cases(r"..\..\source\tests\test_example.py::" + escaped + " PASSED [ 1%]") == [
        {"nodeid": "tests/test_example.py::" + escaped, "outcome": "PASSED"}]
    assert cases("tests/test_example.py::a PASSED\n") == [
        {"nodeid": "tests/test_example.py::a", "outcome": "PASSED"}]
    assert cases("warnings: tests/test_example.py::a PASSED\n") == []
    unrelated = "tests/test_other.py::test_time[123.456]"
    assert semantic(unrelated) == unrelated
    assert semantic("tests/test_management_integration.py::test_proof_context_and_freshness_remain_checked[checked_at-123.456-qualification_stale]") != unrelated
    try:
        cases("tests/test_example.py::a PASSED\ntests/test_example.py::a PASSED\n")
    except ValueError:
        pass
    else:
        raise AssertionError("Duplicate result accepted.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-log", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    controls()
    raw = args.raw_log.read_bytes()
    text = raw.decode("utf-8")
    selected = cases(text)
    counts = dict(Counter(row["outcome"] for row in selected))
    assert counts == {"PASSED": 2335, "FAILED": 1, "SKIPPED": 5}
    assert [r["nodeid"] for r in selected if r["outcome"] == "FAILED"] == [
        "tests/test_connection_executor.py::test_probe_egress_identity_binds_interface"]
    assert "1 failed, 2335 passed, 5 skipped, 4 deselected" in text
    assert re.search(r"collected 2345 items / 4 deselected / 2341 selected", text)
    assert [s for s in text.splitlines() if s.startswith("Offline guard blocked events:")] == [
        "Offline guard blocked events: []"]
    prior = json.loads(args.baseline.read_text(encoding="utf-8"))["selected_nodeids"]
    before = {semantic(node) for node in prior}
    after = {semantic(row["nodeid"]) for row in selected}
    assert len(before) == len(prior) == 2142 and len(after) == len(selected) == 2341
    assert not before - after
    added = sorted(after - before)
    assert len(added) == 199
    additions = dict(Counter(node.partition("::")[0] for node in added))
    assert additions == {
        "tests/test_management_workspace_zoom.py": 37,
        "tests/test_management_deployment_preflight.py": 32,
        "tests/test_management_container_mount_qualify.py": 18,
        "tests/test_management_workspace.py": 75,
        "tests/test_management_ux_stage03_review.py": 37,
    }
    report = {"source_commit": "04dd99d8d702e71376c9239fac75f25aa0060173",
        "collected": 2345, "selected": 2341, "deselected": 4, "counts": counts,
        "selected_nodeids": [row["nodeid"] for row in selected], "selected_cases": selected,
        "prior_semantic_cases_retained": 2142, "added": added, "additions_by_module": additions,
        "removed_semantic_cases": [], "raw_log_sha256": hashlib.sha256(raw).hexdigest(),
        "timestamp_aliases": [{"literal": node, "population_only_alias": semantic(node)}
            for node in prior + [row["nodeid"] for row in selected] if semantic(node) != node],
        "recorder_failures": "Original POSIX-only parser yielded zero cases. First repair incorrectly normalized parameter backslashes; its 97 apparent missing cases rejected. This parser changes only path before ::, preserves all parameter escapes, and aliases only the two preexisting collection-time freshness IDs. Both failed reports retained privately; no test rerun or assertion change.",
        "guard_events": [], "outcome": "PASS_SCOPED_WITH_UNCHANGED_KNOWN_FAILURE"}
    with args.output.open("x", encoding="utf-8") as file:
        file.write(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key:value for key,value in report.items()
                      if key not in {"selected_nodeids", "selected_cases", "added", "timestamp_aliases"}}, indent=2))
