"""Allowlisted single pre-metadata experiment; source and original-oracle binding."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path("G:/NexusQualification/ux-stage05-v1")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage05-v1")
OUT = Path(__file__).parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text())


def main():
    before = load(OUT / "custody-before.json")
    assert before == load(OUT / "custody-after.json")
    declared = json.loads(subprocess.check_output([
        "git", "-c", "safe.directory=" + ROOT.as_posix(), "show",
        before["candidate"] + ":docs/web-control-centre/evidence/ux-remediation/stage05/candidate2-custody.json",
    ], cwd=ROOT))
    assert declared["package_sha256"] == before["package_sha256"]
    assert declared["package_manifest_sha256"] == "09622f3e368dec26529611213623f3653b55ad85cba5e567dd10fceea92dd062"
    directory = PRIVATE / "AppData/Temp/opencode/nexus-diagnostics-browser-13d7y41q"
    initial = PRIVATE / "AppData/Temp/opencode/nexus-diagnostics-browser-vynnlw2s"
    data, guard = load(directory / "independent-stage05-candidate2.json"), load(directory / "report.json")
    assert data["result"] == "PASS_SCOPED_NONFINAL_PRE_METADATA"
    assert all(v is True for v in data["facts"].values())
    assert guard["guard_events"] == [] and guard["page_errors"] == guard["blocked_page_requests"] == 0
    assert all(before["package_sha256"]["nexus/management/static/" + n] == h
               for n, h in guard["asset_sha256"].items())
    old = ast.parse((PRIVATE / "candidate2/baseline-capacity.py").read_text())
    new = ast.parse((ROOT / "scripts/management_ux_stage05_review_browser.py").read_text())
    original = {n.name: ast.dump(n, include_attributes=False) for n in old.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    current = {n.name: ast.dump(n, include_attributes=False) for n in new.body
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    assert all(current[n] == v for n, v in original.items() if n != "exercise")
    assignments = lambda t: {n.targets[0].id: ast.dump(n, include_attributes=False)
        for n in t.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    for name in ("RULES", "CASES"):
        assert assignments(old)[name] == assignments(new)[name]
    tests = sha(ROOT / "tests/test_management_ux_stage05_review.py")
    assert tests == "3e0acceb55858c388c9679923bfe570e340ff755bb083c1dc58b06ba2d26c487"
    result = dict(scope="NONFINAL/PRE_METADATA; one explicit comparison experiment, not full eight/R01-R07",
        candidate=before["candidate"], wheel_sha256=before["wheel_sha256"],
        declared_package_manifest_sha256=declared["package_manifest_sha256"],
        declared92_map_independently_matches=True, custody_before_after_sha256=sha(OUT / "custody-before.json"),
        latest_sampler_sha256=sha(ROOT / "scripts/management_ux_stage05_review_browser.py"),
        original7562_oracles_rules_fixtures_and_tests_preserved=True, tests_sha256=tests,
        experiment=data, guard=guard,
        evidence_sha256=sha(directory / "independent-stage05-candidate2.json"),
        guard_sha256=sha(directory / "report.json"),
        first_failure=dict(source_sha256="6410e1ee3566c7199611219c54d02071f750f38c84c778011d5b170640ec1052",
            evidence=load(initial / "independent-stage05-candidate2.json"),
            evidence_sha256=sha(initial / "independent-stage05-candidate2.json"),
            guard_report="Absent: shared runner raised at disabled Review locator before final guard report"),
        private_log_hashes={p.name: sha(p) for p in sorted((PRIVATE / "candidate2").glob("*private.log"))},
        residuals="No candidate2 lost-response replay or second-race semantic probe. Incarnation/identity hold intact; wait final artifact.",
        privacy="Synthetic body/CAS/status/persisted allowlist only. No raw account/config/key/token/private logs.")
    dest = OUT / "observations.json"
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print("Observations_SHA256=" + sha(dest))


if __name__ == "__main__":
    main()
