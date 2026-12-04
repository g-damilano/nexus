"""Allowlisted native cohort receipt/source packet; never output raw report maps."""
import hashlib
import importlib.util
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
sha = lambda raw: hashlib.sha256(raw).hexdigest()
def read_text(path):
    raw = (ROOT / path).read_bytes()
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
def load(path):
    return json.loads(read_text(path))
def put(name, raw):
    p = ROOT / name
    assert not p.exists(), name
    p.write_bytes(raw)
def json_put(name, data):
    put(name, (json.dumps(data, indent=2) + "\n").encode())

frozen = load("execution-freeze.json")
for name, digest in frozen["files"].items():
    assert sha((ROOT / name).read_bytes()) == digest, "frozen source changed:" + name
pure = load("pure-v1/facts.json")
assert read_text("pure.exit.txt").strip() == "0"
for name in ("provider_annotations_present", "direct_strings_without_provider_annotations",
             "scalar_types_match", "value_and_order_parity", "original_key_parity",
             "primitive_types_only", "fresh_write_and_readback", "conditional_repair_prerequisites"):
    assert pure[name] is True
assert pure["literal_event_count"] == 4 and pure["JSON_depth"] == 10
assert pure["annotated_serialization_attempts"] == pure["actual_UI_child_Docker_socket_port_token_browser_clipboard_calls"] == 0
assert pure["provider_PROPERTY_VALUES_read_or_exported"] is False
observer = load("gui-v1/observer-result.json")
result = load("gui-v1/oracle-result/result.json")
assert observer["oracle"] == result
assert read_text("gui.exit.txt").strip() == "0"
assert observer["host_exit_code"] == 0
assert observer["owned_host_exit_observed"] is True and observer["observer_streams_ended"] is True
assert observer["host_kill"] == observer["production_changes"] == 0
assert set(result) == set(pure["original_root_keys"]) and len(result) == 7
assert type(result["results"]) is list and len(result["results"]) == 1
r = result["results"][0]
assert set(r) == set(pure["original_record_keys"]) and len(r) == 18
true_keys = ("pass", "close_deferred", "primary_timer_stop_observed", "forced_owned_modal",
             "real_child_pending_at_modal", "emergency_visible", "historical_UNKNOWN_after_release",
             "zero_Read_login_browser_token_clipboard")
assert all(r[k] is True for k in true_keys)
assert result["desktop_predicate_bypassed"] is False and result["production_source_changed"] is False
assert r["sixty_second_warning"] is False and r["escape_dispatch_ms"] is None
assert r["fixture_stages"] == ["PREFLIGHT", "CREATE"] and r["fixture_attempts"] == 1
assert r["fixture_events"] == ["volume_create", "bridge_create", "container_create", "start"]
assert r["actual_Docker_events"] == "NOT_RUN" and r["case"] == "emergency"
assert type(r["timer_deliveries"]) is int and r["timer_deliveries"] > 0
for key in ("emergency_close_max_ms", "emergency_escape_dispatch_max_ms"):
    assert type(r[key]) is int and 0 <= r[key] < 500
assert result["outcome"] == "PASS_SCOPED_SYNTHETIC_GUI"
assert observer["outcome"] == "PASS_SCOPED_ONE_ORIGINAL_EMERGENCY_ORACLE"
bundle = load("custody-before.json")
for path, record in bundle["sources"].items():
    assert sha((ROOT / path).read_bytes()) == record["sha256"]
    if path.startswith("input/package/"):
        assert (ROOT / path).read_bytes() == (ROOT / path.replace("input/", "replay/", 1)).read_bytes()
copied = {name: sha((ROOT / "input/package/Create Nexus" / name).read_bytes())
          for name in result["copied8_sha256"]}
