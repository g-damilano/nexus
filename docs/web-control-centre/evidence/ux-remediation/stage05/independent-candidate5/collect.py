"""Composite bounded review: retain candidate4 cohort; add only affected candidate5."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path("G:/NexusQualification/ux-stage05-v1")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage05-v1")
OUT = Path(__file__).parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text())


def main():
    custody = load(OUT / "custody-before.json")
    assert custody == load(OUT / "custody-after.json")
    assert custody["changed_package_paths_from_candidate4"] == ["nexus/management/configuration.py"]
    prior = load(OUT.parent / "independent-candidate4/observations.json")
    assert sha(OUT.parent / "independent-candidate4/observations.json") == "c9410a4d75bdefde1c004750857f7017306d5f3cc7c42096b16ce00f100791ee"
    source = ROOT / "scripts/management_ux_stage05_review_browser.py"
    assert sha(source) == "41ff1b27a5720e6e77a55937122e629556d83756ad929cd308a110cff9784379"
    result = dict(candidate=custody["commit"], status="PASS_SCOPED_COMPOSITE_C4_UNAFFECTED_C5_AFFECTED",
        source_sha256=sha(source), tests_sha256=sha(ROOT / "tests/test_management_ux_stage05_review.py"),
        custody_before_after_sha256=sha(OUT / "custody-before.json"),
        candidate4_evidence_sha256=sha(OUT.parent / "independent-candidate4/observations.json"),
        affected_runs={})
    for mode, suffix in (("mismatch", "qq_thuer"), ("unreadable", "lqpnnrgu"), ("unchanged-io", "nv9rn2mv")):
        d = PRIVATE / "AppData/Temp/opencode" / ("nexus-diagnostics-browser-" + suffix)
        data, guard = load(d / "independent-stage05-replace.json"), load(d / "report.json")
        assert data["result"] == "PASS" and all(v is True for v in data["facts"].values())
        assert data["in_failure"]["no_identity_mint"] is True
        assert data["in_failure"]["token_map_unchanged"] is True
        assert guard["guard_events"] == [] and guard["page_errors"] == guard["blocked_page_requests"] == 0
        assert all(custody["package_sha256"]["nexus/management/static/" + n] == h
                   for n, h in guard["asset_sha256"].items())
        if mode == "mismatch":
            assert data["facts"]["unchanged_parent_oracle_actual"] is True
        result["affected_runs"][mode] = dict(evidence=data, guard=guard,
            evidence_sha256=sha(d / "independent-stage05-replace.json"),
            guard_sha256=sha(d / "report.json"),
            CLI_sha256=sha(PRIVATE / "candidate5" / ("affected-replace-" + mode + "-private.log")))
    # Only dispatch and added affected function differ; preserve prior controls.
    old = ast.parse((PRIVATE / "candidate5/candidate4-sampler.py").read_text())
    new = ast.parse(source.read_text())
    funcs = lambda tree: {n.name: ast.dump(n, include_attributes=False) for n in tree.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    assert all(funcs(new)[n] == v for n, v in funcs(old).items() if n != "exercise")
    result["candidate4_functions_fixtures_and_oracles_preserved_except_dispatch"] = True
    assert result["tests_sha256"] == "fb6f8b14ab1ad58bb3a933fd27114cd7e2108328a1c96ee41f1fa4ea6b7bfe7d"
    oracle = PRIVATE / "candidate5/original_replace_oracle.py"
    result["unchanged_parent_oracle_sha256"] = sha(oracle)
    assert sha(oracle) == "6aa1704f8bf250986bfc21ac1d9bad427d297a52a66b4a5917a43325d3d50ba9"
    result["original_oracle_invocation"] = "Original function/body called unchanged with real installed ConfigurationStore, own actual G tmp_path and pytest.MonkeyPatch within guarded browser fixture. Not a separate pytest collection/pass total or Python JS model."
    result["named_disposition"] = {
        n: ("PASS_SCOPED_C4_GUARDS_PLUS_C5_REPLACEMENT_REPAIR" if n == "identity_second_race"
            else "PASS_C4_UNAFFECTED_COHORT_INHERITED_BY_EXACT_DELTA_REVIEW")
        for n in prior["named_cases"]
    }
    assert len(result["named_disposition"]) == 8
    result["summary"] = dict(candidate5_browser_runs=3, candidate4_browser_runs_retained_not_repeated=9,
        original_named_oracles=8, composite_scoped_pass=8, observed_identity_gap="CLOSED_IN_TESTED_SCOPE",
        not_claimed="No candidate5 nine-scenario/full/1194/Docker/zoom execution; parent final qualification pending")
    result["privacy"] = "Synthetic proof/body/CAS/allowlisted state and failure-phase booleans only. No account/key/config bytes or private host logs."
    dest = OUT / "observations.json"
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print("Observations_SHA256=" + sha(dest))
    print(json.dumps(result["summary"]))


if __name__ == "__main__":
    main()
