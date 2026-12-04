"""Freeze actual A07 facts and the failed cleanup boundary; no test retry."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parent
sha = lambda raw: hashlib.sha256(raw).hexdigest()
def put(name, raw):
    p = ROOT / name
    assert not p.exists(), name
    p.write_bytes(raw)
def json_put(name, value):
    put(name, (json.dumps(value, indent=2) + "\n").encode())
def text(name):
    raw = (ROOT / name).read_bytes()
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
def load(name):
    return json.loads((ROOT / name).read_bytes())

frozen = load("adapter-freeze.json")
for name, digest in frozen["files"].items():
    assert sha((ROOT / name).read_bytes()) == digest, "adapter source drift:" + name
assert (ROOT / "oracles.py").read_bytes() == (ROOT.parent / "oracles.py").read_bytes()
assert (ROOT / "test_oracles.py").read_bytes() == (ROOT.parent / "test_oracles.py").read_bytes()
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
tree = ast.parse((ROOT / "oracles.py").read_text())
cases = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign)
    and any(isinstance(t, ast.Name) and t.id == "CASES" for t in n.targets)))
test_names = [n.name for n in ast.parse((ROOT / "test_oracles.py").read_text()).body
              if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
assert len(cases) == 18 and len(test_names) == 9
results = {}
for case, contract in cases.items():
    row = load("output/" + case + ".json")
    assert row["case"] == case and row["outcome"] == "PASS"
    assert set(row["facts"]) == set(contract["facts"])
    assert all(type(v) is bool and v is True for v in row["facts"].values())
    results[case] = row
assert sum(len(r["facts"]) for r in results.values()) == 72
log = text("attempt1-private.log")
assert text("attempt1.exit.txt").strip() == "1"
assert re.findall(r"\.{9,}", log) == ["." * 27] and "[100%]" in log
assert "Offline guard blocked events: []" in log
assert "FAILED" not in log and "WinError 32" in log
assert "tempfile.py" in log and "shutil.py" in log
frames = [dict(file=Path(p).name, line=int(n)) for p, n in
          re.findall(r'File "([^"]+)", line (\d+)', log)]
failure = dict(
    classification="POST_PYTEST_LAUNCHER_TEMP_CLEANUP_SHARING_VIOLATION",
    launcher_exit=1, WinError=32, affected_resource_kind="own temporary log file",
    exact_private_trace_locator="attempt1-private.log", raw_trace_not_published=True,
    traceback_source_frames=frames, exact_file_identity_kept_private=True,
    pytest_completed_progress=27, reached100percent=True, guard_blocked_events=0,
    product_case_failures_observed=0, all18_fact_files_completed=True,
    cleanup_completed=False, root_cause="Not independently established; do not infer a product defect or force cleanup",
    retry=0, timeout_guard_predicate_changes=0, no_successful_launcher_exit_claim=True)
json_put("first-run-failure.json", failure)

# Read-only protected-source boundary comparison; no author result adopted.
old_server = (ROOT.parent / "frozen/src/nexus/management/server.py").read_text()
new_server = (ROOT / "frozen/src/nexus/management/server.py").read_text()
def functions(source):
    return {node.name: node for node in ast.walk(ast.parse(source))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
old_functions, new_functions = functions(old_server), functions(new_server)
protected = {}
for name in ("_json", "session", "login", "logout", "history_backup", "history_preview",
             "history_confirm", "history_cancel", "history_archives"):
    same = ast.dump(old_functions[name], include_attributes=False) == ast.dump(
        new_functions[name], include_attributes=False)
    assert same, "protected policy changed:" + name
    protected[name] = dict(canonical_AST_unchanged=True)
put("protected-server-source.diff", "".join(difflib.unified_diff(
    old_server.splitlines(True), new_server.splitlines(True),
    fromfile="7ec-protected/server.py", tofile="954-core/server.py")).encode())
json_put("protected-source-boundaries.json", protected)
# Raw actual trace hash remains restricted, not a protected-state digest in Git.
json_put("private-evidence-index.json", {
    "attempt1-private.log": dict(sha256=sha((ROOT / "attempt1-private.log").read_bytes()),
                               bytes=(ROOT / "attempt1-private.log").stat().st_size,
                               public_copy=False),
    "temporary_state": dict(locator=str(ROOT / "local/Temp/opencode"),
                            raw_state_or_log_copy=False, forced_delete=False)})
receipt = dict(
    outcome="HOLD_CLEAN_LAUNCHER_QUALIFICATION__18_SEMANTIC_CASES_PASS",
    application="954098bcf491e68b70cab5493152608186e69a1d",
    handoff="efff91e65fb5bb68ea2dbe70d15512863c1be515",
    wheel_sha256=load("custody-before.json")["wheel_sha256"],
    initial_prerequisite_packet_sha256="545688dee6d5439ecbbfc1e20ef658efd09e671fc4d89ce121d0f95a8a7ed9f0",
    original_requirements_source_freeze_sha256="5b294b612460df3245c3767ec2ab13ac574837ab910b445d72f1fbd802bc3fa1",
    original_oracles_unchanged=True, original_controls_unchanged=True,
    adapter_source_freeze_sha256=sha((ROOT / "adapter-freeze.json").read_bytes()),
    adapter_test_source_sha256=sha((ROOT / "test_core.py").read_bytes()),
    oracles_source_sha256=sha((ROOT / "oracles.py").read_bytes()),
    original_controls_source_sha256=sha((ROOT / "test_oracles.py").read_bytes()),
    binding="ADAPTER-BINDING.md; new real aiohttp adapter with exact original oracle/helper copies, no changed expectation",
    population=dict(actual_semantic_cases_completed=18, actual_required_facts_PASS=72,
                    semantic_fact_FAIL=0, original_strict_controls_PASS=9,
                    pytest_progress_PASS=27, offline_guard_blocked_events=0,
                    launcher_exit=1, cleanup_failure=1, reruns=0,
                    no_global_or_installed_process_acceptance=True),
    actual_cases=results, evaluator_tests=test_names, first_run_failure=failure,
    coverage_precision=[
        "E01 actual create/edit and unbound canonical plan/action yield saved/saved/blocked/rejected, not positive live-applied evidence",
        "E04 unsupported POST event route still enforces inherited CSRF before405; no invented POST query/export API",
        "E06 expiry/logout/restart/reauthorization observed; active-session replacement is source-qualified unchanged login invalidation, not separately isolated while old session remains active",
        "E13 independently actual corrupted owned configuration: unfiltered both routes retain real events with zero config lookup; valid service filter503, malformed400",
        "E17 actual synchronous export completion/discard/re-read; mid-stream cancellation NOT_RUN because no awaited GET reader seam",
        "E18 original StubControl proves exact argument/response routing only; no simulated result promoted to lifecycle/admission success"],
    coverage_hold="Clean launcher exit0 is NOT obtained. No repeat or predicate/guard/cleanup workaround performed. An additional isolated active-session replacement scenario would strengthen E06; it is not newly asserted as an executed subcase.",
    source_boundaries=protected,
    source_custody=dict(raw2763_paths_blobs_and_population_before_after_equal=True,
                       all93_source_root_wheel_installed_build_src_before_after_equal=True,
                       all5_entrypoints_before_after_equal=True,
                       no_source_cache_extras=True,
                       package_manifest_sha256="45e0e104bcd40a55b4935e88fb2f7f76af5ef936dc4b7746b6e3fe78ab3a6bd3",
                       source_proof_sha256="182cf6c9f756932e7a9e8252dfa3e8b95f6715559757c5b7cacbd03a49622d76",
                       custody_before_sha256=sha((ROOT / "custody-before.json").read_bytes()),
                       custody_after_sha256=sha((ROOT / "custody-after.json").read_bytes()),
                       source_proof_locator="G:/NexusQualification/management-events-core-runtime/candidate2-source-blob-proof.json"),
    preserved_reviewer_failures=["preparation-first-failure.json: old envelope parser assumption before product import",
                                 "adapter-syntax-first-failure.json: unmatched parenthesis before execution",
                                 "first-run-failure.json: actual first guarded run ended in own-temp cleanup failure"],
    known_parent_history="ca232 config-fault failure and repair disclosed AFTER independent requirements freeze; E13 is original-purpose independent execution, not a preblind discovery or replay of parent's2/227.",
    privacy="Public boolean/count facts and immutable source/package hashes only. No raw actual responses, session/cursor/generation values, keys/config/instance/history fingerprints, profiles/traffic/private errors or raw logs copied. Restricted log digest/state coverage is local private-evidence-index.json.",
    remaining_holds=["Clean guarded launcher qualification", "Full AdvancedUI/runtime events/pause-resume/search/full D02/A07 remains HOLD",
                     "Combined A01+93files/final full/integration parent-owned; no merge here",
                     "Ordinary install/live/human/native/G00/G17/Q/H/full-product unchanged",
                     "No positive live/admission or actual installed process claim"],
    next="Parent disposition of exact retained cleanup failure and coverage limits; no product repair, blind retry, progress polling or broad old replay.",
    operations="No sockets/listeners/DNS/process spawning/VPN/Docker/browser/GUI/native/creation in this A07 replay. No prod/oracle/guard/auth/writer policy edit or commit/push/index.")
json_put("review.json", receipt)
recipe = r"""# A07candidate2 actual first-run source packet — HOLD clean launcher

