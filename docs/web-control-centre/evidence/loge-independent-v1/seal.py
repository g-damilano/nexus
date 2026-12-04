"""Static custody and public packet readback only; no shipping execution."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "cb6066b9836d3af599552207ea867a5dae4a88ef"
SOURCE = "0825cda330ec68066b09b5ba64235943eda5cfff"
FINAL = "ce97c8519c0aca5cbd8a1950443ce484af6fff1e"
PARENT = "4c7d4ff7f95da16bcc481f2f640ee6e7d9e6955c"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

def tree(commit,prefix):
    return {line.split("\t")[1][len(prefix)+1:]:line.split()[2]
        for line in git("ls-tree","-r",commit,prefix).decode().splitlines()}

before,current,mirror = tree(BASE,"src/nexus"),tree(FINAL,"src/nexus"),tree(FINAL,"nexus")
assert len(current) == len(before) == 94 and current == mirror and current.keys() == before.keys()
assert [k for k in current if current[k] != before[k]] == ["management/server.py"]
parent_diff = git("diff-tree","--no-commit-id","--name-status","-r",BASE,PARENT).decode().splitlines()
assert all(line.split("\t")[1].startswith("docs/") or line.split("\t")[1] == "README.md" for line in parent_diff)
old = git("cat-file","blob",BASE+":src/nexus/management/server.py").decode()
new = (ROOT/"input/src/nexus/management/server.py").read_text()
def segment(text,name):
    return next(ast.get_source_segment(text,node) for node in ast.walk(ast.parse(text))
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and node.name == name)
equal = {}
for name in ("Management","protect","cleanup","runtime_log_lifecycle"):
    assert segment(old,name) == segment(new,name)
    equal[name] = sha(segment(new,name).encode())
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
for path,pin in frozen["files"].items():
    assert sha((ROOT/"input"/path).read_bytes()) == pin["sha256"]
recipe_path = "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py"
recipe = git("cat-file","blob",BASE+":"+recipe_path)
assert sha(recipe) == "ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc"
wrapper = ROOT/"input/docs/web-control-centre/evidence/runtime-log-export-v1/installed-replay.py"
assert sha(wrapper.read_bytes()) == "c90ed3855c5bff1e8024553d8da40c62d4609500cb7c73085760fdb3961f056b"
node = next(node.value for node in ast.parse(wrapper.read_text()).body if isinstance(node,ast.Assign)
    and any(isinstance(t,ast.Name) and t.id == "bindings" for t in node.targets))
mapping = {ast.literal_eval(key):(BASE if isinstance(value,ast.Name) and value.id == "parent" else ast.literal_eval(value))
    for key,value in zip(node.keys,node.values)}
assert len(mapping) == 5
bound = recipe.decode()
for key,value in mapping.items():
    assert bound.count(key) == 1
    bound = bound.replace(key,value)
assert SOURCE in bound
assert json.loads((ROOT/"execution.json").read_text())["accepted_execution"]
(ROOT/"custody.json").write_text(json.dumps({
    "source":SOURCE,"shipping":FINAL,"base":BASE,
    "exact94_mirrors_only_server_replaced":True,"other93_unchanged":True,
    "unchanged_critical_function_hashes":equal,"frozen_inputs_unchanged_after_execution":True,
    "shipping_only_diff":frozen["shipping_only_diff"],"parent_checkpoint_docs_only_diff":parent_diff,
    "static_exact_five_recipe_bindings":mapping,"bound_recipe_sha256":sha(bound.encode()),
    "installed_build_replay_target_hash_execution":"NONE",
},indent=2))
files = ["REVIEW.md","recover.py","run.py","seal.py","frozen-inputs.json","custody.json",
    "replay-plan.json","execution.json","server.diff","inventory-test.diff",
    "input/tests/test_runtime_log_export.py",
    "input/docs/web-control-centre/runtime-log-export-contract-v1.md",
    "input/docs/web-control-centre/runtime-log-export-receipt-v1.md",
    "input/docs/web-control-centre/evidence/runtime-log-export-v1/installed-replay.py",
    "input/docs/web-control-centre/evidence/runtime-log-export-v1/installed-results.json",
    "input/docs/web-control-centre/evidence/runtime-log-export-v1/source-results.json",
    "input/docs/web-control-centre/evidence/runtime-log-export-v1/inventory-delta.json"]
manifest = {name:{"sha256":sha((ROOT/name).read_bytes()),"bytes":(ROOT/name).stat().st_size} for name in files}
(ROOT/"SHA256-MANIFEST.json").write_text(json.dumps(manifest,indent=2))
files.append("SHA256-MANIFEST.json")
archive = ROOT/"loge-independent-v1-accept-scoped.zip"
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
print(json.dumps({"recommendation":"ACCEPT_SCOPED independent source plus producer installed evidence-reviewed",
    "zip":str(archive),"sha256":digest,"pinned_files_readback_verified":len(sealed),
    "independent_source_cases_passed":6,"independent_shipping_execution":"NONE"},indent=2))
