"""Recover one transitive original source dependency, no runtime import."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
name = "management_ux_oracles.py"
raw = subprocess.check_output(["git", "-C", "G:/NexusQualification/ux-stage07-v1", "-c",
    "safe.directory=G:/NexusQualification/ux-stage07-v1", "show",
    "c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4:scripts/" + name], stderr=subprocess.PIPE)
target = root / "qualified/scripts" / name
assert not target.exists()
target.write_bytes(raw)
(root / "dependency-manifest.json").write_text(json.dumps(
    {name: hashlib.sha256(raw).hexdigest()}, indent=2) + "\n")
