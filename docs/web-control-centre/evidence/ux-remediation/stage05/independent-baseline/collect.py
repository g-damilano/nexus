"""Small allowlisted derivative; no raw protected credential/config data."""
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
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    before = load(OUT / "custody-before.json")
    assert before == load(OUT / "custody-after.json")
    cohorts = {
        "initial": "423f17b01da435788fe33a09d897f887064a6f140f0d126b8ee1bf609df8f426",
        "scoped": "48a3ce925cd554fca31b9264f1a7e153b883128e88d94c472ef9d2aacd9c5f75",
        "final": "7562b4bb409d1c80c8a0e68d85e06d44ac0d62014d7e8aa04eb20888795529fd",
    }
    runs = {
        "conflict": ("a3a2zvmr", "final"),
        "identity": ("sfi10vfh", "initial"),
        "lost": ("401chv7i", "scoped"),
        "confirmed": ("d70gycpw", "scoped"),
        "auth": ("dazijq67", "final"),
    }
    result = dict(scope="Independent actual installed A0 baseline only",
                  baseline=before["baseline"], cohorts=cohorts, runs={}, results={},
                  custody_before_sha256=sha(OUT / "custody-before.json"),
                  custody_after_sha256=sha(OUT / "custody-after.json"))
    for case, (suffix, cohort) in runs.items():
        directory = PRIVATE / "AppData/Temp/opencode" / ("nexus-diagnostics-browser-" + suffix)
        data = load(directory / "independent-stage05.json")
        guard = load(directory / "report.json")
        assert guard["guard_events"] == [] and guard["page_errors"] == guard["blocked_page_requests"] == 0
        assert all(before["package_sha256"]["nexus/management/static/" + n] == h
                   for n, h in guard["asset_sha256"].items())
        assert all(v in (None, True) for v in data["results"].values())
        result["results"].update({n: "NOT_RUN" if v is None else "PASS" for n, v in data["results"].items()})
        result["runs"][case] = dict(source_sha256=cohorts[cohort], evidence=data,
            evidence_sha256=sha(directory / "independent-stage05.json"),
            guard_sha256=sha(directory / "report.json"), guard=guard)
    assert len(result["results"]) == 8
    result["summary"] = {k: list(result["results"].values()).count(k) for k in ("PASS", "FAIL", "NOT_RUN")}
    result["retained_private_logs"] = {p.name: sha(p) for p in sorted(PRIVATE.glob("*private.log"))}
    old = ast.parse((PRIVATE / "capacity-initial.py").read_text())
    new = ast.parse((ROOT / "scripts/management_ux_stage05_review_browser.py").read_text())
    funcs = lambda tree: {n.name: ast.dump(n, include_attributes=False) for n in tree.body
                          if isinstance(n, ast.FunctionDef)}
    for name in ("exact_set", "exact_D", "assess", "qualify", "exact_body", "persisted"):
        assert funcs(old)[name] == funcs(new)[name]
    result["pure_oracle_functions_AST_unchanged"] = True
    result["tests_sha256"] = sha(ROOT / "tests/test_management_ux_stage05_review.py")
    assert result["tests_sha256"] == "3e0acceb55858c388c9679923bfe570e340ff755bb083c1dc58b06ba2d26c487"
    result["retained_nonqualifying_reports"] = {}
    for suffix in ("1ys9s8fg", "35_dt92k"):
        p = PRIVATE / "AppData/Temp/opencode" / ("nexus-diagnostics-browser-" + suffix) / "independent-stage05.json"
        result["retained_nonqualifying_reports"][suffix] = dict(sha256=sha(p), original=load(p))
    result["initial_complete_derivative_sha256"] = sha(OUT / "observations.json")
    assert result["initial_complete_derivative_sha256"] == "6da406609c3fbd28499421dd1fc6bd755a0df05f5f12f422d0e60f034dcecc93"
    dest = OUT / "observations-final.json"
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print("Observations_SHA256=" + sha(dest))
    print(json.dumps(result["summary"]))


if __name__ == "__main__":
    main()
