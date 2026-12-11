"""L63 mirror-parity / single-copy verification (read-only evidence tool).

The ND-05 DNS-coexistence slice changed exactly two files:
  scripts/management_topology_preflight.py
  tests/test_management_topology_preflight.py

Both live at repo root only. The src/nexus <-> nexus/ mirror pair (AGENTS.md
"packaged source is src/nexus; nexus/ is a historical root mirror") is NOT
touched by this slice. This script verifies, read-only:

1. No mirror counterpart of either changed file exists under nexus/ or
   src/nexus/ (path-existence check), so there is nothing to mirror and no
   byte-equality pair to compare.
2. No module under nexus/ or src/nexus/ references the changed module by
   name, so no packaged copy can silently diverge.
3. Records the pre-edit blob (at the lane-start pin and at the intervening
   HEAD) and the post-edit working-tree SHA-256/length of each changed file,
   plus the post-edit git blob id.

Exit 0 = PASS, exit 1 = FAIL. No writes, no network, no subprocess besides
read-only git plumbing.
"""
import hashlib
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]

LANE_START_PIN = "4ff95bae1bcf765eb5fedd6dd3a7ad6a33d51433"
CHANGED = (
    "scripts/management_topology_preflight.py",
    "tests/test_management_topology_preflight.py",
)


def git(*args):
    done = subprocess.run(("git",) + args, cwd=ROOT, capture_output=True, check=True)
    return done.stdout.decode("utf-8").strip()


def sha256(data):
    return hashlib.sha256(data).hexdigest().upper()


lines = []
head = git("rev-parse", "HEAD")
lines.append("L63 mirror-parity / single-copy verification (read-only)")
lines.append(f"lane-start pin : {LANE_START_PIN}")
lines.append(f"current HEAD   : {head}")
lines.append(f"HEAD moved since lane start: {head != LANE_START_PIN}")
lines.append("")

ok = True
for rel in CHANGED:
    path = ROOT / rel
    start_blob = git("rev-parse", f"{LANE_START_PIN}:{rel}")
    head_blob = git("rev-parse", f"{head}:{rel}")
    worktree = path.read_bytes()
    lines.append(rel)
    lines.append(f"  blob at lane-start pin : {start_blob}")
    lines.append(f"  blob at current HEAD   : {head_blob}")
    lines.append(f"  blob unchanged by intervening commits: {start_blob == head_blob}")
    lines.append(f"  worktree SHA-256 (post-edit): {sha256(worktree)}")
    lines.append(f"  worktree length (post-edit): {len(worktree)} bytes")
    lines.append(f"  post-edit git blob id       : {git('hash-object', rel)}")
    for base in ("nexus", "src/nexus"):
        counterpart = ROOT / base / rel
        exists = counterpart.exists()
        ok = ok and not exists
        lines.append(f"  counterpart {base}/{rel}: exists={exists}")
    lines.append("")

refs = 0
for base in ("nexus", "src/nexus"):
    for pyfile in sorted((ROOT / base).rglob("*.py")):
        try:
            text = pyfile.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if "management_topology_preflight" in text or "topology_preflight" in text:
            refs += 1
            ok = False
            lines.append(f"  REFERENCE under {base}: {pyfile.relative_to(ROOT)}")
lines.append(f"references to the changed module under nexus/ or src/nexus/: {refs}")
lines.append("")
lines.append("VERDICT: " + ("PASS" if ok else "FAIL") + " - single tracked copy at repo root;"
             " no nexus/ or src/nexus/ counterpart exists and none references the module;"
             " the src/nexus<->nexus/ mirror pair is untouched by this slice, so the mirror"
             " byte-equality obligation is vacuously satisfied (nothing to mirror).")
print("\n".join(lines))
sys.exit(0 if ok else 1)
