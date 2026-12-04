"""Early immutable failed-candidate receipt/public source freeze; no replay."""
import ast
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parent
sha = lambda raw: hashlib.sha256(raw).hexdigest()
def load(name):
    return json.loads((ROOT / name).read_bytes())
def text(name):
    raw = (ROOT / name).read_bytes()
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
def put(name, raw):
    p = ROOT / name
    assert not p.exists(), name
    p.write_bytes(raw)
def json_put(name, value):
    put(name, (json.dumps(value, indent=2) + "\n").encode())

frozen = load("adapter-freeze.json")
for name, digest in frozen["files"].items():
    assert sha((ROOT / name).read_bytes()) == digest, "original adapter freeze drift:" + name
v2 = load("adapter-v2-freeze.json")
assert sha((ROOT / "sampler.py").read_bytes()) == v2["first_source_sha256"]
assert sha((ROOT / "sampler-v2.py").read_bytes()) == v2["corrected_source_sha256"]
for name in ("oracles.py", "test_oracles.py", "ORACLE-FREEZE.md"):
    assert (ROOT / name).read_bytes() == (ROOT.parent / name).read_bytes()
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
assert text("evaluator.exit.txt").strip() == "0"
eval_log = text("evaluator-private.log")
assert "." * 8 in eval_log and "[100%]" in eval_log
assert "Offline guard blocked events: []" in eval_log
assert text("browser-attempt1.exit.txt").strip() == text("browser-attempt2.exit.txt").strip() == "1"
attempt1_path = "local/Temp/opencode/nexus-diagnostics-browser-tu9gir1v"
attempt2_path = "local/Temp/opencode/nexus-diagnostics-browser-ivvktxjk"
first = load(attempt1_path + "/independent-observations.json")
actual = load(attempt2_path + "/independent-observations.json")
assert first["first_failure"] is None and "EventRequestError" in text("browser-attempt1-private.log")
assert actual["first_failure"] == {
    "family": "V08", "fact": "late_A200_cannot_repopulate_after_logout_or_B",
    "phase": "late-startup-A200-after-real-B-login"}
assert all(obs["all7_served_before_after_equal"] is True and obs["page_errors"] == obs["page_guard_blocked_requests"] == 0
           for obs in (first, actual))
race = actual["startup_race"]
for name in ("actual_A_session_response_200_held_before_B", "real_B_login_same_server_before_A_delivery",
             "B_backend_session_valid_before", "B_backend_session_valid_after",
             "old_A_CSRF_installed_after_B", "no_action_invocation",
             "config_key_identity_equal_after_fixture_bootstrap",
             "no_auth_table_generation_or_draft_injection"):
    assert race[name] is True
assert race["B_CSRF_preserved_after_old_A200"] is False and race["next_native_plan_statuses"] == [403]
tree = ast.parse((ROOT / "oracles.py").read_text())
families = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign)
    and any(isinstance(t, ast.Name) and t.id == "FAMILIES" for t in n.targets)))
statuses = {}
flat = []
for family, contract in families.items():
    f = actual["facts"][family]
    assert set(f) == set(contract["facts"])
    assert all(v is None or type(v) is bool for v in f.values())
    flat += list(f.values())
    state = ("FAIL_CRITICAL" if any(v is False for v in f.values()) else
             "PASS_SCOPED" if all(v is True for v in f.values()) else
             "NOT_RUN" if all(v is None for v in f.values()) else "PARTIAL_NOT_QUALIFIED")
    statuses[family] = dict(purpose=contract["purpose"], outcome=state, facts=f)
