"""Publish only allowlisted synthetic baseline facts and exact artifact custody."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path("G:/NexusQualification/ux-stage03-v1")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage03-c914a")
OUT = Path(__file__).resolve().parent
INSTALLED = Path("G:/NexusQualification/ux-stage02-runtime/candidate3-installed")
WHEEL = Path("G:/NexusQualification/ux-stage02-runtime/candidate3-artifacts/nexus_router-0.1.0-py3-none-any.whl")
RUNS = {
    "initial": dict(navigation="pugo8pmi", **{"failed-save": "6gax__n8"},
                    conflict="0u9x386y", auth="uco9986l", cleanup="b3zjkc9a"),
    "final": dict(navigation="ktm6vguy", **{"failed-save": "neu766e1"},
                  conflict="r_7xzidu", auth="zewp1pwm", cleanup="v1c9am53"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    custody = json.loads((OUT / "custody-before.json").read_text(encoding="utf-8"))
    with zipfile.ZipFile(WHEEL) as archive:
        for name, digest in custody["package_sha256"].items():
            assert sha(INSTALLED / name) == digest
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
    assert sha(WHEEL) == custody["wheel_sha256"]
    current = {}
    for name, digest in custody["shared_seams"].items():
        data = (ROOT / "scripts" / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == digest
        current[name] = digest
    frozen = {
        "scripts/management_ux_stage03_review_browser.py": "04d9d1f7e2fc0143dd364874b0b3f990a9754a503d04e30cbb26cc9749128f4a",
        "tests/test_management_ux_stage03_review.py": "70371fa80d2ab007fc94579b219dea363fa06d68c6928d4d08f09a6775058b74",
    }
    for name, digest in frozen.items():
        assert sha(ROOT / name) == digest
        snapshot = PRIVATE / "frozen975" / ("capacity-final__" + name.replace("/", "__"))
        assert sha(snapshot) == digest
    result = {
        "scope": "Actual installed synthetic stage03 baseline, not candidate acceptance",
        "baseline": custody["baseline"],
        "wheel_sha256": custody["wheel_sha256"],
        "metadata_limit": custody["artifact_limit"],
        "final_frozen_sources": frozen,
        "installed_package_and_shared_seams_unchanged_after": True,
        "runs": {}, "private_hashes": {}, "initial_results_retained": {},
    }
    for generation, cases in RUNS.items():
        for case, suffix in cases.items():
            directory = PRIVATE / "AppData/Temp/opencode" / ("nexus-diagnostics-browser-" + suffix)
            facts = json.loads((directory / "independent-stage03.json").read_text(encoding="utf-8"))
            guard = json.loads((directory / "report.json").read_text(encoding="utf-8"))
            assert guard["guard_events"] == [] and guard["blocked_page_requests"] == guard["page_errors"] == 0
            assert guard["asset_sha256"]["app.js"] == custody["assets"]["app.js"]
            assert guard["asset_sha256"]["index.html"] == custody["assets"]["index.html"]
            if generation == "final":
                result["runs"][case] = {
                    "results": facts["results"], "facts": facts["facts"],
                    "expected_draft": facts["expected_draft"],
                    "absent_capabilities": facts["absent_capabilities"],
                    "browser": guard["browser"]["product"],
                    "guard_events": [], "blocked_page_requests": 0, "page_errors": 0,
                }
            else:
                result["initial_results_retained"][case] = facts["results"]
            log = PRIVATE / (("final-" if generation == "final" else "") + f"baseline-{case}-private.log")
            result["private_hashes"][generation + "/" + case] = {
                "expected_observed": sha(directory / "independent-stage03.json"),
                "guard_report": sha(directory / "report.json"), "CLI": sha(log),
            }
    values = [value for case in result["runs"].values() for value in case["results"].values()]
    result["summary"] = {
        "named_cases": len(values), "pass": sum(v is True for v in values),
        "fail": sum(v is False for v in values), "not_run": sum(v is None for v in values)}
    result["pure_logs"] = {
        "original33_sha256": sha(PRIVATE / "pure-capacity-private.log"),
        "final35_sha256": sha(PRIVATE / "final-pure-capacity-private.log")}
    result["post_custody"] = {"package_files": 92, "unchanged_shared_seams": current,
                             "frozen_capacity": frozen}
    destination = OUT / "observations.json"
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result["summary"]))
    print("Observations SHA256=" + sha(destination))
    print("Before custody SHA256=" + sha(OUT / "custody-before.json"))


if __name__ == "__main__":
    main()
