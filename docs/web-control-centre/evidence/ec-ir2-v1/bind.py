"""Read-only historical/source association and fresh narrow followup staging."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "candidate2"
SOURCE = Path("G:/NexusQualification/management-events-core-runtime/candidate2-source")
APP = "954098bcf491e68b70cab5493152608186e69a1d"
sha = lambda raw: hashlib.sha256(raw).hexdigest()
def put(name, raw):
    p = ROOT / name
    assert not p.exists(), name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
def json_put(name, value):
    put(name, (json.dumps(value, indent=2) + "\n").encode())

assert sha((OLD / "review.json").read_bytes()) == "21731faeff8b877a2e8a14cbfd82c8d35961e49404394c91fd924622d8842ec4"
old_freeze = json.loads((OLD / "adapter-freeze.json").read_bytes())
prepare = (OLD / "prepare.py").read_bytes()
assert sha(prepare) == old_freeze["files"]["prepare.py"]
put("prepare.py", prepare)
raw = (OLD / "attempt1-private.log").read_bytes()
index = json.loads((OLD / "private-evidence-index.json").read_bytes())
assert sha(raw) == index["attempt1-private.log"]["sha256"]
text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
targets = re.findall(r"PermissionError: [^\r\n]*: '([^']+)'", text)
assert targets
targets = [re.sub(r"\r?\n\s*", "", p).strip().replace("\\\\", "\\") for p in targets]
under_own = all(p.lower().startswith(str(OLD / "local/Temp/opencode").lower() + "\\") for p in targets)
known_sink = all(Path(p).name in {"nexus_debug.log", "nexus_info.log"} for p in targets)
assert under_own and known_sink
files = ("scripts/egress_diagnostic_test_cleanup.py", "src/nexus/utilities/logger.py",
         "src/nexus/logger.py", "src/nexus/management/bootstrap.py")
pins = {}
for name in files:
    source = (SOURCE / name).read_bytes()
    committed = subprocess.check_output(["git", "-C", "G:/NexusQualification/ux-stage07-v1", "-c",
        "safe.directory=G:/NexusQualification/ux-stage07-v1", "show", APP + ":" + name], stderr=subprocess.PIPE)
    assert source == committed
    put("frozen/" + name, source)
    pins[name] = sha(source)
helper = (SOURCE / files[0]).read_text()
assert len(helper.splitlines()) == 13
json_put("historical-association.json", dict(
    source_commit=APP, historical_trace_hash_verified_privately=True,
    sharing_error_count=len(targets), target_is_within_original_owned_temp=True,
    target_matches_actual_Nexus_default_file_sink_source=True,
    source_initialization="nexus.logger facade imports nexus.utilities.logger.default_logger; _ensure_configured opens two default Loguru file sinks in DEFAULT_LOG_DIR, defaulting to process cwd set by safe_pytest",
    original_failure_phase="TemporaryDirectory cleanup after pytest completion/zero guard events",
    historical_handle_or_process_not_inspected=True,
    exact_old_paths_and_raw_error_values_kept_private=True,
    unchanged_source_pins=pins,
    fresh_owned_lock_close_probe_still_required=True))
json_put("historical-association-private.json", dict(
    original_trace_sha256=sha(raw), exact_failed_files=targets,
    original_trace_locator=str(OLD / "attempt1-private.log")))
print("Verified private retained trace association with own default Nexus sinks; no historical handle claim")
