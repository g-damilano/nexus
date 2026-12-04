"""Read-only public immutable blocker evidence; never execute PS/Docker/driver."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "0787338cbf8d4950a1b01e1864c69f1e785d3512"
OWNER = "bcb145452df36bb4e521c1b91847d77497356895"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

expected = [
    "docs/web-control-centre/docker-restart-contract-v1.md",
    "docs/web-control-centre/docker-restart-receipt-v1.md",
    "docs/web-control-centre/evidence/docker-restart-v1/manifest.json",
    "docs/web-control-centre/evidence/docker-restart-v1/replay.py",
    "docs/web-control-centre/evidence/docker-restart-v1/results.json",
]
diff = git("diff-tree","--no-commit-id","--name-status","-r",BASE,OWNER).decode().splitlines()
assert diff == ["A\t"+p for p in expected]
assert git("rev-parse",OWNER+"^").decode().strip() == BASE
paths = expected + ["AGENTS.md","docs/web-control-centre/OPENCODE-HANDOFF.md",
    "docs/web-control-centre/OPENCODE-GOAL.txt"]
manifest = {}
for path in paths:
    raw = git("cat-file","blob",OWNER+":"+path)
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(raw)
    manifest[path] = {"sha256":sha(raw),"bytes":len(raw),
        "git_blob":git("rev-parse",OWNER+":"+path).decode().strip()}
assert manifest[expected[3]]["sha256"] == "0026a95d8b3b9e0e53662e6fbb52e5c02aaabc6e81d9a759782b5ec03366b9c8"
def tree(commit,prefix):
    return {line.split("\t")[1][len(prefix)+1:]:line.split()[2]
        for line in git("ls-tree","-r",commit,prefix).decode().splitlines()}
before,current,mirror = tree(BASE,"src/nexus"),tree(OWNER,"src/nexus"),tree(OWNER,"nexus")
assert len(current) == 94 and before == current == mirror
(ROOT/"custody.json").write_text(json.dumps({
    "owner":OWNER,"direct_parent":BASE,"exact_diff":diff,
    "five_added_qualification_files_only":True,"all94_production_unchanged_exact_mirrors":True,
    "files":manifest,"ps_docker_host_test_execution":"NONE; public Git evidence review",
},indent=2))
print(json.dumps({"exact_diff":diff,"files":{p:manifest[p] for p in expected}},indent=2))
