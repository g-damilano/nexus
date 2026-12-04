"""Read-only acquisition and byte custody; no target imports or application run."""
from pathlib import Path
import ast
import configparser
import hashlib
import io
import json
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = Path("G:/NexusQualification/bulk-profile-import-ui-v1")
FIXED = Path("G:/NexusQualification/bu08/fixed")
OLD = Path("G:/NexusQualification/biui-ir1")
OWNER = "22b549de69e31c870108f22c62e946a730ec4d13"
PRODUCT = "2b459af9a309fe81a3bff222778d40fcfce460c1"
def sha(b):
    return hashlib.sha256(b).hexdigest()
def git(*args):
    return subprocess.run(["git", "-c", f"safe.directory={REPO.as_posix()}",
        "-c", "core.autocrlf=false", "-c", "core.eol=lf", "-C", str(REPO),
        *args], check=True, capture_output=True).stdout
def dump(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=2)+"\n", encoding="utf-8")

assert sys.version_info[:3] == (3, 12, 10)
freeze = Path("G:/NexusQualification/bulk-import-independent-v1/guided-ui-freeze-v1/FREEZE.md").read_bytes()
assert sha(freeze) == "e0955b30ed718666829eb512d72c7b8e5fec9ecb3a31b840292d126c83cdcd84"
packet = OLD / "public-packet-v1"
assert sha((packet/"PACKET-FILES.json").read_bytes()) == "f52ff76c3b3f32b89742c7a43df0030f96aecb415b38bf52c610bf60d3422f69"
for item in json.loads((packet/"PACKET-FILES.json").read_bytes())["files"]:
    assert sha((packet/item["path"]).read_bytes()) == item["sha256"], item["path"]
assert sha(Path("G:/NexusQualification/authority-review-20261203/orchestration-v03.md").read_bytes()) == "8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7"
assert sha(Path("G:/NexusQualification/authority-review-20261203/RVR_CALR-original.txt").read_bytes()) == "5bcc07269c9c5b47d654d14c553de8ad4ceae1fd7f4e93b0b5086a828e3172eb"
for directory in ("appdata/Temp/opencode", "cache", "temp", "results", "references", "wheels"):
    (ROOT/directory).mkdir(parents=True, exist_ok=True)
assert git("rev-parse", OWNER).decode().strip() == OWNER
assert git("rev-parse", PRODUCT).decode().strip() == PRODUCT
owner_paths = [
    "docs/web-control-centre/bulk-profile-import-ui-cross-route-handoff.md",
    "docs/web-control-centre/bulk-profile-import-ui-u07-handoff.md",
    *["docs/web-control-centre/evidence/bulk-profile-import-ui-cross-route-v1/"+x
      for x in ("REPLAY.md", "custody.json", "replay-manifest.json", "production.diff")]]
refs = {}
for path in owner_paths:
    b = git("show", f"{OWNER}:{path}")
    (ROOT/"references"/Path(path).name).write_bytes(b)
    refs[path] = sha(b)
manifest = json.loads((FIXED/"source-manifest.json").read_bytes())
assert len(manifest) == 3403
tree = {}
for line in git("ls-tree", "-r", "-z", PRODUCT).split(b"\0"):
    if line:
        meta, path = line.split(b"\t", 1)
        mode, kind, blob = meta.decode().split()
        assert kind == "blob"
        tree[path.decode()] = blob
assert tree == {x["path"]:x["blob"] for x in manifest}
archive = (FIXED/"source.zip").read_bytes()
assert sha(archive) == "6fa25b3894e3d2ef05871b77720b4e46f5165b3f27fa089166908d662fc634b5"
wheel_path = next((FIXED/"wheels").glob("*.whl"))
wheel = wheel_path.read_bytes()
assert sha(wheel) == "3e84eae6c771e953b1a279354fec3888f9f1a272149452b6c18df09441bd8d62"
with zipfile.ZipFile(io.BytesIO(archive)) as z:
    names = {n for n in z.namelist() if not n.endswith("/")}
    assert names == set(tree)
    for item in manifest:
        b = z.read(item["path"])
        assert sha(b) == item["sha256"]
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest() == item["blob"]
        assert (FIXED/"raw"/item["path"]).read_bytes() == b
assert not (ROOT/"raw").exists() and not (ROOT/"installed").exists()
shutil.copytree(FIXED/"raw", ROOT/"raw")
shutil.copytree(FIXED/"installed", ROOT/"installed")
(ROOT/"source.zip").write_bytes(archive)
(ROOT/"wheels"/wheel_path.name).write_bytes(wheel)
shutil.copy2(FIXED/"source-manifest.json", ROOT/"source-manifest.json")
shutil.copy2(FIXED/"custody.json", ROOT/"artifact-custody-original.json")
(ROOT/"FREEZE.md").write_bytes(freeze)
for name, expected in {
    "evaluator.py":"72a513d042e77466098a5afe4a082368a240b4da738d44a5ff72557b1267acfa",
    "review_driver.py":"78d9be4d659bc8e5434913b62afd9aa3d1056241877a1c3163bd3a20d5022216"}.items():
    b = (OLD/name).read_bytes()
    assert sha(b) == expected
    ast.parse(b)
    (ROOT/name).write_bytes(b)
framework = {}
for name in ("management_diagnostics_browser.py", "management_control_browser.py", "management_browser_smoke.py"):
    b = (ROOT/"raw/scripts"/name).read_bytes()
    assert b == (OLD/"raw/scripts"/name).read_bytes(), name
    framework[name] = sha(b)
dump("source-pins-private.json", {
    "owner":OWNER,"product":PRODUCT,"owner_tree":git("rev-parse", OWNER+"^{tree}").decode().strip(),
    "product_tree":git("rev-parse", PRODUCT+"^{tree}").decode().strip(),
    "current_owner_branch":git("rev-parse", "work/bulk-profile-import-ui-v1").decode().strip(),
    "references":refs,"framework":framework,"python":sys.version,
    "custody":"LOCAL_ONLY; exact Git objects and sealed supplied artifacts; no fresh remote readback",
    "original_packet_manifest_sha256":sha((packet/"PACKET-FILES.json").read_bytes())})
print("Acquired exact source3403, sealed wheel/install and unchanged original driver/evaluator/framework; no application execution.")
