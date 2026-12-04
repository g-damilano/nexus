"""Immutable LOG-O inputs only; no owner worktree or recovered code execution."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "3b1b3c46986fcd7d73ad15cf99b530d7802aaaf4"
SOURCE = "8057b732e923cee7fc2ea3dab1f26024e53ceefb"
OWNER = "48530d7cd92c4a04652966ed3e6370e3048bce96"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

paths = ["AGENTS.md","docs/web-control-centre/OPENCODE-HANDOFF.md",
    "docs/web-control-centre/OPENCODE-GOAL.txt","docs/web-control-centre/DEVELOPMENT-UNITS.md",
    "docs/web-control-centre/APPROACH-VALIDATION-20261204.md",
    "docs/web-control-centre/runtime-log-owner-contract-v1.md",
    "docs/web-control-centre/runtime-log-owner-receipt-v1.md",
    "docs/web-control-centre/evidence/runtime-log-owner-v1/installed-replay.py",
    "docs/web-control-centre/evidence/runtime-log-owner-v1/installed-results.json",
    "docs/web-control-centre/evidence/runtime-log-owner-v1/source-results.json",
    "docs/web-control-centre/evidence/runtime-log-owner-v1/inventory-delta.json",
    "tests/test_runtime_log_owner.py","tests/test_runtime_log_api.py",
    "tests/test_management_server.py","tests/__init__.py",
    "tests/test_management_batch_composition.py","scripts/safe_pytest.py",
    "scripts/egress_diagnostic_test_cleanup.py","pyproject.toml","nexus/management/server.py",
    "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py"]
paths += git("ls-tree","-r","--name-only",OWNER,"src/nexus").decode().splitlines()
manifest = {}
for path in paths:
    data = git("cat-file","blob",OWNER+":"+path)
    destination = ROOT/"input"/path
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(data)
    manifest[path] = {"sha256":sha(data),"bytes":len(data)}
assert manifest["src/nexus/management/server.py"]["sha256"] == "2b570d97272cb54d2824d27f679884306a13dc1629fb34f2dc5eba58e2f71915"
assert manifest["tests/test_runtime_log_owner.py"]["sha256"] == "9c600ed05fc1287c2aeaa9ac8eb71be9bc6ea28e35c20e4e6a078e6859575f06"
assert manifest["src/nexus/observability/runtime_logs.py"]["sha256"] == "883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230"
assert manifest["nexus/management/server.py"] == manifest["src/nexus/management/server.py"]
for path in ("src/nexus/management/server.py","tests/test_runtime_log_owner.py"):
    assert git("cat-file","blob",SOURCE+":"+path) == (ROOT/"input"/path).read_bytes()
shipping_diff = git("diff-tree","--no-commit-id","--name-status","-r",SOURCE,OWNER).decode().splitlines()
assert all(line.split("\t")[1].startswith("docs/web-control-centre/") for line in shipping_diff)
(ROOT/"server.diff").write_bytes(git("diff","--no-ext-diff","--no-textconv",BASE,SOURCE,"--","src/nexus/management/server.py"))
(ROOT/"inventory-test.diff").write_bytes(git("diff","--no-ext-diff","--no-textconv",BASE,SOURCE,"--","tests/test_management_batch_composition.py"))
(ROOT/"frozen-inputs.json").write_text(json.dumps({"base":BASE,"source":SOURCE,"shipping_owner":OWNER,
    "shipping_only_diff":shipping_diff,"source_and_tests_unchanged_at_shipping":True,"files":manifest},indent=2))
print(json.dumps({"shipping_diff":shipping_diff,"server_sha256":manifest["src/nexus/management/server.py"]["sha256"]},indent=2))
