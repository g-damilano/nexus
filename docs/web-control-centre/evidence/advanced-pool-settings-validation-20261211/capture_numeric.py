"""Affected-only capture; retain first manifest and failed witnesses unchanged."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
command = [
    r"J:\GitHub\nexus\.venv\Scripts\python.exe", "-B", "-P", "scripts/safe_pytest.py",
    "-o", "addopts=", "-vv", str(OUT / "test_numeric_valid_fixture.py"),
]
start = time.monotonic()
child = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
entry = {"argv": command, "native_exit": child.returncode,
         "elapsed_seconds": time.monotonic() - start}
for name in ("stdout", "stderr"):
    raw = getattr(child, name)
    public = raw.replace(str(ROOT).encode(), b"<repo>").replace(
        rb"J:\GitHub\nexus\.venv", b"<venv>")
    (OUT / f"numeric-valid-{name}.txt").write_bytes(public)
    entry[name] = {"original_sha256": hashlib.sha256(raw).hexdigest(),
                   "public_sha256": hashlib.sha256(public).hexdigest()}
(OUT / "numeric-valid-result.json").write_text(json.dumps(entry, indent=2) + "\n", encoding="utf-8")
print(json.dumps(entry))
raise SystemExit(child.returncode)
