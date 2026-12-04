"""Seal source-bound blocker review; never execute PowerShell/Docker/evidence."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
OWNER = "bcb145452df36bb4e521c1b91847d77497356895"
sha = lambda data:hashlib.sha256(data).hexdigest()
custody = json.loads((ROOT/"custody.json").read_text())
source = json.loads((ROOT/"source-custody.json").read_text())
for path,pin in {**custody["files"],**source["files"]}.items():
    assert sha((ROOT/"input"/path).read_bytes()) == pin["sha256"]
pins = {}
for path in ("src/nexus/management/server.py","src/nexus/observability/runtime_logs.py"):
    raw = subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false","cat-file","blob",OWNER+":"+path],cwd=REPO)
    pins[path] = sha(raw)
(ROOT/"production-pins.json").write_text(json.dumps({"current_package_count":94,
    "source_pins":pins,"requested_DEP_B_image_count":93,
    "artifact_counts_distinct_not_runtime_equivalence":True},indent=2))
files = ["REVIEW.md","custody.json","source-custody.json","production-pins.json",
    "recover.py","recover-sources.py","seal.py"]
files += ["input/"+path for path in custody["files"] if "docker-restart" in path]
files += ["input/"+path for path in source["files"]]
manifest = {name:{"sha256":sha((ROOT/name).read_bytes()),"bytes":(ROOT/name).stat().st_size} for name in files}
(ROOT/"SHA256-MANIFEST.json").write_text(json.dumps(manifest,indent=2))
files.append("SHA256-MANIFEST.json")
archive = ROOT/"depp-docker-independent-hold-v1.zip"
with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as output:
    for name in sorted(files):
        info = zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.compress_type = zipfile.ZIP_DEFLATED
        output.writestr(info,(ROOT/name).read_bytes())
with zipfile.ZipFile(archive) as readback:
    sealed = json.loads(readback.read("SHA256-MANIFEST.json"))
    assert set(readback.namelist()) == set(sealed)|{"SHA256-MANIFEST.json"}
    for name,pin in sealed.items():
        raw = readback.read(name)
        assert sha(raw) == pin["sha256"] and len(raw) == pin["bytes"]
digest = sha(archive.read_bytes())
(ROOT/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n")
print(json.dumps({"recommendation":"HOLD_SCOPED; adequate source-bound blocker evidence, NOT restart PASS",
    "zip":str(archive),"sha256":digest,"pinned_files_readback_verified":len(sealed),
    "independent_native_docker_test_execution":"NONE"},indent=2))
