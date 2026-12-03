"""Public-safe independent canonical2 result: booleans/counts, source hashes only."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from evaluate import INDEX, RULES, qualify_scope, valid_case

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def text(path):
    raw = path.read_bytes()
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")


assert sha(ROOT.parent / "review.json") == "c4f6300ec96d883eacb5afd5428d4c79d1c076698c1c84e01d98e8b0169256a4"
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
assert (ROOT / "full-custody-before.json").read_bytes() == (ROOT / "full-custody-after.json").read_bytes()
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after-final.json").read_bytes()
assert (ROOT / "full-custody-before.json").read_bytes() == (ROOT / "full-custody-after-final.json").read_bytes()
custody = json.loads((ROOT / "custody-before.json").read_text())
full = json.loads((ROOT / "full-custody-before.json").read_text())
for name, digest in custody["frozen_sha256"].items():
    assert sha(ROOT / "frozen" / name) == digest
cohorts = {
    "runs/status/nexus-diagnostics-browser-n569iyts": "sampler-first.py",
    "runs/expiry/nexus-diagnostics-browser-6gfugrs3": "sampler-first.py",
    "runs/cleanup/nexus-diagnostics-browser-xrwxxksn": "sampler-first.py",
    "runs/boundaries/nexus-diagnostics-browser-bul1yuai": "sampler-first.py",
    "runs/boundaries/nexus-diagnostics-browser-e2dvwuak": "sampler-v2.py",
    "runs/boundaries/nexus-diagnostics-browser-4iqu8smh": "sampler-v3.py",
    "runs/capacity/nexus-diagnostics-browser-iu8yb_6q": "sampler-v3.py",
    "runs/capacity/nexus-diagnostics-browser-fy5cjjnq": "sampler-v4.py",
    "runs/capacity/nexus-diagnostics-browser-3o9ualbk": "sampler-v5.py",
    "runs/foreign-restart/nexus-diagnostics-browser-k92xph8s": "sampler-v7.py",
    "runs/capacity/nexus-diagnostics-browser-rcvav06n": "sampler-v8.py",
    "runs/age-gap/nexus-diagnostics-browser-hdpvv8e3": "sampler.py",
}
assert {p.parent.relative_to(ROOT).as_posix() for p in (ROOT / "runs").glob("*/*/observations.json")} == set(cohorts)
records = {}
artifacts = set()
for name, script in cohorts.items():
    path = ROOT / name
    obs = json.loads((path / "observations.json").read_text())
    assert obs["application"] == "c340b54c" and obs["artifact"] == "canonical2"
    artifacts.add(name + "/observations.json")
    completed = obs["status"] == "PASS"
    if completed:
        run = json.loads((path / "report.json").read_text())
        assert not run["guard_events"] and not run["blocked_page_requests"] and not run["page_errors"]
        assert run["browser"]["product"] == "Chrome/158.0.8127.89"
        assert obs["served_before"] == obs["served_after"] and len(obs["served_after"]) == 7
        for asset, digest in obs["served_after"].items():
            file = "index.html" if asset == "/" else asset[1:]
            assert digest == custody["package_sha256"]["nexus/management/static/" + file]
        artifacts.add(name + "/report.json")
    records[name] = dict(executing_source=script, source_sha256=sha(ROOT / script),
                         completed=completed, observations=obs)
selected = {}
for case, index in INDEX.items():
    out = Path((ROOT / (index + "-output.txt")).read_text())
    selected[case] = json.loads((out / "observations.json").read_text())
    assert valid_case(case, selected[case])
    assert text(ROOT / (index + ".exit.txt")).strip() == "0"
    source_hash = text(ROOT / (index + "-source.sha256.txt")).strip()
    assert source_hash == records[out.relative_to(ROOT).as_posix()]["source_sha256"]
assert all(qualify_scope(d, selected) for d in ("D01", "D02", "D03", "D04"))
assert sum(len(RULES[c]) for c in RULES) == 60
for name in ("capacity-tests", "capacity-tests-final", "custody-after", "full-custody-after",
             "custody-after-final", "full-custody-after-final", "inheritance"):
    assert text(ROOT / (name + ".exit.txt")).strip() == "0"
for p in ROOT.iterdir():
    if p.is_file() and p.suffix in (".py", ".ps1", ".md", ".log", ".txt", ".json") and p.name != "review.json":
        artifacts.add(p.name)
result = dict(
    disposition="D01 PASS_SCOPED; D02 PASS_SCOPED_HONEST_DISCLOSURE; D03 PASS_SCOPED; D04 PASS_SCOPED",
    application=custody["application"], artifact="CANONICAL_CANDIDATE2_ONLY",
    custody_commit=custody["custody_commit"], affected_evidence_commit=custody["evidence"],
    wheel_sha256=custody["wheel_sha256"], raw92_manifest_sha256=custody["package_manifest_sha256"],
    full2537_proof_sha256=full["original_proof_sha256"],
    custody_before_after_sha256=sha(ROOT / "custody-before.json"),
    full_custody_before_after=full,
    raw_custody_interpretation="Full2537 exact source path/Git-blob population, source/root/wheel/install92/all5 before/after and seven actual HTTP-served asset hashes per completed task. Disposable build retains2534 Git files plus3 regenerated egg-info files; PKG-INFO and entrypoints exactly match wheel metadata. Pre-build2537 copy proof is original producer evidence, not a newly executed historical event. No normalization/source/artifact replacement.",
    requirement_order=dict(
        frozen_oracles_sha256=sha(ROOT.parent / "oracle-freeze.md"),
        candidate_plan_sha256=sha(ROOT / "plan.md"),
        baseline_private_receipt_sha256="c4f6300ec96d883eacb5afd5428d4c79d1c076698c1c84e01d98e8b0169256a4",
        baseline_locator="G:/NexusQualification/ux-stage07-independent-v1/review.json (restricted original; contains prior protected-state fingerprints, NOT included here)",
        order="Original18/4 baseline and frozen D01–D04/INV01–10 read first, then exact committed c340 app/index and canonical2/affected/core receipts. No changing worktree/progress read; no noncanonical candidate1 tests.",
        exposure="Oracles preceded candidate inspection. Artifact heads-ups and the later8ce audit/ID-mapping instructions are acknowledged as post-freeze deltas, not falsely called fully pre-artifact-blind evidence. No audit/changing source/rationale was loaded to redesign or expand current scope.",
    ),
    cases=selected,
    critical_scope={
        "D01": dict(status="PASS_SCOPED",
            actual="Unobserved service in denominator, four actual bound discrete samples, compact3/full4 native disclosure, dry-run invalidation, new actual request recovery, known config generation invalidation, real virtual-browser timer-only expiry retaining visible focus/open detail/scroll/history/B/D without API/probe/write. Dedicated numeric age check matches actual bound HTTP sample within display granularity; actual restart gap disclosure states no continuity/recovery. Fresh server/runtime-adapter objects after listener/session restart show historical-only coverage-lost/unknown.",
            not_claimed="OS-process crash/reboot not newly executed; prior process custody source/proof retained separately."),
        "D02": dict(status="PASS_SCOPED_HONEST_DISCLOSURE",
            actual="Normal task hides raw revision/lifecycle/storage burden; explicit technical/full-history and Advanced native disclosure remain. Exact status->service Control handoff retains original B/D and sends no request. Logs correctly unavailable.",
            full_logging="HOLD_UNIMPLEMENTED_A07. No live stream/filter/pause/resume/redacted-log export delivered or inferred from copy."),
        "D03": dict(status="PASS_SCOPED",
            actual="Installation-wide context, overview/only-chosen native form, encrypted downloads, actual preview safe Cancel/readonly byte equality/visible return, lease expiry refusal, config-stale refusal, actual confirm401 clears capabilities/context/upload, reauth no replay, real foreign-instance encrypted backup refusal. Exact selected archive export/ack/digest disclosure and expiry-before-deletion proof, preserving peers/key/config/history.",
            inherited="Original unchanged backend/session/file-identity/digest/one-use protections and exact canonical2 producer15 are named inherited/source-qualified scope, not fabricated independent replay."),
        "D04": dict(status="PASS_SCOPED",
            actual="Three explicitly consented canonical preparation restores create3 archives; capacity409 preserves all evidence. Contextual archive task, unacknowledged preview blocked, expired review no deletion, fresh exact review deletes only selected archive, native return preserves original repair/upload focus with no automatic repair. One actual committed repair with lost delivery shows uncertainty; hidden-confirm negative and explicit refresh do not replay. Simultaneous config/inventory/status500 retains exact valid Stop plan/cancel focus and unchanged B/D/state.",
            counts="Selected completed capacity cohort:4 history confirm requests =3 explicit preparation+1 explicit committed/lost response;2 archive confirm requests =1 expired/refused+1 selected local deletion. Not2 deletions or automatic work.",
            inherited="Uncertain archive-removal response handling is unchanged and covered by original canonical2 producer15/source-qualified backend boundaries; not called a newly independently executed uncertain-removal case."),
    },
    independent_population="Seven selected completed canonical2 tasks /60 case-scoped actual critical proof entries, including19 append-only observations for16 capacity facts. Common-context/overlapping baseline/producer/earlier attempts are not added as unique coverage.",
    strict_capacity_tests="6/6: actual scoped ledger, missing timer focus, NOT_RUN/integer truthiness, wrong confirm count, first-false/later-true repeat preservation, unavailable-copy cannot qualify D03. Original baseline4 source/oracles preserved, not rerun.",
    first_failures_and_cohorts=[
        "Initial full_custody-first.py incorrectly required all tracked generated build metadata to stay Git-identical post-build. Three egg-info differences diagnosed with all2537 immutable source files verified. Exact first source/assertion/mismatch public hashes retained. Application/raw source never normalized or modified.",
        "First two boundaries runs reached real backup200 then preview500 because the reviewer constructor function lacked HistoryRecovery.MAX_TRANSFER. Second adds only status/category diagnostics. Replace wrapper with actual subclass preserving class constants and supported monotonic injection; affected boundaries then passes. No product fix, larger body limit or oracle relaxation.",
        "First capacity run reached real capacity hold/list/export200 then local Windows PermissionError while reading not-yet-complete download. Archive-only completion handling left next attempt exposed to the same initial-backup race. Both sources/logs/partial HTTP facts retained. Read complete JSON with same100x50ms budget for both downloads; no repeated export, permission change or weakened ciphertext check.",
        "Completed pre-append capacity report remains exact earlier cohort. Collector allowed repeated keys to overwrite earlier observations; it is not the final both-phase acceptance cohort. Preserve exact sampler-v7 and older outputs, add append-only repeated observations/AND acceptance and one narrow affected capacity replay. Final selected cohort proves both export/ack/digest phases; negative canary prevents erasing first false.",
        "First foreign-restart attempt returned PermissionError before exercise/observations. Exact source/log/exit preserved; no candidate task result claimed. One serialized fresh retry with unmodified guards succeeds. No browser-startup reliability guarantee or product defect inferred.",
    ],
    exact_all_attempts=records,
    preexercise_failed_attempt=dict(case="foreign-restart-first", executing_source="sampler-v6.py",
        source_sha256=sha(ROOT / "sampler-v6.py"), exception="PermissionError", observations="NOT_RUN_before_exercise",
        logs="foreign-restart-first.log / .exit.txt / -source.sha256.txt"),
    inherited_boundaries=json.loads((ROOT / "inherited-boundaries.json").read_text()),
    scoped_ceilings=[
        "Management-only synthetic trusted admission/terminal executor and simulated lifecycle fixture; no live VPN, real traffic/route operational proof, broker/firstaccess/clipboard or creation review/repair.",
        "Full logs delivery is mandatory but unimplemented HOLD under D02/A07; D03 PASS comes from actual encrypted repair/archive cases, not unavailable copy. Conditional L03 batch/labels remains held.",
        "No newly executed OS-process crash/reboot/process6 suite or all original archive15 replay; source/producer inheritance explicitly labelled. No source262/625/1194/full/Docker/genuine zoom/native114 reruns.",
        "Q01 only named isolated task/evaluator scope; parent owns final full populations. Q02 responsive/zoom/assistive checks and Q03 paired human/end-to-end review are not qualified by these empty-capture task reports. No human satisfaction, ordinary installer, native-method/G00/G17, full-product, publication or live acceptance.",
        "A01/A02 later composition hypotheses, A04/A05 live/probe classification and A09 publication currentness are not erased or claimed completed. Audit ID typo caused no replay.",
    ],
    privacy="Public receipt contains source/package/static hashes and allowlisted booleans/counts only. Actual protected key/config/instance/history bytes/fingerprints and preview/session/ciphertext/caps remain unexported in owned private fixture state. No new restricted fingerprint log was needed; the original baseline restricted hash locator is retained rather than copied.",
    artifacts={name: dict(sha256=sha(ROOT / name), bytes=(ROOT / name).stat().st_size) for name in sorted(artifacts)},
    publication_allowlist="This receipt and indexed reviewer source/observations/runner reports/test logs plus pinned public source manifests only. Never recursively copy runs/**/state, private-foreign*, owned-downloads, private-logs, profiles, keys/config/envelopes/token/identity files or Chromium cache.",
    writes="Only G:/NexusQualification/ux-stage07-independent-v1/candidate2. Original baseline and all earlier attempts unchanged. No owner/register/Git write/push, progress polling or creation task inspection.",
    no_material_product_defect_observed=True,
    next="Parent final full/Docker/genuine zoom/integration/readback and currentness map. No broader reviewer replay or implementation change authorized by this scoped result.",
)
dest = ROOT / "review.json"
assert not dest.exists()
dest.write_text(json.dumps(result, indent=2) + "\n")
print("review_sha256=" + sha(dest))
print("sampler_sha256=" + sha(ROOT / "sampler.py"))
print("tests_sha256=" + sha(ROOT / "test_capacity.py"))
