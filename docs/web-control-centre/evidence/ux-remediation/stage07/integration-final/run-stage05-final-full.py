"""Freeze exact Git bytes and run one supported full regression."""
from pathlib import Path
import subprocess, io, zipfile, os, json, hashlib, uuid, time

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
stage = Path("G:/NexusQualification") / ("stage05-raw-full-" + uuid.uuid4().hex[:12])
stage.mkdir()
source = stage / "source"
source.mkdir()
git = ["git", "-c", "safe.directory=" + root.as_posix(),
       "-c", "core.autocrlf=false", "-c", "core.eol=lf"]
head = subprocess.check_output(git + ["rev-parse", "HEAD"], cwd=root).decode().strip()
zipfile.ZipFile(io.BytesIO(subprocess.check_output(
    git + ["archive", "--format=zip", head], cwd=root))).extractall(source)
records = []
for line in subprocess.check_output(git + ["ls-tree", "-r", "-z", head], cwd=root).split(b"\0"):
    if not line:
        continue
    meta, name = line.split(b"\t")
    mode, kind, blob = meta.decode().split()
    assert kind == "blob"
    p = name.decode()
    data = (source / p).read_bytes()
    assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blob, p
    records.append({"path": p, "blob": blob, "sha256": hashlib.sha256(data).hexdigest()})
expected = json.loads((source / "docs/web-control-centre/evidence/ux-remediation/stage05/candidate5-custody.json").read_text())["package_sha256"]
assert len(expected) == 92
for p, h in expected.items():
    assert hashlib.sha256((source / "src" / p).read_bytes()).hexdigest() == h
    assert (source / "src" / p).read_bytes() == (source / p).read_bytes()
(stage / "source-manifest.json").write_bytes((json.dumps(records, indent=2) + "\n").encode())
env = {k: v for k, v in os.environ.items() if not k.startswith("NEXUS_") and k not in ["VPN_LIBRARY_PATH", "PYTHONPATH"]}
env.update(LOCALAPPDATA=str(stage / "AppData"), TEMP=str(stage), TMP=str(stage), PYTHONDONTWRITEBYTECODE="1")
(stage / "AppData/Temp/opencode").mkdir(parents=True)
cmd = ["F:/GitHub/nexus/.venv/Scripts/python.exe", "-P", "scripts/safe_pytest.py",
       "tests", "-o", "addopts=", "-v", "-ra", "--tb=short"]
proof = {"source_commit": head, "stage": str(stage), "raw_files_verified": len(records),
         "package_pairs": 92, "command": cmd, "status": "RUNNING"}
(stage / "execution.json").write_bytes((json.dumps(proof, indent=2) + "\n").encode())
Path("G:/NexusQualification/stage05-final-full-pointer.txt").write_text(str(stage))
start = time.monotonic()
with (stage / "raw-full.log").open("wb") as out:
    p = subprocess.run(cmd, cwd=source, env=env, stdout=out, stderr=subprocess.STDOUT, timeout=900)
proof.update(status="COMPLETED", exit=p.returncode, wall_seconds=round(time.monotonic()-start, 2),
             log_sha256=hashlib.sha256((stage / "raw-full.log").read_bytes()).hexdigest())
(stage / "execution.json").write_bytes((json.dumps(proof, indent=2) + "\n").encode())
print(json.dumps(proof, indent=2))
print((stage / "raw-full.log").read_text(errors="replace")[-6000:])
