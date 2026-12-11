r"""L57 mirror-parity + CRLF-integrity check for the favicon-401 fix.

Run: & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P docs/web-control-centre/evidence/favicon-401-resolution-l57-20261211/verify-mirror-parity-l57.py
Read-only; writes nothing. Exit code 0 only if all checks hold.
"""
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src/nexus/management/static/index.html"
MIRROR = ROOT / "nexus/management/static/index.html"
ICON_LINE = b'  <link rel="icon" href="/nexus-mark.svg">\r\n'

failures = []


def check(label, ok):
    print(f"{label}: {ok}")
    if not ok:
        failures.append(label)


src = SRC.read_bytes()
mirror = MIRROR.read_bytes()

print(f"src sha256:    {sha256(src).hexdigest()} length={len(src)}")
print(f"mirror sha256: {sha256(mirror).hexdigest()} length={len(mirror)}")
check("mirror sha256 equal", sha256(src).hexdigest() == sha256(mirror).hexdigest())
check("mirror bytes equal", src == mirror)
check("mirror byte lengths equal", len(src) == len(mirror))

# Working tree is CRLF (core.autocrlf=true, * text=auto): the inserted line
# must be CRLF-terminated and no stray lone-LF may have been introduced.
check("src fully CRLF (no lone LF)", src.replace(b"\r\n", b"").count(b"\n") == 0)
check("mirror fully CRLF (no lone LF)", mirror.replace(b"\r\n", b"").count(b"\n") == 0)
check("src icon line present CRLF-terminated", src.count(ICON_LINE) == 1)
check("mirror icon line present CRLF-terminated", mirror.count(ICON_LINE) == 1)

# The icon target must be an existing static asset (served without session).
check("nexus-mark.svg exists", (ROOT / "src/nexus/management/static/nexus-mark.svg").is_file())

# Normalized (LF) digests, for the record against the stale ui-i/a02 pins.
print(f"src normalized sha256: {sha256(src.replace(b'\r\n', b'\n')).hexdigest()}")

sys.exit(1 if failures else 0)