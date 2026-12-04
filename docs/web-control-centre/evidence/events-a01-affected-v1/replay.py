"""Freeze the combined backend/A01 source, then replay only affected contracts."""
from pathlib import Path
import hashlib
import io
import json
import os
import subprocess
import time
import uuid
import zipfile

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
stage = Path("G:/NexusQualification") / ("events-a01-affected-" + uuid.uuid4().hex[:12])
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
manifest = json.loads((source / "docs/web-control-centre/evidence/management-events-core-v1/candidate2-custody.json").read_text())
expected = manifest["package_sha256"]
assert len(expected) == 93
changed = []
for name, digest in expected.items():
    data = (source / "src" / name).read_bytes()
    assert data == (source / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        changed.append(name)
assert changed == ["nexus/management/static/app.js"]
assert hashlib.sha256((source / "src" / changed[0]).read_bytes()).hexdigest() == \
    "9b6f36272ac79b241b5f323f67c86fb45c9f670eaf70f42b4ffe8b400836040c"
files = [
    "tests/test_management_composition.py", "tests/test_management_ux_projection.py",
    "tests/test_management_ux_stage02_review.py", "tests/test_management_ux_stage02_capacity_counterexamples.py",
    "tests/test_management_status_workspace.py", "tests/test_management_service_control_http.py",
    "tests/test_management_control_browser.py", "tests/test_management_server.py",
    "tests/test_management_security_review.py", "tests/test_management_events.py",
    "tests/test_management_events_http.py", "tests/test_management_events_config_failure.py",
]
command = ["F:/GitHub/nexus/.venv/Scripts/python.exe", "-P", "scripts/safe_pytest.py",
           *files, "-p", "scripts.egress_diagnostic_test_cleanup", "-o", "addopts=",
           "-o", "cache_dir=" + str(stage / "pytest-cache"), "-v", "-ra", "--tb=short"]
env = {key: value for key, value in os.environ.items() if not key.startswith("NEXUS_")
       and key not in {"VPN_LIBRARY_PATH", "PYTHONPATH"}}
env.update(LOCALAPPDATA=str(stage / "AppData"), TEMP=str(stage), TMP=str(stage),
           PYTHONDONTWRITEBYTECODE="1")
(stage / "AppData/Temp/opencode").mkdir(parents=True)
(stage / "source-manifest.json").write_bytes((json.dumps(records, indent=2) + "\n").encode())
proof = {"source_commit": head, "scope": "Combined A01/event-core affected source only; no full/UI/live claim",
         "raw_Git_files": len(records), "package_pairs": 93, "changed_from_event_candidate2": changed,
         "command": command, "status": "RUNNING"}
(stage / "execution.json").write_bytes((json.dumps(proof, indent=2) + "\n").encode())
start = time.monotonic()
with (stage / "result.log").open("wb") as log:
    result = subprocess.run(command, cwd=source, env=env, stdout=log,
                            stderr=subprocess.STDOUT, timeout=300)
proof.update(status="COMPLETED", exit=result.returncode,
             wall_seconds=round(time.monotonic() - start, 2),
             log_sha256=hashlib.sha256((stage / "result.log").read_bytes()).hexdigest())
actual = {path.relative_to(source).as_posix() for path in source.rglob("*") if path.is_file()}
assert actual == {row["path"] for row in records}
for row in records:
    assert hashlib.sha256((source / row["path"]).read_bytes()).hexdigest() == row["sha256"]
proof["raw_source_postflight_equal_preflight"] = True
(stage / "execution.json").write_bytes((json.dumps(proof, indent=2) + "\n").encode())
print(json.dumps({"stage": str(stage), **proof}, indent=2))
print((stage / "result.log").read_text(encoding="utf8")[-3500:].encode("ascii", "backslashreplace").decode())
