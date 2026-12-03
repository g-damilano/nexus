"""Allowlisted stage04 baseline derivative and post-run immutable-byte checks."""
import ast
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path("G:/NexusQualification/ux-stage04-v1")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage04-c914a")
OUT = Path(__file__).resolve().parent
RUNS = {
    "selection": ("eqjurqjk", "baseline-scoped-selection-private.log"),
    "stale": ("obkb2btm", "baseline-final-stale-private.log"),
    "identity": ("8liv1u90", "baseline-identity-private.log"),
    "boundaries": ("uq0q9o4y", "baseline-final-boundaries-private.log"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    before = load(OUT / "custody-before.json")
    installed = Path("G:/NexusQualification/ux-stage03-runtime/candidate5-installed")
    wheel = Path("G:/NexusQualification/ux-stage03-runtime/candidate5-artifacts/nexus_router-0.1.0-py3-none-any.whl")
    assert sha(wheel) == before["wheel_sha256"]
    with zipfile.ZipFile(wheel) as archive:
        for name, digest in before["package_sha256"].items():
            assert sha(installed / name) == digest
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
    for name, digest in before["seams"].items():
        raw = (ROOT / "scripts" / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(raw).hexdigest() == digest
    source = ROOT / "scripts/management_ux_stage04_review_browser.py"
    tests = ROOT / "tests/test_management_ux_stage04_review.py"
    assert sha(source) == "e7acbed47795cc7181ccc61a1ceff79dad54ccc2c2e0598722e104efc8f03e81"
    assert sha(tests) == "dc4e42415232ea7af6e5c6f54daa24e4b6cbca5ee501d7d364505994cc319dad"
    old = PRIVATE / "frozen09/capacity__scripts__management_ux_stage04_review_browser.py"
    assert sha(old) == "7747b734d6fcfa57dc3f0b115af21a8ee0217a14203e4b81a3fead56131656be"
    funcs = lambda path: {n.name: ast.dump(n, include_attributes=False)
                         for n in ast.parse(path.read_text()).body if isinstance(n, ast.FunctionDef)}
    for name in ("exact_members", "exact_draft", "assess", "qualify"):
        assert funcs(old)[name] == funcs(source)[name]
    result = dict(scope="Independent actual installed stage04 baseline only",
                  baseline=before["baseline"], wheel_sha256=before["wheel_sha256"],
                  package_and_shared_seams_unchanged_after=True,
                  frozen_source_sha256=sha(source), tests_sha256=sha(tests),
                  original_source_sha256=sha(old), product_oracles_AST_unchanged=True,
                  case_results={}, runs={}, private_hashes={})
    for case, (suffix, log) in RUNS.items():
        directory = PRIVATE / "AppData/Temp/opencode" / ("nexus-diagnostics-browser-" + suffix)
        data, guard = load(directory / "independent-stage04.json"), load(directory / "report.json")
        assert guard["guard_events"] == [] and guard["blocked_page_requests"] == guard["page_errors"] == 0
        assert all(before["package_sha256"]["nexus/management/static/" + n] == h
                   for n, h in guard["asset_sha256"].items())
        result["case_results"].update({n: "NOT_RUN" if v is None else "PASS" if v is True else "FAIL"
                                      for n, v in data["results"].items()})
        result["runs"][case] = dict(
            source_sha256=("fc0eb2ce08ba06e948ccc66f6d847fdf19bf5472b0eac405c4786a8b859d8851"
                           if case == "selection" else sha(old) if case == "identity" else sha(source)),
            facts=data["facts"], results=data["results"], absent_capabilities=data["absent_capabilities"],
            browser=guard["browser"]["product"], guard_events=[], blocked_page_requests=0, page_errors=0)
        result["private_hashes"][case] = {
            "expected_observed": sha(directory / "independent-stage04.json"),
            "guard_report": sha(directory / "report.json"), "CLI": sha(PRIVATE / log)}
    assert len(result["case_results"]) == 8
    result["summary"] = {k: list(result["case_results"].values()).count(v)
                         for k, v in (("pass", "PASS"), ("fail", "FAIL"), ("not_run", "NOT_RUN"))}
    result["retained_setup_failures"] = {
        case: sha(PRIVATE / f"baseline-{case}-private.log") for case in ("selection", "stale")}
    result["pure27_log_sha256"] = sha(PRIVATE / "pure-private.log")
    result["privacy"] = "Synthetic expected/observed membership/CAS and booleans only. Raw state/profile/credential/private logs retained outside repository."
    result["initial_complete_observations_retained_sha256"] = sha(OUT / "observations.json")
    assert result["initial_complete_observations_retained_sha256"] == "efee84ae205e2c9a52af3ca02e8fe5bc19794bc69ede0a9801278a248005a650"
    result["last_source_increment"] = "Visible stale/loss labels now require actual visibility, not hidden textContent. Replayed only stale/boundaries, kept selection/identity under their exact earlier source hashes; all product oracles unchanged."
    destination = OUT / "observations-final.json"
    assert not destination.exists()
    destination.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print("Observations SHA256=" + sha(destination))
    print("Before custody SHA256=" + sha(OUT / "custody-before.json"))
    print(json.dumps(result["summary"]))


if __name__ == "__main__":
    main()
