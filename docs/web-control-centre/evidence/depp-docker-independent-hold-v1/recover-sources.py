"""Static source custody only; PowerShell files are never loaded/executed."""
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

paths = [
    "scripts/Start-NexusManagementCandidate.ps1",
    "scripts/Manage-NexusManagementCandidate.ps1",
    "scripts/Start-NexusComposeCandidate.ps1",
]
manifest = {}
for path in paths:
    raw = git("cat-file","blob",BASE+":"+path)
    assert raw == git("cat-file","blob",OWNER+":"+path)
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(raw)
    manifest[path] = {"sha256":sha(raw),"bytes":len(raw),
        "git_blob":git("rev-parse",BASE+":"+path).decode().strip(),"unchanged_at_final":True}
expected = json.loads((ROOT/"input/docs/web-control-centre/evidence/docker-restart-v1/manifest.json").read_text())
for pin in expected["files"].values():
    assert manifest[pin["source_path"]]["sha256"] == pin["sha256"]
    assert manifest[pin["source_path"]]["bytes"] == pin["bytes"]
(ROOT/"source-custody.json").write_text(json.dumps({"base":BASE,"files":manifest,
    "ps_dot_source_docker_native_execution":"NONE"},indent=2))
print(json.dumps(manifest,indent=2))
