import hashlib
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
OWNER = "9cc6cf4dd4f87506b79ffc36b3f5d62d4a7b5d67"
BASE = "6bc96d67a04c45357b69531ff2c3a9d8807d2ea4"

def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={REPO}",
        "-c", "core.commitGraph=false", *args], cwd=REPO)

paths = [
    "AGENTS.md", "docs/web-control-centre/OPENCODE-HANDOFF.md",
    "docs/web-control-centre/OPENCODE-GOAL.txt",
    "docs/web-control-centre/DEVELOPMENT-UNITS.md",
    "docs/web-control-centre/APPROACH-VALIDATION-20261204.md",
    "docs/web-control-centre/management-events-core-contract-v1.md",
    "docs/web-control-centre/runtime-log-source-contract-v1.md",
    "docs/web-control-centre/runtime-log-source-receipt-v1.md",
    "docs/web-control-centre/evidence/runtime-log-source-v1/inventory-extension.json",
    "tests/test_runtime_log_source.py", "tests/test_connection_executor.py",
    "tests/test_management_batch_composition.py", "tests/__init__.py",
    "scripts/safe_pytest.py", "scripts/egress_diagnostic_test_cleanup.py",
    "pyproject.toml",
]
# Only package scope is materialized, not a full repository/evidence scan.
paths += git("ls-tree", "-r", "--name-only", OWNER, "src/nexus").decode().splitlines()
paths += ["nexus/observability/runtime_logs.py"]
manifest = {}
for path in paths:
    data = git("cat-file", "blob", f"{OWNER}:{path}")
    dest = ROOT / "input" / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    manifest[path] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
assert manifest["src/nexus/observability/runtime_logs.py"]["sha256"] == "b2082aef54a5d324997da97f30f6095c60bd96039c593c953a7a23f11c9682f8"
assert (ROOT/"input/src/nexus/observability/runtime_logs.py").read_bytes() == (ROOT/"input/nexus/observability/runtime_logs.py").read_bytes()
(ROOT/"input-manifest.json").write_text(json.dumps({"owner": OWNER, "base": BASE, "files": manifest}, indent=2))
print(json.dumps({"files":len(paths), "module_sha256":manifest["src/nexus/observability/runtime_logs.py"]["sha256"], "mirror_equal":True}))
