"""Capture native child exit and byte-preserved output except public path labels."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
PYTHON = r"J:\GitHub\nexus\.venv\Scripts\python.exe"
CANDIDATE = "847f5232b02b5cd12e42c040d8e09962b394e89d"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def digest(data):
    return hashlib.sha256(data).hexdigest()


paths = [
    "src/nexus/management/configuration.py", "nexus/management/configuration.py",
    "src/nexus/management/server.py", "nexus/management/server.py",
    "src/nexus/runtime_config.py", "nexus/runtime_config.py",
    "src/nexus/config.py", "nexus/config.py",
    "tests/test_management_advanced_pool_settings.py",
    "tests/test_management_configuration.py", "tests/test_management_configuration_review.py",
    "tests/test_management_service_control_http.py", "scripts/safe_pytest.py",
    "pyproject.toml",
]


def identities():
    result = {}
    for path in paths:
        raw = (ROOT / path).read_bytes()
        committed = git("show", f"{CANDIDATE}:{path}")
        result[path] = {
            "raw_sha256": digest(raw), "committed_sha256": digest(committed),
            "git_blob": git("rev-parse", f"{CANDIDATE}:{path}").decode().strip(),
            "lf_normalized_matches_candidate": raw.replace(b"\r\n", b"\n") == committed.replace(b"\r\n", b"\n"),
        }
    return result


manifest = {"candidate": CANDIDATE, "head_before": git("rev-parse", "HEAD").decode().strip(),
            "before": identities(), "commands": []}
assert manifest["head_before"] == CANDIDATE
assert all(row["lf_normalized_matches_candidate"] for row in manifest["before"].values())
for name, tests in [
    ("cohort", ["tests/test_management_advanced_pool_settings.py",
                "tests/test_management_configuration.py", "tests/test_management_configuration_review.py"]),
    ("independent", [str(OUT / "test_independent_pool.py")]),
]:
    command = [PYTHON, "-B", "-P", "scripts/safe_pytest.py", "-o", "addopts=", "-vv", *tests]
    start = time.monotonic()
    child = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    entry = {"name": name, "argv": command, "native_exit": child.returncode,
             "elapsed_seconds": time.monotonic() - start}
    for stream in ("stdout", "stderr"):
        raw = getattr(child, stream)
        public = raw.replace(str(ROOT).encode(), b"<repo>").replace(
            str(Path(PYTHON).parent.parent).encode(), b"<venv>")
        (OUT / f"{name}-{stream}.txt").write_bytes(public)
        entry[stream] = {"original_sha256": digest(raw), "public_sha256": digest(public)}
    manifest["commands"].append(entry)
manifest["after"] = identities()
manifest["head_after"] = git("rev-parse", "HEAD").decode().strip()
manifest["unchanged_inputs"] = manifest["before"] == manifest["after"]
manifest["mirrors_equal"] = {
    name: (ROOT / f"src/nexus/{name}").read_bytes() == (ROOT / f"nexus/{name}").read_bytes()
    for name in ("management/configuration.py", "management/server.py", "runtime_config.py", "config.py")
}
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: manifest[key] for key in ("head_after", "unchanged_inputs", "mirrors_equal")}))
print([(entry["name"], entry["native_exit"]) for entry in manifest["commands"]])
sys.exit(int(any(entry["native_exit"] != 0 for entry in manifest["commands"])))
