"""Allowlisted independent candidate5 replay/custody derivative."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path("G:/NexusQualification/ux-stage03-v1")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage03-c914a")
OUT = Path(__file__).resolve().parent
RUNS = {
    "navigation": ("3kawjsl1", "candidate5-visible-resume-navigation-private.log"),
    "failed-save": ("ty64jict", "candidate5-unchanged-retry-failed-save-private.log"),
    "conflict": ("n3g1xkc3", "candidate5-first-conflict-private.log"),
    "auth": ("yg7_s45u", "candidate5-first-auth-private.log"),
    "cleanup": ("vo_u5qur", "candidate5-first-cleanup-private.log"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    before, after = load(OUT / "custody-before.json"), load(OUT / "custody-after.json")
    assert {k: v for k, v in before.items() if k != "owned"} == {
        k: v for k, v in after.items() if k != "owned"}
    old = PRIVATE / "frozen975/coordinator-after__scripts__management_ux_stage03_review_browser.py"
    current = ROOT / "scripts/management_ux_stage03_review_browser.py"
    assert sha(old) == "a6176fbb9e3c502bd2bc617e2b986e062876553421b077ef56e7b61ad56f1c9d"
    assert sha(current) == "27c2656ed72be7410e04eb70f2201ebab0538fa653fea4dbd094888943b3668a"
    assert sha(ROOT / "tests/test_management_ux_stage03_review.py") == "8dc9c7078d9530cf34566e3d711dd9dd4010446f25b44c42fa359dcbd7098341"
    def nodes(path):
        return {n.name: ast.dump(n, include_attributes=False)
                for n in ast.parse(path.read_text(encoding="utf-8")).body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    old_nodes, new_nodes = nodes(old), nodes(current)
    changed = [name for name in old_nodes if old_nodes[name] != new_nodes[name]]
    assert changed == ["navigation"]
    def literals(path):
        return {n.targets[0].id: ast.literal_eval(n.value)
                for n in ast.parse(path.read_text(encoding="utf-8")).body
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id in {"HELPERS", "CASES", "RULES", "DRAFTS", "CAPACITY_PROOFS"}}
    assert literals(old) == literals(current)
    result = {
        "status": "PASS_SCOPED_11_OF_11",
        "commit": before["commit"], "wheel_sha256": before["wheel_sha256"],
        "source_package_before_after_unchanged": True,
        "old_sampler_sha256": sha(old), "adapted_sampler_sha256": sha(current),
        "tests_sha256": sha(ROOT / "tests/test_management_ux_stage03_review.py"),
        "only_changed_existing_function": changed,
        "HELPERS_attempt_marker_controls_and_product_oracles_unchanged": True,
        "case_results": {}, "runs": {}, "private_hashes": {}, "retained_failed_attempts": [],
    }
    for case, (suffix, log) in RUNS.items():
        directory = PRIVATE / "AppData/Temp/opencode" / ("nexus-diagnostics-browser-" + suffix)
        data, guard = load(directory / "independent-stage03.json"), load(directory / "report.json")
        assert data["outcome"] == "PASS_SCOPED" and all(v is True for v in data["results"].values())
        assert guard["guard_events"] == [] and guard["blocked_page_requests"] == guard["page_errors"] == 0
        assert all(before["package_sha256"]["nexus/management/static/" + n] == h
                   for n, h in guard["asset_sha256"].items())
        result["case_results"].update({n: "PASS" for n in data["results"]})
        result["runs"][case] = dict(
            source_sha256=sha(current) if case == "navigation" else sha(old),
            facts=data["facts"], expected_draft=data["expected_draft"],
            results=data["results"], guard_events=[], blocked_page_requests=0, page_errors=0,
            browser=guard["browser"]["product"], asset_sha256=guard["asset_sha256"])
        result["private_hashes"][case] = {
            "expected_observed": sha(directory / "independent-stage03.json"),
            "guard_report": sha(directory / "report.json"), "CLI": sha(PRIVATE / log)}
    for log, meaning in (
        ("candidate5-first-navigation-private.log", "DevToolsActivePort PermissionError before UI execution"),
        ("candidate5-first-failed-save-private.log", "DevToolsActivePort PermissionError before UI execution"),
        ("candidate5-unchanged-retry-navigation-private.log",
         "Frozen a617 sampler hits hidden editor-import after correct Status->Control overview; locator failure")):
        result["retained_failed_attempts"].append({"meaning": meaning, "private_log_sha256": sha(PRIVATE / log)})
    assert len(result["case_results"]) == 11
    result["summary"] = {"passed": 11, "failed": 0, "not_run": 0}
    result["locator_adaptation"] = (
        "Only when editor is actually hidden after Control, activate actual visible Resume, require "
        "strict observed activation plus exact draft equality and visible editor before using editor-import. "
        "No direct render/view manipulation, authority change or relaxed assertion.")
    result["limits"] = [
        "Independent actual installed synthetic subset, not producer narrative or actual live VPN.",
        "Mixed source custody: navigation alone uses justified locator-only27c adaptation; other five results use frozena617.",
        "No repeat of unchanged pure37 or actual15 JS canaries; byte/AST equality proves those controls retained.",
        "No genuine zoom/full accessibility/human/native-method/stage03 publication or closure claim.",
        "Raw credentials/state/profiles/console/private logs remain outside repository; facts are synthetic allowlisted values.",
    ]
    destination = OUT / "observations.json"
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Observation SHA256=" + sha(destination))
    print("Custody before SHA256=" + sha(OUT / "custody-before.json"))
    print("Custody after SHA256=" + sha(OUT / "custody-after.json"))


if __name__ == "__main__":
    main()
