"""Append-only composite followup receipt/packet, no test or cleanup execution."""
import ast
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "candidate2"
NEW = ROOT / "replacement-attempt2"
sha = lambda raw: hashlib.sha256(raw).hexdigest()
def load(path):
    return json.loads((ROOT / path).read_bytes())
def text(path):
    raw = (ROOT / path).read_bytes()
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
def put(path, raw):
    p = ROOT / path
    assert not p.exists(), path
    p.write_bytes(raw)
def json_put(path, value):
    put(path, (json.dumps(value, indent=2) + "\n").encode())

frozen = load("followup-source-freeze.json")
for name, digest in frozen["files"].items():
    assert sha((ROOT / name).read_bytes()) == digest, "followup source drift:" + name
new_freeze = load("replacement-attempt2/source-freeze.json")
for name, digest in new_freeze["files"].items():
    assert sha((NEW / name).read_bytes()) == digest, "corrected adapter drift:" + name
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
assert (ROOT / "test_oracles.py").read_bytes() == (OLD / "test_oracles.py").read_bytes()
assert (ROOT / "oracles.py").read_bytes() == (OLD / "oracles.py").read_bytes()
assert sha((OLD / "review.json").read_bytes()) == "21731faeff8b877a2e8a14cbfd82c8d35961e49404394c91fd924622d8842ec4"
assert sha((OLD / "events-core-candidate2-independent-v1.zip").read_bytes()) == "d6bba1e6ce4411d7a5193ef2952651dd97a42f590243d8a00fa3e3e332fda49c"
creation = Path("G:/NexusQualification/creation-emergency-independent-v1/creation-emergency-independent-v1.zip")
assert sha(creation.read_bytes()) == "4c47cd1acf1470fe0b00a47fdaaaa4a0c2eb45d37085efd0468c69203e04b6d4"
for preserved_root in (OLD, creation.parent):
    preserved_manifest = json.loads((preserved_root / "PACKET-FILES.json").read_bytes())
    for name, row in preserved_manifest.items():
        assert sha((preserved_root / name).read_bytes()) == row["sha256"], "preserved source changed:" + name
probe = load("probe-qualification.json")
assert probe["phase2_helper_reuse_eligible"] is True and probe["launcher_exit"] == 0
assert text("probe.exit.txt").strip() == "0"
assert text("narrow2.exit.txt").strip() == "1"
assert text("replacement-attempt2/actual-E06.exit.txt").strip() == "0"
probe_log, narrow_log, final_log = text("probe-private.log"), text("narrow2-private.log"), text("replacement-attempt2/actual-E06-private.log")
assert all("Offline guard blocked events: []" in log for log in (probe_log, narrow_log, final_log))
assert "." * 11 + "F" in narrow_log and "AttributeError" in narrow_log and "NoneType" in narrow_log
assert "WinError 32" not in narrow_log and "WinError 32" not in final_log
assert "[100%]" in probe_log and "[100%]" in final_log
replacement = load("replacement-attempt2/output/replacement.json")
assert len(replacement["facts"]) == 12
assert all(type(v) is bool and v is True for v in replacement["facts"].values())
assert replacement["statuses"] == {
    "A_before_renewal": [200, 200], "A_after_renewal_before_B": [200, 200],
    "B": [200, 200], "A_after_B": [401, 401], "cookie_A_without_header": [401, 401],
    "B_after_rejections": [200, 200]}
old_nodes = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(
    (ROOT / "test_replacement.py").read_text()).body if isinstance(n, ast.FunctionDef)}
new_nodes = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(
    (NEW / "test_replacement.py").read_text()).body if isinstance(n, ast.FunctionDef)}
for name in ("test_E06_requires_A_actually_active_before_B", "test_E06_rejects_A_still_valid_after_B"):
    assert old_nodes[name] == new_nodes[name]
