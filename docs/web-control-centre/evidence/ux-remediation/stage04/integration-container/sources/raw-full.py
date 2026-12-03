"""One raw-LF integrated regression; reuse qualified path-only result parser."""
from pathlib import Path
from collections import Counter
import hashlib
import importlib.util
import io
import json
import os
import re
import subprocess
import uuid
import zipfile

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
git = ["git", "-c", "safe.directory=" + root.as_posix(),
       "-c", "core.autocrlf=false", "-c", "core.eol=lf"]
head = subprocess.check_output(git + ["rev-parse", "HEAD"], cwd=root).decode().strip()
assert re.fullmatch("[a-f0-9]{40}", head)
stage = Path("G:/NexusQualification") / ("stage04-raw-full-" + uuid.uuid4().hex[:12])
stage.mkdir()
source = stage / "source"
source.mkdir()
zipfile.ZipFile(io.BytesIO(subprocess.check_output(
    git + ["archive", "--format=zip", head], cwd=root))).extractall(source)
manifest = []
for entry in subprocess.check_output(git + ["ls-tree", "-r", "-z", head], cwd=root).split(b"\0"):
    if not entry:
        continue
    meta, path = entry.split(b"\t", 1)
    mode, kind, blob = meta.decode().split()
    assert kind == "blob"
    name = path.decode()
    data = (source / name).read_bytes()
    assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blob
    manifest.append({"path": name, "blob": blob, "sha256": hashlib.sha256(data).hexdigest()})
packages = [p for p in (source / "src/nexus").rglob("*") if p.is_file()]
assert len(packages) == 92
for path in packages:
    assert path.read_bytes() == (source / path.relative_to(source / "src")).read_bytes()
(stage / "source-manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode())
env = {k:v for k,v in os.environ.items() if not k.startswith("NEXUS_")
       and k not in {"VPN_LIBRARY_PATH", "PYTHONPATH"}}
env.update(LOCALAPPDATA=str(stage / "AppData"), TEMP=str(stage), TMP=str(stage),
           PYTHONDONTWRITEBYTECODE="1")
(stage / "AppData/Temp/opencode").mkdir(parents=True)
command = ["F:/GitHub/nexus/.venv/Scripts/python.exe", "-P", "scripts/safe_pytest.py",
           "tests", "-o", "addopts=", "-v", "-ra", "--tb=short"]
result = subprocess.run(command, cwd=source, env=env, capture_output=True,
                        encoding="utf-8", errors="replace", timeout=600)
log = result.stdout + result.stderr
(stage / "raw-full.log").write_bytes(log.encode())
parser_path = source / "docs/web-control-centre/evidence/ux-remediation/stage03/integration-final/collect.py"
spec = importlib.util.spec_from_file_location("qualified_population_parser", parser_path)
parser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parser)
parser.controls()
selected = parser.cases(log)
counts = dict(Counter(row["outcome"] for row in selected))
population = {"source_commit": head, "archive_options": ["core.autocrlf=false", "core.eol=lf"],
    "selected_nodeids": [row["nodeid"] for row in selected], "selected_cases": selected,
    "counts": counts, "command": command, "exit": result.returncode,
    "raw_source_files": len(manifest), "mirrors": len(packages),
    "log_sha256": hashlib.sha256(log.encode()).hexdigest(),
    "guard_output": [line for line in log.splitlines() if line.startswith("Offline guard blocked events:")]}
(stage / "population.json").write_bytes((json.dumps(population, indent=2) + "\n").encode())
print(json.dumps({"stage": str(stage), **{k:v for k,v in population.items()
      if k not in {"selected_nodeids", "selected_cases", "command"}}}, indent=2), flush=True)
print(log[-4500:], flush=True)
assert counts == {"PASSED": 2402, "FAILED": 1, "SKIPPED": 5}
assert [row["nodeid"] for row in selected if row["outcome"] == "FAILED"] == [
    "tests/test_connection_executor.py::test_probe_egress_identity_binds_interface"]
assert result.returncode == 1 and population["guard_output"] == ["Offline guard blocked events: []"]