18 real semantic cases/72 fact assertions and nine unchanged reviewer controls
completed PASS (27 pytest dots/100%; zero offline guard events). The original
launcher then raised PermissionError WinError32 during TemporaryDirectory cleanup
of an owned log file and exited1. This failure is preserved, NOT exit0/global
qualification. No rerun/forced delete/log handler/guard/predicate fix was made.
Root cause of the outstanding sharing handle is not independently established.

Exact candidate954098bcf491e68b70cab5493152608186e69a1d, handoffefff91, wheel207c0bd.
raw2763 exact Git path/blob/file population and all93 source/root/wheel/install/
build-src/all5 entries were verified before/after; no cache extras in SOURCE.
The UI remains oldc340; no A01 merge. No installed server/process execution:
the source-native real aiohttp parser/middleware/route pipeline is byte-bound to
the equal installed93 files. No parent227/229/full2534 or old UI/native replay.

Original requirements/oracles preceded candidate exposure. The original
oracles.py/test_oracles.py and actual real-byte Requests helper are exact copies.
New test_core.py binding is explicit in ADAPTER-BINDING.md and adapter-freeze.json.
Historical parser/syntax sources and actual cleanup failure remain separate
cohorts, not product faults or weakened tests. Creation/native results
belong to their separate task; this packet performs no GUI/native operation.

