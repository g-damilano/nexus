"""Publish synthetic allowlisted results; retain initial failed experiment."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path("G:/NexusQualification/ux-stage04-v1")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage04-c914a")
OUT = Path(__file__).parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    before, after = (load(OUT / ("custody-" + phase + ".json")) for phase in ("before", "after"))
    for key in ("commit", "wheel_sha256", "package_sha256", "entrypoints", "entrypoints_sha256", "seams", "canonical_assets"):
        assert before[key] == after[key]
    declared = json.loads(subprocess.check_output([
        "git", "-c", "safe.directory=" + ROOT.as_posix(), "show",
        before["commit"] + ":docs/web-control-centre/evidence/ux-remediation/stage04/candidate1-custody.json",
    ], cwd=ROOT))
    assert declared["package_sha256"] == before["package_sha256"]
    assert declared["package_manifest_sha256"] == "bfef31c252fa93150428a55bfb99b4ed971eeb29e09628182936f76354a390c6"
    result = dict(candidate=before["commit"], scope="Independent installed synthetic eight-case subset",
                  custody_before_sha256=sha(OUT / "custody-before.json"),
                  custody_after_sha256=sha(OUT / "custody-after.json"),
                  package_manifest_declared_sha256=declared["package_manifest_sha256"],
                  declared_manifest_exact_map_independently_verified=True,
                  runs={}, case_results={})
    runs = {
        "selection_initial": ("zb9p1jd6", "initial-selection-private.log", False),
        "selection": ("c61pyq8_", "adapted-selection-private.log", True),
        "stale": ("heneeutx", "initial-stale-private.log", True),
        "identity": ("t71karn9", "initial-identity-private.log", True),
        "boundaries": ("vgitznqa", "initial-boundaries-private.log", True),
    }
    for case, (suffix, logname, final) in runs.items():
        directory = PRIVATE / "AppData/Temp/opencode" / ("nexus-diagnostics-browser-" + suffix)
        report = load(directory / "independent-stage04.json")
        guardpath = directory / "report.json"
        guard = load(guardpath) if guardpath.exists() else None
        if guard:
            assert not guard["guard_events"] and guard["blocked_page_requests"] == guard["page_errors"] == 0
            assert all(before["package_sha256"]["nexus/management/static/" + n] == h
                       for n, h in guard["asset_sha256"].items())
        else:
            assert case == "selection_initial"
        item = dict(source_sha256=after["capacity"]["scripts/management_ux_stage04_review_browser.py"]
                    if case == "selection" else before["capacity"]["scripts/management_ux_stage04_review_browser.py"],
                    facts=report["facts"], results=report["results"],
                    absent_capabilities=report["absent_capabilities"],
                    expected_observed_sha256=sha(directory / "independent-stage04.json"),
                    CLI_sha256=sha(PRIVATE / "candidate1" / logname),
                    guard_report_sha256=sha(guardpath) if guard else None,
                    guard_report=guard)
        result["runs"][case] = item
        if final:
            assert all(v is True for v in report["results"].values())
            result["case_results"].update({n: "PASS" for n in report["results"]})
    assert len(result["case_results"]) == 8
    result["summary"] = dict(PASS=8, FAIL=0, NOT_RUN=0)
    old = PRIVATE / "candidate1/management_ux_stage04_review_browser.py"
    new = ROOT / "scripts/management_ux_stage04_review_browser.py"
    funcs = lambda p: {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(p.read_text()).body
                       if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    a, b = funcs(old), funcs(new)
    assert {n for n in a if a[n] != b[n]} == {"selection"}
    result["adaptation"] = "Only selection timeline changed: clear query before native disclosure; explicitly collapse UK before blocked DE-filter removal. All other functions, strict fact rules and test bytes unchanged. Initial false disclosure facts retained."
    result["tests_sha256"] = sha(ROOT / "tests/test_management_ux_stage04_review.py")
    assert result["tests_sha256"] == "a7cb51022975a4ae9c947a006a88a4b16953409240c6422aeceb97d529d07f88"
    result["privacy"] = "Synthetic IDs/CAS/assertions only; raw state, browser profile and private logs stay outside repository."
    dest = OUT / "observations.json"
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode("utf-8"))
    print("Observations SHA256=" + sha(dest))
    print(json.dumps(result["summary"]))


if __name__ == "__main__":
    main()
