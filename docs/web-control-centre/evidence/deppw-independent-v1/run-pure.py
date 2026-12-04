"""Execute ONLY the unchanged wrapper's --pure branch; no host driver execution."""
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import time

ROOT = Path(__file__).parent
wrapper = ROOT/"input/docs/web-control-centre/evidence/state-restart-windows-v1/restart-replay-v2.py"
custody = json.loads((ROOT/"custody.json").read_text())
for path,pin in custody["files"].items():
    assert hashlib.sha256((ROOT/"input"/path).read_bytes()).hexdigest() == pin["sha256"]
private = ROOT/"private-pure"
assert not private.exists(), "No retry"
for name in ("local/Temp/opencode","temp","cache"):
    (private/name).mkdir(parents=True,exist_ok=True)
os.environ.update(LOCALAPPDATA=str(private/"local"),TEMP=str(private/"temp"),
                  TMP=str(private/"temp"),PYTHONDONTWRITEBYTECODE="1")
command = [sys.executable,"-B","-P",str(wrapper),"--pure"]
(ROOT/"pure-plan.json").write_text(json.dumps({
    "invocation":[sys.executable,"-B","-P",str(Path(__file__).resolve())],
    "underlying_argv":[str(wrapper),"--pure"],"equivalent_direct_command":command,
    "execution":"runpy of exact raw-LF wrapper under --pure only; no Popen",
    "custody_sha256":hashlib.sha256((ROOT/"custody.json").read_bytes()).hexdigest(),
    "stop":"any unexpected failure; no retry/repair/host suffix",
},indent=2))
sys.argv = [str(wrapper),"--pure"]
started = time.monotonic()
code = 0
with (ROOT/"pure-results.json").open("w",encoding="utf-8") as out, (private/"stderr.txt").open("w",encoding="utf-8") as err:
    with redirect_stdout(out), redirect_stderr(err):
        try:
            runpy.run_path(str(wrapper),run_name="__main__")
        except SystemExit as exit:
            code = exit.code
elapsed = time.monotonic()-started
facts = json.loads((ROOT/"pure-results.json").read_text())
assert code == 0 and facts["status"] == "PASS_SCOPED"
assert (facts["passed"],facts["allowed_controls"],facts["rejected_controls"]) == (29,3,26)
assert facts["process_or_network_events"] == []
record = {"exit_code":code,"elapsed_seconds":elapsed,"passed":29,"allowed":3,
    "rejected":26,"process_or_network_events":[],
    "stderr_nonempty":bool((private/"stderr.txt").read_text()),
    "host_restart_build_install_execution":"NONE"}
(ROOT/"pure-execution.json").write_text(json.dumps(record,indent=2))
print(json.dumps(record,indent=2))
