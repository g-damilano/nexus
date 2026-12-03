"""Collect only reviewer code and allowlisted observations, never fixture secrets."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from evaluate import auth_semantic_clear, qualify

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
before = json.loads((ROOT / "custody-before.json").read_text())
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
for name, digest in before["frozen_sha256"].items():
    assert sha(ROOT / "frozen" / name) == digest

# Map actual cohorts to the exact script that executed them, not the final script.
cohorts = {
    "runs/core/nexus-diagnostics-browser-il83prmi": "sampler-first.py",
    "runs/core/nexus-diagnostics-browser-0gswum9a": "sampler-v2.py",
    "runs/rejects/nexus-diagnostics-browser-k_7hzko4": "sampler-v2.py",
    "runs/import-refresh/nexus-diagnostics-browser-554x0d8f": "sampler-v2.py",
    "runs/import-lost/nexus-diagnostics-browser-q1p8faoa": "sampler-v2.py",
    "runs/account-lost/nexus-diagnostics-browser-zh8llr97": "sampler-v2.py",
    "runs/auth-import/nexus-diagnostics-browser-zr_7o_qd": "sampler-v2.py",
    "runs/auth-import/nexus-diagnostics-browser-j_bb18o1": "sampler-v3.py",
    "runs/problem/nexus-diagnostics-browser-l1q81qsk": "sampler-v3.py",
    "runs/problem/nexus-diagnostics-browser-nacatguk": "sampler-v4.py",
    "runs/exits/nexus-diagnostics-browser-rg5gxwj6": "sampler-v4.py",
    "runs/context/nexus-diagnostics-browser-7r2k8lvh": "sampler-v5.py",
    "runs/cleanup/nexus-diagnostics-browser-_ui3tu8o": "sampler-v5.py",
    "runs/cleanup/nexus-diagnostics-browser-ojk_07ju": "sampler-v6.py",
    "runs/overview-logout/nexus-diagnostics-browser-gl0c4cpy": "sampler-v7.py",
    "runs/overview-logout/nexus-diagnostics-browser-58abtpo9": "sampler.py",
}
assert sha(ROOT / "sampler-first.py") == "1b9134a6b30a1668383c9afb9302067be15b69b592696775ee72e6d1c07e7553"
assert {str(p.parent.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "runs").glob("*/*/observations.json")} == set(cohorts)
records = {}
artifacts = set()
for directory, script in cohorts.items():
    p = ROOT / directory
    data = json.loads((p / "observations.json").read_text())
    assert data["core"] == "e4039b50" and data["evidence"] == "1704a97b"
    for path, digest in data["served_before"].items():
        name = "index.html" if path == "/" else path[1:]
        assert digest == before["package_sha256"]["nexus/management/static/" + name]
    completed = data["status"] != "INCOMPLETE"
    if completed:
        assert data["served_before"] == data["served_after"] and len(data["served_after"]) == 7
        run_report = json.loads((p / "report.json").read_text())
        assert not run_report["guard_events"] and not run_report["blocked_page_requests"] and not run_report["page_errors"]
        assert run_report["browser"]["product"] == "Chrome/158.0.8127.89"
        artifacts.add(directory + "/report.json")
    records[directory] = dict(script=script, script_sha256=sha(ROOT / script),
                              completed=completed, observations=data)
    artifacts.add(directory + "/observations.json")


def case_path(name, ending):
    return next(p for p in records if p.startswith("runs/" + name + "/") and p.endswith(ending))


def observed(name, ending, *keys):
    rec = records[case_path(name, ending)]
    f = rec["observations"]["facts"]
    return all(f.get(k, {}).get("observed") is True and f.get(k, {}).get("status") == "PASS" for k in keys)


ledger = {
    "imports": "PASS",
    "contextual_account_CAS": "PASS",
    "import_refresh_vs_uncertain": "PASS",
    "account_uncertain": "PASS",
    "auth_import": "PASS",
    "exit_secrets_hidden_tasks": "PASS",
    "disappearing_target": "PASS",
    "managed_problem_origin": "NOT_RUN",
    "retained_cleanup": "PASS",
    "Control_overview_logout": "PASS",
}
for name, ending in (
    ("core", "0gswum9a"), ("rejects", "k_7hzko4"),
    ("import-refresh", "554x0d8f"), ("import-lost", "q1p8faoa"),
    ("account-lost", "zh8llr97"), ("context", "7r2k8lvh"),
    ("cleanup", "ojk_07ju"), ("overview-logout", "58abtpo9"),
):
    assert records[case_path(name, ending)]["observations"]["status"] == "PASS"
detail = records[case_path("auth-import", "j_bb18o1")]["observations"]["facts"]
assert auth_semantic_clear(detail)
assert observed("exits", "rg5gxwj6",
    "S06_A0_EXIT_RETENTION_fixed_native_Close", "back_exit_clears_password",
    "status_exit_clears_password", "Control_exit_clears_password",
    "manual_scope_preserved_after_exits", "hidden_enabled_account_import_handlers_no_write",
    "hidden_password_focus_rejected")
assert not qualify(ledger)
for p in ROOT.iterdir():
    if p.is_file() and p.suffix in (".py", ".ps1", ".log", ".txt", ".md", ".json") and p.name != "review.json":
        artifacts.add(p.name)
# No recursive generic directory collection; state/private-logs/profile never enter.
artifact_hashes = {name: dict(sha256=sha(ROOT / name), bytes=(ROOT / name).stat().st_size)
                   for name in sorted(artifacts)}
result = dict(
    disposition="L01 HOLD; L02 HOLD; L03 HOLD/NOT_RUN",
    core=before["core"], evidence_commit=before["commit"],
    actual_package_change="Only mirrored app.js/index.html. No package change core->evidence. All other90 backend/protocol/design package files unchanged.",
    wheel_sha256=before["wheel_sha256"], package_manifest_sha256=before["package_manifest_sha256"],
    custody_before_after_sha256=sha(ROOT / "custody-before.json"),
    custody="Independent all92 Git/core/evidence/root/source/root/wheel/installed raw bytes, all5 entrypoints before/after; original qualified harness/baseline sampler/tests also unchanged. Completed runs all seven actual served assets hash-match before/after. Incomplete attempt served-after not run, never certified.",
    original_frozen_requirements_sha256=sha(ROOT.parent / "independent-preparation.md"),
    candidate_plan_sha256=sha(ROOT / "plan.md"),
    baseline_review_sha256=sha(ROOT.parent / "review.json"),
    final_sampler_sha256=sha(ROOT / "sampler.py"),
    tests_sha256=sha(ROOT / "test_sampler.py"),
    critical_ledger=ledger, strict_acceptance=qualify(ledger),
    actual_expected_observed_status_and_source_cohorts=records,
    repaired_baseline_exit_gap="Actual native Close, Back, Status, Control detours now clear new password; account selections/original B/D and stored bytes retained. These seven partial-run facts remain valid observations although the later cleanup fixture setup failed; they are not relabelled as a completed exits run.",
    managed_problem_branch=dict(
        status="NOT_RUN", gates=["L01", "L02"],
        actual="First bare-managed fixture produced no problem row; second unsafe-directive fixture produced no managed problem-row control and failed fixture precondition. Both native attempts/source/logs retained.",
        source_inference="Canonical ProfileInventory.inspect initializes credential_requirement='none', assigns returned _parse result only on success. A blocked parse throws before returning managed_account. updateReview problems use missing/non-static status (or stale inventory, when account actions disabled). Thus ordinary blocked/missing managed-profile fixture cannot reach the new managed problem-row action with actual fresh canonical evidence.",
        not_claimed="Not proof of a security failure, a new backend policy requirement, producer-fixed bug, delivered problem-row workflow or justification to delete the oracle.",
        minimal_parent_question="Supply an authorized reproducible canonical state that reaches a fresh enabled managed problem-row action, or explicitly resolve this still-held obligation. No forged inventory/product draft write or new framework used.",
        separately_passed="Actual native managed endpoint-row entry/return, disappearing file->canonical refresh absence, Use-only/Save fences and visible endpoint-search fallback with identical original B/D.",
    ),
    first_failures_and_adaptations=[
        "First core reached real account200 then ValueError in reviewer's raw-key decryption assertion; source/observations retained. Use canonical fixture.accounts._key() validation/normalization for the same decrypt equality check; no product/assertion weakening. Replayed only affected core.",
        "Baseline /not.*verified/ false remains untouched. Candidate saved_truth checks actual valid negative copy and rejects missing negative/positive readiness canaries. No product copy changed; core actual text passed.",
        "Two actual import-submit401 runs retained FAIL for wrong literal 'Local session ended'. Diagnostic run recorded every cleanup atom PASS plus 'Local authorization ended' and 'No operation will be replayed'. Strict derived semantic auth ledger requires all recorded atoms, actual401, unchanged files, reauth no replay and leak checks. Raw failure statuses stay unchanged; no third auth replay.",
        "First two problem-row attempts failed fixture assumptions; branch NOT_RUN, not acceptance. Endpoint/disappearance scenario is separate and not a substitute pass.",
        "Exits run's seven observations passed before KeyError: no retained synthetic runtime record had been created. New cleanup-only case explicitly starts owned simulated adapter via native control before editing; no real VPN or operator action. First cleanup-only attempt lacked original visibility HELPERS before that setup and failed RuntimeError. Install same unchanged HELPERS before setup; affected cleanup passes, count-neutral Stop cancel excludes only explicit setup start.",
        "First Control overview/logout attempt completed four overview observations but timed out on the real dirty-draft discard confirm. Preserve source/log/observations. Reuse original qualified decision helper to explicitly accept confirmation; no private draft.dirty=false write. Affected overview/logout then passes.",
        "Return-focus adaptation disclosed: generic baseline search return was correct before Stage06; new core proves exact native Import origin, endpoint-row origin and safe disappearance fallback with equal/stronger B/D/incarnation/no-mutation assertions. No unchanged48-oracle claim.",
    ],
    tests="11/11 own evaluator controls passed: original5 untouched plus saved-negative truth/positive canaries, retained first false, strict auth actual-component/missing/secret-negative checks, and NOT_RUN prevents acceptance.",
    scope_limits=[
        "No L01/L02 strict closure while managed problem-origin critical branch NOT_RUN. L03 batch/archive/labels explicitly unimplemented HOLD/NOT_RUN, not delivered or deleted.",
        "Rejection task explicitly observes HTTP201/409/422/400, file truth/no overwrite, B/D and exact return. It does not separately serialize a runtime-action counter; do not infer an independent per-rejection no-activation assertion beyond named facts. Core/import-fault tasks explicitly assert no activation.",
        "No exhaustive account-failure crossproduct, full keyboard/screen-reader/human acceptance, OS picker, genuine zoom or ordinary install. No source776/1194/full2481 reruns, parent-known egress failure preserved outside.",
        "No new private/native-method authority recovery or certification, G00/G17/full-product/live holds unchanged; original preparation exposure retained, not fully blind rationale work.",
        "No producer adapter imported or trusted wholesale. Original runner/Fixture/Chrome158 numeric-loopback/Fetch/process guards unchanged; native strict visibility helper preserved. Hidden-account/import negatives directly dispatch with valid inputs/enabled button, bypass all navigation; hidden Stop negative remains direct.",
        "No author/register/Git write, changing worktree inspection, first-access IO/replay, Docker, clipboard, real token export/profile/credential, live VPN or other-owner lab mutation.",
    ],
    artifacts=artifact_hashes,
    publication_allowlist="This review.json and explicit artifacts only. Never copy runs/**/state, credential keys, config/envelopes, token/instance files, private-logs or browser-profile residue. Only synthetic IDs, booleans/statuses, public code and hashes.",
    next="Parent resolve managed problem-row canonical fixture/obligation; wait for explicit immutable follow-up. No author repair or progress polling.",
)
dest = ROOT / "review.json"
assert not dest.exists()
dest.write_text(json.dumps(result, indent=2) + "\n")
print("review_sha256=" + sha(dest))
print("final_sampler_sha256=" + sha(ROOT / "sampler.py"))
print("test_sampler_sha256=" + sha(ROOT / "test_sampler.py"))
