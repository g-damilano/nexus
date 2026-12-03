"""Allowlisted derivatives of completed private candidate2 execution evidence."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
PRIVATE = Path("G:/NexusQualification/ux-independent-stage02-c914a")
RUNS = {
    "projection": PRIVATE / "AppData/Temp/opencode/nexus-diagnostics-browser-jjm4wudx",
    "cleanup": PRIVATE / "AppData/Temp/opencode/nexus-diagnostics-browser-fxk5jkku",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect():
    before = json.loads((OUT / "custody-before.json").read_text(encoding="utf-8"))
    after = json.loads((OUT / "custody-after.json").read_text(encoding="utf-8"))
    assert before == after, "Package, wheel, canonical or sampler/dependency identity drift"
    record = {
        "scope": "Independent actual installed candidate2 synthetic nine-case subset",
        "source_commit": before["source_commit"],
        "wheel_sha256": before["wheel_sha256"],
        "package_manifest_sha256": before["manifest_sorted_compact_sha256"],
        "harness_sha256": before["working_harness_and_dependency_sha256"][
            "scripts/management_ux_stage02_review_browser.py"],
        "before_after_custody_identical": True,
        "case_results": {},
        "runs": {},
        "private_artifact_hashes": {},
    }
    for case, directory in RUNS.items():
        owned = json.loads((directory / "independent-stage02.json").read_text(encoding="utf-8"))
        guard = json.loads((directory / "report.json").read_text(encoding="utf-8"))
        assert owned["outcome"] == "PASS_SCOPED"
        assert all(value is True for value in owned["results"].values())
        assert guard["scenarios"] == owned["results"]
        assert guard["guard_events"] == [] and guard["blocked_page_requests"] == 0
        assert guard["page_errors"] == 0
        for name, value in guard["asset_sha256"].items():
            assert before["package_sha256"]["nexus/management/static/" + name] == value
        record["case_results"].update(owned["statuses"])
        facts = owned["facts"]
        # Keep expected/observed numeric/semantic values; raw time-bearing DOM
        # and all authentication/state files remain in private G-drive custody.
        if case == "projection":
            facts["card"].pop("normal_text")
            facts["card"].pop("details_text")
            facts["copy"].pop("card_text")
        record["runs"][case] = {
            "outcome": owned["outcome"],
            "results": owned["results"],
            "facts": facts,
            "browser": guard["browser"]["product"],
            "guard_events": guard["guard_events"],
            "blocked_page_requests": guard["blocked_page_requests"],
            "page_errors": guard["page_errors"],
            "captures": guard["captures"],
            "asset_sha256": guard["asset_sha256"],
        }
        record["private_artifact_hashes"][case] = {
            "expected_observed": digest(directory / "independent-stage02.json"),
            "guard_report": digest(directory / "report.json"),
            "CLI_log": digest(PRIVATE / f"candidate2-frozen-{case}-private.log"),
        }
    assert len(record["case_results"]) == 9
    record["summary"] = {"passed": 9, "failed": 0, "not_run": 0}
    record["limits"] = [
        "Actual unchanged sampler via DOM handlers/native Escape; not full accessibility or physical-pointer/human acceptance.",
        "Clipboard API argument seam, not host clipboard integration.",
        "Admission/adapter synthetic; real canonical HTTP and diagnostic observer, no live VPN.",
        "No screenshot/true200%/broad compatibility replay in this subset.",
        "Private profiles/state/credentials/raw DOM/logs retained outside the repository; only allowlisted derivative published.",
    ]
    return record


if __name__ == "__main__":
    destination = OUT / "observations.json"
    assert not destination.exists()
    destination.write_text(json.dumps(collect(), indent=2), encoding="utf-8")
    print(destination)
