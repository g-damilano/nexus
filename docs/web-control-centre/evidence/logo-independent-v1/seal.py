"""Custody and deterministic packet readback only; no shipping/test execution."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "3b1b3c46986fcd7d73ad15cf99b530d7802aaaf4"
SOURCE = "8057b732e923cee7fc2ea3dab1f26024e53ceefb"
OWNER = "48530d7cd92c4a04652966ed3e6370e3048bce96"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

def tree(commit,prefix):
    return {line.split("\t")[1][len(prefix)+1:]:line.split()[2]
        for line in git("ls-tree","-r",commit,prefix).decode().splitlines()}

old,current,mirror = tree(BASE,"src/nexus"),tree(OWNER,"src/nexus"),tree(OWNER,"nexus")
assert len(old) == len(current) == 94 and current == mirror and old.keys() == current.keys()
assert [k for k in old if old[k] != current[k]] == ["management/server.py"]
before = git("cat-file","blob",BASE+":src/nexus/management/server.py").decode()
after = (ROOT/"input/src/nexus/management/server.py").read_text()
def segment(text,name):
    return next(ast.get_source_segment(text,node) for node in ast.walk(ast.parse(text))
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and node.name == name)
equal_functions = {}
for name in ("Management","protect","runtime_logs","cleanup"):
    assert segment(before,name) == segment(after,name)
    equal_functions[name] = sha(segment(after,name).encode())
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
for path,pin in frozen["files"].items():
    assert sha((ROOT/"input"/path).read_bytes()) == pin["sha256"]
recipe_path = "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py"
recipe = git("cat-file","blob",BASE+":"+recipe_path)
assert sha(recipe) == "ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc"
wrapper_path = ROOT/"input/docs/web-control-centre/evidence/runtime-log-owner-v1/installed-replay.py"
mapping_node = next(node.value for node in ast.parse(wrapper_path.read_text()).body
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id == "bindings" for t in node.targets))
mapping = {}
for key,value in zip(mapping_node.keys,mapping_node.values):
    mapping[ast.literal_eval(key)] = BASE if isinstance(value,ast.Name) and value.id == "parent" else ast.literal_eval(value)
assert len(mapping) == 5
text = recipe.decode()
for key,value in mapping.items():
    assert text.count(key) == 1
    text = text.replace(key,value)
assert SOURCE in text and BASE in text
dependency_root = Path("F:/GitHub/nexus/.venv/Lib/site-packages")
dependency_pins = {str(dependency_root/path):sha((dependency_root/path).read_bytes())
    for path in ("aiohttp/web_app.py","aiohttp/web_runner.py","loguru/_handler.py")}
prior = {
    "G:/NexusQualification/loga-independent-v1/loga-independent-v1-source-pass-shipping-pending.zip":"f79aebc6dd78ebc0134d92986254e1c2e25b9cdeb9d89ece54158db40b0ca04f",
    "G:/NexusQualification/loga-independent-addendum-v2/loga-independent-final-addendum-v2.zip":"cbc6ab04c252209284080226bb435b2fd3080d923052eb12e8c98bced23af44c",
    "G:/NexusQualification/logr-independent-v2/logr-independent-v2-source-pass-shipping-hold.zip":"8e6014f238736540fcc91985348ad496f0fa5739a7744506baf9c82c2d0673ac",
}
for path,digest in prior.items():
    assert sha(Path(path).read_bytes()) == digest
(ROOT/"custody.json").write_text(json.dumps({
    "base":BASE,"source":SOURCE,"shipping":OWNER,
    "exact94_source_root_blob_equality":True,"sole_changed_member":"management/server.py",
    "other93_unchanged":True,"unchanged_function_hashes":equal_functions,
    "source_shipping_diff":frozen["shipping_only_diff"],
    "static_recipe_five_bindings_only":mapping,"static_bound_recipe_sha256":sha(text.encode()),
    "dependency_source_pins":dependency_pins,"prior_packets_readback_unchanged":prior,
    "frozen_inputs_unchanged_after_execution":True,"shipping_execution":"NONE",
},indent=2))
assert json.loads((ROOT/"execution.json").read_text())["accepted_execution"]
files = ["REVIEW.md","recover.py","run.py","seal.py","frozen-inputs.json","custody.json",
    "replay-plan.json","execution.json","server.diff","inventory-test.diff",
    "input/tests/test_runtime_log_owner.py",
    "input/docs/web-control-centre/runtime-log-owner-contract-v1.md",
    "input/docs/web-control-centre/runtime-log-owner-receipt-v1.md",
    "input/docs/web-control-centre/evidence/runtime-log-owner-v1/installed-replay.py",
    "input/docs/web-control-centre/evidence/runtime-log-owner-v1/installed-results.json",
    "input/docs/web-control-centre/evidence/runtime-log-owner-v1/source-results.json",
    "input/docs/web-control-centre/evidence/runtime-log-owner-v1/inventory-delta.json"]
manifest = {name:{"sha256":sha((ROOT/name).read_bytes()),"bytes":(ROOT/name).stat().st_size} for name in files}
(ROOT/"SHA256-MANIFEST.json").write_text(json.dumps(manifest,indent=2))
files.append("SHA256-MANIFEST.json")
archive = ROOT/"logo-independent-v1-accept-scoped.zip"
with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as output:
    for name in sorted(files):
        info = zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.compress_type = zipfile.ZIP_DEFLATED
        output.writestr(info,(ROOT/name).read_bytes())
with zipfile.ZipFile(archive) as readback:
    sealed = json.loads(readback.read("SHA256-MANIFEST.json"))
    assert set(readback.namelist()) == set(sealed)|{"SHA256-MANIFEST.json"}
    for name,pin in sealed.items():
        data = readback.read(name)
        assert sha(data) == pin["sha256"] and len(data) == pin["bytes"]
digest = sha(archive.read_bytes())
(ROOT/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n")
print(json.dumps({"recommendation":"ACCEPT_SCOPED; independent source plus producer shipping evidence-reviewed",
    "zip":str(archive),"sha256":digest,"pinned_files_readback_verified":len(sealed),
    "source_cases_passed":6,"installed_independent_execution":"NONE"},indent=2))
