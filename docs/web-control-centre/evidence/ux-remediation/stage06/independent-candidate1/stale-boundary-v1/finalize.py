"""Versioned scope resolution; preserve historical receipt and exact cohorts."""
import hashlib
import importlib.util
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
expected_old = "ad9c50efab14aba0e5ad1b53ae612328b4d51a28851dfd75fa23d97558d9835b"
assert sha(PARENT / "review.json") == expected_old
raw_old = (PARENT / "review.json").read_bytes()
old = json.loads(raw_old)
for name, data in old["artifacts"].items():
    assert sha(PARENT / name) == data["sha256"], "historical_evidence_changed"
archive = ROOT / "historical-review-ad9.json"
assert not archive.exists()
archive.write_bytes(raw_old)
assert sha(archive) == expected_old
output = Path((ROOT / "output.txt").read_text())
obs = json.loads((output / "observations.json").read_text())
run = json.loads((output / "report.json").read_text())
required = (
    "canonical_managed_import201_and_persisted",
    "import_did_not_autoselect_or_change_original_B_D",
    "native_explicit_selection_exact",
    "fresh_canonical_selected_record_has_managed_marker",
    "real_inventory_GET_delivered500_prior_managed_retained",
    "selected_stale_problem_row_visible_account_action_disabled",
    "visible_stale_reason_and_explicit_refresh",
    "unchanged_native_visibility_helper_rejects_disabled_attempt",
    "disabled_attempt_no_task_request_or_draft_change",
    "canonical_successful_Refresh_clears_stale_problem",
    "fresh_recovery_same_original_B_D_incarnation_no_widen",
    "fresh_trusted_target_review_not_automatic_assignment",
    "fresh_normal_origin_return_exact_and_no_assignment",
    "one_import_no_other_mutation_activation_or_persistence_change",
)
assert set(obs["facts"]) == set(required)
boundary_pass = all(obs["facts"][k] == dict(expected=True, observed=True, status="PASS") for k in required)
assert obs["status"] == "PASS" and boundary_pass
assert not run["guard_events"] and not run["blocked_page_requests"] and not run["page_errors"]
assert run["browser"]["product"] == "Chrome/158.0.8127.89"
assert obs["served_before"] == obs["served_after"] and len(obs["served_after"]) == 7
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
custody = json.loads((ROOT / "custody-before.json").read_text())
assert custody["probe_sha256"] == sha(ROOT / "probe.py")
for path, digest in obs["served_after"].items():
    name = "index.html" if path == "/" else path[1:]
    assert digest == custody["package_sha256"]["nexus/management/static/" + name]
wheel = Path("G:/NexusQualification/ux-stage06-runtime/candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl")
with zipfile.ZipFile(wheel) as z:
    source = z.read("nexus/utilities/profile_inventory.py")
    assert hashlib.sha256(source).hexdigest() == custody["package_sha256"]["nexus/utilities/profile_inventory.py"]
source_copy = ROOT / "source-profile_inventory.py"
assert not source_copy.exists()
source_copy.write_bytes(source)
return_line = next(i for i, line in enumerate(source.decode().splitlines(), 1)
                   if 'return "managed_account" if "auth-user-pass"' in line)
assert old["critical_ledger"]["managed_problem_origin"] == "NOT_RUN"
inherited = {k: v for k, v in old["critical_ledger"].items() if k != "managed_problem_origin"}
assert inherited and all(v == "PASS" for v in inherited.values())
spec = importlib.util.spec_from_file_location("unchanged_semantic_evaluator", PARENT / "evaluate.py")
evaluator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluator)
auth_rec = next(v for k, v in old["actual_expected_observed_status_and_source_cohorts"].items()
                if k.endswith("j_bb18o1"))
