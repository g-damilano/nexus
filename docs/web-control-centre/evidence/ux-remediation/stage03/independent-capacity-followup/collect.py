"""Allowlisted follow-up derivative; source/AST/hash checks, no target execution."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path("G:/NexusQualification/ux-stage03-v1")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage03-c914a")
STAGE = ROOT / "docs/web-control-centre/evidence/ux-remediation/stage03"
OUT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    old_source = PRIVATE / "frozen975/coordinator-before__scripts__management_ux_stage03_review_browser.py"
    old_tests = PRIVATE / "frozen975/coordinator-before__tests__test_management_ux_stage03_review.py"
    assert sha(old_source) == "04d9d1f7e2fc0143dd364874b0b3f990a9754a503d04e30cbb26cc9749128f4a"
    assert sha(old_tests) == "70371fa80d2ab007fc94579b219dea363fa06d68c6928d4d08f09a6775058b74"
    source = ROOT / "scripts/management_ux_stage03_review_browser.py"
    tests = ROOT / "tests/test_management_ux_stage03_review.py"
    assert sha(source) == "a6176fbb9e3c502bd2bc617e2b986e062876553421b077ef56e7b61ad56f1c9d"
    assert sha(tests) == "8dc9c7078d9530cf34566e3d711dd9dd4010446f25b44c42fa359dcbd7098341"
    functions = lambda path: {n.name: ast.dump(n, include_attributes=False)
                              for n in ast.parse(path.read_text(encoding="utf-8")).body
                              if isinstance(n, ast.FunctionDef)}
    before_tests, after_tests = functions(old_tests), functions(tests)
    assert all(after_tests.get(name) == value for name, value in before_tests.items())
    old_oracles, new_oracles = functions(old_source), functions(source)
    for name in ("exact_draft", "assess", "evaluate_case", "qualify"):
        assert old_oracles[name] == new_oracles[name]
    assert sha(STAGE / "independent-baseline/observations.json") == "03cfcce59e05c4a63deed834c875e4d28b43852dbef5d9d466ec67e0ed5435b6"
    custody = load(STAGE / "independent-baseline/custody-before.json")
    installed = Path("G:/NexusQualification/ux-stage02-runtime/candidate3-installed")
    assert all(sha(installed / name) == digest for name, digest in custody["package_sha256"].items())
    for name, digest in custody["shared_seams"].items():
        assert hashlib.sha256((ROOT / "scripts" / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digest
    result = {
        "scope": "Actual extracted JS canaries plus relevant baseline traces, not candidate replay",
        "old_source_sha256": sha(old_source), "old_tests_sha256": sha(old_tests),
        "new_source_sha256": sha(source), "new_tests_sha256": sha(tests),
        "all_original_test_functions_and_decorators_AST_equal": True,
        "original_test_functions": len(before_tests),
        "all_original_product_oracles_AST_equal": True,
        "all92_installed_and_shared_seams_unchanged_after": True,
        "original35_source_baseline_preserved": True,
        "canaries": {}, "repaired_source_baseline": {},
        "private_hashes": {},
    }
    cases = {
        "before": ("i00bjknu", "coordinator-before-JS-canary-private.log"),
        "after": ("nmkcp42p", "coordinator-after-JS-canary-private.log"),
        "navigation": ("3dayowrj", "coordinator-repaired-baseline-navigation-private.log"),
        "failed-save": ("ku9gm8uq", "coordinator-repaired-baseline-failed-save-private.log"),
        "conflict": ("bmaesgju", "coordinator-repaired-baseline-conflict-private.log"),
        "auth": ("ldv5q1ug", "coordinator-repaired-baseline-auth-private.log"),
    }
    for name, (suffix, log) in cases.items():
        directory = PRIVATE / "AppData/Temp/opencode" / ("nexus-diagnostics-browser-" + suffix)
        canary = name in ("before", "after")
        evidence = directory / ("independent-stage03-capacity.json" if canary else "independent-stage03.json")
        data, guard = load(evidence), load(directory / "report.json")
        assert guard["guard_events"] == [] and guard["blocked_page_requests"] == guard["page_errors"] == 0
        assert guard["asset_sha256"]["app.js"] == custody["assets"]["app.js"]
        assert guard["asset_sha256"]["index.html"] == custody["assets"]["index.html"]
        data["browser"] = guard["browser"]["product"]
        data["guard_events"] = []
        data["blocked_page_requests"] = data["page_errors"] = 0
        result["canaries" if canary else "repaired_source_baseline"][name] = data
        result["private_hashes"][name] = {
            "expected_observed": sha(evidence), "guard_report": sha(directory / "report.json"),
            "CLI": sha(PRIVATE / log)}
    values = [v for data in result["repaired_source_baseline"].values() for v in data["results"].values()]
    result["repaired_baseline_summary"] = {
        "named_cases": len(values), "pass": sum(v is True for v in values),
        "fail": sum(v is False for v in values), "not_run": sum(v is None for v in values)}
    result["cleanup_old_source_only"] = "No new cleanup execution; its PASS/NOT_RUN remain attributed to04d9 source."
    result["pure37_log_sha256"] = sha(PRIVATE / "coordinator-followup-pure-private.log")
    result["limits"] = "Canary exports booleans/hashes only; no ID/base/auth/body/console values. Baseline facts are synthetic allowed draft fields. No author candidate, network mutation canary, Docker or broad forensic claim."
    destination = OUT / "observations.json"
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Observations SHA256=" + sha(destination))
    print(json.dumps(result["repaired_baseline_summary"]))
    print("Original test functions AST-equal=" + str(len(before_tests)))


if __name__ == "__main__":
    main()