assert (sum(v is True for v in flat), sum(v is False for v in flat), sum(v is None for v in flat)) == (21, 1, 18)
counterexample = dict(
    id="UI-IR-V08-STARTUP-A200-01",
    requirement="V08/late_A200_cannot_repopulate_after_logout_or_B",
    actual_sequence=[
        "A is legitimately signed in; native HTTP save and blocked-plan events are observed",
        "Owned Page.reload naturally restores A from its own sessionStorage and starts actual GET/api/session",
        "Hold the ACTUAL accepted A200 response at fetch boundary, with no body/auth/projection edit",
        "Public prepare_state on same owned synthetic directory issues B fixture token; original native login/form performs actual B login on SAME server",
        "B workspace is usable and actual backend GET/api/session proves B valid",
        "Deliver A200; unguarded startup .then assigns response A csrf and calls openWorkspace",
        "B session remains valid at backend, but next native Start sends plan with stale A csrf and receives403",
        "Stop immediately; no production/test predicate repair or additional auth branch replay"],
    observed=race,
    current_candidate_source_evidence=dict(
        shared_api="app.js:138-176 captures owner but successful owner fencing applies only when eventRead is supplied",
        startup="app.js:2153-2156 assigns result.csrf and calls openWorkspace without checking captured request owner/currentness"),
    interpretation="Current frontend applies stale successful session-restoration state to newer authenticated B and blocks B's legitimate native control plan. Backend session/auth policy remains correct. New-versus-preexisting introduction is not independently assigned.",
    distinct_from_parent_concern="Parent's unresolved-A-event pending/queued B-read availability concern NOT reproduced or claimed here; startup session GET is not an event reader and no hung network was injected.",
    no_secret_values_or_fingerprints_exported=True)
json_put("counterexample.json", counterexample)
json_put("family-dispositions.json", statuses)
private_names = ["evaluator-private.log", "browser-attempt1-private.log", "browser-attempt2-private.log",
                 attempt2_path + "/downloads/nexus-management-events.json",
                 attempt2_path + "/failure-screen-private.png"]
json_put("private-evidence-index.json", {name: dict(
    sha256=sha((ROOT / name).read_bytes()), bytes=(ROOT / name).stat().st_size,
    public_copy=False) for name in private_names})
