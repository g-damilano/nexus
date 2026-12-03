"""Owned stage02/entry-boundary build, installed custody and protected HTTP."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import uuid
import zipfile
import argparse
import shutil
import tomllib

ROOT = Path("G:/NexusQualification/integrate-ux-docker-v1")
BASE = Path("G:/NexusQualification")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source-commit", required=True)
parser.add_argument("--app-js-sha256", required=True)
parser.add_argument("--port", required=True, type=int)
parser.add_argument("--base-image", required=True)
args = parser.parse_args()
assert len(args.source_commit) == 40 and len(args.app_js_sha256) == 64
assert 1024 <= args.port <= 65535
stage = BASE / ("stage02-combined-" + uuid.uuid4().hex[:12])
stage.mkdir()
source = stage / "source"
source.mkdir()
state = {"stage": str(stage), "source": str(source), "phase": "materialize"}
git = ["git", "-c", "safe.directory=" + ROOT.as_posix(),
       "-c", "core.autocrlf=false", "-c", "core.eol=lf"]
env = {k:v for k,v in os.environ.items()
       if not k.startswith("NEXUS_") and k not in {"VPN_LIBRARY_PATH", "PYTHONPATH"}}
env.update(TEMP=str(stage), TMP=str(stage), PYTHONDONTWRITEBYTECODE="1")
try:
    commit = subprocess.check_output(git + ["rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    assert commit == args.source_commit
    state["source_commit"] = commit
    zipfile.ZipFile(io.BytesIO(subprocess.check_output(
        git + ["archive", "--format=zip", commit], cwd=ROOT))).extractall(source)
    entries = subprocess.check_output(
        git + ["ls-tree", "-r", "-z", commit], cwd=ROOT).split(b"\0")
    records = []
    for entry in filter(None, entries):
        meta, path = entry.split(b"\t", 1)
        mode, kind, blob = meta.decode().split()
        if kind != "blob":
            raise ValueError("Unexpected archive object.")
        path = path.decode()
        data = (source/path).read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        assert actual == blob, path
        records.append({"path":path, "blob":blob, "sha256":hashlib.sha256(data).hexdigest()})
    assert hashlib.sha256((source/"src/nexus/management/static/app.js").read_bytes()).hexdigest() == \
        args.app_js_sha256
    for path in (source/"src/nexus").rglob("*"):
        if path.is_file():
            assert path.read_bytes() == (source/path.relative_to(source/"src")).read_bytes()
    (stage/"raw-source-manifest.json").write_text(json.dumps(records,indent=2)+"\n")
    spec = importlib.util.spec_from_file_location(
        "owned_container_qualifier", source/"scripts/management_container_qualify.py")
    qualifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(qualifier)
    qualifier.storage_preflight(BASE)
    prior = Path("G:/NexusQualification/round23-e5aa0c55787e/qualification-state.json")
    d = json.loads(prior.read_text())
    docker = qualifier.Docker(d["docker"], d["context"], stage)
    tag = "nexus-qualification:" + stage.name
    assert args.base_image == "sha256:0ffe213f7b337edc40c490acece455d5efe87f70fc93db2a74c52510dfbdebfa"
    assert docker.json(["image","inspect",args.base_image,"--format","{{json .Id}}"]) == args.base_image
    base_tag = "nexus-entry-base:" + stage.name
    docker.call(["tag", args.base_image, base_tag])
    assert docker.json(["image","inspect",base_tag,"--format","{{json .Id}}"]) == args.base_image
    wheel_source = stage / "wheel-source"
    wheel_source.mkdir()
    for name in ("pyproject.toml", "README.md"):
        shutil.copyfile(source/name, wheel_source/name)
    shutil.copytree(source/"src/nexus", wheel_source/"src/nexus")
    context = stage/"image-input"
    context.mkdir()
    build_env = dict(env, PYTHONPATH="G:/NexusQualification/ux-runtime/venv/Lib/site-packages",
                     PIP_CACHE_DIR=str(stage/"pip-cache"))
    wheel_build = subprocess.run([sys.executable,"-m","pip","wheel","--no-index",
        "--no-deps","--no-build-isolation","--wheel-dir",str(context),str(wheel_source)],
        cwd=stage,env=build_env,capture_output=True,encoding="utf-8",errors="replace",timeout=180)
    (stage/"wheel-build-private.log").write_text(wheel_build.stdout+wheel_build.stderr,encoding="utf-8")
    if wheel_build.returncode:
        raise RuntimeError("Offline combined wheel build failed; private diagnostics retained.")
    wheel, = context.glob("*.whl")
    expected = {r["path"]:r["sha256"] for r in records if r["path"].startswith("src/nexus/")}
    with zipfile.ZipFile(wheel) as archive:
        actual = {"src/"+name:hashlib.sha256(archive.read(name)).hexdigest()
                  for name in archive.namelist() if name.startswith("nexus/") and not name.endswith("/")}
        assert actual == expected and len(actual) == 92
    recipe = (f"FROM {base_tag}\nUSER 0:0\nCOPY {wheel.name} /tmp/{wheel.name}\n"
              f"RUN python -m pip install --no-index --no-deps --force-reinstall /tmp/{wheel.name}\n"
              "USER 10001:10001\n")
    (context/"Dockerfile").write_text(recipe,encoding="utf-8")
    state.update(docker=d["docker"], context=d["context"], tag=tag, phase="build",
                 base_image=args.base_image, offline_derivative_build=True,
                 wheel_sha256=hashlib.sha256(wheel.read_bytes()).hexdigest(),
                 source_pyproject_sha256=hashlib.sha256((source/"pyproject.toml").read_bytes()).hexdigest(),
                 build_recipe=recipe)
    build = subprocess.run(docker.prefix + ["build", "--pull=false", "--file",
        str(context/"Dockerfile"), "--network=none", "--tag", tag, str(context)],
        capture_output=True, encoding="utf-8", errors="replace", timeout=600, env=env)
    (stage/"build-private.log").write_text(build.stdout+build.stderr, encoding="utf-8")
    if build.returncode:
        raise RuntimeError("Owned image build failed; private diagnostics retained.")
    image = docker.json(["image","inspect",tag,"--format","{{json .Id}}"])
    state.update(image=image, phase="management-http")
    command = [sys.executable,"-P",str(source/"scripts/management_container_qualify.py"),
        "--docker",d["docker"],"--context",d["context"],"--image",image,
        "--source",str(source),"--workspace",str(BASE),"--port",str(args.port),"--keep-running"]
    result = subprocess.run(command, capture_output=True, encoding="utf-8",
                            errors="replace", timeout=180, env=env)
    (stage/"management-private.log").write_text(result.stdout+result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError("Owned HTTP/persistence qualification failed; private evidence retained.")
    output = Path(result.stdout.strip())
    report = json.loads((output/"report.json").read_text())
    assert report["outcome"] == "PASS"
    resources = json.loads((output/"private-resources.json").read_text())
    info = docker.json(["inspect",resources["container"],"--format","{{json .}}"])
    assert info["Config"]["Labels"]["nexus.qualification.session"] == output.name.split("-")[-1]
    assert info["Image"] == image
    proof_code = (
        "from pathlib import Path;import nexus,sys,sysconfig,hashlib,json,os,importlib.metadata;"
        "root=Path(nexus.__file__).parent;assert root==Path(sysconfig.get_paths()['purelib'])/'nexus';"
        "entry=list(importlib.metadata.entry_points(group='console_scripts',name='nexus-management'));"
        "assert len(entry)==1;"
        "entries={e.name:e.value for e in importlib.metadata.distribution('nexus-router').entry_points if e.group=='console_scripts'};"
        "script=Path(sysconfig.get_path('scripts'))/'nexus-management';"
        "print(json.dumps({'files':{'src/nexus/'+p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() "
        "for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts},'uid':os.getuid(),"
        "'installed_site_packages':True,'console_entry':entry[0].value,"
        "'all_console_entries':entries,"
        "'console_script_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),"
        "'python':sys.version,'dependency_versions':{d.metadata['Name']:d.version for d in importlib.metadata.distributions()},"
        "'console_direct_bootstrap_import':'from nexus.management.bootstrap import main' in script.read_text()}))")
    proof = json.loads(docker.call(["exec",resources["container"],"python","-c",proof_code]))
    assert proof["files"] == expected and len(expected) == 92 and proof["uid"] == 10001
    assert proof["console_entry"] == "nexus.management.bootstrap:main"
    assert proof["console_direct_bootstrap_import"] is True
    assert proof["all_console_entries"] == tomllib.loads((source/"pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
    (stage/"installed-package-proof.json").write_text(json.dumps(proof,indent=2)+"\n")
    state.update(qualification_result=str(output), outcome="PASS",
                 installed_package_file_count=len(expected), phase="ready-for-ui")
except Exception as error:
    state.update(outcome="FAIL", failure_type=type(error).__name__)
    raise
finally:
    (stage/"state.json").write_text(json.dumps(state,indent=2)+"\n")
    pointer = BASE/(stage.name + "-pointer.txt")
    with pointer.open("x",encoding="utf-8") as handle:
        handle.write(str(stage)+"\n")
    print(json.dumps(state,indent=2),flush=True)
