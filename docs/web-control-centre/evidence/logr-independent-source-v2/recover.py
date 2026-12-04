import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
OWNER = "162e6857f0be6c42a76870b8ef4c1f65c913f9d4"
BASE = "6bc96d67a04c45357b69531ff2c3a9d8807d2ea4"

def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={REPO}",
        "-c", "core.commitGraph=false", *args], cwd=REPO)

def tree(commit, prefix):
    return {line.split("\t")[1][len(prefix)+1:]:line.split()[2]
            for line in git("ls-tree", "-r", commit, prefix).decode().splitlines()}

old, current, mirror = tree(BASE, "src/nexus"), tree(OWNER, "src/nexus"), tree(OWNER, "nexus")
assert len(old) == 93 and len(current) == 94 and current == mirror
assert set(current)-set(old) == {"observability/runtime_logs.py"}
assert all(current[k] == v for k,v in old.items())
paths = [
    "AGENTS.md", "docs/web-control-centre/runtime-log-source-repair-v2.md",
    "docs/web-control-centre/runtime-log-source-contract-v1.md",
    "docs/web-control-centre/evidence/runtime-log-source-v1/inventory-extension-v2.json",
    "tests/test_runtime_log_source.py", "tests/test_runtime_log_prefilter.py",
    "tests/test_independent_preformat.py", "tests/__init__.py",
    "scripts/safe_pytest.py", "scripts/egress_diagnostic_test_cleanup.py",
    "tests/test_connection_executor.py", "tests/test_management_batch_composition.py",
    "pyproject.toml", "nexus/observability/runtime_logs.py",
]
paths += ["src/nexus/"+k for k in current]
manifest = {}
for path in paths:
    data = git("cat-file", "blob", f"{OWNER}:{path}")
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    manifest[path] = {"sha256":hashlib.sha256(data).hexdigest(), "bytes":len(data)}
pins = {
    "src/nexus/observability/runtime_logs.py":"883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230",
    "tests/test_runtime_log_prefilter.py":"38ffd1ebe81127147352d24bd7e11262c39878fea424c446d000e2e8ecb58694",
    "tests/test_independent_preformat.py":"9c8d16821d8bd6466d690891ca07e1bf80c021ef1cc974a09c1b8f74cc0ab86b",
    "docs/web-control-centre/evidence/runtime-log-source-v1/inventory-extension-v2.json":"ebf0999ae52691f4c39fffb35e410b31641518c044aabad2dbede25b97fa6b91",
}
for path, digest in pins.items():
    assert manifest[path]["sha256"] == digest
assert (ROOT/"input/tests/test_independent_preformat.py").read_bytes() == Path("G:/NexusQualification/logr-independent-v1/input/tests/test_independent_preformat.py").read_bytes()
original = Path("G:/NexusQualification/logr-independent-v1/logr-independent-critical-v1.zip")
assert hashlib.sha256(original.read_bytes()).hexdigest() == "07b2727b25c8d3e37d35e14dbad1ee88ee8c6b5caf38eb23a9be2d157b224572"
extension = json.loads((ROOT/"input/docs/web-control-centre/evidence/runtime-log-source-v1/inventory-extension-v2.json").read_bytes())
authority = git("cat-file", "blob", f"{OWNER}:{extension['old_authority']}")
assert hashlib.sha256(authority).hexdigest() == extension["old_authority_sha256"]
deps = Path("F:/GitHub/nexus/.venv/Lib/site-packages/loguru")
dependency_pins = {name:hashlib.sha256((deps/name).read_bytes()).hexdigest()
    for name in ("__init__.py","_handler.py","_logger.py","_better_exceptions.py")}
(ROOT/"frozen-inputs.json").write_text(json.dumps({
    "owner":OWNER, "base":BASE, "old93_unchanged":True,
    "exact94_source_mirror_blob_equality":True, "sole_addition":"observability/runtime_logs.py",
    "old_authority_sha256":extension["old_authority_sha256"],
    "original_evaluator_byte_identical":True,
    "original_fail_zip_unchanged":True,
    "files":manifest, "loguru_dependency_pins":dependency_pins}, indent=2))
print("Frozen before execution: owner162e6857; exact94 mirrors; old93 unchanged; original evaluator byte-identical; original FAIL ZIP preserved.")
