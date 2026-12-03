"""Allowlisted independent candidate3 derivative, not a browser/test rerun."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
PRIVATE = Path("G:/NexusQualification/ux-independent-stage02-c914a")
RUNS = {
    "projection": PRIVATE / "AppData/Temp/opencode/nexus-diagnostics-browser-8hkfinvj",
    "cleanup": PRIVATE / "AppData/Temp/opencode/nexus-diagnostics-browser-w36k2g6_",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect():
    before = json.loads((OUT / "custody-before.json").read_text(encoding="utf-8"))
    after = json.loads((OUT / "custody-after.json").read_text(encoding="utf-8"))
    assert before == after
    result = {
        "scope": "Independent actual installed final UI candidate3 nine-case subset",
        "source_commit": before["commit"], "source_parent": before["parent"],
        "wheel_sha256": before["wheel_sha256"],
        "package_manifest_sha256": before["manifest_sorted_compact_sha256"],
        "harness_sha256": before["working_harness_and_dependency_sha256"][
            "scripts/management_ux_stage02_review_browser.py"],
        "before_after_custody_identical": True,
        "bounded_HTML_source_review": before["html_review"],
        "HTML_source_review_is_not_full_accessibility": True,
        "case_results": {}, "runs": {}, "private_artifact_hashes": {},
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
        result["case_results"].update(owned["statuses"])
        facts = owned["facts"]
        if case == "projection":
            for key in ("normal_text", "details_text"):
                facts["card"].pop(key)
            facts["copy"].pop("card_text")
        result["runs"][case] = {
            "outcome": owned["outcome"], "results": owned["results"], "facts": facts,
            "browser": guard["browser"]["product"], "guard_events": [],
            "blocked_page_requests": 0, "page_errors": 0,
            "captures": guard["captures"], "asset_sha256": guard["asset_sha256"],
        }
        result["private_artifact_hashes"][case] = {
            "expected_observed": digest(directory / "independent-stage02.json"),
            "guard_report": digest(directory / "report.json"),
            "CLI_log": digest(PRIVATE / f"candidate3-frozen-{case}-private.log"),
        }
    assert len(result["case_results"]) == 9
    result["summary"] = {"passed": 9, "failed": 0, "not_run": 0}
    result["limits"] = [
        "Fresh candidate3 runs, not relabelled candidate2 results; previous artifact evidence remains untouched.",
        "DOM handlers/native Escape and clipboard API sink, not host clipboard/full accessibility/human acceptance.",
        "Synthetic admission/adapter; real diagnostic observer/canonical HTTP; no live VPN or operator state.",
        "No pure93, broad producer suite, Docker, true200% or combined full-source replay repeated here.",
        "Raw state, profiles, secrets and time-bearing DOM/logs remain in private G-drive custody outside repository.",
        "C01-C03/stage closure held for coordinator combined-artifact qualification and publication.",
    ]
    return result


if __name__ == "__main__":
    destination = OUT / "observations.json"
    assert not destination.exists()
    destination.write_text(json.dumps(collect(), indent=2), encoding="utf-8")
    print(destination)
