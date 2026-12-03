"""One exact-Git A01 wheel; isolated G: build/install, no Docker or service."""
from pathlib import Path
import hashlib
import io
import json
import os
import shutil
import subprocess
import tomllib
import zipfile

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
stage = Path("G:/NexusQualification/a01-runtime")
stage.mkdir(exist_ok=False)
source = stage / "candidate1-source"
build = stage / "candidate1-build"
artifacts = stage / "candidate1-artifacts"
installed = stage / "candidate1-installed"
source.mkdir()
artifacts.mkdir()
git = ["git", "-c", "safe.directory=" + root.as_posix(),
       "-c", "core.commitGraph=false", "-c", "core.autocrlf=false", "-c", "core.eol=lf"]
head = subprocess.check_output(git + ["rev-parse", "HEAD"], cwd=root).decode().strip()
assert head.startswith("f182380e")
zipfile.ZipFile(io.BytesIO(subprocess.check_output(
    git + ["archive", "--format=zip", head], cwd=root))).extractall(source)
records = []
for row in subprocess.check_output(git + ["ls-tree", "-r", "-z", head], cwd=root).split(b"\0"):
    if not row:
        continue
    meta, name = row.split(b"\t")
    mode, kind, blob = meta.decode().split()
    assert kind == "blob"
    path = name.decode()
    raw = (source / path).read_bytes()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == blob
    records.append({"path": path, "blob": blob, "sha256": hashlib.sha256(raw).hexdigest()})
expected = {p.relative_to(source / "src").as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (source / "src/nexus").rglob("*") if p.is_file()}
assert len(expected) == 92
for name in expected:
    assert (source / "src" / name).read_bytes() == (source / name).read_bytes()
build.mkdir()
for name in ("pyproject.toml", "README.md"):
    shutil.copyfile(source / name, build / name)
shutil.copytree(source / "src/nexus", build / "src/nexus")
env = {k: v for k, v in os.environ.items() if not k.startswith("NEXUS_")
       and k not in {"VPN_LIBRARY_PATH", "PYTHONPATH"}}
temp = stage / "temp"
temp.mkdir()
env.update(TEMP=str(temp), TMP=str(temp), LOCALAPPDATA=str(stage / "AppData"),
           PYTHONDONTWRITEBYTECODE="1", PIP_CACHE_DIR=str(stage / "pip-cache"),
           PYTHONPATH="G:/NexusQualification/ux-runtime/venv/Lib/site-packages")
python = "F:/GitHub/nexus/.venv/Scripts/python.exe"
commands = [
    [python, "-m", "pip", "wheel", "--no-index", "--no-deps", "--no-build-isolation",
     "--wheel-dir", str(artifacts), str(build)],
]
for index, command in enumerate(commands):
    result = subprocess.run(command, cwd=stage, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=180)
    (stage / f"build-{index}.log").write_bytes(result.stdout)
    assert result.returncode == 0, "Owned wheel build failed; original log retained"
wheel, = artifacts.glob("*.whl")
with zipfile.ZipFile(wheel) as archive:
    actual = {name: hashlib.sha256(archive.read(name)).hexdigest()
              for name in archive.namelist() if name.startswith("nexus/") and not name.endswith("/")}
assert actual == expected
command = [python, "-m", "pip", "install", "--no-index", "--no-deps",
           "--target", str(installed), str(wheel)]
result = subprocess.run(command, cwd=stage, env=env, stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT, timeout=180)
(stage / "install.log").write_bytes(result.stdout)
assert result.returncode == 0, "Owned target install failed; log retained"
for name, digest in expected.items():
    assert hashlib.sha256((installed / name).read_bytes()).hexdigest() == digest
entries = tomllib.loads((source / "pyproject.toml").read_text(encoding="utf8"))["project"]["scripts"]
import configparser
parser = configparser.ConfigParser()
metadata, = installed.glob("*.dist-info/entry_points.txt")
parser.read(metadata, encoding="utf8")
assert dict(parser["console_scripts"]) == entries and len(entries) == 5
old = json.loads((source / "docs/web-control-centre/evidence/egress-binding-truth-v1/candidate1-custody.json").read_text())["package_sha256"]
changed = [name for name, digest in expected.items() if old[name] != digest]
assert changed == ["nexus/management/static/app.js"]
proof = {"scope": "A01 candidate1 raw Git/source/root/wheel/installed custody only",
         "source_commit": head, "source": str(source), "installed": str(installed),
         "wheel": str(wheel), "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
         "raw_Git_files_verified": len(records), "package_sha256": expected,
         "all5_console_entries": entries, "changed_from_A05": changed,
         "status": "PASS_CUSTODY_ONLY", "no_tests_or_Docker_or_VPN": True}
(stage / "source-blob-proof.json").write_bytes((json.dumps(records, indent=2) + "\n").encode())
proof["source_blob_proof_sha256"] = hashlib.sha256((stage / "source-blob-proof.json").read_bytes()).hexdigest()
(stage / "candidate1-custody.json").write_bytes((json.dumps(proof, indent=2) + "\n").encode())
print(json.dumps({k: v for k, v in proof.items() if k != "package_sha256"}, indent=2))
