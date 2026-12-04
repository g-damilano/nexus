"""Read-only immutable public driver/evidence recovery, never driver execution."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "45d23f9f2ea4f48bc0f47d3bc408a02b2551aec7"
OWNER = "b7c03828b20156691d84e2309474d1d1d9af70c4"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

assert git("rev-parse",OWNER+"^").decode().strip() == BASE
expected = [
    "docs/web-control-centre/evidence/runtime-log-host-v1/host-replay.py",
    "docs/web-control-centre/evidence/runtime-log-host-v1/results.json",
    "docs/web-control-centre/runtime-log-host-contract-v1.md",
    "docs/web-control-centre/runtime-log-host-receipt-v1.md",
]
diff = git("diff-tree","--no-commit-id","--name-status","-r",BASE,OWNER).decode().splitlines()
assert diff == ["A\t"+p for p in expected]
paths = expected + ["AGENTS.md","docs/web-control-centre/OPENCODE-HANDOFF.md",
    "docs/web-control-centre/OPENCODE-GOAL.txt"]
manifest = {}
for path in paths:
    data = git("cat-file","blob",OWNER+":"+path)
    destination = ROOT/"input"/path
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(data)
    manifest[path] = {"sha256":sha(data),"bytes":len(data),
        "git_blob":git("rev-parse",OWNER+":"+path).decode().strip()}
driver = expected[0]
assert manifest[driver]["sha256"] == "93503302a0bedf20005b33b0a1c0c03ccb267e79c84d324d992fbca2a9c1117a"
def tree(commit,prefix):
    return {line.split("\t")[1][len(prefix)+1:]:line.split()[2]
        for line in git("ls-tree","-r",commit,prefix).decode().splitlines()}
before,after,mirror = tree(BASE,"src/nexus"),tree(OWNER,"src/nexus"),tree(OWNER,"nexus")
assert len(after) == 94 and before == after == mirror
pins = {}
for path in ("src/nexus/management/server.py","src/nexus/observability/runtime_logs.py"):
    pins[path] = sha(git("cat-file","blob",OWNER+":"+path))
prior = {
    "G:/NexusQualification/logo-independent-v1/logo-independent-v1-accept-scoped.zip":"3fd7f27b44ed5e59c08c387427009f995b12e09e7a5ece4e9654a20a1439d799",
    "G:/NexusQualification/loga-independent-addendum-v2/loga-independent-final-addendum-v2.zip":"cbc6ab04c252209284080226bb435b2fd3080d923052eb12e8c98bced23af44c",
    "G:/NexusQualification/logr-independent-addendum-v3/logr-independent-final-addendum-v3.zip":"17152f66d4fc0c0559ff0c2086a623dbc9966221f9c70455f501c2952a81e67e",
}
for path,digest in prior.items():
    assert sha(Path(path).read_bytes()) == digest
(ROOT/"custody.json").write_text(json.dumps({
    "owner":OWNER,"direct_parent":BASE,"exact_diff":diff,"recovered_files":manifest,
    "all94_production_blobs_unchanged_and_exact_mirrors":True,
    "production_source_pins":pins,"prior_packets_readback_unchanged":prior,
    "host_application_test_build_execution":"NONE; read-only Git and public evidence review",
},indent=2))
print(json.dumps({"files":{p:manifest[p] for p in expected},"all94_unchanged":True},indent=2))
