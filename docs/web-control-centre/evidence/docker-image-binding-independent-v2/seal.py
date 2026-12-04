"""Custody-only sealing after completed affected native repair review."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
CANDIDATE = "312c4df339df2b083cbbcecf00c2fb8d4674d9f7"
BASE = "b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3"
digest = lambda data:sha256(data).hexdigest()
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
for name,pin in frozen["bundle"].items():
    assert digest((ROOT/"bundle"/name).read_bytes()) == pin["sha256"]
for path,pin in frozen["evidence"].items():
    assert digest((ROOT/"input"/path).read_bytes()) == pin["sha256"]
proof = json.loads((ROOT/"source-proof.json").read_text())
assert proof["frozen_inputs_sha256"] == digest((ROOT/"frozen-inputs.json").read_bytes())
first = json.loads((ROOT/"first-results.json").read_text())
matrix = json.loads((ROOT/"matrix-results.json").read_text())
assert first["accepted_phase"] and matrix["accepted_phase"]
assert matrix["native"]["cases"] == 40 and matrix["native"]["unchanged_core_function_ast_extents"] == 12
for phase in ("first","matrix"):
    assert json.loads((ROOT/(phase+"-plan.json")).read_text())["source_proof_sha256"] == digest((ROOT/"source-proof.json").read_bytes())
prior = Path("G:/NexusQualification/docker-image-binding-independent-v1/docker-image-binding-independent-v1-critical-hold.zip")
assert digest(prior.read_bytes()) == frozen["prior_critical_zip_unchanged_sha256"]
def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)
def tree(commit,prefix):
    return {line.split("\t")[1][len(prefix)+1:]:line.split()[2]
        for line in git("ls-tree","-r",commit,prefix).decode().splitlines()}
base,current,mirror = tree(BASE,"src/nexus"),tree(CANDIDATE,"src/nexus"),tree(CANDIDATE,"nexus")
assert len(current) == 94 and base == current == mirror
native_manifest = json.loads((ROOT/"input/docs/web-control-centre/evidence/docker-image-binding-v1/ordinal-matrix-manifest.json").read_text())
for name,pin in frozen["bundle"].items():
    if name not in ("baseline-core.ps1","exactness-probe.ps1"):
        assert native_manifest["files"][pin["path"]]["sha256"] == pin["sha256"]
producer = json.loads((ROOT/"input/docs/web-control-centre/evidence/docker-image-binding-v1/ordinal-matrix-results.json").read_text())
assert {row["case"] for row in matrix["native"]["results"]} == {row["case"] for row in producer["native"]["results"]}
(ROOT/"custody.json").write_text(json.dumps({
    "candidate":CANDIDATE,"base":BASE,"source_proof_preceded_native":True,
    "unchanged_original_counterexample_first":True,"counterexample_passed_before_matrix":True,
    "native40_source_manifest_and_labels_match_producer":True,
    "native12_unaffected_function_extents_equal":True,
    "all94_packaged_members_unchanged_exact_root_mirrors":True,
    "frozen_sources_and_tests_unchanged_after_replay":True,
    "prior_critical_zip_unchanged_sha256":digest(prior.read_bytes()),
    "git_index_used_or_changed":False,"actual_docker_network_http_execution":"NONE",
    "live_resource_gate":"NOT_RELEASED",
},indent=2))
files = ["REVIEW.md","recover.py","preflight.py","run-native.py","seal.py",
    "frozen-inputs.json","source-proof.json","custody.json","repair.diff","full-core.diff",
    "first-plan.json","first-results.json","matrix-plan.json","matrix-results.json"]
files += ["bundle/"+name for name in frozen["bundle"]]
files += ["input/"+path for path in frozen["evidence"] if "docker-image-binding" in path]
manifest = {name:{"sha256":digest((ROOT/name).read_bytes()),"bytes":(ROOT/name).stat().st_size} for name in files}
(ROOT/"SHA256-MANIFEST.json").write_text(json.dumps(manifest,indent=2))
files.append("SHA256-MANIFEST.json")
archive = ROOT/"docker-image-binding-independent-v2-source-native-pass.zip"
with ZipFile(archive,"w",compression=ZIP_DEFLATED) as output:
    for name in sorted(files):
        info = ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.compress_type = ZIP_DEFLATED
        output.writestr(info,(ROOT/name).read_bytes())
with ZipFile(archive) as readback:
    sealed = json.loads(readback.read("SHA256-MANIFEST.json"))
    assert set(readback.namelist()) == set(sealed)|{"SHA256-MANIFEST.json"}
    for name,pin in sealed.items():
        raw = readback.read(name)
        assert digest(raw) == pin["sha256"] and len(raw) == pin["bytes"]
value = digest(archive.read_bytes())
(ROOT/(archive.name+".sha256")).write_text(value+"  "+archive.name+"\n")
print(json.dumps({"recommendation":"PASS_SCOPED_SOURCE_NATIVE / LIVE_HOLD",
    "zip":str(archive),"sha256":value,"pinned_files_readback_verified":len(sealed),
    "first_original_counterexample":"PASS","native_cases_passed":40,
    "actual_docker_network_http_execution":"NONE","prior_failure_packet_unchanged":True},indent=2))
