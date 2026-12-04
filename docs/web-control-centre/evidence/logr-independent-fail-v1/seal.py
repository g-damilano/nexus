"""Custody-only finalization after stop; no further application/test execution."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

root = Path(__file__).parent
repo = "G:/NexusQualification/integrate-ux-docker-v1"
owner = "9cc6cf4dd4f87506b79ffc36b3f5d62d4a7b5d67"
base = "6bc96d67a04c45357b69531ff2c3a9d8807d2ea4"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={repo}",
        "-c", "core.commitGraph=false", *args], cwd=repo)

def tree(commit, prefix):
    output = git("ls-tree", "-r", commit, prefix).decode().splitlines()
    return {line.split("\t")[1][len(prefix)+1:]: line.split()[2] for line in output}

old = tree(base, "src/nexus")
current = tree(owner, "src/nexus")
mirror = tree(owner, "nexus")
assert len(old) == 93 and len(current) == 94
assert set(current)-set(old) == {"observability/runtime_logs.py"}
assert all(current[k] == v for k,v in old.items())
assert current == mirror
extension = (root/"input/docs/web-control-centre/evidence/runtime-log-source-v1/inventory-extension.json").read_bytes()
assert sha(extension) == "b39957c53edb6f7d9082b7efdd55da720fd71739f9de0345478a32314458051d"
ext = json.loads(extension)
authority = git("cat-file", "blob", f"{owner}:{ext['old_authority']}")
assert sha(authority) == ext["old_authority_sha256"]
pin_paths = [
    root/"input/src/nexus/observability/runtime_logs.py",
    root/"input/nexus/observability/runtime_logs.py",
    root/"input/src/nexus/utilities/logger.py",
    root/"input/src/nexus/executors/connection_executor.py",
    root/"input/src/nexus/executors/base_executor.py",
    root/"input/tests/test_runtime_log_source.py",
    root/"input/tests/test_connection_executor.py",
    root/"input/tests/test_independent_preformat.py",
    root/"input/scripts/safe_pytest.py",
    root/"input/scripts/egress_diagnostic_test_cleanup.py",
]
dependency_dir = Path("F:/GitHub/nexus/.venv/Lib/site-packages/loguru")
pin_paths += [dependency_dir/name for name in ("__init__.py", "_logger.py", "_handler.py", "_better_exceptions.py", "_recattrs.py")]
version = re.search(r'__version__ = "([^"]+)"', (dependency_dir/"__init__.py").read_text()).group(1)
assert version == "0.8.0"
custody = {
    "owner":owner, "base":base, "old_count":93, "current_count":94,
    "old93_blob_ids_unchanged":True, "exact_source_mirror_tree_equal":True,
    "sole_addition":"observability/runtime_logs.py",
    "inventory_extension_sha256":sha(extension),
    "immutable_old_authority_sha256":sha(authority),
    "loguru_version":version,
    "python_executable":"F:/GitHub/nexus/.venv/Scripts/python.exe",
    "source_and_test_pins":{str(p):sha(p.read_bytes()) for p in pin_paths},
}
(root/"custody.json").write_text(json.dumps(custody, indent=2))
# Publish only sanitized counters and the exact standard summary/guard lines.
text = (root/"private/stdout.txt").read_text()
summary = [s for s in text.splitlines() if re.match(r"^(?:1 failed, 4 passed|Offline guard blocked events:|Packaged imports:)", s)]
assert len(summary) == 3
(root/"result-summary.txt").write_text("\n".join(summary)+"\n")
files = [
    "REVIEW.md", "recover.py", "run.py", "seal.py", "execution.json",
    "facts.json", "custody.json", "input-manifest.json", "result-summary.txt",
    "input/tests/test_independent_preformat.py",
]
manifest = {name:{"sha256":sha((root/name).read_bytes()), "bytes":(root/name).stat().st_size} for name in files}
(root/"SHA256-MANIFEST.json").write_text(json.dumps(manifest, indent=2))
files.append("SHA256-MANIFEST.json")
archive = root/"logr-independent-critical-v1.zip"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as out:
    for name in sorted(files):
        item = zipfile.ZipInfo(name, date_time=(1980,1,1,0,0,0))
        item.compress_type = zipfile.ZIP_DEFLATED
        out.writestr(item, (root/name).read_bytes())
digest = sha(archive.read_bytes())
(root/"logr-independent-critical-v1.zip.sha256").write_text(digest+"  "+archive.name+"\n")
print(json.dumps({"zip":str(archive), "sha256":digest, "inventory": "old93 unchanged; exact94 mirrors; sole pinned addition", "result":summary}, indent=2))
