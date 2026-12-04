"""Immutable LOG-A recovery and custody; no owner worktree access."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
OWNER = "53fcfea39a4953cbf98b43292bbf8376eb63a45a"
BASE = "0353059a00f8988bafe689def971bca686988673"

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

paths = ["AGENTS.md","docs/web-control-centre/OPENCODE-HANDOFF.md",
    "docs/web-control-centre/OPENCODE-GOAL.txt",
    "docs/web-control-centre/runtime-log-api-contract-v1.md",
    "docs/web-control-centre/runtime-log-api-receipt-v1.md",
    "docs/web-control-centre/evidence/runtime-log-api-v1/inventory-delta.json",
    "tests/test_runtime_log_api.py","tests/test_management_server.py","tests/__init__.py",
    "tests/test_management_batch_composition.py","scripts/safe_pytest.py",
    "scripts/egress_diagnostic_test_cleanup.py","pyproject.toml","nexus/management/server.py"]
paths += git("ls-tree","-r","--name-only",OWNER,"src/nexus").decode().splitlines()
manifest = {}
for path in paths:
    data = git("cat-file","blob",f"{OWNER}:{path}")
    destination = ROOT/"input"/path
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(data)
    manifest[path] = {"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)}
assert manifest["tests/test_runtime_log_api.py"]["sha256"] == "74cf3582a192e7ea751fc18abc5eb7734c8ce770f6e51932b68c184bc4e625a4"
assert manifest["src/nexus/observability/runtime_logs.py"]["sha256"] == "883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230"
assert (ROOT/"input/src/nexus/management/server.py").read_bytes() == (ROOT/"input/nexus/management/server.py").read_bytes()
diff = git("diff","--no-ext-diff","--no-textconv",BASE,OWNER,"--","src/nexus/management/server.py")
(ROOT/"server.diff").write_bytes(diff)
test_diff = git("diff","--no-ext-diff","--no-textconv",BASE,OWNER,"--","tests/test_management_batch_composition.py")
(ROOT/"inventory-test.diff").write_bytes(test_diff)
delta = json.loads((ROOT/"input/docs/web-control-centre/evidence/runtime-log-api-v1/inventory-delta.json").read_bytes())
(ROOT/"frozen-inputs.json").write_text(json.dumps({"owner":OWNER,"base":BASE,
    "exact_diff":git("diff-tree","--no-commit-id","--name-status","-r",BASE,OWNER).decode().splitlines(),
    "server_mirror_equal":True,"files":manifest,"inventory_delta":delta},indent=2))
print(json.dumps({"server_sha256":manifest["src/nexus/management/server.py"]["sha256"],
    "test_sha256":manifest["tests/test_runtime_log_api.py"]["sha256"],
    "inventory_delta":delta},indent=2))
