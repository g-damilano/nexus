"""Thin source-only replay; evidence remains outside the immutable source."""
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
git = ["git", "-c", "safe.directory="+root.as_posix(), "-c", "core.commitGraph=false",
       "-c", "core.autocrlf=false", "-c", "core.eol=lf"]
post = "--post" in sys.argv
stage = Path("G:/NexusQualification") / ("ui-i-post-" if post else "ui-i-baseline-") / uuid.uuid4().hex[:12]
stage.mkdir(parents=True)
source = stage / "source"
source.mkdir()
tree = subprocess.check_output(git + (["write-tree"] if post else ["rev-parse", "HEAD^{tree}"]), cwd=root).decode().strip()
zipfile.ZipFile(io.BytesIO(subprocess.check_output(git+["archive", "--format=zip", tree], cwd=root))).extractall(source)
manifest = {p.relative_to(source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in source.rglob("*") if p.is_file()}
files = ["tests/test_management_a02_projection.py", "tests/test_management_workspace.py"]
if post:
    files += ["tests/test_management_batch_composition.py", "tests/test_management_batch_import_ui.py",
              "tests/test_management_batch_retention.py", "tests/test_management_import_target_fence.py",
              "tests/test_management_library_workspace.py", "tests/test_management_endpoint_workspace.py",
              "tests/test_management_visual_contract.py"]
env = {k:v for k,v in os.environ.items() if not k.startswith("NEXUS_") and k not in {"VPN_LIBRARY_PATH", "PYTHONPATH"}}
env.update(LOCALAPPDATA=str(stage/"AppData"), TEMP=str(stage), TMP=str(stage), PYTHONDONTWRITEBYTECODE="1")
(stage/"AppData/Temp/opencode").mkdir(parents=True)
command = ["F:/GitHub/nexus/.venv/Scripts/python.exe", "-P", "scripts/safe_pytest.py", *files,
           "-o", "addopts=", "-p", "scripts.egress_diagnostic_test_cleanup",
           "-o", "cache_dir="+str(stage/"cache"), "-v", "-ra", "--tb=short",
           "--junitxml="+str(stage/"results.xml")]
record = {"tree":tree, "command":command, "environment":env, "phase":"source-only",
          "python":sys.version, "status":"RUNNING"}
# Retain only relevant public-safe environment, never inherited credentials.
record["environment"] = {k:env[k] for k in ("LOCALAPPDATA","TEMP","TMP","PYTHONDONTWRITEBYTECODE")}
(stage/"source-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
start = time.monotonic()
with (stage/"result.log").open("wb") as log:
    result = subprocess.run(command, cwd=source, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=600)
record.update(exit=result.returncode, wall_seconds=round(time.monotonic()-start,2), status="COMPLETED")
actual = {p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
          for p in source.rglob("*") if p.is_file()}
record["source_postflight_equal_preflight"] = actual == manifest
record["log_sha256"] = hashlib.sha256((stage/"result.log").read_bytes()).hexdigest()
(stage/"execution.json").write_text(json.dumps(record,indent=2)+"\n")
print(stage)
print(json.dumps(record,indent=2))
print((stage/"result.log").read_text(encoding="utf-8")[-7000:].encode("ascii","backslashreplace").decode())
