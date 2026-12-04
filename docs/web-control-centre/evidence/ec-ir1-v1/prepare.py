"""Immutable A07candidate2 source/package/guard custody, no product imports."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
RUNTIME = Path("G:/NexusQualification/management-events-core-runtime")
APP = "954098bcf491e68b70cab5493152608186e69a1d"
HANDOFF = "efff91e65fb5bb68ea2dbe70d15512863c1be515"
sha = lambda b: hashlib.sha256(b).hexdigest()
def git(*args):
    return subprocess.check_output(["git", "-C", "G:/NexusQualification/ux-stage07-v1", "-c",
        "safe.directory=G:/NexusQualification/ux-stage07-v1", *args], stderr=subprocess.PIPE)
def put(name, raw):
    path = ROOT / name
    assert not path.exists(), name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)

phase = sys.argv[1]
assert phase in ("before", "after")
parent_raw = git("show", HANDOFF + ":docs/web-control-centre/evidence/management-events-core-v1/candidate2-custody.json")
parent = json.loads(parent_raw)
proof_raw = Path(parent["source_proof"]).read_bytes()
assert sha(proof_raw) == "182cf6c9f756932e7a9e8252dfa3e8b95f6715559757c5b7cacbd03a49622d76"
proof_object = json.loads(proof_raw)
assert proof_object["source_commit"] == APP
proof = [dict(path=path, blob=row["git_blob"], sha256=row["sha256"])
         for path, row in proof_object["files"].items()]
source = Path(parent["source"])
tree = {}
for part in git("ls-tree", "-rz", APP).split(b"\0"):
    if part:
        header, name = part.split(b"\t")
        assert header.decode().split()[1] == "blob"
        tree[name.decode()] = header.decode().split()[2]
assert len(proof) == len(tree) == 2763
assert {r["path"]: r["blob"] for r in proof} == tree
assert {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()} == set(tree)
for row in proof:
    raw = (source / row["path"]).read_bytes()
    assert sha(raw) == row["sha256"]
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["blob"]
wheel = Path(parent["wheel"])
assert sha(wheel.read_bytes()) == "207c0bd074930c469d854251dd5f6915e5792b8ae3c14addf165a6de49bf0348"
with zipfile.ZipFile(wheel) as z:
    names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
    assert len(names) == 93
    for n in names:
        raw = z.read(n)
        assert raw == (source / "src" / n).read_bytes() == (source / n).read_bytes()
        assert raw == (Path(parent["installed"]) / n).read_bytes()
        assert raw == (RUNTIME / "candidate2-build-source/src" / n).read_bytes()
        assert sha(raw) == parent["package_sha256"][n]
    ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
    raw = z.read(ep)
    assert raw == (Path(parent["installed"]) / ep).read_bytes()
    entries = dict(l.split(" = ", 1) for l in raw.decode().splitlines() if " = " in l)
    assert entries == parent["all5_console_entries"] and len(entries) == 5
guard = (source / "scripts/safe_pytest.py").read_bytes()
assert guard == (ROOT.parent / "frozen/scripts/safe_pytest.py").read_bytes()
record = dict(application=APP, handoff=HANDOFF, raw2763_exact_paths_and_blobs=True,
              no_source_cache_extras=True, all93_root_source_wheel_install_build_src=True,
              console_entries=entries, package_manifest_sha256=parent["package_manifest_sha256"],
              package_sha256=parent["package_sha256"], wheel_sha256=sha(wheel.read_bytes()),
              source_proof_sha256=sha(proof_raw), original_safe_pytest_sha256=sha(guard))
assert record["package_manifest_sha256"] == "45e0e104bcd40a55b4935e88fb2f7f76af5ef936dc4b7746b6e3fe78ab3a6bd3"
if phase == "before":
    for name in ("src/nexus/management/events.py", "src/nexus/management/server.py",
                 "docs/web-control-centre/management-events-core-contract-v1.md"):
        put("frozen/" + name, git("show", APP + ":" + name))
    put("frozen/candidate2-custody.json", parent_raw)
    put("protocol_requests.py", (ROOT.parent / "frozen/tests/test_management_service_control_http.py").read_bytes())
    put("oracles.py", (ROOT.parent / "oracles.py").read_bytes())
    put("test_oracles.py", (ROOT.parent / "test_oracles.py").read_bytes())
else:
    assert record == json.loads((ROOT / "custody-before.json").read_bytes())
put("custody-" + phase + ".json", (json.dumps(record, indent=2) + "\n").encode())
print(sha((ROOT / ("custody-" + phase + ".json")).read_bytes()))