## Exact executed command/dependencies

Existing interpreter G:\NexusQualification\ux-runtime\venv\Scripts\python.exe,
existing pytest/aiohttp/pytest_asyncio/multidict/runtime only. No install/upgrade.
Child TEMP/TMP=<own>\temp; LOCALAPPDATA=<own>\local;
PYTHONDONTWRITEBYTECODE=1. Original source guard unchanged and executed:

python.exe -P G:\NexusQualification\management-events-core-runtime\candidate2-source\scripts\safe_pytest.py `
  <own>\test_oracles.py <own>\test_core.py -x -q `
  -o cache_dir=<own>\output\pytest-cache

Explicit own G: cache is OUTSIDE immutable candidate source. Guard basetemp,
state and logs remain under own G output. Original source import ownership,
no-process/no-network guard and source config were not altered.

For an explicitly authorized reproduction use a fresh nonexistent own G root,
copy only this public source layout and create temp, local\Temp\opencode and
output. Refuse any existing E*.json/output or old root. Preserve every first
failure and source. Never copy actual private state/logs/profile/capabilities.
The command is historical, not authority to retry the failed cleanup or make
the next qualification PASS. First obtain parent disposition; do not globally
close handlers, change launcher/temp cleanup, add exceptions, increase timeout
or conceal exit1. The finalizer is original-run-ID-bound, not a generic new
receipt generator. New runs need exact new source/case maps.

