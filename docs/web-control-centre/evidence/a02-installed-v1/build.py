"""Existing F: interpreter + already installed offline backend, separate build copy."""
from hashlib import sha256
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
BACKEND = Path("G:/NexusQualification/ux-runtime/venv/Lib/site-packages")
assert (ROOT / "raw-source-proof.json").is_file()
assert not (ROOT / "artifacts").exists()
sys.path.insert(0, str(BACKEND))
import setuptools
import setuptools.build_meta as backend
import wheel

assert Path(setuptools.__file__).resolve().is_relative_to(BACKEND)
assert Path(wheel.__file__).resolve().is_relative_to(BACKEND)
versions = {name:metadata.version(name) for name in ("setuptools","wheel")}
artifacts = ROOT / "artifacts"
artifacts.mkdir()
os.chdir(ROOT / "build-source")
name = backend.build_wheel(str(artifacts))
p = artifacts / name
assert p.is_file() and name == "nexus_router-0.1.0-py3-none-any.whl"
record = dict(product_source="a64f9226a2b260432a74c8158fe86d31c8fdd4bd",
    interpreter=sys.executable, backend_origin=str(BACKEND), backend_versions=versions,
    wheel=name, wheel_sha256=sha256(p.read_bytes()).hexdigest(),
    no_dependency_download_or_environment_install=True, immutable_source_not_build_directory=True)
(ROOT / "build-record.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
print(json.dumps(record,indent=2))