assert len(copied) == 8 and copied == result["copied8_sha256"]
fixture = ROOT / "gui-v1/oracle-result/fixed fixture"
fixture_hashes = {name: sha((fixture / name).read_bytes()) for name in result["fixture_source_sha256"]}
assert len(fixture_hashes) == 2 and fixture_hashes == result["fixture_source_sha256"] == load("gui-v1/oracle-result/fixture-before.json")
terminal = load("terminal-allowlisted.json")
assert terminal["owned_host_absent"] is True and terminal["direct_children_count"] == 0
assert terminal["process_mutations"] == 0
assert read_text("evaluator-tests.exit.txt").strip() == "0"
assert "Ran 5 tests" in read_text("evaluator-tests.log")
spec = importlib.util.spec_from_file_location("strict_evaluator", ROOT / "evaluate.py")
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)
facts = dict(
    host_exited=observer["owned_host_exit_observed"] is True and observer["host_exit_code"] == 0,
    stdout_EOF=observer["observer_streams_ended"] is True,
    stderr_EOF=observer["observer_streams_ended"] is True,
    final_JSON_parsed=type(result) is dict and observer["oracle"] == result,
    root7_result18_exact=len(result) == 7 and len(r) == 18,
    expected_population_exact=len(result["results"]) == 1 and r["fixture_attempts"] == 1
        and r["fixture_events"] == ["volume_create", "bridge_create", "container_create", "start"],
    all_original_booleans_true=all(r[k] is True for k in true_keys),
    actual_pending_process_before_dispose=r["real_child_pending_at_modal"] is True and r["forced_owned_modal"] is True,
    emergency_visible=r["emergency_visible"] is True,
    emergency_Close_Escape_responsive_original_bound=r["close_deferred"] is True
        and 0 <= r["emergency_close_max_ms"] < 500 and 0 <= r["emergency_escape_dispatch_max_ms"] < 500,
    primary_callbacks_stopped=r["primary_timer_stop_observed"] is True,
    actual_terminal_and_drain_release=observer["host_exit_code"] == 0 and r["pass"] is True
        and bundle["production_identical_at_required_source"] is True,
    historical_UNKNOWN_preserved=r["historical_UNKNOWN_after_release"] is True,
    no_forbidden_authority=r["zero_Read_login_browser_token_clipboard"] is True
        and r["fixture_stages"] == ["PREFLIGHT", "CREATE"] and r["actual_Docker_events"] == "NOT_RUN"
        and result["desktop_predicate_bypassed"] is False and observer["host_kill"] == 0,
)
assert e.qualify(facts) is True
private_files = [
    "pure-launch-private.log", "gui-launch-private.log", "gui-v1/host-private.json",
    "gui-v1/stdout-private.log", "gui-v1/stderr-private.log",
    "gui-v1/observer-result.json", "gui-v1/oracle-result/result.json",
    "gui-v1/oracle-result/partial-result.json", "gui-v1/oracle-result/fixture-before.json",
]
# Digests for raw actual outputs stay in a RESTRICTED local index, not packet.
json_put("private-evidence-index.json", {p: dict(sha256=sha((ROOT / p).read_bytes()),
                                                bytes=(ROOT / p).stat().st_size) for p in private_files})