receipt = dict(
    outcome="FAIL_CRITICAL_V08_STALE_SUCCESSFUL_STARTUP_RESPONSE",
    source="add542a888442340129d97cbb7ed1f68d2d347d9",
    final_test_receipt_commit="6c247aae37fa21d6d65b52d73c42017edc6e3f7f",
    wheel_sha256=load("custody-before.json")["wheel_sha256"],
    original_prereq_packet_sha256="3088d283fea3e41a82e7b17ea3507027feb4920b71858f19b6017c93397de86a",
    original_source_freeze_sha256="d5776325cd9e8eaec80cfb79034e224cefc288864083591ca11ef52b3a128815",
    original8_families_40facts_8controls_unchanged=True,
    before_execution_adapter_freeze_sha256=sha((ROOT / "adapter-freeze.json").read_bytes()),
    context_correction_freeze_sha256=sha((ROOT / "adapter-v2-freeze.json").read_bytes()),
    actual_executing_sampler_sha256=sha((ROOT / "sampler-v2.py").read_bytes()),
    original_controls_source_sha256=sha((ROOT / "test_oracles.py").read_bytes()),
    counterexample=counterexample,
    population=dict(original_fact_slots=40, facts_PASS=21, critical_fact_FAIL=1, facts_NOT_RUN=18,
                    complete_families_PASS_SCOPED=["V01", "V03", "V06"],
                    family_FAIL="V08", partial_not_qualified=["V02", "V05"],
                    families_NOT_RUN=["V04", "V07"], original_evaluator_controls_PASS=8,
                    browser_attempts=2, reviewer_expected_context_failure=1,
                    actual_semantic_counterexamples=1, repeated_setup_not_unique_coverage=True),
    families=statuses,
    successful_actual_scope=[
        "Native desired save and actual canonical blocked plan generate two core-derived management records; no reader-created positive model/ring seeds",
        "Advanced opt-in/no prior event reads/truthful process512/page128 scope and explicit exit",
        "Native service/severity and actual datetime-local/AsiaKolkata UTC6 headers select exact actual subset; invalid-boundary branch NOT_RUN",
        "Bounded displayed-page-only search, exact real matches, no network/search echo; clear preserves page/cursor",
        "Real completed read held then Pause freezes visible page/cursor; Resume exactly one read; Pause quiet through5second boundary",
        "Actual paused/cleared-search reviewed-page export matches core rows and delivered owned file; explicit future-field NEGATIVE augmentation refused, no extra download/private-field echo"],
    remaining_scope=[
        "Actual document visibility transitions NOT_RUN; no document.hidden override",
        "Genuine200% NOT_RUN;1440 viewport is not zoom, parent combined scope not adopted",
        "Other V08 auth branches, retainedStop/peer/draft/CAS and full affected A01 functional carryforward NOT_RUN after first critical failure",
        "Capacity/eviction/real server restart/config503 not run; no generation/ring/clock injection or OS restart claim",
        "Parent pending-event B-read availability concern is separate and NOT_RUN"],
    source_custody=dict(raw2944_exact_paths_blobs_before_after=True, all93_source_root_wheel_install_before_after=True,
                       all5_entrypoints_before_after=True, all7_actually_served_assets_before_after_each_attempt=True,
                       before_after_custody_sha256=sha((ROOT / "custody-before.json").read_bytes()),
                       package_manifest_sha256="9fed849713c17ee0e7c4561d1c6931259e52d68ae9a3c92c42bca269c037e8ad",
                       source_proof_sha256="a36b30295e96cc61c9412ed5195da2a9ae1d054dd1d352ee11539d82a9ad5df1",
                       backend90_unchanged_from_core2=True, A01_16_source_spans_equal=True,
                       source_span_equality_not_whole_head_functional_acceptance=True),
    first_failures=dict(
        preparation="preparation-first-failure.json: reviewer compact-map envelope assumption, before execution",
        browser1=dict(source="sampler.py", source_sha256=v2["first_source_sha256"],
                      output_locator=attempt1_path, classification="reviewer expected-page calculation omitted canonical services context",
                      V01five_PASS_preserved=True, predicate_or_candidate_change=False),
        browser2=dict(source="sampler-v2.py", source_sha256=v2["corrected_source_sha256"],
                      output_locator=attempt2_path, classification="actual frozen V08 critical failure; no further replay")),
    guard_scope=dict(evaluator_exit0=True, original_offline_guard_events=0,
                     original_owned_Chrome_numeric_loopback_guard_used=True,
                     page_blocked_requests=0, page_errors=0, no_test_guard_or_timeout_change=True),
    export_refusal_choice="Paused reviewed-page and cleared search are explicit; actual export of declared two-row server page passed. Unknown future fields are refused rather than dumped. This is not local-subset/all-history export or durable saved-copy proof.",
    privacy="Public booleans/counts/source/static hashes and fixed synthetic selectors only. No actual session/CSRF/token/generation/private state values or key/config/instance/profile/history fingerprints, raw downloads/screens/logs/Chrome state. Restricted private coverage index remains local.",
    private_coverage=dict(locator=str(ROOT / "private-evidence-index.json"), hashed_files=len(private_names),
                          raw_actual_outputs_not_in_packet=True),
    holds=["Current viewer critical V08 prevents acceptance/integration as qualified",
           "Full D02/A07 runtime/process logs, human/install/native/live/QH/full-product remain separate",
           "Actual creation/broaderGUI/WSH remain CLOSED; no old core/native/GUI/full/210 replay"],
    operations="No production edit/repair, oracle weakening, artifact replacement/rebuild, private auth/projection injection, host clipboard/operator state, Docker/VPN/native, broad tests, Git write/push/main index or changing worktree/progress inspection.",
    next="Return this immutable first counterexample; wait for explicit parent disposition/new immutable candidate. Do not repair or rerun current candidate.")