SOURCE = Path("G:/NexusQualification/management-events-core-runtime/candidate2-source")
pins = load("server-bootstrap-function-pins.json")
current = {}
for prefix, path, names in (
    ("server", SOURCE / "src/nexus/management/server.py", ("login", "session", "logout")),
    ("bootstrap", SOURCE / "src/nexus/management/bootstrap.py", ("consume_login", "prepare_state")),
):
    nodes = {n.name: n for n in ast.walk(ast.parse(path.read_text()))
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for name in names:
        current[prefix + "." + name] = sha(ast.dump(nodes[name], include_attributes=False).encode())
assert current == pins
assert (SOURCE / "scripts/egress_diagnostic_test_cleanup.py").read_bytes() == (ROOT / "frozen/scripts/egress_diagnostic_test_cleanup.py").read_bytes()
private_paths = ["probe-private.log", "narrow2-private.log", "replacement-attempt2/actual-E06-private.log",
                 "historical-association-private.json", "output/owned-sink-probe-private.json"]
json_put("private-evidence-index.json", {p: dict(sha256=sha((ROOT / p).read_bytes()),
                                              bytes=(ROOT / p).stat().st_size,
                                              public_copy=False) for p in private_paths})
cohorts = dict(
    original_run1=dict(review_sha256="21731faeff8b877a2e8a14cbfd82c8d35961e49404394c91fd924622d8842ec4",
                       semantic_cases=18, required_facts_PASS=72, original_controls_PASS=9,
                       launcher_exit=1, cleanup_WinError32_retained=True, replayed=False),
    fresh_owned_probe=dict(product_API_cases=0, actual_probe_tests=1, launcher_exit=0,
                           guard_blocked_events=0, hook_direct_call_after_actual_association=True,
                           source_sha256=sha((ROOT / "test_owned_sink_probe.py").read_bytes())),
    narrow_run2_first=dict(original_controls_PASS=9, new_E06_negative_controls_PASS=2,
                          actual_E06_subcase="INCOMPLETE_ADAPTER_ERROR_AFTER_B_LOGIN",
                          launcher_exit=1, cleanup_failure=False, guard_blocked_events=0,
                          source_sha256=sha((ROOT / "test_replacement.py").read_bytes()),
                          failure="narrow2-first-failure.json", preserved=True),
    narrow_E06_corrected_only=dict(actual_E06_subcase_PASS=1, supplementary_boolean_facts=12,
                                   original9_or_other18_NOT_REPEATED=True, launcher_exit=0,
                                   guard_blocked_events=0,
                                   source_sha256=sha((NEW / "test_replacement.py").read_bytes()),
                                   response_capture_only_diff="replacement-attempt2/response-capture-only.diff"))
json_put("cohorts.json", cohorts)
receipt = dict(
    outcome="PASS_SCOPED_COMPOSITE__E06_ACTIVE_REPLACEMENT_AND_CHILD_TEARDOWN",
    application="954098bcf491e68b70cab5493152608186e69a1d",
    wheel_sha256=load("custody-before.json")["wheel_sha256"],
    followup_source_freeze_sha256=sha((ROOT / "followup-source-freeze.json").read_bytes()),
    corrected_E06_source_freeze_sha256=sha((NEW / "source-freeze.json").read_bytes()),
    original18_run1_and_creation_packets_unchanged=True,
    original_oracles_and9_controls_unchanged=True,
    original9_control_source_sha256=sha((ROOT / "test_oracles.py").read_bytes()),
    old_run1_not_relabelled_as_clean=True, no_new_18_or27_clean_run_claim=True,
    cohorts=cohorts,
    owned_sink_root_cause_scope=dict(
        historical_read_only_association=load("historical-association.json"),
        actual_fresh_positive_negative_probe=probe,
        conclusion="Fresh same-source own sinks reproduce Win32 rename lock; same unchanged hook closes same file objects and normal original temp deletion/exit0 succeeds. Historical own-default-sink trace matches this mechanism; no claim historical held handle/process was observed.",
        hook_sha256=sha((ROOT / "frozen/scripts/egress_diagnostic_test_cleanup.py").read_bytes()),
        helper_changed=False, manual_log_delete_or_forced_unlock=False),
    E06_active_replacement=replacement,
    E06_scope="Controlled TEST prepare_state token renewal on one same synthetic state while same app/manager runs; no product reissue/restart API or private auth table/consume_login patch. Nonempty synthetic nonprofile bytes unchanged.",
    clean_owned_launcher_proof=dict(pure_probe_exit0=True, actual_E06_exit0=True,
                                    original_guard_unchanged=True, guard_blocked_events=0,
                                    all_cache_output_outside_immutable_SOURCE=True,
                                    no_cleanup_exception_suppression_or_global_policy_change=True),
    carryforward_justification=[
        "Original18/72 and original9 exact source/facts retained with original exit1/WinError32, not rewritten",
        "Original failure occurred after all27 assertion passes and zero guard events; source-associated own sink teardown now reproduced/closed by actual same-file causal probe",
        "New actual E06 closes previously unisolated ACTIVE replacement, without expiry/logout/restart before B or private session writes",
        "Original9 plus two strict E06 rejection controls passed before the retained narrow2 response-capture adapter error; unchanged AST/source and isolated literal nature justify carryforward, not a clean12-run claim",
        "Only the failed E06 adapter boundary was corrected in a fresh source/output cohort; actual B response observed directly through unchanged original request protocol; all predicates retained plus explicit200 assertion",
        "Same candidate all2763/93/5 and server/bootstrap pins before/after; no prod/artifact/methodology change"],
    scoped_dispositions=dict(clean_own_temp_teardown_hold="CLOSED_SCOPED",
                             E06_active_replacement_gap="CLOSED_SCOPED",
                             core_foundation="PASS_SCOPED_COMPOSITE_NOT_GLOBAL_CLEAN_RUN",
                             original_run1_exit1="PRESERVED_HISTORICAL"),
    source_custody=dict(raw2763_all93_all5_before_after_equal=True,
                       custody_sha256=sha((ROOT / "custody-before.json").read_bytes()),
                       no_source_cache_extras=True, server_bootstrap_function_pins_equal=True),
    first_followup_failure=load("narrow2-first-failure.json"),
    privacy="Public counts/booleans/source hashes only. Actual sink paths/handles, raw trace/provider/handler repr, tokens/sessions/CSRF, config/key/instance/profile/generation values and private log digests remain private.",
    private_coverage=dict(locator=str(ROOT / "private-evidence-index.json"), hashed_private_files=len(private_paths),
                          no_raw_private_copy=True),
    holds=["Full D02/A07 AdvancedUI/runtime events/pause-resume/search remain HOLD",
           "Ordinary install/live/human/native/G00/G17/Q/H/full-product unchanged",
           "Creation/broaderGUI/WSH remain CLOSED; no creation test repeated",
           "Parent combined A01+93files/full/integration/publication separate"],
    operations="TEST_ONLY process-local helper reuse. No prod/auth/writer/guard/predicate edit, new dependencies/host handle tool/socket/Docker/browser/native/VPN, forced unlock/tree cleanup, broad replay, Git write/push/index or owner progress inspection.")
json_put("review.json", receipt)
recipe = r"""# A07candidate2 narrow followup — source/custody replay packet

Same immutable954098bc / wheel207c0bd, unchanged2763/source93/root93/install93/
wheel93/all5 and original server/bootstrap function pins. Original run1 packet/
review and creation packet remain byte-identical. This is a scoped COMPOSITE,
NOT a new clean18/27 run and NOT rewriting original exit1/cleanup evidence.

## Evidence sequence and exact limits

1. Read/hash old private WinError32 trace; exact failed file belongs to original
   own G temp and source-defined Nexus default sink. No historical live handle
   inspection, raw path/repr/provider dump or host handle tool.
2. Freeze followup-source-freeze.json BEFORE execution. One pure owned logger
   test through original safe_pytest: actual same-source Loguru open file objects,
   two actual rename-sharing violations; fixed nonsecret line only; unchanged
   13-line egress_diagnostic_test_cleanup.py hook called only after association;
   both saved file objects closed, actual rename succeeds, original temp deleted
   normally and launcherexit0. No manual deletion/forced unlock.
3. Only after causal probe passes, NARROWrun2 loads unchanged helper as pytest
   plugin. Original9 and two new E06 rejection controls pass; actual E06 first
   adapter mistakenly expects Requests.login return value (it returns None).
   Retained exit1/AttributeError; no product semantic/cleanup failure, no claim of
   a clean12-run. Partial A-before-B200 facts preserved.
4. Fresh replacement-attempt2 corrects ONLY response capture: actual B POST/login
   through original request method, exact original client credential update,
   retained predicates + explicit HTTP200 assertion. No extra login call or
   private server auth/consume_login patch. Freeze explicit diff/hash before
   running ONLY actual E06 node; don't repeat passed9/2 or old18. Exit0/zero guard.

Actual E06 proves A read/export200 before renewal AND immediately before B,
same owned app/state; public prepare_state renews fixture token, existing
consume_login naturally reads file. B actual login replaces A; B200/A401 on
both routes; Bsession+oldCSRF403 before body; cookie cannot revive A; B remains
valid; events/generation and config/key/identity/nonempty synthetic nonprofile
bytes unchanged; no GET feedback/control replay. This is TEST bootstrap renewal,
not product reissue API, lifecycle restart or new production authority.

## Existing interpreter/guard; no new platform/dependency

G:\NexusQualification\ux-runtime\venv\Scripts\python.exe -P
G:\NexusQualification\management-events-core-runtime\candidate2-source\scripts\safe_pytest.py
Source original guard owns packaged imports and network/process prohibition.
All child TEMP/TMP/LOCALAPPDATA and pytest cache are in fresh own G, never SOURCE;
PYTHONDONTWRITEBYTECODE=1. Exact helper is source-hash/Git-bound, child-local only.
Never patch helper, ignore cleanup failure, force-close foreign handles, install
tools or globally change logging/host policy.

Historical commands (NOT authorization to repeat; new explicit scope needed):

* pure: <guard> <own>\test_owned_sink_probe.py -x -q
  -o cache_dir=<own>\output\probe-pytest-cache
* first narrow: <guard> <own>\test_oracles.py <own>\test_replacement.py
  -p scripts.egress_diagnostic_test_cleanup -x -q
  -o cache_dir=<own>\output\narrow2-pytest-cache
* corrected actual-only:
  <guard> <new>\test_replacement.py::test_E06_active_session_replacement_actual_HTTP
  -p scripts.egress_diagnostic_test_cleanup -x -q
  -o cache_dir=<new>\output\pytest-cache

Before any approved new attempt allocate a fresh nonexistent own G directory and
copy ONLY source/relative helper/evaluator layout. Create temp, local\Temp\opencode,
output there; reject existing output. Do not invoke the first erroneous adapter
as final; retain it historically. Source-freeze/diff/cohorts identify exact first
and corrected execution. Original finalizer binds these archived outputs and
is not a generic new-run generator. No blind retry after semantic/cleanup failure.

Raw traces, exact sink paths, actual tokens/CSRF/session/config/instance/key/
profile bytes/generation values, tempfile logs and output hash index remain
private. Public artifact has source and allowlisted booleans/counts only.
No original18/227/full, native/GUI/creation/live/Docker/socket or other owner work.
All full D02/A07/UI/runtime/native/human/live/ordinary-install/full-product holds
remain. Parent owns broader integration/publication. No prod edits or push.
"""
put("REPLAY.md", recipe.encode())
allowed = {}
names = ["bind.py", "prepare.py", "historical-association.json", "custody-before.json",
         "custody-after.json", "oracles.py", "test_oracles.py", "protocol_requests.py",
         "test_owned_sink_probe.py", "replacement_eval.py", "test_replacement.py",
         "freeze_followup.py", "followup-source-freeze.json", "followup-adapter.diff",
         "server-bootstrap-function-pins.json", "check_probe.py", "probe-qualification.json",
         "inspect_narrow_failure.py", "narrow2-first-failure.json", "stage_replacement_attempt2.py",
         "cohorts.json", "review.json", "REPLAY.md", "finalize.py",
         "output/owned-sink-probe.json", "output/replacement.json",
         "replacement-attempt2/protocol_requests.py", "replacement-attempt2/replacement_eval.py",
         "replacement-attempt2/test_replacement.py", "replacement-attempt2/source-freeze.json",
         "replacement-attempt2/response-capture-only.diff", "replacement-attempt2/output/replacement.json"]
names += [p.relative_to(ROOT).as_posix() for p in (ROOT / "frozen").rglob("*") if p.is_file()]
allowed.update({n: n for n in names})
allowed["history/run1-review.json"] = str(OLD / "review.json")
allowed["history/run1-first-run-failure.json"] = str(OLD / "first-run-failure.json")
manifest = {dest: dict(origin=src, sha256=sha((ROOT / src).read_bytes()), bytes=(ROOT / src).stat().st_size)
            for dest, src in sorted(allowed.items())}
manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode()
put("PACKET-FILES.json", manifest_raw)
archive = ROOT / "events-core-narrow-followup-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for dest, src in [*sorted(allowed.items()), ("PACKET-FILES.json", "PACKET-FILES.json")]:
        info = zipfile.ZipInfo(dest, (2026, 12, 4, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (ROOT / src).read_bytes())
with zipfile.ZipFile(archive) as z:
    for name, row in manifest.items():
        assert sha(z.read(name)) == row["sha256"]
summary = dict(
    outcome=receipt["outcome"], archive=str(archive), archive_sha256=sha(archive.read_bytes()),
    review_sha256=sha((ROOT / "review.json").read_bytes()), manifest_sha256=sha(manifest_raw),
    manifest_files=len(manifest), followup_source_freeze_sha256=receipt["followup_source_freeze_sha256"],
    corrected_E06_source_freeze_sha256=receipt["corrected_E06_source_freeze_sha256"],
    original18_NOT_REPLAYED=True, old_exit1_retained=True,
    pure_probe_exit0=True, corrected_actual_E06_exit0=True,
    unchanged_original9_controls_PASS=True, strict_E06_negative_controls_PASS=2,
    source2763_all93_all5_before_after=True, no_push=True)
json_put("freeze-summary.json", summary)
print(json.dumps(summary, indent=2))
