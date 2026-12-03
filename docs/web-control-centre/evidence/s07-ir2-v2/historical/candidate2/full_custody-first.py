"""Independently check all2537 raw Git blobs; no normalization or build execution."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPO = "G:/NexusQualification/ux-stage07-v1"
APP = "c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4"
RUNTIME = Path("G:/NexusQualification/ux-stage07-runtime")
phase = sys.argv[1]
assert phase in ("before", "after")
raw = subprocess.check_output(["git", "-C", REPO, "-c", "safe.directory=" + REPO,
    "ls-tree", "-rz", "--full-tree", APP], stderr=subprocess.PIPE)
tree = {}
for line in raw.split(b"\0"):
    if not line:
        continue
    meta, path = line.split(b"\t", 1)
    mode, kind, blob = meta.decode().split()
    assert kind == "blob"
    tree[path.decode()] = (mode, blob)
assert len(tree) == 2537
proof = json.loads((ROOT / "frozen/docs/web-control-centre/evidence/ux-remediation/stage07/producer/candidate2-source-blob-proof.json").read_text())
assert set(tree) == set(proof["files"])
source = RUNTIME / "candidate2-source"
build = RUNTIME / "candidate2-build-source"
actual_paths = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
assert actual_paths == set(tree)
checked = {}
for name, (mode, blob) in tree.items():
    data = (source / name).read_bytes()
    assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blob
    entry = proof["files"][name]
    assert entry == dict(mode=mode, git_blob=blob, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
    assert data == (build / name).read_bytes()
    checked[name] = blob
extras = {p.relative_to(build).as_posix() for p in build.rglob("*") if p.is_file()} - set(tree)
assert all(n.startswith(("build/", "src/nexus_router.egg-info/", "nexus_router.egg-info/")) for n in extras)
record = dict(application=APP, raw_git_file_count=len(checked), source_exact_path_population=True,
              source_and_build_every_Git_blob_verified=True, build_generated_extras_allowed=len(extras),
              path_blob_manifest_sha256=hashlib.sha256(json.dumps(checked, sort_keys=True).encode()).hexdigest(),
              original_proof_sha256=hashlib.sha256((ROOT / "frozen/docs/web-control-centre/evidence/ux-remediation/stage07/producer/candidate2-source-blob-proof.json").read_bytes()).hexdigest())
if phase == "after":
    assert record == json.loads((ROOT / "full-custody-before.json").read_text())
dest = ROOT / ("full-custody-" + phase + ".json")
assert not dest.exists()
dest.write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record))
