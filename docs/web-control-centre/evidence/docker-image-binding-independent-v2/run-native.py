"""Two conditional immutable native phases: original counterexample, then native40."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).parent
assert os.name == "nt" and sys.version.split()[0] == "3.12.10" and sys.dont_write_bytecode
assert len(sys.argv) == 2 and sys.argv[1] in ("first","matrix")
phase = sys.argv[1]
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
proof = json.loads((ROOT/"source-proof.json").read_text())
assert sha256((ROOT/"frozen-inputs.json").read_bytes()).hexdigest() == proof["frozen_inputs_sha256"]
bundle = ROOT/"bundle"
for name,pin in frozen["bundle"].items():
    assert sha256((bundle/name).read_bytes()).hexdigest() == pin["sha256"]
if phase == "matrix":
    first = json.loads((ROOT/"first-results.json").read_text())
    assert first["accepted_phase"] and first["native_exit_code"] == 0
else:
    assert not (ROOT/"matrix-results.json").exists()
private = ROOT/("private-"+phase)
assert not private.exists(), "No retry"
for name in ("temp","cache","local/Temp/opencode","logs"):
    (private/name).mkdir(parents=True,exist_ok=True)
env = dict(os.environ,PYTHONDONTWRITEBYTECODE="1",TEMP=str(private/"temp"),
    TMP=str(private/"temp"),LOCALAPPDATA=str(private/"local"),
    PSModuleAnalysisCachePath=str(private/"cache/module-analysis.bin"))
env.pop("PYTHONPATH",None)
command = ["C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe",
    "-NoProfile","-NonInteractive","-File"]
if phase == "first":
    command += [str(bundle/"exactness-probe.ps1"),"-Core",str(bundle/"Start-NexusManagementCandidate.ps1")]
else:
    command += [str(bundle/"management_image_binding_offline.ps1"),
        "-Manager",str(bundle/"Manage-NexusManagementCandidate.ps1"),
        "-CoreHarness",str(bundle/"management_launch_candidate_offline.ps1"),
        "-OwnedHarness",str(bundle/"management_owned_candidate_offline.ps1"),
        "-BaselineCore",str(bundle/"baseline-core.ps1"),"-Root",str(private/"fixtures")]
(ROOT/(phase+"-plan.json")).write_text(json.dumps({
    "phase":phase,"command":command,"cwd":str(private),"timeout_seconds":180,
    "environment_overrides":{k:env[k] for k in ("TEMP","TMP","LOCALAPPDATA","PYTHONDONTWRITEBYTECODE","PSModuleAnalysisCachePath")},
    "source_proof_sha256":sha256((ROOT/"source-proof.json").read_bytes()).hexdigest(),
    "first_unchanged_evaluator_required":True,"git_index_used_or_changed":False,
    "stop":"first critical failure; no repair/retry/matrix/live suffix",
},indent=2))
started = time.monotonic()
with (private/"stdout.txt").open("wb") as out,(private/"stderr.txt").open("wb") as err:
    result = subprocess.run(command,cwd=private,env=env,stdout=out,stderr=err,timeout=180)
record = {"phase":phase,"native_exit_code":result.returncode,
    "outer_elapsed_seconds":round(time.monotonic()-started,3),
    "stderr_empty":(private/"stderr.txt").stat().st_size == 0}
accepted = False
if result.returncode == 0:
    native = json.loads((private/"stdout.txt").read_text(encoding="utf-8-sig"))
    if phase == "first":
        allowed = {"phase","canonical_positive","variant","input_is_string","input_length_delta",
            "ordinal_equal","powershell_case_sensitive_equal","expected_outcome","expected_code",
            "actual_outcome","actual_code","returned_image_is_variant","stateful_operation_invoked"}
        assert set(native) == allowed
        accepted = (native["canonical_positive"] is True and native["ordinal_equal"] is False
            and native["actual_outcome"] == "BLOCKED" and native["actual_code"] == "image_not_qualified"
            and native["returned_image_is_variant"] is False and native["stateful_operation_invoked"] is False)
    else:
        allowed = {"outcome","cases","results","actual_host_source_hmac_file_security_reader",
            "real_docker_calls","http_calls","unchanged_core_function_ast_extents","scope"}
        assert set(native) == allowed
        per_case = {"case","outcome","volume_creates","container_creates","starts","stops","health_checks","browser_requests"}
        assert all(set(case) == per_case for case in native["results"])
        accepted = (native["outcome"] == "PASS" and native["cases"] == len(native["results"]) == 40
            and all(case["outcome"] == "PASS" for case in native["results"])
            and native["real_docker_calls"] == native["http_calls"] == 0
            and native["unchanged_core_function_ast_extents"] == 12)
    record["native"] = native
record["accepted_phase"] = accepted
record["live_docker_network_http_execution"] = "NONE"
(ROOT/(phase+"-results.json")).write_text(json.dumps(record,indent=2))
summary = {k:v for k,v in record.items() if k != "native"}
if phase == "first" and "native" in record:
    summary["facts"] = record["native"]
elif "native" in record:
    summary["cases"] = record["native"]["cases"]
    summary["unchanged_core_functions"] = record["native"]["unchanged_core_function_ast_extents"]
print(json.dumps(summary,indent=2))
raise SystemExit(0 if accepted else 1)
