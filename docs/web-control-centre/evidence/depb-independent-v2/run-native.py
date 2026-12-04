"""One exact producer cohort against raw Git LF; no Docker/app workflow calls."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).parent
assert json.loads((root / "actual-source-comparison.json").read_text())["passed"] is True
for record in json.loads((root / "source-custody.json").read_text()):
    assert hashlib.sha256((root / record["packet_path"]).read_bytes()).hexdigest() == record["sha256"]
runtime = root / "native-execution-v1"
runtime.mkdir(exist_ok=False)
temp = runtime / "temp"
temp.mkdir()
local = runtime / "localappdata"
(local / "Temp/opencode").mkdir(parents=True)
env = dict(os.environ, TEMP=str(temp), TMP=str(temp), LOCALAPPDATA=str(local),
           PYTHONDONTWRITEBYTECODE="1")
command = [
    r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
    "-NoProfile", "-NonInteractive", "-File",
    str(root / "tests/management_compose_binding_offline.ps1"),
    "-Adapter", str(root / "source/Start-NexusManagementCandidate.ps1"),
    "-OriginalAdapter", str(root / "dependencies/Start-NexusManagementCandidate.ps1"),
    "-FixtureSource", str(root / "dependencies/management_launch_candidate_offline.ps1"),
    "-Root", str(runtime / "results")]
(runtime / "command.json").write_text(json.dumps(command, indent=2)+"\n", encoding="utf-8")
start = time.monotonic()
process = subprocess.run(command, cwd=root, env=env, capture_output=True, timeout=120)
elapsed = time.monotonic() - start
(runtime / "stdout.txt").write_bytes(process.stdout)
(runtime / "stderr.txt").write_bytes(process.stderr)
atoms = dict(exit_code=process.returncode, elapsed_seconds=elapsed,
             attempts=1, input_variant="exact raw Git LF",
             old_stop_attempt_native_executed=0,
             native_expected_population=49, unique_new_test_cases=0)
(runtime / "execution.json").write_text(json.dumps(atoms, indent=2)+"\n", encoding="utf-8")
if process.returncode:
    print("STOP_NATIVE_FAILURE")
    sys.exit(process.returncode)
results = json.loads((runtime / "results/guard-results.json").read_text(encoding="utf-8-sig"))
assert len(results) == 49
assert all(r["accepted"] is r["expected_accept"] for r in results)
assert "CANONICAL_GUARD_49_OF_49_PASS_NO_EXTERNAL_CALLS" in process.stdout.decode()
print(process.stdout.decode().strip())
