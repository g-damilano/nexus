"""Phase2 eligibility check, no product execution or cleanup mutation."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
record = json.loads((root / "output/owned-sink-probe.json").read_bytes())
private = json.loads((root / "output/owned-sink-probe-private.json").read_bytes())
assert (root / "probe.exit.txt").read_text().strip() == "0"
assert record["own_file_sink_count"] == record["rename_locked_count"] == record["closed_file_count"] == record["rename_after_close_count"] == 2
assert record["open_owned_sink_association"] is True
assert record["unchanged_hook_called"] is True
assert record["raw_handler_or_path_values_exported"] is False
assert not Path(private["guard_owned_temp"]).exists(), "normal original guard cleanup not completed"
raw = (root / "probe-private.log").read_bytes()
log = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
assert "Offline guard blocked events: []" in log and "[100%]" in log
frozen = json.loads((root / "followup-source-freeze.json").read_bytes())
for n, digest in frozen["files"].items():
    assert hashlib.sha256((root / n).read_bytes()).hexdigest() == digest
out = dict(
    outcome="PASS_SCOPED_OWN_PROCESS_SINK_CAUSAL_PROBE",
    actual_own_Nexus_file_sinks=2, actual_Win32_rename_locks=2,
    same_file_objects_closed_after_unchanged_hook=2, actual_rename_after_closure=2,
    original_guard_temp_deleted_normally=True, launcher_exit=0, guard_blocked_events=0,
    manual_log_delete_or_forced_unlock=False, historical_handle_inspection_claim=False,
    hypothesis_supported="Same source initialization owns locked Loguru file sinks; unchanged child hook closes them before original temp cleanup. Historical trace matches own default sink filename/location; historical held handle was not observed.",
    phase2_helper_reuse_eligible=True)
target = root / "probe-qualification.json"
assert not target.exists()
target.write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=2))