assert evaluator.auth_semantic_clear(auth_rec["observations"]["facts"])
paths = [
    "resolution-freeze.md", "probe.py", "finalize.py", "custody-before.json", "custody-after.json",
    "probe.log", "probe.exit.txt", "output.txt", "historical-review-ad9.json", "source-profile_inventory.py",
    str((output / "observations.json").relative_to(ROOT)).replace("\\", "/"),
    str((output / "report.json").relative_to(ROOT)).replace("\\", "/"),
]
result = dict(
    disposition="L01 PASS_SCOPED; L02 PASS_SCOPED; L03 HOLD/NOT_RUN",
    core=old["core"], evidence_commit=old["evidence_commit"],
    application_change_since_ad9=False,
    wheel_sha256=old["wheel_sha256"], package_manifest_sha256=old["package_manifest_sha256"],
    governing_requirement_before="Contextual account repair with exact trusted targets, original B/D/incarnation, secret/auth/CAS/visibility/cleanup protections. Independent matrix additionally assumed an enabled fresh managed problem-row origin.",
    governing_requirement_after="Same protected goal; parent-authorized canonical interpretation permits repair only from trusted known managed metadata. Unknown blocked/missing records cannot invent managed credential policy. Qualify reachable stale-disabled safety and trusted normal origin, not fictitious fresh-enabled problem activation.",
    resolution_authority="Explicit parent instruction on the ad9 remaining obligation, supplied before this probe. No parser, security or backend policy change authorized or made.",
    source_evidence=dict(
        profile_inventory=dict(path="src/nexus/utilities/profile_inventory.py",
            sha256=hashlib.sha256(source).hexdigest(), inspect_lines="127–147",
            managed_success_return_line=return_line,
            meaning="Managed marker is assigned from successful _parse return only; blocked/missing leaves none."),
        app=dict(path="src/nexus/management/static/app.js",
            sha256=custody["package_sha256"]["nexus/management/static/app.js"],
            lines="548–553, 571, 690–695",
            meaning="Fresh problems use missing/nonstatic; stale uses selected previous records; account action is disabled without fresh inventory."),
    ),
    split_managed_problem_origin=dict(
        historical_fresh_enabled=dict(
            historical_status="NOT_RUN", corrected_status="NOT_APPLICABLE",
            reason="Fresh enabled managed problem-row state is canonically unreachable under this backend; this applies only to that assumption, not all account repair or L01/L02.",
            prior_hold_receipt_sha256=expected_old,
            failed_fixture_records=[
                "runs/problem/nexus-diagnostics-browser-l1q81qsk/observations.json",
                "runs/problem/nexus-diagnostics-browser-nacatguk/observations.json",
            ],
            historical_false_assumption_never_relabelled_PASS=True,
        ),
        actual_stale_disabled_safety=dict(status="PASS", expected_observed=obs["facts"],
            negative_scope="A real activation attempt through the unchanged native visibility helper was rejected because the visible button was disabled. No browser click/handler delivery is claimed; no hidden control or private handler invoked."),
        trusted_endpoint_origin=dict(status="PASS",
            prior_specific_cases="Original actual context/disappearance cohort 7r2k8lvh and core cohort0gswum9a, unchanged and separately named.",
            new_recovery="This probe also actually proves successful fresh Refresh, normal managed action enabled, exact target review and exact original-row focus return with unchanged B/D."),
    ),
    scoped_acceptance_basis=dict(
        inherited_critical_ledger=inherited,
        new_required_reachable_boundary_pass=boundary_pass,
        strict_derived_auth_semantics_preserved=True,
        historical_receipt="historical-review-ad9.json",
        historical_receipt_sha256=expected_old,
        source_cohort_rule="Historical observed results retain their exact executing sampler versions, first failures and statuses in the archived receipt. This is a composite scope disposition, not all final-sampler reruns or unchanged full-matrix acceptance.",
        exit_rule="Seven original named exit/hidden-submit partial facts remain partial facts; separate completed cleanup-only cohort retained. No completed-exits-run claim.",
    ),
    new_actual_execution=dict(
        population="One owned Chrome158 canonical server/HTTP/UI probe, fourteen actual critical checks, no retries.",
        before_after_custody="All92 source/src/root/wheel/installed hashes and all5 entrypoints match pinned prior Git-bound package before/after; seven actual served assets match before/after.",
        custody_sha256=sha(ROOT / "custody-before.json"),
        sampler_sha256=sha(ROOT / "probe.py"), observations=obs,
        guards="Original numeric-loopback/owned-browser/Fetch guards unchanged; zero guard events, blocked page requests or page errors.",
        mutation="Exactly one synthetic managed profile import; explicit native membership selection only. No account/service mutation, activation, stored-account/config change, autowiden or secret entry.",
    ),
    preserved_limits=old["scope_limits"],
    limit_resolution="Only the prior managed problem-origin HOLD in those historical limits is resolved under this explicit canonical split. All other prior scope limitations remain; no rejection-specific unrecorded counter, full-suite, human, ordinary-install, native-method/full-product or live acceptance invented.",
    L03="Unimplemented batch/archive/labels obligation remains HOLD/NOT_RUN. Not deleted, delivered or globally not-applicable.",
    unchanged_history=dict(original_review_still_sha256=sha(PARENT / "review.json"),
        original_requirement_freeze=old["original_frozen_requirements_sha256"],
        original_candidate_plan=old["candidate_plan_sha256"],
        original_wrong_literal_auth_failures="Preserved; strict semantic acceptance still requires every recorded cleanup atom, actual401, valid no-replay notice and no restoration/replay.",
        baseline_saved_truth_false="Preserved; existing corrected evaluator/canary evidence inherited, not rerun or changed."),
    artifacts={p: dict(sha256=sha(ROOT / p), bytes=(ROOT / p).stat().st_size) for p in paths},
    publication_allowlist="This versioned review plus listed artifacts only; never own fixture state/keys/config/envelopes/tokens/private-logs/browser-profile residue. No author/register/Git writes or polling.",
    next="Parent may promote scoped L01/L02 under the stated canonical interpretation. No further reviewer work authorized by this result.",
)
dest = PARENT / "review-v2.json"
assert not dest.exists()
dest.write_text(json.dumps(result, indent=2) + "\n")
assert sha(PARENT / "review.json") == expected_old
print("review_v2_sha256=" + sha(dest))
print("probe_sha256=" + sha(ROOT / "probe.py"))
