"""Allowlisted evidence index only; never collect private fixture state/logs."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
output = Path((ROOT / "baseline-output.txt").read_text())
capacity = json.loads((output / "capacity.json").read_text())
runtime = json.loads((output / "report.json").read_text())
custody = json.loads((ROOT / "custody-before.json").read_text())
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
assert capacity["served_before"] == capacity["served_after"]
assert runtime["browser"]["product"] == "Chrome/158.0.8127.89"
assert runtime["guard_events"] == [] and runtime["blocked_page_requests"] == runtime["page_errors"] == 0
allowlist = [
    "independent-preparation.md", "custody.py", "sampler.py", "test_capacity.py", "finalize.py",
    "custody-before.json", "custody-after.json", "baseline-first.log", "baseline-first.exit.txt",
    "capacity-tests.log", "capacity-tests.exit.txt", "custody-after.log", "custody-after.exit.txt",
    str((output / "capacity.json").relative_to(ROOT)).replace("\\", "/"),
    str((output / "report.json").relative_to(ROOT)).replace("\\", "/"),
]
for name in ("baseline-first.exit.txt", "capacity-tests.exit.txt", "custody-after.exit.txt"):
    raw = (ROOT / name).read_bytes()
    assert raw.decode("utf-16" if raw.startswith(b"\xff\xfe") else "utf-8-sig").strip() == "0"
record = dict(
    disposition="EARLY_FROZEN_REQUIREMENTS_AND_TWO_TASK_BASELINE_CAPACITY; NOT_STAGE06_ACCEPTANCE",
    baseline=custody["baseline"],
    baseline_cohort="Exact candidate5 source src/root, installed and wheel; all92 plus5 console entrypoints; no Stage06 candidate",
    wheel_sha256=custody["wheel_sha256"],
    declared_package_manifest_sha256="1fd21357e0b608c8a6d6906362e367977ae60c7e00f0c4cecce8971252c8ec69",
    custody_before_after_sha256=sha(ROOT / "custody-before.json"),
    source_before_note="sampler preflight checked all92 candidate5-source src/root and installed hashes before app execution; custody.py after rechecked Git/wheel/src/root/installed. Initial custody-before also checked all92 Git/root/wheel/installed and all5 entrypoints.",
    requirements_freeze_sha256=sha(ROOT / "independent-preparation.md"),
    sampler_sha256=sha(ROOT / "sampler.py"), tests_sha256=sha(ROOT / "test_capacity.py"),
    qualified_original_script_hashes=custody["harness_sha256"],
    original_helpers_sha256="e9e1921cf4e558bfc8ceafa0d7c6b48d934950db0d9051d70b9a9bcfaf84a6c0",
    actual_population="One owned Chrome/HTTP fixture run, two linked tasks, 23 observed booleans; five tiny strict evaluator tests, no second browser replay.",
    actual=capacity,
    safety=dict(browser=runtime["browser"]["product"], guard_events=0, blocked_requests=0, page_errors=0,
                served_asset_count_before_after=7, ordinary_browser_profile=False, live_operations=False),
    already_correct=[
        "Accepted single-file managed import: actual201/persisted profile, no automatic account assignment or service selection, exact original B/D/incarnation and return/search focus.",
        "One real200 account PUT to exact UK:s06-one only, not service members UK:a/UK:c; DE:d envelope and unrelated service/config fields preserved privately.",
        "Save clears inputs, no observed storage/URL/string-console leak, no hidden service save/runtime action/retry.",
        "AccountStore revision really changes; service Save fenced and original B/D retained until actual explicit Stage05 review/accept of new CAS. Accept itself does not save.",
    ],
    material_baseline_observation=dict(
        id="S06-A0-EXIT-RETENTION",
        observation="Type own synthetic password into existing account input, activate native library-close, observe nonempty hidden password input; hidden input rejects focus. Reopen and clear via actual input. No request was sent.",
        interpretation="Existing library exit does not provide Stage06's secret-clearing contextual cancellation. Not an observed secret leak, auth loss failure, broken canonical store or proof that a dedicated Cancel exists.",
        reproduction="After explicit account task/review, editor-library -> account-password synthetic input -> library-close -> account-password.value remains nonempty; sampler stores only false boolean.",
        scope="Exact immutable Stage05 baseline only; not an author/candidate finding.",
    ),
    contextual_task_observation="After actual accepted import the UI requires manual lookup/check of UK:s06-one in generic account list (no automatic selection). Existing manual explicit target handling is correct; context-specific reviewed handoff remains an obligation, not a demonstrated backend defect.",
    first_false_predicate=dict(
        field="saved_not_live_truth", actual=False,
        source="sampler.py expects /not.*verified/; exact immutable app source message uses 'No runtime credentials were changed or verified'.",
        disposition="Overnarrow text predicate retained unchanged; no saved/live product defect inferred. This task truth assertion is NOT_QUALIFIED from actual evidence; no browser replay or green relabelling.",
    ),
    limits=[
        "No complete L01/L02/L03 qualification; all listed unexecuted branches remain NOT_RUN, including Control/blocked/empty contextual entry, duplicate/invalid/blocked imports, transport/refresh/auth/cleanup cases.",
        "L03 batch/optional labels are explicitly deferred; single-file scope needs no new schema/backend policy/framework.",
        "Initial working-copy register read exposed producer observations before exact immutable a2 register recovery. No Stage06 code/assets inspected; fully blind rationale preparation cannot be claimed. Exposure retained in original freeze.",
        "Pinned private/native method authority was not newly recovered in this bounded task; no native-method certification. Prior G00/G17/human/ordinary-install/full-product holds remain separate.",
        "Native DOM handlers/checkbox/file UI and read-only app state instrumentation reused qualified helpers; not physical pointer timings, full accessibility/zoom or human acceptance.",
        "No first-access IO/replay/source polling, author Stage06 code inspection, old lab mutation, Docker, real credentials/profiles/token export/clipboard or live operation.",
    ],
    artifacts={name: dict(sha256=sha(ROOT / name), bytes=(ROOT / name).stat().st_size) for name in allowlist},
    publication_allowlist="Only files indexed above plus this review.json; do not copy runs/**/state, keys, config/envelopes, private-logs, browser-profile residue or raw host logs.",
    next="Return this early capacity/requirements result; wait for parent-relayed reproduction or explicitly supplied immutable Stage06 candidate. No polling/repeated baseline work.",
)
assert sum(len(f) for f in capacity["tasks"].values()) == 23
dest = ROOT / "review.json"
assert not dest.exists()
dest.write_bytes((json.dumps(record, indent=2) + "\n").encode())
print("review_sha256=" + sha(dest))
print("sampler_sha256=" + sha(ROOT / "sampler.py"))
print("tests_sha256=" + sha(ROOT / "test_capacity.py"))
print("requirements_sha256=" + sha(ROOT / "independent-preparation.md"))
