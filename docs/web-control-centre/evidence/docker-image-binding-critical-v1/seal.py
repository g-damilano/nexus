"""Seal after first critical counterexample; custody only, no further native run."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3"
CANDIDATE = "0fbb1bb09a436e6403b3fa7782e77e661afe54bd"
digest = lambda data:sha256(data).hexdigest()
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
for name,pin in frozen["bundle"].items():
    assert digest((ROOT/"bundle"/name).read_bytes()) == pin["sha256"]
for path,pin in frozen["evidence"].items():
    assert digest((ROOT/"input"/path).read_bytes()) == pin["sha256"]
def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)
def tree(commit,prefix):
    return {line.split("\t")[1][len(prefix)+1:]:line.split()[2]
        for line in git("ls-tree","-r",commit,prefix).decode().splitlines()}
base,current,mirror = tree(BASE,"src/nexus"),tree(CANDIDATE,"src/nexus"),tree(CANDIDATE,"nexus")
assert len(current) == 94 and base == current == mirror
assert digest((ROOT/"frozen-inputs.json").read_bytes()) == json.loads((ROOT/"native-plan.json").read_text())["frozen_inputs_sha256"]
native = json.loads((ROOT/"native-results.json").read_text())
probe = json.loads((ROOT/"exactness-results.json").read_text())
assert native["status"] == "PASS_NATIVE32"
assert probe["native_exit_code"] == 1 and probe["stderr_empty"]
assert probe["facts"]["canonical_positive"] is True
assert probe["facts"]["ordinal_equal"] is False
assert probe["facts"]["powershell_case_sensitive_equal"] is True
assert probe["facts"]["actual_outcome"] == "PLAN_ONLY"
assert probe["facts"]["returned_image_is_variant"] is True
source_pin = json.loads((ROOT/"input/docs/web-control-centre/evidence/docker-image-binding-v1/candidate-final-manifest.json").read_text())
for name,pin in frozen["bundle"].items():
    if name != "baseline-core.ps1":
        assert source_pin["files"][pin["path"]]["sha256"] == pin["sha256"]
(ROOT/"custody.json").write_text(json.dumps({
    "candidate":CANDIDATE,"base":BASE,"frozen_inputs_unchanged_after_all_execution":True,
    "all94_packaged_members_unchanged_exact_root_mirrors":True,
    "native32_source_and_harness_match_producer_final":True,
    "production_delta":"two exact byte replacements; manager unchanged; native12 other extents equal",
    "critical_first_counterexample":"trailing_u0000 rejected by ordinal equality but accepted as PLAN_ONLY",
    "post_counterexample_native_docker_source_repair":"NOT_RUN",
    "live_resource_gate":"NOT_RELEASED",
    "git_index_used_or_changed":False,
},indent=2))
files = ["REVIEW.md","recover.py","run-native.py","run-exactness.py","exactness-probe.ps1",
    "seal.py","frozen-inputs.json","custody.json","core.diff","native-plan.json",
    "native-results.json","exactness-plan.json","exactness-results.json"]
files += ["bundle/"+name for name in frozen["bundle"]]
files += ["input/"+path for path in frozen["evidence"] if "docker-image-binding" in path]
manifest = {name:{"sha256":digest((ROOT/name).read_bytes()),"bytes":(ROOT/name).stat().st_size} for name in files}
(ROOT/"SHA256-MANIFEST.json").write_text(json.dumps(manifest,indent=2))
files.append("SHA256-MANIFEST.json")
archive = ROOT/"docker-image-binding-independent-v1-critical-hold.zip"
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
        assert digest(raw) == pin["sha256"] and len(raw) == pin["bytes"]
value = digest(archive.read_bytes())
(ROOT/(archive.name+".sha256")).write_text(value+"  "+archive.name+"\n")
print(json.dumps({"disposition":"HOLD_SOURCE / LIVE_HOLD",
    "native32":"PASS retained","critical_counterexample":"trailing_u0000 string accepted as PLAN_ONLY",
    "zip":str(archive),"sha256":value,"pinned_files_readback_verified":len(sealed),
    "post_counterexample_native_execution":"NONE"},indent=2))
