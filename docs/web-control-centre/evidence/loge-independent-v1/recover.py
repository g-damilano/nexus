"""Immutable export-source and public shipping evidence, binary Git LF only."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "cb6066b9836d3af599552207ea867a5dae4a88ef"
SOURCE = "0825cda330ec68066b09b5ba64235943eda5cfff"
FINAL = "ce97c8519c0aca5cbd8a1950443ce484af6fff1e"
PARENT_CURRENT = "4c7d4ff7f95da16bcc481f2f640ee6e7d9e6955c"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

paths = ["AGENTS.md","docs/web-control-centre/OPENCODE-HANDOFF.md",
    "docs/web-control-centre/OPENCODE-GOAL.txt",
    "docs/web-control-centre/runtime-log-export-contract-v1.md",
    "docs/web-control-centre/runtime-log-export-receipt-v1.md",
    "docs/web-control-centre/evidence/runtime-log-export-v1/installed-replay.py",
    "docs/web-control-centre/evidence/runtime-log-export-v1/installed-results.json",
    "docs/web-control-centre/evidence/runtime-log-export-v1/source-results.json",
    "docs/web-control-centre/evidence/runtime-log-export-v1/inventory-delta.json",
    "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py",
    "tests/test_runtime_log_export.py","tests/test_runtime_log_api.py",
    "tests/test_management_server.py","tests/__init__.py",
    "tests/test_management_batch_composition.py","scripts/safe_pytest.py",
    "scripts/egress_diagnostic_test_cleanup.py","pyproject.toml","nexus/management/server.py"]
paths += git("ls-tree","-r","--name-only",FINAL,"src/nexus").decode().splitlines()
manifest = {}
for path in paths:
    data = git("cat-file","blob",FINAL+":"+path)
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)
    manifest[path] = {"sha256":sha(data),"bytes":len(data)}
pins = {
    "src/nexus/management/server.py":"8e4998b485beb99d047c12502257f458a160a71868d76bdd2cb8166921d5ef08",
    "tests/test_runtime_log_export.py":"d14b437c41172facf9da58e77ed96cf0c1731dcd328d93580af5f5238a614af0",
    "src/nexus/observability/runtime_logs.py":"883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230",
    "docs/web-control-centre/evidence/runtime-log-export-v1/inventory-delta.json":"2097c34de3665e9a1dac4627aaaa05fe74451a21d99e9d93a5c85c7e2fa6c099",
}
for path,digest in pins.items():
    assert manifest[path]["sha256"] == digest
for path in ("src/nexus/management/server.py","tests/test_runtime_log_export.py"):
    assert git("cat-file","blob",SOURCE+":"+path) == (ROOT/"input"/path).read_bytes()
assert manifest["nexus/management/server.py"] == manifest["src/nexus/management/server.py"]
shipping_diff = git("diff-tree","--no-commit-id","--name-status","-r",SOURCE,FINAL).decode().splitlines()
assert all(line.split("\t")[1].startswith("docs/web-control-centre/") for line in shipping_diff)
(ROOT/"server.diff").write_bytes(git("diff","--no-ext-diff","--no-textconv",BASE,SOURCE,"--","src/nexus/management/server.py"))
(ROOT/"inventory-test.diff").write_bytes(git("diff","--no-ext-diff","--no-textconv",BASE,SOURCE,"--","tests/test_management_batch_composition.py"))
assert git("ls-tree","-r",BASE,"src/nexus") == git("ls-tree","-r",PARENT_CURRENT,"src/nexus")
(ROOT/"frozen-inputs.json").write_text(json.dumps({
    "base":BASE,"source":SOURCE,"shipping":FINAL,"parent_docs_checkpoint":PARENT_CURRENT,
    "parent_checkpoint_production_unchanged_from_base":True,
    "shipping_only_diff":shipping_diff,"source_tests_unchanged_at_shipping":True,
    "base_to_final_diff":git("diff-tree","--no-commit-id","--name-status","-r",BASE,FINAL).decode().splitlines(),
    "files":manifest},indent=2))
print(json.dumps({"shipping_diff":shipping_diff,"server_sha256":pins["src/nexus/management/server.py"],
    "parent_docs_checkpoint_production_unchanged":True},indent=2))
