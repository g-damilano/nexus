"""Read-only immutable Git and AST custody; recovered recipe is never executed."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
OWNER = "712bdd1e93a7f837b86e975818c3fa85a752e7cd"
BASE = "53fcfea39a4953cbf98b43292bbf8376eb63a45a"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

assert git("rev-parse",OWNER+"^").decode().strip() == BASE
expected = [
    "A\tdocs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py",
    "A\tdocs/web-control-centre/evidence/runtime-log-api-v1/results.json",
    "M\tdocs/web-control-centre/runtime-log-api-receipt-v1.md",
    "M\ttests/test_runtime_log_api.py",
]
actual = git("diff-tree","--no-commit-id","--name-status","-r",BASE,OWNER).decode().splitlines()
assert actual == expected
manifest = {}
for change in actual:
    path = change.split("\t")[1]
    data = git("cat-file","blob",OWNER+":"+path)
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)
    manifest[path] = {"sha256":sha(data),"bytes":len(data),
        "git_blob":git("rev-parse",OWNER+":"+path).decode().strip()}
old_test = git("cat-file","blob",BASE+":tests/test_runtime_log_api.py")
new_test = (ROOT/"input/tests/test_runtime_log_api.py").read_bytes()
old_ast,new_ast = ast.parse(old_test),ast.parse(new_test)
old_nodes = {getattr(node,"name",""):ast.dump(node,include_attributes=False) for node in old_ast.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))}
new_nodes = {getattr(node,"name",""):ast.dump(node,include_attributes=False) for node in new_ast.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))}
assert all(new_nodes[name] == value for name,value in old_nodes.items())
assert len(new_nodes.keys()-old_nodes.keys()) == 1
# Preserve the complete textual delta too, not just assertion AST equality.
(ROOT/"test.diff").write_bytes(git("diff","--no-ext-diff","--no-textconv",BASE,OWNER,"--","tests/test_runtime_log_api.py"))
(ROOT/"receipt.diff").write_bytes(git("diff","--no-ext-diff","--no-textconv",BASE,OWNER,"--","docs/web-control-centre/runtime-log-api-receipt-v1.md"))
pins = {}
for path in ("src/nexus/management/server.py","nexus/management/server.py",
             "src/nexus/observability/runtime_logs.py","scripts/safe_pytest.py",
             "scripts/egress_diagnostic_test_cleanup.py",
             "docs/web-control-centre/evidence/runtime-log-api-v1/inventory-delta.json"):
    old = git("cat-file","blob",BASE+":"+path)
    new = git("cat-file","blob",OWNER+":"+path)
    assert old == new
    pins[path] = sha(new)
assert pins["src/nexus/management/server.py"] == "a57acde5d997a4b3bc4fbc7e25d9b68176c54266f6d5cdc1f0e28cb11627abee"
assert pins["src/nexus/observability/runtime_logs.py"] == "883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230"
prior_path = "G:/NexusQualification/loga-independent-v1/loga-independent-v1-source-pass-shipping-pending.zip"
prior_sha = sha(Path(prior_path).read_bytes())
assert prior_sha == "f79aebc6dd78ebc0134d92986254e1c2e25b9cdeb9d89ece54158db40b0ca04f"
(ROOT/"custody.json").write_text(json.dumps({
    "owner":OWNER,"direct_parent":BASE,"exact_diff":actual,
    "production_and_inventory_unchanged":True,"unchanged_source_pins":pins,
    "original_test_functions_ast_unchanged":True,
    "sole_new_test_function":list(new_nodes.keys()-old_nodes.keys())[0],
    "old_test_sha256":sha(old_test),"recovered_files":manifest,
    "prior_source_pass_zip":{"path":prior_path,"sha256":prior_sha,"unchanged":True},
    "application_test_build_install_execution":"NONE",
},indent=2))
print(json.dumps({"files":manifest,"new_test":list(new_nodes.keys()-old_nodes.keys())},indent=2))
