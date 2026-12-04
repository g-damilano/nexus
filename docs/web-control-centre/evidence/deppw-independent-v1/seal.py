"""Static proof/source capsule custody and ZIP readback, no restart execution."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
OWNER = "2df2b4a800567248a47516622a2d36ce7b4a9dce"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

custody = json.loads((ROOT/"custody.json").read_text())
for path,pin in custody["files"].items():
    assert sha((ROOT/"input"/path).read_bytes()) == pin["sha256"]
assert sha((ROOT/"custody.json").read_bytes()) == json.loads((ROOT/"pure-plan.json").read_text())["custody_sha256"]
def tree(commit):
    return git("ls-tree","-r",commit,"src/nexus")
assert tree(OWNER) == tree("8057b732e923cee7fc2ea3dab1f26024e53ceefb")
capsules = {}
for path in ("src/nexus/management/accounts.py","src/nexus/management/bootstrap.py"):
    raw = git("cat-file","blob",OWNER+":"+path)
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(raw)
    capsules[path] = {"sha256":sha(raw),"bytes":len(raw)}
prior_path = Path("G:/NexusQualification/logh-independent-v1/logh-independent-v1-driver-evidence-accept-scoped.zip")
assert sha(prior_path.read_bytes()) == "8af3877a918f45aabd5dbea3ed3b30309a3f1b5106a697ddc79aa1c5b80c1b88"
proof = json.loads((ROOT/"pure-results.json").read_text())
expected = json.loads((ROOT/"input/docs/web-control-centre/evidence/state-restart-windows-v1/controls-v2.json").read_text())
assert proof["proof"] == expected["proof"]
assert proof["passed"] == 29 and proof["process_or_network_events"] == []
assert {row["label"] for row in proof["controls"] if row["expected_allowed"]} == set(expected["allowed_controls"])
assert {row["label"] for row in proof["controls"] if not row["expected_allowed"]} == set(expected["rejected_controls"])
review_custody = {
    "original_custody_sha256":sha((ROOT/"custody.json").read_bytes()),
    "full94_identical_to_installed_source8057":True,"source_capsules":capsules,
    "independent_pure_proof_and_all_labels_match_producer":True,
    "prior_logh_packet_readback_unchanged":str(prior_path),
    "optional_stdlib_reads":"virtualenv Lib/subprocess.py absent for two slices; no alternate read/retry",
    "restart_host_test_build_install_execution":"NONE; only wrapper pure29 executed",
}
(ROOT/"review-custody.json").write_text(json.dumps(review_custody,indent=2))
files = ["REVIEW.md","recover.py","run-pure.py","seal.py","custody.json",
    "review-custody.json","pure-plan.json","pure-execution.json","pure-results.json"]
files += ["input/"+path for path in custody["files"] if "state-restart-windows" in path]
files += ["input/"+path for path in capsules]
manifest = {name:{"sha256":sha((ROOT/name).read_bytes()),"bytes":(ROOT/name).stat().st_size} for name in files}
(ROOT/"SHA256-MANIFEST.json").write_text(json.dumps(manifest,indent=2))
files.append("SHA256-MANIFEST.json")
archive = ROOT/"deppw-independent-v1-accept-scoped.zip"
with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as output:
    for name in sorted(files):
        info = zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.compress_type = zipfile.ZIP_DEFLATED
        output.writestr(info,(ROOT/name).read_bytes())
with zipfile.ZipFile(archive) as readback:
    sealed = json.loads(readback.read("SHA256-MANIFEST.json"))
    assert set(readback.namelist()) == set(sealed)|{"SHA256-MANIFEST.json"}
    for name,pin in sealed.items():
        raw = readback.read(name)
        assert sha(raw) == pin["sha256"] and len(raw) == pin["bytes"]
digest = sha(archive.read_bytes())
(ROOT/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n")
print(json.dumps({"recommendation":"ACCEPT_SCOPED producer restart evidence-reviewed; independent pure29 PASS",
    "zip":str(archive),"sha256":digest,"pinned_files_readback_verified":len(sealed),
    "actual_independent_restart_execution":"NONE","v1_failure_preserved":True},indent=2))
