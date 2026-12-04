"""Immutable ordinal repair capsule; never uses owner/parent Git index."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3"
PREVIOUS = "0fbb1bb09a436e6403b3fa7782e77e661afe54bd"
CANDIDATE = "312c4df339df2b083cbbcecf00c2fb8d4674d9f7"
digest = lambda data:sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

def blob(commit,path):
    return git("cat-file","blob",commit+":"+path)

prior = Path("G:/NexusQualification/docker-image-binding-independent-v1/docker-image-binding-independent-v1-critical-hold.zip")
assert digest(prior.read_bytes()) == "df7e8b6634bc4f8cf7446fe4ee2e2741f46b88658d6715f806fcb32abcdcd385"
specs = {
    "Start-NexusManagementCandidate.ps1":(CANDIDATE,"scripts/Start-NexusManagementCandidate.ps1"),
    "Manage-NexusManagementCandidate.ps1":(CANDIDATE,"scripts/Manage-NexusManagementCandidate.ps1"),
    "baseline-core.ps1":(BASE,"scripts/Start-NexusManagementCandidate.ps1"),
    "management_launch_candidate_offline.ps1":(BASE,"tests/management_launch_candidate_offline.ps1"),
    "management_owned_candidate_offline.ps1":(BASE,"tests/management_owned_candidate_offline.ps1"),
    "management_image_binding_offline.ps1":(CANDIDATE,"tests/management_image_binding_offline.ps1"),
}
manifest = {}
for name,(commit,path) in specs.items():
    raw = blob(commit,path)
    assert b"\r" not in raw
    destination = ROOT/"bundle"/name
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(raw)
    manifest[name] = {"commit":commit,"path":path,"sha256":digest(raw),"bytes":len(raw)}
assert manifest["Start-NexusManagementCandidate.ps1"]["sha256"] == "8bcd0865fd7d11d8f4d6eb17d3fe98d14ca9e28865dc3095dc219654382c5023"
assert manifest["Manage-NexusManagementCandidate.ps1"]["sha256"] == "86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691"
assert blob(BASE,"scripts/Manage-NexusManagementCandidate.ps1") == (ROOT/"bundle/Manage-NexusManagementCandidate.ps1").read_bytes()
# Copy EXACT original independent evaluator, without source/oracle edits.
probe = Path("G:/NexusQualification/docker-image-binding-independent-v1/exactness-probe.ps1").read_bytes()
(ROOT/"bundle/exactness-probe.ps1").write_bytes(probe)
manifest["exactness-probe.ps1"] = {"origin":"original independent v1 evaluator",
    "sha256":digest(probe),"bytes":len(probe),"unchanged":True}
changed = git("diff-tree","--no-commit-id","--name-status","-r",PREVIOUS,CANDIDATE).decode().splitlines()
paths = [line.split("\t")[1] for line in git("diff-tree","--no-commit-id","--name-status","-r",BASE,CANDIDATE).decode().splitlines()
    if line.split("\t")[1].startswith("docs/")]
evidence = {}
for path in paths:
    raw = blob(CANDIDATE,path)
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(raw)
    evidence[path] = {"sha256":digest(raw),"bytes":len(raw)}
(ROOT/"repair.diff").write_bytes(git("diff","--no-ext-diff","--no-textconv",PREVIOUS,CANDIDATE,"--","scripts/Start-NexusManagementCandidate.ps1","tests/management_image_binding_offline.ps1"))
(ROOT/"full-core.diff").write_bytes(git("diff","--no-ext-diff","--no-textconv",BASE,CANDIDATE,"--","scripts/Start-NexusManagementCandidate.ps1"))
assert git("ls-tree","-r",BASE,"src/nexus") == git("ls-tree","-r",CANDIDATE,"src/nexus")
(ROOT/"frozen-inputs.json").write_text(json.dumps({
    "candidate":CANDIDATE,"base":BASE,"prior_candidate":PREVIOUS,"repair_commit_diff":changed,
    "bundle":manifest,"evidence":evidence,"manager_and_packaged_source_unchanged":True,
    "original_counterexample_evaluator_byte_identical":True,
    "prior_critical_zip_unchanged_sha256":digest(prior.read_bytes()),
    "git_index_used_or_changed":False,
},indent=2))
print(json.dumps({"bundle":manifest,"prior_packet_unchanged":True},indent=2))
