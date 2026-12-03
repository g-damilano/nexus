"""Independently check all2537 raw Git blobs; no normalization or build execution."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = "G:/NexusQualification/ux-stage07-v1"
APP = "c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4"
RUNTIME = Path("G:/NexusQualification/ux-stage07-runtime")
phase = sys.argv[1]
assert phase in ("before", "after", "after-final")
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
generated = {}
allowed_generated = {"src/nexus_router.egg-info/PKG-INFO", "src/nexus_router.egg-info/SOURCES.txt",
                     "src/nexus_router.egg-info/entry_points.txt"}
for name, (mode, blob) in tree.items():
    data = (source / name).read_bytes()
    assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blob
    entry = proof["files"][name]
    assert entry == dict(mode=mode, git_blob=blob, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
    built = (build / name).read_bytes()
    if data != built:
        assert name in allowed_generated
        generated[name] = hashlib.sha256(built).hexdigest()
    checked[name] = blob
extras = {p.relative_to(build).as_posix() for p in build.rglob("*") if p.is_file()} - set(tree)
assert all(n.startswith(("build/", "src/nexus_router.egg-info/", "nexus_router.egg-info/")) for n in extras)
record = dict(application=APP, raw_git_file_count=len(checked), source_exact_path_population=True,
              source_every_Git_blob_verified=True, build_unchanged_Git_files=len(checked)-len(generated),
              build_regenerated_metadata=generated, build_generated_extras_allowed=len(extras),
              path_blob_manifest_sha256=hashlib.sha256(json.dumps(checked, sort_keys=True).encode()).hexdigest(),
              original_proof_sha256=hashlib.sha256((ROOT / "frozen/docs/web-control-centre/evidence/ux-remediation/stage07/producer/candidate2-source-blob-proof.json").read_bytes()).hexdigest())
with zipfile.ZipFile(RUNTIME / "candidate2-artifacts/nexus_router-0.1.0-py3-none-any.whl") as z:
    metadata = next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))
    ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
    assert z.read(metadata) == (build / "src/nexus_router.egg-info/PKG-INFO").read_bytes()
    assert z.read(ep) == (build / "src/nexus_router.egg-info/entry_points.txt").read_bytes()
if phase in ("after", "after-final"):
    assert record == json.loads((ROOT / "full-custody-before.json").read_text())
dest = ROOT / ("full-custody-" + phase + ".json")
assert not dest.exists()
dest.write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record))
