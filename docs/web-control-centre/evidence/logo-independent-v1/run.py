"""Single frozen six-case lifecycle replay using original safe_pytest."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).parent
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
for path,pin in frozen["files"].items():
    assert hashlib.sha256((ROOT/"input"/path).read_bytes()).hexdigest() == pin["sha256"]
names = [
    "test_owned_startup_retry_api_shutdown_and_idempotent_cleanup",
    "test_ordinary_attach_failure_closes_partial_handle_and_preserves_identity",
    "test_downstream_startup_failure_standard_cleanup_detaches",
    "test_shutdown_failure_or_cancellation_always_detaches_original_identity[False]",
    "test_shutdown_failure_or_cancellation_always_detaches_original_identity[True]",
    "test_both_arguments_rejected_before_manager_or_state_effects",
]
private = ROOT/"private"
assert not private.exists(), "No automatic retry"
for name in ("local/Temp/opencode","temp","cache"):
    (private/name).mkdir(parents=True,exist_ok=True)
env = dict(os.environ)
env.update(LOCALAPPDATA=str(private/"local"),TEMP=str(private/"temp"),
           TMP=str(private/"temp"),PYTHONDONTWRITEBYTECODE="1")
nodes = [str(ROOT/"input/tests/test_runtime_log_owner.py")+"::"+name for name in names]
command = [sys.executable,"-B","-P","scripts/safe_pytest.py",*nodes,
    "-q","-x","-o","addopts=","-o",f"cache_dir={private/'cache'}",
    "-p","loguru","-p","scripts.egress_diagnostic_test_cleanup"]
plan = {"command":command,"cwd":str(ROOT/"input"),"selected_nodes":names,
    "expected_passed":6,"frozen_inputs_sha256":hashlib.sha256((ROOT/"frozen-inputs.json").read_bytes()).hexdigest(),
    "stop":"first critical product/tool/safety failure; no fix/retry/suffix",
    "environment_overrides":{k:env[k] for k in ("LOCALAPPDATA","TEMP","TMP","PYTHONDONTWRITEBYTECODE")}}
(ROOT/"replay-plan.json").write_text(json.dumps(plan,indent=2))
start = time.monotonic()
with (private/"stdout.txt").open("wb") as out,(private/"stderr.txt").open("wb") as err:
    result = subprocess.run(command,cwd=ROOT/"input",env=env,stdout=out,stderr=err)
elapsed = time.monotonic()-start
stdout,stderr = (private/"stdout.txt").read_text(),(private/"stderr.txt").read_text()
text = stdout+"\n"+stderr
summary = [line for line in text.splitlines() if re.match(
    r"^(?:\d+ (?:passed|failed).* in [\d.]+s|Offline guard blocked events:|Packaged imports:)",line)]
diagnostics = {"loguru_error_headers":text.count("Logging error in Loguru Handler"),
    "closed_stream_errors":text.count("I/O operation on closed file")}
record = {"exit_code":result.returncode,"outer_elapsed_seconds":elapsed,"summary":summary,
    "outer_diagnostics":diagnostics,"outer_stderr_nonempty":bool(stderr),
    "six_passed":bool(re.search(r"6 passed(?:, [^\n]+)? in [\d.]+s",text)),
    "guard_empty_reported":"Offline guard blocked events: []" in summary}
record["accepted_execution"] = result.returncode == 0 and record["six_passed"] and record["guard_empty_reported"] and not any(diagnostics.values())
(ROOT/"execution.json").write_text(json.dumps(record,indent=2))
print(json.dumps(record,indent=2))
raise SystemExit(0 if record["accepted_execution"] else 1)