## Scope and evidence

E01 proves real canonical save/edit and unbound-control rejection/plan events,
not a positive live/applied action. Fixed metadata inventory is the only I/O
substitution; no profile bytes/host traffic or private approval writes.
Core fixed catalogue/clock constructor/append/page are actual. Synthetic clocks
and core-only records do not become real runtime events.
E13 independently retains events while actual owned config is corrupt;
unfiltered both routes need no config; service-filter503/malformed400 truthful.
E06 reauthentication/expiry/logout/restart passed; active-session replacement
while prior authority is still active was not separately isolated. Unchanged
login invalidation is source-qualified, not a new executed subcase.
E17 covers completed response discard/re-read, not mid-stream cancellation.
E18 original StubControl is routing/response proof only. No acceptance solely
from outcome strings: exact rows/order/filter membership, schema/known catalogue,
state equality, no-control calls and actual security denials are checked.

Raw first output remains private with a restricted hash index at original own
private-evidence-index.json. The public packet contains source and sanitized
E*.json only, not temporary state, raw responses/cursors/sessions/keys/fingerprints
or logs. Full AdvancedUI/runtime events/pause-resume/search/log UX, ordinary
install/live/human/native/Q/H/full-product and parent combined A01/final full
remain HOLD/separate. No production changes, push/index or owner progress reads.
"""
put("REPLAY.md", recipe.encode())
names = ["prepare.py", "prepare-first.py", "preparation-first-failure.json",
         "test_core-before-syntax-fix.py", "adapter-syntax-first-failure.json",
         "oracles.py", "test_oracles.py", "protocol_requests.py", "test_core.py",
         "ADAPTER-BINDING.md", "freeze_adapter.py", "adapter-freeze.json",
         "custody-before.json", "custody-after.json", "first-run-failure.json",
         "protected-server-source.diff", "protected-source-boundaries.json",
         "inspect_attempt.py", "review.json", "REPLAY.md", "finalize.py"]
names += [p.relative_to(ROOT).as_posix() for p in (ROOT / "frozen").rglob("*") if p.is_file()]
names += ["output/" + case + ".json" for case in cases]
manifest = {n: dict(sha256=sha((ROOT / n).read_bytes()), bytes=(ROOT / n).stat().st_size) for n in sorted(names)}
manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode()
put("PACKET-FILES.json", manifest_raw)
archive = ROOT / "events-core-candidate2-independent-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for name in sorted([*manifest, "PACKET-FILES.json"]):
        info = zipfile.ZipInfo(name, (2026, 12, 4, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (ROOT / name).read_bytes())
with zipfile.ZipFile(archive) as z:
    for name, row in manifest.items():
        assert sha(z.read(name)) == row["sha256"]
summary = dict(outcome=receipt["outcome"], population=receipt["population"],
               archive=str(archive), archive_sha256=sha(archive.read_bytes()),
               review_sha256=sha((ROOT / "review.json").read_bytes()),
               manifest_sha256=sha(manifest_raw), manifest_files=len(manifest),
               source_freeze_sha256=receipt["adapter_source_freeze_sha256"],
               adapter_sha256=receipt["adapter_test_source_sha256"],
               custody_before_after_equal=True, no_push=True)
json_put("freeze-summary.json", summary)
print(json.dumps(summary, indent=2))