json_put("custody-after.json", bundle)
receipt = dict(
    outcome="PASS_SCOPED_ONE_INDEPENDENT_EMERGENCY_COHORT",
    source_commit=bundle["commit"], production_payloads=13,
    required_source=bundle["required_source"],
    requirements_first_freeze_sha256=sha((ROOT / "requirements-freeze.json").read_bytes()),
    execution_source_freeze_sha256=sha((ROOT / "execution-freeze.json").read_bytes()),
    fixture_versioned_source_sha256="e83f899d92fd1290c5ab9474129ea71ea53f92dc58e2135ded2850a3a2722b0c",
    unchanged_observer_sha256="7d05ac0376c47e56345afa7b5a32d9f224c82357668a150704eeac9a6f8bf7fe",
    original_ad253_unchanged=True, exact_one_line_reverse_parity=True,
    pure_prerequisite=dict(passed=True, literal_count=4, scalar_order_type_parity=True,
                           provider_PROPERTY_NAMES_only=True, provider_values_exported=False,
                           primitive_Depth10_fresh_write_readback=True,
                           root_keys=7, record_keys=18, not_a_GUI_result=True),
    critical=facts,
    population=dict(independent_emergency_cohorts=1, native_fault_replays=0,
                    broader_GUI_cohorts=0, WSH_cohorts=0, strict_evaluator_controls_PASS=5,
                    result_rows=1, fixture_attempts=1, fixture_event_count=4,
                    fixture_stage_count=2, timer_deliveries=r["timer_deliveries"]),
    responsiveness=dict(unchanged_bound_ms=500, Close_max_ms=r["emergency_close_max_ms"],
                        Escape_max_ms=r["emergency_escape_dispatch_max_ms"],
                        historical_producer_measurements_not_acceptance_floor=True),
    observations=dict(genuine_gate_not_bypassed=True, local_source_native_compilation=True,
                      pending_native_child_before_Dispose=True, emergency_visible_and_responsive=True,
                      primary_timer_stopped=True, historical_UNKNOWN_after_release=True,
                      observer_host_exit0_and_both_EOF=True, final_JSON_complete_schema_exact=True,
                      copied8_and_fixture2_source_maps_equal=True, one_time_host_absent=True,
                      one_time_direct_child_count=0, forced_cleanup_count=0,
                      no_VERIFY_HANDOFF_retry_Read_login_token_browser_clipboard=True),
    source_qualified_terminal_boundary="Observed original cohort pass includes final native CustodyCount0 after actual pending child/dispose. Exact unchanged CreationNative.Terminal requires actual process exit and completed stdout/stderr Eof; Release refuses otherwise. This is source-qualified composition, not new direct native114 instrumentation or OS-crash proof.",
    source_custody=dict(before_after_equal=True, all13_source_and_alias_and_observer_hashes_unchanged=True,
                       generated_assembly_or_cache_not_copied=True),
    first_failures=dict(source_recovery_abbreviation="recovery-first-failure.json",
                        original_source_preserved="recover-first.py", native_or_pure_failures=0),
    private_coverage=dict(locator=str(ROOT / "private-evidence-index.json"), hashed_files=len(private_files),
                          raw_outputs_and_hash_values_not_in_public_packet=True),
    privacy="Only allowlisted booleans/counts/source hashes; actual native reports/fingerprints/provider values/host identity/CLI/compiler binary/cache/state remain private.",
    limits=["One synthetic owned child/Form emergency cohort, not18/native114/human certification",
            "Production literal exit1 unchanged; historical Phase9 test-only observer unchanged",
            "Actual creation/broaderGUI/WSH remain CLOSED pending parent review",
            "No Docker/socket/port/VPN/operator/clipboard/live/new infrastructure or forced process mutation",
            "No production edits, author tree/progress reads, commit/push/main index or retry"],
)
json_put("review.json", receipt)
recipe = """# Independent exceptional-creation source replay

Requirements freeze preceded producer manifests/source/rationale. Copy only
source13 and test inputs; compile native assembly in fresh own G temp, never use
producer binaries/cache/output. The one-line event reader change and reverse
ad253 parity are in approved-test.diff/custody-before.json; original predicates,
Depth10, root7/result18,500ms and external30s observer are unchanged. Native/
auth/lifecycle/schema sources all match immutable09fcd and required38b.

Executed order: source/requirements/execution freezes; exact original pure
creation_report_boundary_diagnostic.ps1 against originalad253 in fresh pure-v1;
read only its property-NAMES/primitive facts; because PASS, ONE exact
creation_emergency_replay.ps1 with source package and byte-exact repaired legacy
alias in fresh gui-v1; strict evaluator five synthetic controls; one-time exact
owned host/direct-child absence readback. No overlap/retry/kill/forcedclose.

Existing native host:
C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe
-NoProfile -NonInteractive -STA -ExecutionPolicy Bypass -File <own source script>.
Parameters and exact source identities are in execution-freeze.json and original
observer source. Use fresh G: paths only; set child TEMP/TMP/LOCALAPPDATA/APPDATA
and PSModuleAnalysisCachePath to fresh owned G locations before any native run.
Do not alter actual STA/interactive gate or module/production/timeout policy.
Original observer only runs -Cohort Emergency; never broad Affected/WSH/native114.

This packet's result is historical, not authorization to repeat. A new approved
replay must preserve all source layout/parameters but allocate entirely new
directories, never copy private output or overwrite an old attempt. If gate/
prerequisite/observer fails or hangs, STOP: preserve exact retained identities/
CLI privately for parent cleanup, never self Stop/Kill/retry/newbarrier/hideForm.

Primitive literal prereq is not a native result. Source-qualified terminal/drain
composition is explicitly separate from observer stdout/stderr EOF and actual
host exit; no direct new per-native-object instrumentation or114 fault replay.
Private reports/hash maps/logs/native assemblies/cache are excluded; local
private-evidence-index.json retains coverage. Publication uses only safe counts/
booleans/source hashes. Actual creation/broaderGUI/WSH/native-method/human holds
remain. No production edits, source-worktree/progress reads, push or main index.
"""
put("REPLAY.md", recipe.encode())
names = ["ORACLE-FREEZE.md", "evaluate.py", "test_evaluate.py", "requirements-freeze.json",
         "freeze_requirements.py", "freeze_execution.py", "execution-freeze.json",
         "recover.py", "recover-first.py", "recovery-first-failure.json",
         "approved-test.diff", "custody-before.json", "custody-after.json",
         "review.json", "REPLAY.md", "finalize.py"]
names += [p.relative_to(ROOT).as_posix() for folder in ("input", "replay", "frozen")
          for p in (ROOT / folder).rglob("*") if p.is_file()]
manifest = {n: dict(sha256=sha((ROOT / n).read_bytes()), bytes=(ROOT / n).stat().st_size) for n in sorted(names)}
manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode()
put("PACKET-FILES.json", manifest_raw)
archive = ROOT / "creation-emergency-independent-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for name in sorted([*manifest, "PACKET-FILES.json"]):
        info = zipfile.ZipInfo(name, (2026, 12, 4, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (ROOT / name).read_bytes())
with zipfile.ZipFile(archive) as z:
    for name, row in manifest.items():
        assert sha(z.read(name)) == row["sha256"]
summary = dict(outcome=receipt["outcome"], archive=str(archive),
               archive_sha256=sha(archive.read_bytes()), review_sha256=sha((ROOT / "review.json").read_bytes()),
               manifest_sha256=sha(manifest_raw), manifest_files=len(manifest),
               source_freeze_sha256=receipt["execution_source_freeze_sha256"],
               source13_before_after=True, one_cohort=True, no_cleanup=True, no_push=True)
json_put("freeze-summary.json", summary)
print(json.dumps(summary, indent=2))
