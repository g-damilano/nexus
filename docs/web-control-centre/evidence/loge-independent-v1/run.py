"""One frozen six-case export replay through unchanged offline guard."""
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
selection = (
    "test_real_retry_export_matches_get_without_secret_or_feedback or "
    "test_export_is_one_bounded_page_with_actual_loss_metadata or "
    "test_export_unavailable_503_is_not_a_download or "
    "test_detached_empty_export_is_honest_and_never_attaches or "
    "(test_export_protection_precedes_source_call and options0)"
)
private = ROOT/"private"
assert not private.exists(), "No automatic retry"
for name in ("local/Temp/opencode","temp","cache"):
    (private/name).mkdir(parents=True,exist_ok=True)
env = dict(os.environ)
env.update(LOCALAPPDATA=str(private/"local"),TEMP=str(private/"temp"),
           TMP=str(private/"temp"),PYTHONDONTWRITEBYTECODE="1")
command = [sys.executable,"-B","-P","scripts/safe_pytest.py",
    str(ROOT/"input/tests/test_runtime_log_export.py"),"-k",selection,
    "-q","-x","-o","addopts=","-o",f"cache_dir={private/'cache'}",
    "-p","loguru","-p","scripts.egress_diagnostic_test_cleanup"]
plan = {"command":command,"cwd":str(ROOT/"input"),"expected_passed":6,
    "expected_deselected":3,"frozen_inputs_sha256":hashlib.sha256((ROOT/"frozen-inputs.json").read_bytes()).hexdigest(),
    "stop":"first critical product/tool/safety failure; no repair/retry/suffix",
    "environment_overrides":{k:env[k] for k in ("LOCALAPPDATA","TEMP","TMP","PYTHONDONTWRITEBYTECODE")}}
(ROOT/"replay-plan.json").write_text(json.dumps(plan,indent=2))
started = time.monotonic()
with (private/"stdout.txt").open("wb") as out,(private/"stderr.txt").open("wb") as err:
    result = subprocess.run(command,cwd=ROOT/"input",env=env,stdout=out,stderr=err)
elapsed = time.monotonic()-started
stdout,stderr = (private/"stdout.txt").read_text(),(private/"stderr.txt").read_text()
text = stdout+"\n"+stderr
summary = [line for line in text.splitlines() if re.match(
    r"^(?:\d+ (?:passed|failed).* in [\d.]+s|Offline guard blocked events:|Packaged imports:)",line)]
diagnostics = {"loguru_error_headers":text.count("Logging error in Loguru Handler"),
    "closed_stream_errors":text.count("I/O operation on closed file")}
record = {"exit_code":result.returncode,"outer_elapsed_seconds":elapsed,
    "summary":summary,"outer_diagnostics":diagnostics,"outer_stderr_nonempty":bool(stderr),
    "six_passed_three_deselected":bool(re.search(r"6 passed, 3 deselected",text)),
    "guard_empty_reported":"Offline guard blocked events: []" in summary}
record["accepted_execution"] = result.returncode == 0 and record["six_passed_three_deselected"] and record["guard_empty_reported"] and not any(diagnostics.values())
(ROOT/"execution.json").write_text(json.dumps(record,indent=2))
print(json.dumps(record,indent=2))
raise SystemExit(0 if record["accepted_execution"] else 1)
