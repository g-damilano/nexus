"""Readonly Git object/working-source custody; writes only reviewer packet."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path("G:/NexusQualification/integrate-ux-docker-v1")
OUT = Path(__file__).resolve().parent
SOURCE = "874a65cf4d95d517832e08b14ebee98293654dec"
BASE = "93980c2ee37b0d61de0a90d98d6ad2336edb4335"
BASELINE = "e1c9211f"


def git(*args):
    return subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(), *args],
                                   cwd=ROOT, stderr=subprocess.PIPE)


def sha(data):
    return hashlib.sha256(data).hexdigest()


paths = git("ls-tree", "-r", "--name-only", SOURCE, "src/nexus").decode().splitlines()
files = []
for name in paths:
    raw = git("show", SOURCE + ":" + name)
    assert (ROOT / name).read_bytes().replace(b"\r\n", b"\n") == raw
    files.append({"path": name, "git_blob": git("rev-parse", SOURCE + ":" + name).decode().strip(),
                  "raw_git_sha256": sha(raw),
                  "working_bytes_sha256": sha((ROOT / name).read_bytes())})
server = git("show", SOURCE + ":src/nexus/management/server.py")
assert sha(server) == "cc671c7041be3d8554b6939d74b9de06b618233dc11efec38a631e31d33d782f"
assert server == git("show", SOURCE + ":nexus/management/server.py")
changed = git("diff", "--name-only", BASE, SOURCE, "--", "src/nexus").decode().splitlines()
assert changed == ["src/nexus/management/server.py"]
dependency_paths = ["scripts/safe_pytest.py", "scripts/egress_diagnostic_test_cleanup.py",
                    "pyproject.toml", "tests/test_management_security_review.py"]
dependencies = []
for name in dependency_paths:
    raw = git("show", SOURCE + ":" + name)
    assert (ROOT / name).read_bytes().replace(b"\r\n", b"\n") == raw
    dependencies.append({"path": name, "git_blob": git("rev-parse", SOURCE + ":" + name).decode().strip(),
                         "raw_git_sha256": sha(raw)})
diff = git("diff", BASE, SOURCE, "--", "src/nexus/management/server.py",
           "nexus/management/server.py")
(OUT / "source.diff").write_bytes(diff)
baseline_tests = git("show", BASELINE + ":tests/test_management_security_review.py").decode()
candidate_tests = git("show", SOURCE + ":tests/test_management_security_review.py").decode()
original_start = baseline_tests.index('@pytest.mark.parametrize("name", [')
original_end = baseline_tests.index("\n    asyncio.run(scenario())", original_start) + len("\n    asyncio.run(scenario())")
original_fifteen = baseline_tests[original_start:original_end]
assert original_fifteen in candidate_tests
(OUT / "custody.json").write_text(json.dumps({
    "source_commit": SOURCE, "base_commit": BASE,
    "baseline_commit": git("rev-parse", BASELINE).decode().strip(),
    "server_raw_git_sha256": sha(server), "paired_server_equal": True,
    "package_files": len(files), "unchanged_other_package_files": len(files) - 1,
    "changed_package_paths": changed, "baseline_original_15_oracles_unchanged": True,
    "original_15_oracle_block_sha256": sha(original_fifteen.encode()),
    "working_package_normalized_matches_pinned_git": True,
    "dependencies": dependencies, "package_manifest": files,
}, indent=2) + "\n", encoding="utf-8")
print("Custody verified:", len(files), "package files; paired server raw SHA", sha(server))
