"""Frozen independent source replay; one capture-bearing case per process."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).parent
TESTS = ROOT/"input/tests"
GROUPS = {
    "first": [("test_independent_preformat.py", "test_foreign_exception_no_additional_format_callbacks")],
    "matching": [("test_runtime_log_prefilter.py", "test_matching_exception_rejected_before_format")],
    "pure": [
        ("test_runtime_log_prefilter.py", "test_filter_rejects_before_any_reflection["+v+"]")
        for v in ("missing_exception", "attached_exception", "hostile_key",
                  "extra_key", "extra_oversize", "record_oversize", "timezone", "not_record")
    ] + [
        ("test_runtime_log_prefilter.py", "test_filter_does_not_mutate_or_double_count"),
        ("test_runtime_log_prefilter.py", "test_threaded_filter_delivery_attach_close_owns_only_its_handle"),
    ],
    "retry": [("test_runtime_log_source.py", "test_real_retry_projection_and_legacy_noninterference[True]")],
    "filter_failure": [("test_runtime_log_prefilter.py", "test_filter_failure_contained_before_real_retry")],
}
if sys.argv[1:] == ["freeze"]:
    plan = {
        "order":list(GROUPS), "groups":GROUPS,
        "separate_process_per_group":True, "unchanged_original_first":True,
        "stop":"nonzero exit, missing guard result, new outer Loguru/closed-stream diagnostic",
        "shipping":"NOT_RUN / known owner fixture HOLD",
        "input_manifest_sha256":hashlib.sha256((ROOT/"frozen-inputs.json").read_bytes()).hexdigest(),
    }
    (ROOT/"replay-plan.json").write_text(json.dumps(plan, indent=2))
    print("Plan frozen; no application/test executed.")
    raise SystemExit(0)

stage = sys.argv[1]
assert stage in GROUPS
order = list(GROUPS)
for prior in order[:order.index(stage)]:
    assert json.loads((ROOT/(prior+"-execution.json")).read_text())["accepted_execution"]
assert not (ROOT/(stage+"-execution.json")).exists(), "No automatic retry"
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
for path, pin in frozen["files"].items():
    assert hashlib.sha256((ROOT/"input"/path).read_bytes()).hexdigest() == pin["sha256"]
private = ROOT/"private"/stage
for name in ("local/Temp/opencode", "temp", "cache"):
    (private/name).mkdir(parents=True, exist_ok=True)
env = dict(os.environ)
env.update(LOCALAPPDATA=str(private/"local"), TEMP=str(private/"temp"),
           TMP=str(private/"temp"), PYTHONDONTWRITEBYTECODE="1",
           LOGR_FACTS=str(ROOT/(stage+"-facts.json")))
nodes = [str(TESTS/file)+"::"+node for file,node in GROUPS[stage]]
cmd = [sys.executable, "-B", "-P", "scripts/safe_pytest.py", *nodes,
       "-q", "-x", "-o", "addopts=", "-o", f"cache_dir={private/'cache'}",
       "-p", "loguru", "-p", "scripts.egress_diagnostic_test_cleanup"]
start = time.monotonic()
with (private/"stdout.txt").open("wb") as out, (private/"stderr.txt").open("wb") as err:
    result = subprocess.run(cmd, cwd=ROOT/"input", env=env, stdout=out, stderr=err)
duration = time.monotonic()-start
text = (private/"stdout.txt").read_text() + "\n" + (private/"stderr.txt").read_text()
diagnostics = {
    "loguru_error_headers":len(re.findall(r"Logging error in Loguru Handler", text)),
    "closed_stream_errors":len(re.findall(r"I/O operation on closed file", text)),
}
summary = [line for line in text.splitlines()
           if re.match(r"^(?:\d+ (?:passed|failed).* in [\d.]+s|Offline guard blocked events:|Packaged imports:)", line)]
guard_ok = "Offline guard blocked events: []" in summary
record = {
    "stage":stage, "command":cmd, "cwd":str(ROOT/"input"),
    "environment_overrides":{k:env[k] for k in ("LOCALAPPDATA","TEMP","TMP","PYTHONDONTWRITEBYTECODE","LOGR_FACTS")},
    "exit_code":result.returncode, "outer_elapsed_seconds":duration,
    "summary":summary, "outer_diagnostics":diagnostics,
    "accepted_execution":result.returncode == 0 and guard_ok and not any(diagnostics.values()),
}
if (ROOT/(stage+"-facts.json")).exists():
    record["facts"] = json.loads((ROOT/(stage+"-facts.json")).read_text())
(ROOT/(stage+"-execution.json")).write_text(json.dumps(record, indent=2))
print(json.dumps(record, indent=2))
raise SystemExit(0 if record["accepted_execution"] else 1)
