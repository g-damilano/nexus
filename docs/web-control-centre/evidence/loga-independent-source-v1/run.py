"""One frozen six-case source replay through the unchanged offline launcher."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).parent
manifest = json.loads((ROOT/"frozen-inputs.json").read_text())
for path,pin in manifest["files"].items():
    assert hashlib.sha256((ROOT/"input"/path).read_bytes()).hexdigest() == pin["sha256"]
expression = (
    "test_real_retry_to_authenticated_snapshot_no_control_or_secret_flow or "
    "test_unconfigured_is_unavailable_not_healthy_empty or "
    "test_source_failure_fixed_503_without_raw_exception_or_events or "
    "test_exact_type_only_no_duck_or_subclass_callbacks or "
    "(test_protection_precedes_source_read and (headers0 or headers12))"
)
private = ROOT/"private"
assert not private.exists(), "No automatic retry"
for name in ("local/Temp/opencode","temp","cache"):
    (private/name).mkdir(parents=True,exist_ok=True)
env = dict(os.environ)
env.update(LOCALAPPDATA=str(private/"local"),TEMP=str(private/"temp"),
           TMP=str(private/"temp"),PYTHONDONTWRITEBYTECODE="1")
command = [sys.executable,"-B","-P","scripts/safe_pytest.py",
    str(ROOT/"input/tests/test_runtime_log_api.py"),"-k",expression,
    "-q","-x","-o","addopts=","-o",f"cache_dir={private/'cache'}",
    "-p","loguru","-p","scripts.egress_diagnostic_test_cleanup"]
plan = {"command":command,"cwd":str(ROOT/"input"),"expected_passed":6,
    "expected_deselected":13,"frozen_inputs_sha256":hashlib.sha256((ROOT/"frozen-inputs.json").read_bytes()).hexdigest(),
    "stop":"first critical product/tool/safety failure; no retry or repair",
    "environment_overrides":{k:env[k] for k in ("LOCALAPPDATA","TEMP","TMP","PYTHONDONTWRITEBYTECODE")}}
(ROOT/"replay-plan.json").write_text(json.dumps(plan,indent=2))
start = time.monotonic()
with (private/"stdout.txt").open("wb") as out,(private/"stderr.txt").open("wb") as err:
    result = subprocess.run(command,cwd=ROOT/"input",env=env,stdout=out,stderr=err)
duration = time.monotonic()-start
stdout = (private/"stdout.txt").read_text()
stderr = (private/"stderr.txt").read_text()
text = stdout+"\n"+stderr
summary = [line for line in text.splitlines() if re.match(
    r"^(?:\d+ (?:passed|failed).* in [\d.]+s|Offline guard blocked events:|Packaged imports:)",line)]
markers = {"loguru_error_headers":text.count("Logging error in Loguru Handler"),
           "closed_stream_errors":text.count("I/O operation on closed file")}
record = {"exit_code":result.returncode,"outer_elapsed_seconds":duration,
    "summary":summary,"outer_diagnostics":markers,"outer_stderr_nonempty":bool(stderr),
    "six_passed_thirteen_deselected":bool(re.search(r"6 passed, 13 deselected",text)),
    "guard_empty_reported":"Offline guard blocked events: []" in summary}
record["accepted_execution"] = result.returncode == 0 and record["six_passed_thirteen_deselected"] and record["guard_empty_reported"] and not any(markers.values())
(ROOT/"execution.json").write_text(json.dumps(record,indent=2))
print(json.dumps(record,indent=2))
raise SystemExit(0 if record["accepted_execution"] else 1)