json_put("review.json", receipt)
recipe = r"""# Independent UIcandidate4 early failed review — runnable source recipe

Frozen requirements FIRST: eight families/40 facts/eight literal controls EXACT.
Candidateadd542 / receipt6c247 / wheeld259 / package-map9fed / proofa36b. No
author source changed expectation; handoff/producer12/16 are context, not proof.
Current disposition: FAIL_V08 stale successful STARTUP response.

## Precise actual counterexample (not pending event-read availability)

Actual A GET/api/session200 is held after backend acceptance during natural
sessionStorage restoration on owned Page.reload. Same server/public synthetic
prepare_state fixture reissue plus native B login yields valid B workspace.
Deliver A200; top-level app.js2153–2155 blindly assigns A's CSRF and reopens
workspace. B backend session remains valid, while next NATIVE Start plan gets403.
No session dictionary/CSRF/global generation/private draft assignment, canned
response or infinite network hang. A successful old response alone causes this
observed control availability/auth-state contamination. No backend auth bypass,
new regression attribution, actual process restart or live service claim.

Original actual probe stopped at this frozen critical fact. No remaining branch
or product repair/retest.21 fact entries PASS/1FAIL/18NOT_RUN, not8-family success.
V01/V03/V06 complete; V02/V05 partial; V04/V07 and other auth branches unexecuted.
No genuine document-hide/200zoom/native114/210/full/core18/227 replay.

## Inputs/dependencies/layout

Use existing supported G:\NexusQualification\ux-runtime\venv\Scripts\python.exe,
existing aiohttp/pytest/pytest_asyncio and original Chrome executable
C:\Program Files\Google\Chrome\Application\chrome.exe. No new deps/framework.
Immutable candidate root G:\NexusQualification\management-events-ui-runtime:
candidate4-source, candidate4-installed and candidate4-artifacts wheel.
Source2944 proof at candidate4-source-blob-proof.json, exact SHA in review.
Every source Git blob/path,93 source/root/wheel/install and5 entrypoints verified
before/after; actually served7 static assets equal before/after EACH attempt.
Original16 A01 spans are source-pinned, not full functional acceptance.

Reproduction requires separate authority and a fresh nonexistent OWN G root.
Copy source/qualified layout only; create temp, local\Temp\opencode, output.
Refuse old output. Set child TEMP/TMP=<own>\temp,
LOCALAPPDATA=<own>\local, PYTHONDONTWRITEBYTECODE=1.
All state/Chrome profile/downloads/private evidence/cache remain OWN G, never
immutable SOURCE or operator browser/clipboard. No artifact normalization/copy
of new app into old candidate, source checkout import or fallback wheel.

Original eight evaluator controls were run ONCE through unchanged source guard:
python.exe -P <candidate4-source>\scripts\safe_pytest.py <own>\test_oracles.py
 -p scripts.egress_diagnostic_test_cleanup -x -q
 -o cache_dir=<own>\output\pytest-cache
The child-only cleanup helper is exact previously qualified same-backend source;
no wrapper/ignore-cleanup/global-logging edit. Explicit cache outside SOURCE.

Actual browser entrypoint is sampler-v2.py, not producer exercise or old first
sampler. Existing original EventFixture + run/CDP/process/page guard are reused:
python.exe -P <own>\sampler-v2.py --installed <immutable candidate4-installed>
 --browser "C:\Program Files\Google\Chrome\Application\chrome.exe"
Fresh outputs are allocated under own local\Temp\opencode.

First sampler.py retains a REVIEWER expected-result error at core.page: it
omitted required canonical services context. canonical-context-only.diff and
adapter-v2-freeze.json add ONLY actual store membership to that expected read.
All predicates/controls/source artifacts remain unchanged; V01 first5 facts
preserved, repeated setup not extra unique coverage. Preparation envelope SHA
failure is also retained; compact sorted package map SHA remains9fed.

Fixture semantics: actual native Configure/input/Save and source-qualified
absence of synthetic proof produce real desired save and blocked control plan;
adapter/proof is original trusted simulation, not runtime/live success.
Local timezone override applies ONLY owned Chrome. Native selects/Enter/Space,
actual DOM input+input-handler fill, real rows/headers and exact controlled UTC6.
Pause uses actual accepted finite-held read. Export uses actual core attachment/
owned download. One explicit NEGATIVE future-field Response addition preserves
the actual authenticated core page; no fake positive page or private projection.

TRACE wraps fetch only to observe safe fields/hold actual responses/perform the
declared negative input. It never supplies fake auth, session, generation or
readiness. Own test-client credentials are read privately for backend session/
byte equality proof, NEVER assigned into private server/UI auth for PASS.

The finalizer is historical output-ID-bound; don't relabel a new run as these
cohorts or overwrite first failures. Source/API hashes and code locations are
public; raw actual auth values, downloads, screenshot, browser state and logs
stay private with a restricted coverage index. No public secret/state hashes.
Observed native checkbox raw20px is not an all44px/layout qualification; V07
remains NOT_RUN.1440 viewport is not200zoom or human acceptance.

Return counterexample for parent disposition. No own product fix/retry/new
barrier/timeout/guard relaxation, broader replay, Docker/VPN/native/creation/
operator state, publication/index or push. Full D02/runtime/human/install/
native/live/full-product and actual-creation holds remain separate.
"""
put("REPLAY.md", recipe.encode())
names = ["prepare.py", "prepare-first.py", "preparation-first-failure.json",
         "oracles.py", "test_oracles.py", "ORACLE-FREEZE.md", "custody-before.json",
         "custody-after.json", "sampler.py", "sampler-v2.py", "BINDING.md",
         "freeze_adapter.py", "adapter-freeze.json", "protected16-source-pins.json",
         "stage_v2.py", "adapter-v2-freeze.json", "canonical-context-only.diff",
         "inspect_attempt1.py", "counterexample.json", "family-dispositions.json",
         "review.json", "REPLAY.md", "finalize.py"]
