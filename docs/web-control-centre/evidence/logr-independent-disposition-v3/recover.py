"""Read-only immutable Git custody; does not execute recovered evidence."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
OWNER = "d5c66c18b4fef6a9bfe15c3c96571f93c85b40c2"
QUALIFIED = "162e6857f0be6c42a76870b8ef4c1f65c913f9d4"

def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={REPO}",
        "-c", "core.commitGraph=false", *args], cwd=REPO)

assert git("rev-parse", OWNER+"^").decode().strip() == QUALIFIED
changes = git("diff-tree", "--no-commit-id", "--name-status", "-r", QUALIFIED, OWNER).decode().splitlines()
expected = [
    "docs/web-control-centre/evidence/runtime-log-source-v1/fixture-isolation-replay-v3.py",
    "docs/web-control-centre/evidence/runtime-log-source-v1/fixture-provenance-v3.py",
    "docs/web-control-centre/evidence/runtime-log-source-v1/fixture-recovery-v3-results.json",
    "docs/web-control-centre/runtime-log-source-fixture-recovery-v3.md",
]
assert changes == ["A\t"+p for p in expected]
manifest = {}
for path in expected:
    data = git("cat-file", "blob", OWNER+":"+path)
    destination = ROOT/"input"/path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    manifest[path] = {"sha256":hashlib.sha256(data).hexdigest(), "bytes":len(data),
                      "git_blob":git("rev-parse", OWNER+":"+path).decode().strip()}
source_paths = [
    "src/nexus/observability/runtime_logs.py", "nexus/observability/runtime_logs.py",
    "tests/test_runtime_log_source.py", "tests/test_runtime_log_prefilter.py",
    "tests/test_independent_preformat.py", "tests/test_management_batch_composition.py",
    "docs/web-control-centre/evidence/runtime-log-source-v1/inventory-extension-v2.json",
    "scripts/safe_pytest.py", "scripts/egress_diagnostic_test_cleanup.py",
]
pins = {}
for path in source_paths:
    before = git("cat-file", "blob", QUALIFIED+":"+path)
    after = git("cat-file", "blob", OWNER+":"+path)
    assert before == after
    pins[path] = hashlib.sha256(after).hexdigest()
assert pins["src/nexus/observability/runtime_logs.py"] == "883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230"
prior = {
    "G:/NexusQualification/logr-independent-v1/logr-independent-critical-v1.zip":"07b2727b25c8d3e37d35e14dbad1ee88ee8c6b5caf38eb23a9be2d157b224572",
    "G:/NexusQualification/logr-independent-v2/logr-independent-v2-source-pass-shipping-hold.zip":"8e6014f238736540fcc91985348ad496f0fa5739a7744506baf9c82c2d0673ac",
}
for path,digest in prior.items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
(ROOT/"custody.json").write_text(json.dumps({
    "owner":OWNER, "direct_parent":QUALIFIED, "exact_diff":changes,
    "whole_commit_delta_only_four_added_evidence_receipt_files":True,
    "production_tests_inventory_unchanged":True,
    "recovered_evidence":manifest, "unchanged_source_test_pins":pins,
    "prior_packets_readback_unchanged":prior,
    "application_test_shipping_execution":"NONE; read-only Git/evidence review",
}, indent=2))
print(json.dumps({"exact_diff":changes, "recovered_evidence":manifest}, indent=2))
