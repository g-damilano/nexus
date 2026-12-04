"""Exact isolated replay; raw synthetic logger outputs stay private."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).parent
private = root / "private"
for name in ("local/Temp/opencode", "temp", "cache"):
    (private/name).mkdir(parents=True, exist_ok=True)
env = dict(os.environ)
env.update(LOCALAPPDATA=str(private/"local"), TEMP=str(private/"temp"),
           TMP=str(private/"temp"), PYTHONDONTWRITEBYTECODE="1",
           LOGR_FACTS=str(root/"facts.json"))
tests = root/"input/tests"
nodes = [
    str(tests/"test_connection_executor.py")+"::test_connection_executor_dry_run_returns_structure",
    str(tests/"test_connection_executor.py")+"::test_connection_executor_non_dry_run_uses_credentials",
    str(tests/"test_runtime_log_source.py")+"::test_real_retry_projection_and_legacy_noninterference[True]",
    str(tests/"test_runtime_log_source.py")+"::test_observer_failure_during_real_retry_no_raw_fallback[projection]",
    str(tests/"test_independent_preformat.py")+"::test_foreign_exception_no_additional_format_callbacks",
]
cmd = [sys.executable, "-B", "-P", "scripts/safe_pytest.py", *nodes,
       "-q", "-x", "-o", "addopts=", "-o", f"cache_dir={private/'cache'}",
       "-p", "loguru", "-p", "scripts.egress_diagnostic_test_cleanup"]
start = time.monotonic()
with (private/"stdout.txt").open("wb") as out, (private/"stderr.txt").open("wb") as err:
    result = subprocess.run(cmd, cwd=root/"input", env=env, stdout=out, stderr=err)
record = {"command":cmd, "cwd":str(root/"input"),
          "environment_overrides":{k:env[k] for k in ("LOCALAPPDATA","TEMP","TMP","PYTHONDONTWRITEBYTECODE","LOGR_FACTS")},
          "exit_code":result.returncode, "elapsed_seconds":time.monotonic()-start}
(root/"execution.json").write_text(json.dumps(record, indent=2))
print(json.dumps(record, indent=2))
if (root/"facts.json").exists():
    print((root/"facts.json").read_text())
