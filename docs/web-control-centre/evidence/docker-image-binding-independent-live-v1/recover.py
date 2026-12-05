"""Immutable PUBLIC live-driver/evidence custody; no recovered recipe execution."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
SOURCE = "312c4df339df2b083cbbcecf00c2fb8d4674d9f7"
FROZEN = "a384946ee1e80544ee38c91cbbd18c72c3b0314a"
FINAL = "e8ad8f7fee8850f39ff58d9ce9505d2c9230a64a"
digest = lambda data:sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

prefix = "docs/web-control-centre/evidence/docker-image-binding-v1/"
paths = [prefix+name for name in ("docker_replay.py","live-contract.md",
    "live-execution-manifest.json","live-manifest.json","live-parent-release.json",
    "live-results.json","live-source-inspection.json","live_native_plan.ps1")]
paths += ["docs/web-control-centre/docker-image-binding-contract-v1.md",
          "docs/web-control-centre/docker-image-binding-receipt-v1.md"]
files = {}
for path in paths:
    raw = git("cat-file","blob",FINAL+":"+path)
    dest = ROOT/"input"/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(raw)
    files[path] = {"sha256":digest(raw),"bytes":len(raw),
        "git_blob":git("rev-parse",FINAL+":"+path).decode().strip()}
recipe = prefix+"docker_replay.py"
assert files[recipe]["sha256"] == "3e98f771670f619f12e8b3aa459ae5007b7d689a48582230d345be70e7e9faf1"
assert git("cat-file","blob",FROZEN+":"+recipe) == (ROOT/"input"/recipe).read_bytes()
pin_paths = ["scripts/Start-NexusManagementCandidate.ps1",
    "scripts/Manage-NexusManagementCandidate.ps1","tests/management_image_binding_offline.ps1"]
pins = {}
for path in pin_paths:
    raw = git("cat-file","blob",SOURCE+":"+path)
    assert raw == git("cat-file","blob",FINAL+":"+path)
    pins[path] = digest(raw)
assert pins[pin_paths[0]] == "8bcd0865fd7d11d8f4d6eb17d3fe98d14ca9e28865dc3095dc219654382c5023"
assert pins[pin_paths[1]] == "86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691"
source_diff = git("diff-tree","--no-commit-id","--name-status","-r",SOURCE,FINAL).decode().splitlines()
assert all(line.split("\t")[1].startswith("docs/") for line in source_diff)
prior = Path("G:/NexusQualification/docker-image-binding-independent-v2/docker-image-binding-independent-v2-source-native-pass.zip")
assert digest(prior.read_bytes()) == "ef0df8d04d3524ce6ed804d781ff62dc8e2c070b22f7819c149e778be26d6fe0"
(ROOT/"custody.json").write_text(json.dumps({
    "accepted_source":SOURCE,"frozen_recipe":FROZEN,"final_evidence":FINAL,
    "source_to_final_diff":source_diff,
    "frozen_to_final_diff":git("diff-tree","--no-commit-id","--name-status","-r",FROZEN,FINAL).decode().splitlines(),
    "source_guard_manager_native40_test_byte_unchanged":True,
    "recipe_byte_unchanged_since_freeze":True,"unchanged_source_pins":pins,"files":files,
    "prior_source_native_packet_unchanged_sha256":digest(prior.read_bytes()),
    "independent_docker_native_http_host_execution":"NONE; immutable public Git reads only",
},indent=2))
print(json.dumps({"files":files,"source_tests_unchanged":True,"recipe_unchanged":True},indent=2))