names += [p.relative_to(ROOT).as_posix() for folder in ("qualified", "frozen")
          for p in (ROOT / folder).rglob("*") if p.is_file()]
allowed = {n: n for n in names}
allowed["evidence/attempt1-observations.json"] = attempt1_path + "/independent-observations.json"
allowed["evidence/attempt2-observations.json"] = attempt2_path + "/independent-observations.json"
manifest = {dest: dict(origin=src, sha256=sha((ROOT / src).read_bytes()), bytes=(ROOT / src).stat().st_size)
            for dest, src in sorted(allowed.items())}
manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode()
put("PACKET-FILES.json", manifest_raw)
archive = ROOT / "events-ui-candidate4-independent-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for dest, src in [*sorted(allowed.items()), ("PACKET-FILES.json", "PACKET-FILES.json")]:
        info = zipfile.ZipInfo(dest, (2026, 12, 4, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (ROOT / src).read_bytes())
with zipfile.ZipFile(archive) as z:
    for name, row in manifest.items():
        assert sha(z.read(name)) == row["sha256"]
summary = dict(outcome=receipt["outcome"], population=receipt["population"],
               archive=str(archive), archive_sha256=sha(archive.read_bytes()),
               review_sha256=sha((ROOT / "review.json").read_bytes()),
               manifest_sha256=sha(manifest_raw), manifest_files=len(manifest),
               adapter_freeze_sha256=receipt["before_execution_adapter_freeze_sha256"],
               executing_sampler_sha256=receipt["actual_executing_sampler_sha256"],
               original_oracles_unchanged=True, all93_all5_served7_before_after=True, no_push=True)
json_put("freeze-summary.json", summary)
print(json.dumps(summary, indent=2))
