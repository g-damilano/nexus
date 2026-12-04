"""Immutable candidate4/source/installed custody and original guard recovery."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
RUNTIME = Path("G:/NexusQualification/management-events-ui-runtime")
APP = "add542a888442340129d97cbb7ed1f68d2d347d9"
RECEIPT = "6c247aae37fa21d6d65b52d73c42017edc6e3f7f"
sha = lambda b: hashlib.sha256(b).hexdigest()
def git(*args):
    return subprocess.check_output(["git", "-C", "G:/NexusQualification/ux-stage07-v1", "-c",
        "safe.directory=G:/NexusQualification/ux-stage07-v1", *args], stderr=subprocess.PIPE)
def put(name, raw):
    p = ROOT / name
    assert not p.exists(), name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)

phase = sys.argv[1]
assert phase in ("before", "after")
assert sha((BASE / "source-freeze.json").read_bytes()) == "d5776325cd9e8eaec80cfb79034e224cefc288864083591ca11ef52b3a128815"
assert sha((BASE / "events-ui-prereq-v1.zip").read_bytes()) == "3088d283fea3e41a82e7b17ea3507027feb4920b71858f19b6017c93397de86a"
manifest_raw = git("show", RECEIPT + ":docs/web-control-centre/evidence/management-events-ui-v1/source-manifest-candidate4.json")
manifest = json.loads(manifest_raw)
package_manifest_sha = sha(json.dumps(manifest["raw_LF_package_sha256"], sort_keys=True,
                                     separators=(",", ":")).encode())
assert package_manifest_sha == "9fed849713c17ee0e7c4561d1c6931259e52d68ae9a3c92c42bca269c037e8ad"
proof_raw = (RUNTIME / "candidate4-source-blob-proof.json").read_bytes()
assert sha(proof_raw) == "a36b30295e96cc61c9412ed5195da2a9ae1d054dd1d352ee11539d82a9ad5df1"
proof = json.loads(proof_raw)
rows = proof if type(proof) is list else [
    dict(path=p, blob=r["git_blob"], sha256=r["sha256"]) for p, r in proof["files"].items()]
tree = {}
for record in git("ls-tree", "-rz", APP).split(b"\0"):
    if record:
        header, path = record.split(b"\t")
        assert header.decode().split()[1] == "blob"
        tree[path.decode()] = header.decode().split()[2]
assert len(rows) == len(tree) == 2944
assert {r["path"]: r["blob"] for r in rows} == tree
source = RUNTIME / "candidate4-source"
assert {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()} == set(tree)
for row in rows:
    raw = (source / row["path"]).read_bytes()
    assert sha(raw) == row["sha256"]
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["blob"]
wheel = RUNTIME / "candidate4-artifacts/nexus_router-0.1.0-py3-none-any.whl"
assert sha(wheel.read_bytes()) == "d25902c91ec0e62f2cad9a48c63e8dabd66714d4814f04a39c270ede4a9093cd"
with zipfile.ZipFile(wheel) as z:
    names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
    assert len(names) == 93
    hashes = {}
    for n in names:
        raw = z.read(n)
        assert raw == (source / "src" / n).read_bytes() == (source / n).read_bytes()
        assert raw == (RUNTIME / "candidate4-installed" / n).read_bytes()
        assert sha(raw) == manifest["raw_LF_package_sha256"][n]
        hashes[n] = sha(raw)
    ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
    raw = z.read(ep)
    assert raw == (RUNTIME / "candidate4-installed" / ep).read_bytes()
    entries = dict(l.split(" = ", 1) for l in raw.decode().splitlines() if " = " in l)
    assert entries == manifest["all5_console_entries"] and len(entries) == 5
old = json.loads(Path("G:/NexusQualification/events-core-independent-v1/candidate2/custody-before.json").read_bytes())
changed = {n for n in hashes if hashes[n] != old["package_sha256"][n]}
assert changed == {"nexus/management/static/app.js", "nexus/management/static/index.html", "nexus/management/static/style.css"}
scripts = ("management_browser_smoke.py", "management_control_browser.py",
           "management_diagnostics_browser.py", "management_composition_browser.py",
           "management_ux_oracles.py", "management_events_ui_browser.py")
helper_hashes = {}
for name in scripts:
    raw = git("show", APP + ":scripts/" + name)
    if phase == "before":
        put("qualified/scripts/" + name, raw)
    assert (ROOT / "qualified/scripts" / name).read_bytes() == raw
    helper_hashes[name] = sha(raw)
guard = git("show", APP + ":scripts/safe_pytest.py")
assert guard == (BASE / "frozen/scripts/safe_pytest.py").read_bytes()
helper = git("show", APP + ":scripts/egress_diagnostic_test_cleanup.py")
assert helper == Path("G:/NexusQualification/events-core-independent-v1/candidate2-followup/frozen/scripts/egress_diagnostic_test_cleanup.py").read_bytes()
record = dict(application=APP, receipt=RECEIPT, raw2944_paths_blobs_and_no_extras=True,
              package_sha256=hashes, wheel_sha256=sha(wheel.read_bytes()), console_entries=entries,
              package_manifest_sha256=package_manifest_sha, source_proof_sha256=sha(proof_raw),
              backend90_unchanged_from_core2=True, helper_sha256=helper_hashes,
              original_safe_pytest_sha256=sha(guard), unchanged_child_cleanup_sha256=sha(helper))
if phase == "before":
    for name in ("oracles.py", "test_oracles.py", "ORACLE-FREEZE.md"):
        put(name, (BASE / name).read_bytes())
    for name in ("app.js", "index.html", "style.css"):
        put("frozen/" + name, (source / "src/nexus/management/static" / name).read_bytes())
    put("frozen/handoff.md", git("show", RECEIPT + ":docs/web-control-centre/management-events-ui-early-handoff-v1.md"))
else:
    assert record == json.loads((ROOT / "custody-before.json").read_bytes())
put("custody-" + phase + ".json", (json.dumps(record, indent=2) + "\n").encode())
print(sha((ROOT / ("custody-" + phase + ".json")).read_bytes()))
