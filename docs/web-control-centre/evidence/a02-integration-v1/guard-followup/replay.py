"""One exact-Git batch/event-core integration replay with external state/cache."""
from pathlib import Path
import hashlib
import io
import json
import os
import subprocess
import sys
import time
import uuid
import zipfile

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
guard_contract = "--guard-contract" in sys.argv
a02 = "--a02" in sys.argv or guard_contract
prefix = "a02-enter-contract-" if guard_contract else "a02-selective-affected-" if a02 else "batch-combined-affected-"
stage = Path("G:/NexusQualification") / (prefix + uuid.uuid4().hex[:12])
stage.mkdir()
source = stage / "source"
source.mkdir()
git = ["git", "-c", "safe.directory=" + root.as_posix(), "-c", "core.commitGraph=false",
       "-c", "core.autocrlf=false", "-c", "core.eol=lf"]
head = subprocess.check_output(git + ["rev-parse", "HEAD"], cwd=root).decode().strip()
zipfile.ZipFile(io.BytesIO(subprocess.check_output(
    git + ["archive", "--format=zip", head], cwd=root))).extractall(source)
records = []
for row in subprocess.check_output(git + ["ls-tree", "-r", "-z", head], cwd=root).split(b"\0"):
    if not row:
        continue
    meta, name = row.split(b"\t")
    mode, kind, blob = meta.decode().split()
    assert kind == "blob"
    name = name.decode()
    data = (source / name).read_bytes()
    assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blob
    records.append({"path": name, "blob": blob, "sha256": hashlib.sha256(data).hexdigest()})
package = {}
owner = "a14c621edae943ea5305a385434abf9e2618ccf7"
projection = json.loads((source / "docs/web-control-centre/evidence/a02-integration-v1/projection.json").read_text()) if a02 else None
for row in subprocess.check_output(
        git + ["ls-tree", "-r", "-z", owner, "src/nexus"], cwd=root).split(b"\0"):
    if not row:
        continue
    meta, name = row.split(b"\t")
    path = name.decode()
    relative = path.removeprefix("src/")
    data = (source / path).read_bytes()
    blob = meta.decode().split()[2]
    if a02 and path.startswith("src/nexus/management/static/") and Path(path).name in projection["files"]:
        assert hashlib.sha256(data).hexdigest() == projection["files"][Path(path).name]["projected_sha256"]
    else:
        assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blob
    assert data == (source / relative).read_bytes()
    package[relative] = hashlib.sha256(data).hexdigest()
assert len(package) == 93
files = [
    "tests/test_management_profile_batch.py", "tests/test_management_profile_upload.py",
    "tests/test_profile_library.py", "tests/test_profile_inventory.py",
    "tests/test_managed_credential_profiles.py", "tests/test_bulk_profile_import_baseline.py",
    "tests/test_management_events_http.py", "tests/test_management_events_config_failure.py",
    "tests/test_management_server.py", "tests/test_management_security_review.py",
]
if a02:
    files = [
        "tests/test_management_a02_projection.py", "tests/test_management_workspace.py",
        "tests/test_management_endpoint_workspace.py", "tests/test_management_library_workspace.py",
        "tests/test_management_visual_contract.py", "tests/test_management_ux_stage03_review.py",
        "tests/test_management_ux_stage04_review.py", "tests/test_management_ux_stage05_review.py",
        "tests/test_management_conflict_workspace.py", "tests/test_management_composition.py",
        "tests/test_management_status_workspace.py",
    ]
if guard_contract:
    files = [
        str(source / "tests/test_management_workspace.py") + "::test_single_submit_handler_and_field_enter_rule_preserve_button_keyboard",
        "tests/test_management_a02_projection.py",
    ]
command = ["F:/GitHub/nexus/.venv/Scripts/python.exe", "-P", "scripts/safe_pytest.py",
           *files, "-p", "scripts.egress_diagnostic_test_cleanup", "-o", "addopts=",
           "-o", "cache_dir=" + str(stage / "pytest-cache"), "-v", "-ra", "--tb=short",
           "--junitxml=" + str(stage / "results.xml")]
env = {key: value for key, value in os.environ.items() if not key.startswith("NEXUS_")
       and key not in {"VPN_LIBRARY_PATH", "PYTHONPATH"}}
env.update(LOCALAPPDATA=str(stage / "AppData"), TEMP=str(stage), TMP=str(stage),
           PYTHONDONTWRITEBYTECODE="1")
(stage / "AppData/Temp/opencode").mkdir(parents=True)
(stage / "source-manifest.json").write_bytes((json.dumps(records, indent=2) + "\n").encode())
(stage / "package-manifest.json").write_bytes((json.dumps(package, indent=2) + "\n").encode())
proof = {"source_commit": head, "baseline_owner_package_commit": owner,
         "scope": "A02-only projection with batch/event-core; source scope, no installed/full/live acceptance" if a02 else "Combined batch/event-core affected source; no installed/UI/full/live acceptance",
         "raw_Git_files": len(records), "package_pairs": 93, "command": command, "status": "RUNNING"}
if a02:
    proof["changed_package_paths"] = ["nexus/management/static/" + name for name in projection["files"]]
    proof["projection_sha256"] = hashlib.sha256((source / "docs/web-control-centre/evidence/a02-integration-v1/projection.json").read_bytes()).hexdigest()
if guard_contract:
    proof["scope"] = "Versioned Enter source contract plus projection controls only; production unchanged from a64f9226"
(stage / "execution.json").write_bytes((json.dumps(proof, indent=2) + "\n").encode())
start = time.monotonic()
with (stage / "result.log").open("wb") as log:
    result = subprocess.run(command, cwd=source, env=env, stdout=log,
                            stderr=subprocess.STDOUT, timeout=600)
proof.update(status="COMPLETED", exit=result.returncode, wall_seconds=round(time.monotonic()-start, 2),
             log_sha256=hashlib.sha256((stage / "result.log").read_bytes()).hexdigest())
actual = {path.relative_to(source).as_posix() for path in source.rglob("*") if path.is_file()}
assert actual == {row["path"] for row in records}
for row in records:
    assert hashlib.sha256((source / row["path"]).read_bytes()).hexdigest() == row["sha256"]
proof["raw_source_postflight_equal_preflight"] = True
(stage / "execution.json").write_bytes((json.dumps(proof, indent=2) + "\n").encode())
print(json.dumps({"stage": str(stage), **proof}, indent=2))
print((stage / "result.log").read_text(encoding="utf8")[-5000:].encode("ascii", "backslashreplace").decode())
