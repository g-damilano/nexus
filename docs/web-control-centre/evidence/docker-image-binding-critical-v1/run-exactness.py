"""One named-risk pure-plan probe, no native32 repeat, manager or Docker calls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).parent
assert sys.dont_write_bytecode and sys.version.split()[0] == "3.12.10"
assert json.loads((ROOT/"native-results.json").read_text())["status"] == "PASS_NATIVE32"
core = ROOT/"bundle/Start-NexusManagementCandidate.ps1"
assert sha256(core.read_bytes()).hexdigest() == "f8ca6b5406d3c32d845239b8dadcbe14cef757bf0b0aac698b6f452e1f898846"
private = ROOT/"private-exactness"
assert not private.exists(), "No retry"
for name in ("temp","cache","local/Temp/opencode"):
    (private/name).mkdir(parents=True,exist_ok=True)
env = dict(os.environ,PYTHONDONTWRITEBYTECODE="1",TEMP=str(private/"temp"),
    TMP=str(private/"temp"),LOCALAPPDATA=str(private/"local"),
    PSModuleAnalysisCachePath=str(private/"cache/module-analysis.bin"))
env.pop("PYTHONPATH",None)
command = ["C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe",
    "-NoProfile","-NonInteractive","-File",str(ROOT/"exactness-probe.ps1"),"-Core",str(core)]
(ROOT/"exactness-plan.json").write_text(json.dumps({
    "command":command,"cwd":str(private),"risk":"ordinal exact-string policy versus culture-aware comparison",
    "scope":"Get-NexusLaunchPlan only; canonical positive control and one trailing-u0000 variant",
    "probe_sha256":sha256((ROOT/"exactness-probe.ps1").read_bytes()).hexdigest(),
    "production_core_sha256":sha256(core.read_bytes()).hexdigest(),
    "stop":"on first counterexample, no source/oracle repair, retry or live suffix",
},indent=2))
start = time.monotonic()
with (private/"stdout.txt").open("wb") as out,(private/"stderr.txt").open("wb") as err:
    result = subprocess.run(command,cwd=private,env=env,stdout=out,stderr=err,timeout=30)
facts = json.loads((private/"stdout.txt").read_text(encoding="utf-8-sig"))
record = {"native_exit_code":result.returncode,"outer_elapsed_seconds":round(time.monotonic()-start,3),
    "stderr_empty":(private/"stderr.txt").stat().st_size == 0,"facts":facts}
(ROOT/"exactness-results.json").write_text(json.dumps(record,indent=2))
print(json.dumps(record,indent=2))
raise SystemExit(result.returncode)
