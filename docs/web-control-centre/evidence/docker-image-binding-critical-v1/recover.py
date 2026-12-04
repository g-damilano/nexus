"""Exact immutable six-file native bundle and public evidence; no Git index reads."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
BASE = "b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3"
CANDIDATE = "0fbb1bb09a436e6403b3fa7782e77e661afe54bd"
sha = lambda data:hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

def blob(commit,path):
    return git("cat-file","blob",commit+":"+path)

bundle_specs = {
    "Start-NexusManagementCandidate.ps1":(CANDIDATE,"scripts/Start-NexusManagementCandidate.ps1"),
    "Manage-NexusManagementCandidate.ps1":(CANDIDATE,"scripts/Manage-NexusManagementCandidate.ps1"),
    "management_launch_candidate_offline.ps1":(BASE,"tests/management_launch_candidate_offline.ps1"),
    "management_owned_candidate_offline.ps1":(BASE,"tests/management_owned_candidate_offline.ps1"),
    "management_image_binding_offline.ps1":(CANDIDATE,"tests/management_image_binding_offline.ps1"),
    "baseline-core.ps1":(BASE,"scripts/Start-NexusManagementCandidate.ps1"),
}
manifest = {}
for name,(commit,path) in bundle_specs.items():
    raw = blob(commit,path)
    assert b"\r" not in raw
    dest = ROOT/"bundle"/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(raw)
    manifest[name] = {"commit":commit,"path":path,"sha256":sha(raw),"bytes":len(raw)}
assert manifest["Start-NexusManagementCandidate.ps1"]["sha256"] == "f8ca6b5406d3c32d845239b8dadcbe14cef757bf0b0aac698b6f452e1f898846"
assert manifest["Manage-NexusManagementCandidate.ps1"]["sha256"] == "86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691"
assert manifest["management_image_binding_offline.ps1"]["sha256"] == "991b3a74a7b1ba9909c81253abdddff9e9e443f54aa7ee9ebb2cca751edff8bf"
assert manifest["baseline-core.ps1"]["sha256"] == "1f0032df723aee895b5bf1eb293fc773071bd36ec89c231366096d7d1e037bee"
old = (ROOT/"bundle/baseline-core.ps1").read_bytes()
changes = [
    (b"Qualified only for the explicit local image below, Linux/amd64 and G: storage.",
     b"Qualified only for the two explicit local images below, Linux/amd64 and G: storage."),
    (b"elseif ($ImageId -cne 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f') {",
     b"elseif ($ImageId -isnot [string] -or\n"
     b"        ($ImageId -cne 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f' -and\n"
     b"         $ImageId -cne 'sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1')) {"),
]
new = old
for before,after in changes:
    assert new.count(before) == 1
    new = new.replace(before,after)
assert new == (ROOT/"bundle/Start-NexusManagementCandidate.ps1").read_bytes()
assert blob(BASE,"scripts/Manage-NexusManagementCandidate.ps1") == (ROOT/"bundle/Manage-NexusManagementCandidate.ps1").read_bytes()
diff = git("diff-tree","--no-commit-id","--name-status","-r",BASE,CANDIDATE).decode().splitlines()
paths = [line.split("\t")[1] for line in diff if line.split("\t")[1].startswith("docs/")]
paths += ["AGENTS.md","docs/web-control-centre/OPENCODE-HANDOFF.md","docs/web-control-centre/OPENCODE-GOAL.txt"]
evidence = {}
for path in paths:
    raw = blob(CANDIDATE,path)
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(raw)
    evidence[path] = {"sha256":sha(raw),"bytes":len(raw)}
assert git("ls-tree","-r",BASE,"src/nexus") == git("ls-tree","-r",CANDIDATE,"src/nexus")
(ROOT/"core.diff").write_bytes(git("diff","--no-ext-diff","--no-textconv",BASE,CANDIDATE,"--","scripts/Start-NexusManagementCandidate.ps1"))
(ROOT/"frozen-inputs.json").write_text(json.dumps({
    "candidate":CANDIDATE,"base":BASE,"exact_commit_diff":diff,"bundle":manifest,
    "two_exact_count_one_production_byte_replacements_verified":True,
    "manager_byte_unchanged":True,"packaged_production_tree_unchanged":True,
    "evidence":evidence,"git_index_used_or_changed":False,
},indent=2))
print(json.dumps({"bundle":manifest,"production_delta":"two exact frozen replacements; manager unchanged"},indent=2))
