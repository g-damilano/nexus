"""One final unchanged native32 invocation; no index, Docker CLI or actual network."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).parent
assert os.name == "nt" and sys.version.split()[0] == "3.12.10" and sys.dont_write_bytecode
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
bundle = ROOT/"bundle"
for name,pin in frozen["bundle"].items():
    raw = (bundle/name).read_bytes()
    assert sha256(raw).hexdigest() == pin["sha256"] and b"\r" not in raw
private = ROOT/"private-native32"
assert not private.exists(), "No automatic retry"
for name in ("temp","cache","local/Temp/opencode","logs"):
    (private/name).mkdir(parents=True,exist_ok=True)
env = dict(os.environ,PYTHONDONTWRITEBYTECODE="1",TEMP=str(private/"temp"),
    TMP=str(private/"temp"),LOCALAPPDATA=str(private/"local"),
    PSModuleAnalysisCachePath=str(private/"cache/module-analysis.bin"))
env.pop("PYTHONPATH",None)
command = [
    "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe",
    "-NoProfile","-NonInteractive","-File",str(bundle/"management_image_binding_offline.ps1"),
    "-Manager",str(bundle/"Manage-NexusManagementCandidate.ps1"),
    "-CoreHarness",str(bundle/"management_launch_candidate_offline.ps1"),
    "-OwnedHarness",str(bundle/"management_owned_candidate_offline.ps1"),
    "-BaselineCore",str(bundle/"baseline-core.ps1"),"-Root",str(private/"fixtures"),
]
(ROOT/"native-plan.json").write_text(json.dumps({
    "command":command,"cwd":str(private),"expected_cases":32,"timeout_seconds":180,
    "frozen_inputs_sha256":sha256((ROOT/"frozen-inputs.json").read_bytes()).hexdigest(),
    "environment_overrides":{k:env[k] for k in ("TEMP","TMP","LOCALAPPDATA","PYTHONDONTWRITEBYTECODE","PSModuleAnalysisCachePath")},
    "git_index_used_or_changed":False,
    "stop":"first unexpected failure; no retry/repair/source or oracle drift",
},indent=2))
start = time.monotonic()
with (private/"stdout.txt").open("wb") as out,(private/"stderr.txt").open("wb") as err:
    result = subprocess.run(command,cwd=private,env=env,stdout=out,stderr=err,timeout=180)
record = {
    "native_exit_code":result.returncode,"outer_elapsed_seconds":round(time.monotonic()-start,3),
    "stderr_empty":(private/"stderr.txt").stat().st_size == 0,
    "actual_docker_host_network_execution":"NONE; existing mocked seams",
}
if result.returncode == 0:
    native = json.loads((private/"stdout.txt").read_text(encoding="utf-8-sig"))
    allowed = {"outcome","cases","results","actual_host_source_hmac_file_security_reader",
        "real_docker_calls","http_calls","unchanged_core_function_ast_extents","scope"}
    assert set(native) == allowed
    per_case = {"case","outcome","volume_creates","container_creates","starts","stops","health_checks","browser_requests"}
    assert all(set(case) == per_case for case in native["results"])
    assert native["outcome"] == "PASS" and native["cases"] == len(native["results"]) == 32
    assert all(case["outcome"] == "PASS" for case in native["results"])
    assert native["real_docker_calls"] == native["http_calls"] == 0
    assert native["unchanged_core_function_ast_extents"] == 12
    record["native"] = native
    record["status"] = "PASS_NATIVE32"
else:
    record["status"] = "HOLD_native_failure_private_diagnostics"
    record["not_run_suffix"] = True
(ROOT/"native-results.json").write_text(json.dumps(record,indent=2))
print(json.dumps({k:v for k,v in record.items() if k != "native"},indent=2))
if "native" in record:
    print(json.dumps({"cases":record["native"]["cases"],
        "unchanged_core_functions":record["native"]["unchanged_core_function_ast_extents"],
        "real_docker_calls":record["native"]["real_docker_calls"],
        "http_calls":record["native"]["http_calls"]},indent=2))
raise SystemExit(result.returncode)
