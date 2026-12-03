"""Candidate4 unaffected actual branches, never erase parent identity HOLD."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path("G:/NexusQualification/ux-stage05-v1")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage05-v1")
OUT = Path(__file__).parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text())


def main():
    custody = load(OUT / "custody-before.json")
    assert custody == load(OUT / "custody-after.json")
    runs = {
        "final-safety": "rq8r_1jk", "final-compare": "xy0qtzr7", "final-identity": "pkxwpyhe",
        "final-second-race": "7cmzhddr", "final-lost-match": "j_2xz_lj",
        "final-lost-different": "cs_s_4bf", "final-lost-unreadable": "0nq3ok4c",
        "final-confirmed": "g5gkhwx1", "final-auth": "0ezs5r02",
    }
    source = ROOT / "scripts/management_ux_stage05_review_browser.py"
    assert sha(source) == "6ed1628bb36248c5015961d9629cade5e9ad46a7f86a30ede1fe4d3898340d0a"
    result = dict(candidate=custody["commit"], status="OVERALL_HOLD_PARENT_REPLACE_OBSERVATION_DEFECT",
        source_sha256=sha(source), tests_sha256=sha(ROOT / "tests/test_management_ux_stage05_review.py"),
        custody_before_after_sha256=sha(OUT / "custody-before.json"), runs={}, named_cases={})
    for case, suffix in runs.items():
        d = PRIVATE / "AppData/Temp/opencode" / ("nexus-diagnostics-browser-" + suffix)
        filename = "independent-stage05-final-compare.json" if case == "final-compare" else "independent-stage05-final.json"
        data, guard = load(d / filename), load(d / "report.json")
        assert guard["guard_events"] == [] and guard["page_errors"] == guard["blocked_page_requests"] == 0
        assert all(custody["package_sha256"]["nexus/management/static/" + n] == h
                   for n, h in guard["asset_sha256"].items())
        if case == "final-compare":
            assert all(v is True for v in data["facts"].values())
            # Inner legacy experiment title is not final qualification authority.
            result["named_cases"]["explicit_review_CAS"] = "PASS_CANDIDATE4_UNAFFECTED_SCOPE"
        else:
            for name, value in data["results"].items():
                assert value is True or case == "final-identity" and value is None
                if name in ("second_race_semantics", "identity_second_race"):
                    continue
                if name in result["named_cases"]:
                    assert result["named_cases"][name] == "PASS_CANDIDATE4_UNAFFECTED_SCOPE"
                result["named_cases"][name] = "PASS_CANDIDATE4_UNAFFECTED_SCOPE"
            protocols = data["protocols"]
            assert protocols
            assert all(p["protocol"] == "incarnation-v1" or
                       case == "final-identity" and p["method"] == "GET" and p["protocol"] is None
                       for p in protocols)
        result["runs"][case] = dict(evidence=data, guard=guard,
            evidence_sha256=sha(d / filename), guard_sha256=sha(d / "report.json"),
            CLI_sha256=sha(PRIVATE / "candidate4" / (case + "-private.log")))
    identity = result["runs"]["final-identity"]["evidence"]["facts"]["identity_second_race"]
    assert all(v is True for v in identity["critical_server_checks"].values())
    assert result["runs"]["final-second-race"]["evidence"]["results"]["second_race_semantics"] is True
    result["named_cases"]["identity_second_race"] = "HOLD_PARENT_REPLACE_OBSERVATION_DEFECT"
    assert len(result["named_cases"]) == 8
    result["summary"] = dict(PASS_UNAFFECTED=7, HOLD=1, executed_browser_scenarios=9,
                            overall="HOLD; not eight-case qualification")
    # Preserve old11 tests without rerunning them;13 collected, only new2 executed.
    before = ast.parse((PRIVATE / "candidate4/before-tests.py").read_text())
    after = ast.parse((ROOT / "tests/test_management_ux_stage05_review.py").read_text())
    funcs = lambda tree: {n.name: ast.dump(n, include_attributes=False) for n in tree.body if isinstance(n, ast.FunctionDef)}
    assert all(funcs(after)[n] == v for n, v in funcs(before).items())
    result["original11_test_function_and_decorator_AST_preserved"] = True
    initial_rules = ast.parse((PRIVATE / "candidate4/before-reviewer.py").read_text())
    current = ast.parse(source.read_text())
    assigns = lambda tree: {n.targets[0].id: ast.dump(n, include_attributes=False)
        for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    assert assigns(initial_rules)["RULES"] == assigns(current)["RULES"]
    result["original_eight_RULES_preserved"] = True
    # Source shape preservation plus actual unversioned GET no-metadata check.
    def method(path, name):
        tree = ast.parse(path.read_text())
        return ast.dump(next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name),
                        include_attributes=False)
    assert method(PRIVATE / "configuration.py", "_snapshot") == method(PRIVATE / "candidate4/configuration.py", "_snapshot")
    result["default_snapshot_AST_identical_to_A0"] = True
    result["pure_additions_log_sha256"] = sha(PRIVATE / "candidate4/pure-additions-private.log")
    result["parent_oracle_sha256"] = sha(Path("G:/NexusQualification/stage05-replace-observation-v1/test_replace_observation.py"))
    result["parent_result_attribution"] = "Parent executed1fail/1.06s/zero audit events; not reviewer replay. _replace observed changed bytes then restore resurrects old proof. No candidate5 evidence inferred."
    dest = OUT / "observations.json"
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print("Observations_SHA256=" + sha(dest))
    print(json.dumps(result["summary"]))


if __name__ == "__main__":
    main()
