"""Binary-LF public evidence materialization; no recovered host-driver execution."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "cb6066b9836d3af599552207ea867a5dae4a88ef"
FAILED = "ac29bbaf726073bd66d8a2c1395e77e28bdb6432"
OWNER = "2df2b4a800567248a47516622a2d36ce7b4a9dce"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

diff = git("diff-tree","--no-commit-id","--name-status","-r",BASE,OWNER).decode().splitlines()
assert all(line.startswith("A\tdocs/web-control-centre/") for line in diff)
paths = [line.split("\t")[1] for line in diff]
paths += ["AGENTS.md","docs/web-control-centre/OPENCODE-HANDOFF.md",
    "docs/web-control-centre/OPENCODE-GOAL.txt","docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md",
    "docs/web-control-centre/DEVELOPMENT-UNITS.md",
    "docs/web-control-centre/evidence/runtime-log-host-v1/host-replay.py"]
manifest = {}
for path in paths:
    data = git("cat-file","blob",OWNER+":"+path)
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)
    manifest[path] = {"sha256":sha(data),"bytes":len(data),
        "git_blob":git("rev-parse",OWNER+":"+path).decode().strip()}
prefix = "docs/web-control-centre/evidence/state-restart-windows-v1/"
assert manifest[prefix+"restart-replay.py"]["sha256"] == "f39648926296d6db77cd9c7b40bd8406ddf32fd60da0feb97b9b1cb048aa13dd"
assert manifest[prefix+"restart-replay-v2.py"]["sha256"] == "49ed3922073f0800885079b880e18d66bd18f8fb078c49b2c4ee73d6e84f33d6"
for suffix in ("restart-replay.py","results.json"):
    assert git("cat-file","blob",FAILED+":"+prefix+suffix) == (ROOT/"input"/(prefix+suffix)).read_bytes()
def tree(commit,prefix):
    return {line.split("\t")[1][len(prefix)+1:]:line.split()[2]
        for line in git("ls-tree","-r",commit,prefix).decode().splitlines()}
before,after,mirror = tree(BASE,"src/nexus"),tree(OWNER,"src/nexus"),tree(OWNER,"nexus")
assert len(after) == 94 and before == after == mirror
pins = {path:sha(git("cat-file","blob",OWNER+":"+path))
    for path in ("src/nexus/management/server.py","src/nexus/observability/runtime_logs.py")}
(ROOT/"custody.json").write_text(json.dumps({
    "base":BASE,"original_hold":FAILED,"final":OWNER,
    "base_to_hold_diff":git("diff-tree","--no-commit-id","--name-status","-r",BASE,FAILED).decode().splitlines(),
    "hold_to_final_diff":git("diff-tree","--no-commit-id","--name-status","-r",FAILED,OWNER).decode().splitlines(),
    "base_to_final_diff":diff,"original_driver_failure_atoms_unchanged":True,
    "all94_production_unchanged_and_exact_mirrors":True,"production_pins":pins,
    "files":manifest,"binary_raw_lf_materialization":True,
},indent=2))
print(json.dumps({"diff":diff,"v1_original_failure_preserved":True,"all94_unchanged":True},indent=2))
