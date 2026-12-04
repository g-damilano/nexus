"""Custody-only finalization and deterministic sanitized archive readback."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
OWNER = "53fcfea39a4953cbf98b43292bbf8376eb63a45a"
BASE = "0353059a00f8988bafe689def971bca686988673"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

def tree(commit,prefix):
    return {line.split("\t")[1][len(prefix)+1:]:line.split()[2]
        for line in git("ls-tree","-r",commit,prefix).decode().splitlines()}

old,current,mirror = tree(BASE,"src/nexus"),tree(OWNER,"src/nexus"),tree(OWNER,"nexus")
assert len(old) == len(current) == 94 and current == mirror
assert old.keys() == current.keys()
changed = [k for k in current if current[k] != old[k]]
assert changed == ["management/server.py"]
old_server = git("cat-file","blob",f"{BASE}:src/nexus/management/server.py").decode()
new_server = (ROOT/"input/src/nexus/management/server.py").read_text()
def protect(text):
    return next(ast.get_source_segment(text,node) for node in ast.walk(ast.parse(text))
        if isinstance(node,ast.AsyncFunctionDef) and node.name == "protect")
assert protect(old_server) == protect(new_server)
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
for path,pin in frozen["files"].items():
    assert sha((ROOT/"input"/path).read_bytes()) == pin["sha256"]
prior = {
    "G:/NexusQualification/logr-independent-v1/logr-independent-critical-v1.zip":"07b2727b25c8d3e37d35e14dbad1ee88ee8c6b5caf38eb23a9be2d157b224572",
    "G:/NexusQualification/logr-independent-v2/logr-independent-v2-source-pass-shipping-hold.zip":"8e6014f238736540fcc91985348ad496f0fa5739a7744506baf9c82c2d0673ac",
    "G:/NexusQualification/logr-independent-addendum-v3/logr-independent-final-addendum-v3.zip":"17152f66d4fc0c0559ff0c2086a623dbc9966221f9c70455f501c2952a81e67e",
}
for path,digest in prior.items():
    assert sha(Path(path).read_bytes()) == digest
custody = {"owner":OWNER,"base":BASE,"exact94_source_root_blob_equality":True,
    "sole_changed_production_member":"management/server.py","other93_unchanged":True,
    "protect_function_byte_equal":True,"protect_sha256":sha(protect(new_server).encode()),
    "frozen_inputs_unchanged_after_execution":True,"prior_packets_unchanged":prior}
(ROOT/"custody.json").write_text(json.dumps(custody,indent=2))
assert json.loads((ROOT/"execution.json").read_text())["accepted_execution"]
files = ["REVIEW.md","recover.py","run.py","seal.py","frozen-inputs.json",
    "replay-plan.json","execution.json","custody.json","server.diff","inventory-test.diff"]
manifest = {name:{"sha256":sha((ROOT/name).read_bytes()),"bytes":(ROOT/name).stat().st_size} for name in files}
(ROOT/"SHA256-MANIFEST.json").write_text(json.dumps(manifest,indent=2))
files.append("SHA256-MANIFEST.json")
archive = ROOT/"loga-independent-v1-source-pass-shipping-pending.zip"
with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as output:
    for name in sorted(files):
        info = zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.compress_type = zipfile.ZIP_DEFLATED
        output.writestr(info,(ROOT/name).read_bytes())
with zipfile.ZipFile(archive) as readback:
    sealed = json.loads(readback.read("SHA256-MANIFEST.json"))
    assert set(readback.namelist()) == set(sealed)|{"SHA256-MANIFEST.json"}
    for name,pin in sealed.items():
        assert sha(readback.read(name)) == pin["sha256"] and len(readback.read(name)) == pin["bytes"]
digest = sha(archive.read_bytes())
(ROOT/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n")
print(json.dumps({"status":"PASS_SCOPED_SOURCE / SHIPPING PENDING","zip":str(archive),
    "sha256":digest,"pinned_files_verified":len(sealed),"production_members":94,
    "only_server_changed":True,"middleware_unchanged":True},indent=2))
