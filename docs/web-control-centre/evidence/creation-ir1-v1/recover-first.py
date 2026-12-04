"""Allowlisted source-only recovery after independent requirements freeze."""
import difflib
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
PRODUCER = Path("G:/NexusQualification/creation-report-boundary-private-v1")
COMMIT = "09fcd05bd0e43c68466e90b457f490c8ab7861c3"
REPO = "G:/NexusQualification/ux-stage07-v1"
sha = lambda b: hashlib.sha256(b).hexdigest()
def git(*args):
    return subprocess.check_output(["git", "-C", REPO, "-c", "safe.directory=" + REPO, *args], stderr=subprocess.PIPE)
def put(name, raw):
    path = ROOT / name
    assert not path.exists(), name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)

assert (ROOT / "requirements-freeze.json").is_file()
gui = json.loads((PRODUCER / "freeze-gui-v1.json").read_bytes())
pure = json.loads((PRODUCER / "freeze-pure-v1.json").read_bytes())
assert gui["package"]["source"] == pure["package"]["source"]
earlier = git("rev-parse", "--verify", "38b7b^{commit}").decode().strip()
assert sha(Path(gui["package"]["archive"]).read_bytes()) == "f5a9960c55f84a046df7cd492319c2da5987be7b5a136885bba140a4365a2001"
hashes = {}
assert len(gui["package"]["source"]) == 13
for name, record in gui["package"]["source"].items():
    raw = (Path(gui["package"]["directory"]) / name).read_bytes()
    assert sha(raw) == record["sha256"]
    assert raw == git("show", COMMIT + ":" + record["path"])
    assert raw == git("show", earlier + ":" + record["path"])
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == record["blob"]
    dest = "input/package/Create Nexus/" + name
    put(dest, raw)
    hashes[dest] = record
manifest_raw = (Path(gui["package"]["directory"]) / "source-manifest.json").read_bytes()
assert sha(manifest_raw) == gui["package"]["manifest_sha256"]
put("input/package/Create Nexus/source-manifest.json", manifest_raw)
for path, record in gui["source_tests"].items():
    raw = git("show", COMMIT + ":" + path)
    assert sha(raw) == record["sha256"]
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == record["blob"]
    put("input/" + path, raw)
    hashes["input/" + path] = record
versioned = (ROOT / "input/tests/creation_candidate_gui_broader_events_v2.ps1").read_bytes()
old = (ROOT / "input/tests/creation_candidate_gui_broader.ps1").read_bytes()
external_versioned_alias = (PRODUCER / "raw-gui-v1/repaired/creation_candidate_gui_broader.ps1").read_bytes()
external_observer = (PRODUCER / "raw-gui-v1/tests/creation_emergency_replay.ps1").read_bytes()
assert versioned == external_versioned_alias
assert external_observer == (ROOT / "input/tests/creation_emergency_replay.ps1").read_bytes()
diff = list(difflib.unified_diff(old.decode().splitlines(True), versioned.decode().splitlines(True),
                               fromfile="original/ad253", tofile="versioned/e83f"))
removed = [line[1:] for line in diff if line.startswith("-") and not line.startswith("---")]
added = [line[1:] for line in diff if line.startswith("+") and not line.startswith("+++")]
assert len(removed) == len(added) == 1
assert "Get-Content" in removed[0] and "[IO.File]::ReadAllLines" in added[0]
assert "| Where-Object" in removed[0] and "| Where-Object" in added[0]
assert versioned.count(added[0].encode()) == 1
assert versioned.replace(added[0].encode(), removed[0].encode()) == old
put("approved-test.diff", "".join(diff).encode())
# Byte-identical legacy leaf alias, not a changed evaluator or production source.
put("replay/tests/creation_candidate_gui_broader.ps1", versioned)
put("replay/tests/creation_emergency_replay.ps1", external_observer)
for name, record in gui["package"]["source"].items():
    put("replay/package/Create Nexus/" + name, (ROOT / "input/package/Create Nexus" / name).read_bytes())
put("replay/package/Create Nexus/source-manifest.json", manifest_raw)
receipt_path = "docs/web-control-centre/graphical-creation-report-boundary-repair-v1.md"
put("frozen/producer-receipt.md", git("show", COMMIT + ":" + receipt_path))
put("custody-before.json", (json.dumps(dict(
    commit=COMMIT, required_source=earlier, production_payloads=13,
    production_identical_at_required_source=True,
    zip_sha256="f5a9960c55f84a046df7cd492319c2da5987be7b5a136885bba140a4365a2001",
    source_manifest_sha256=sha(manifest_raw), sources=hashes,
    versioned_alias_byte_identical=True, observer_unchanged=True,
    approved_diff_exactly_one_line=True, reverse_original_sha256=sha(old),
    no_producer_outputs_state_binary_or_cache_copied=True), indent=2) + "\n").encode())
print("13 source payloads / four test sources / exact alias and observer recovered; no execution")
