"""Static AST/hash/result cross-checks and immutable Git reads ONLY.

Does not import, compile/execute, inspect-mode run or invoke the recovered recipe.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
FROZEN = "a384946ee1e80544ee38c91cbbd18c72c3b0314a"
FINAL = "e8ad8f7fee8850f39ff58d9ce9505d2c9230a64a"
PREFIX = "docs/web-control-centre/evidence/docker-image-binding-v1/"
digest = lambda data:sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-c",f"safe.directory={REPO}","-c",
        "core.commitGraph=false",*args],cwd=REPO)

def read(name):
    return (ROOT/"input"/(PREFIX+name)).read_bytes()

def document(name):
    return json.loads(read(name))

custody = json.loads((ROOT/"custody.json").read_text())
for path,pin in custody["files"].items():
    assert digest((ROOT/"input"/path).read_bytes()) == pin["sha256"]
immutable_frozen = {}
for name in ("docker_replay.py","live_native_plan.ps1","live-manifest.json",
             "live-contract.md","live-source-inspection.json"):
    assert git("cat-file","blob",FROZEN+":"+PREFIX+name) == read(name)
    immutable_frozen[name] = digest(read(name))
tree = ast.parse(read("docker_replay.py"))
constants = {}
for node in tree.body:
    if isinstance(node,ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0],ast.Name):
        if node.targets[0].id in {"SOURCE","IMAGE","PINS","PROFILE","MEMBERS","READER"}:
            constants[node.targets[0].id] = ast.literal_eval(node.value)
manifest = document("live-manifest.json")
execution = document("live-execution-manifest.json")
release = document("live-parent-release.json")
results = document("live-results.json")
inspection = document("live-source-inspection.json")
assert constants["SOURCE"] == manifest["source_commit"] == execution["source_commit"] == release["source_commit"]
assert constants["IMAGE"] == manifest["image"] == execution["image"]
assert constants["PINS"] == manifest["core_manager_sha256"]
for name,pin in manifest["recipe_files"].items():
    assert digest(read(name)) == pin
assert digest(constants["READER"].encode()) == manifest["reader_sha256"]
reader_tree = ast.parse(constants["READER"])  # Syntax/data inspection only.
allowed = next(ast.literal_eval(n.value) for n in reader_tree.body if isinstance(n,ast.Assign)
    and any(isinstance(t,ast.Name) and t.id == "allowed" for t in n.targets))
assert len(allowed) == 7 and allowed == {
    "instance-id":128,"credential.key":128,"configuration.json":1048576,
    "bootstrap-token":512,"profiles/North/alpha.ovpn":16384,
    "profiles/South/beta.ovpn":16384,"profiles/North/spare.ovpn":16384,
}
fixture_path = manifest["fixture"]["path"]
fixture_raw = git("cat-file","blob",FROZEN+":"+fixture_path)
assert digest(fixture_raw) == manifest["fixture"]["sha256"]
fixture_constants = {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(fixture_raw).body
    if isinstance(n,ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0],ast.Name)
    and n.targets[0].id in {"PROFILE","MEMBERS"}}
assert fixture_constants == {name:constants[name] for name in ("PROFILE","MEMBERS")}
source_pins = {}
for name,pin in constants["PINS"].items():
    path = "scripts/"+name
    raw = git("cat-file","blob",constants["SOURCE"]+":"+path)
    assert digest(raw) == pin
    assert git("cat-file","blob",FINAL+":"+path) == raw
    source_pins[path] = pin
assert execution["recipe_sha256"] == release["recipe_sha256"] == inspection["recipe_sha256"] == digest(read("docker_replay.py"))
assert execution["frozen_input_manifest_sha256"] == digest(read("live-manifest.json"))
assert execution["public_results_sha256"] == digest(read("live-results.json"))
assert execution["recipe_commit"] == release["recipe_commit"] == FROZEN
assert execution["core_sha256"] == release["core_sha256"] == constants["PINS"]["Start-NexusManagementCandidate.ps1"]
assert execution["manager_sha256"] == release["manager_sha256"] == constants["PINS"]["Manage-NexusManagementCandidate.ps1"]
assert release["attempt_limit"] == execution["attempts"] == results["actual_restart_attempts"] == 1
assert release["recorded_before_live_invocation"] is True
assert execution["executor_exit_code"] == 0 and results["status"] == "PASS_SCOPED" and results["phase"] == "complete"
assert execution["earliest_failure_phase"] is None and execution["critical_hold"] is None
assert execution["not_run_suffix_within_frozen_journey"] == []
assert "hold" not in results and "failure_disposition" not in results
assert results["state_operation_uncertain"] is False and results["authority_or_identity_uncertain"] is False
assert results["confirmed_native_state_calls"] == 4 and results["starts"] == results["stops"] == 2
assert results["private_reader_calls"] == 4
expected_http = [
    ("A","health",200),("A","unauthenticated",401),("A","login",200),
    ("A","profile_upload",201),("A","profile_upload",201),("A","profile_upload",201),
    ("A","inventory_before_accounts",200),("A","accounts_revision",200),
    ("A","accounts_save",200),("A","service_create",200),
    ("A","configuration",200),("A","accounts",200),("A","inventory",200),
    ("B","old_session",401),("B","old_token",401),("B","fresh_login",200),
    ("B","configuration",200),("B","accounts",200),("B","inventory",200),
]
assert [(row["stage"],row["name"],row["status"]) for row in results["http"]] == expected_http
assert results["management_operations_attempted"] == ["Launch","Status","Status","Status","Stop","Start","Status","Status","Stop"]
for name in ("persistent_bytes_equal","managed_accounts_decrypted_after_restart","safe_api_state_equal",
    "old_session_401","old_token_401","new_login_200_consumed","response_secret_exclusion",
    "authority_bytes_unchanged","exact_identity_mount_network_volume_unchanged","final_stopped_resources_retained"):
    assert results[name] is True
assert results["adapter_auth_verified"] is False and results["adapter_persistence_verified"] is False
assert results["anonymous_volumes"] == results["old_lab_operations"] == results["source_or_authority_rewrites"] == 0
source_tree = git("ls-tree","-r",constants["SOURCE"],"src/nexus")
assert source_tree == git("ls-tree","-r",FINAL,"src/nexus")
proof = {
    "status":"PASS_STATIC_PUBLIC_EVIDENCE_CONSISTENCY_ONLY",
    "frozen_recipe_helper_contract_manifest_inspection_unchanged":immutable_frozen,
    "source_pins_verified_against_immutable_git":source_pins,
    "reader_ast_hash_and_fixed_seven_path_bounds_verified":True,
    "fixture_ast_literals_hash_verified_without_fixture_execution":True,
    "execution_release_manifest_result_hashes_consistent":True,
    "nineteen_direct_api_rows_and_four_reader_calls_match":True,
    "container_start_stop_count_four_plus_initial_three_resource_creations":True,
    "source_native40_and_packaged_production_unchanged":True,
    "release_timing":"parent/producer record and explicit current authority; not independently timestamped",
    "actual_independent_recipe_native_docker_http_host_execution":"NONE",
    "private_state_or_process_log_inspection":"NONE",
}
(ROOT/"static-verification.json").write_text(json.dumps(proof,indent=2))
print(json.dumps({k:v for k,v in proof.items() if k not in ("frozen_recipe_helper_contract_manifest_inspection_unchanged","source_pins_verified_against_immutable_git")},indent=2))
