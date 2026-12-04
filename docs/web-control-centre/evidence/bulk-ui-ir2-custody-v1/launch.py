"""Record exact commands privately, once only. No retries or changed target logic."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
stage=sys.argv[1]
assert stage in {"controls","primary"}
marker=ROOT/"results"/(stage+"-command.json")
assert not marker.exists(), "Never retry an existing stage"
argv=[sys.executable,"-B",str(ROOT/("evaluator.py" if stage=="controls" else "review_driver.py"))]
if stage=="primary":
    assert json.loads((ROOT/"results/controls-result.json").read_text())["returncode"]==0
    qualified=json.loads((ROOT/"results/controls-stdout.txt").read_text())
    assert qualified["positive"]=="PASS" and len(qualified["negatives"])==12
    assert all(v=="REJECTED" for v in qualified["negatives"].values())
    assert (ROOT/"custody-pre.json").exists()
    argv+=["--installed",str(ROOT/"installed"),"--browser","C:/Program Files/Google/Chrome/Application/chrome.exe"]
env=os.environ.copy()
changes={"PYTHONDONTWRITEBYTECODE":"1","LOCALAPPDATA":str(ROOT/"appdata"),
 "TEMP":str(ROOT/"temp"),"TMP":str(ROOT/"temp"),"PIP_CACHE_DIR":str(ROOT/"cache")}
env.update(changes)
marker.write_text(json.dumps({"argv":argv,"cwd":str(ROOT),"environment":changes,
 "freeze_sha256":hashlib.sha256((ROOT/"ADAPTER-FREEZE-v1.md").read_bytes()).hexdigest()},indent=2)+"\n")
with (ROOT/"results"/(stage+"-stdout.txt")).open("wb") as out, (ROOT/"results"/(stage+"-stderr.txt")).open("wb") as err:
    result=subprocess.run(argv,cwd=ROOT,env=env,stdout=out,stderr=err)
(ROOT/"results"/(stage+"-result.json")).write_text(json.dumps({"returncode":result.returncode},indent=2)+"\n")
print(stage, "exit", result.returncode)
raise SystemExit(result.returncode)
