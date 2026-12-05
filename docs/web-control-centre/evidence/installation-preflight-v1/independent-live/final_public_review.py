"""Local public Git/JSON consistency only. No recipe execution or private reads."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).parent
REPO = Path("G:/NexusQualification/integrate-ux-docker-v1")
GIT = ["git", "-c", "safe.directory=" + REPO.as_posix(),
       "-c", "core.commitGraph=false", "-C", str(REPO)]
SOURCE = "5a1f6af9e098864c21323ac9d77b080209634656"
RELEASE = "1f504fb9f146417502ea17f93dadb7b5956bb46b"
SUCCESS = "0507918f2002ef6eae25580eaa77e036f6b50ca5"
PREFIX = "docs/web-control-centre/evidence/installation-preflight-v1/"
records = []
checks = []


def git(*args):
    return subprocess.run(GIT + list(args), check=True, capture_output=True).stdout


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    checks.append(name)


def public(name, commit=SUCCESS):
    path = PREFIX + name
    data = git("show", f"{commit}:{path}")
    blob = git("rev-parse", f"{commit}:{path}").decode().strip()
    records.append({"commit": commit, "path": path, "git_blob": blob,
                    "sha256": sha256(data).hexdigest(), "bytes": len(data)})
    return data


check("resolve_success", git("rev-parse", "0507918f").decode().strip() == SUCCESS)
check("resolve_release", git("rev-parse", "1f504fb9").decode().strip() == RELEASE)
check("success_direct_child_of_release", git("rev-parse", SUCCESS + "^").decode().strip() == RELEASE)
check("release_direct_child_of_source", git("rev-parse", RELEASE + "^").decode().strip() == SOURCE)
check("no_source_test_runtime_delta_since_accepted_source",
      not git("diff", "--name-only", SOURCE, SUCCESS, "--", "scripts", "src", "nexus", "tests").strip())
for tree in ("src/nexus", "nexus"):
    check("unchanged_application_since_base_" + tree,
          git("rev-parse", f"8b8ad40c:{tree}") == git("rev-parse", f"{SUCCESS}:{tree}"))

recipe_raw = public("replay.py")
recipe_sha = "be9291d6e90f71ff233abf049a2ec3ec8413e164c150d2cbba14ad75e80369ca"
check("recipe_exact_reviewed_hash", sha256(recipe_raw).hexdigest() == recipe_sha)
check("recipe_unchanged_at_release", recipe_raw == public("replay.py", RELEASE))
check("recipe_matches_review_snapshot", recipe_raw == (ROOT / "recipe-inputs/replay.py").read_bytes())
inputs_raw = public("prepared-inputs.json")
inputs = json.loads(inputs_raw)
check("prepared_inputs_exact_reviewed_hash", sha256(inputs_raw).hexdigest() == "113a098ad90d18ad01466de4df44ab102db49aa48fe47887dc58240e0bd8dd18")
check("prepared_inputs_at_release_unchanged", inputs_raw == public("prepared-inputs.json", RELEASE))
check("source_commit_input", inputs["base"] == SOURCE)
check("recipe_input_binding", inputs["recipe_sha256"] == recipe_sha)
check("helper_input_binding", inputs["helper_sha256"] == "a46509afa35aed88b22133fa950cd7d6aef00f529939da3d9c6b43193e39ec37")
for name, pin in inputs["source_pins"].items():
    check("source_raw_git_pin_" + name, sha256(git("show", f"{SOURCE}:scripts/{name}")).hexdigest() == pin)
for side in ("original", "derived"):
    check("bundle_population_" + side, len(inputs[side]) == 6)
    for name in ("Start-NexusManagementCandidate.ps1", "Start-NexusComposeCandidate.ps1",
                 "Prepare-NexusComposePortCandidate.ps1"):
        check("bundle_source_binding_" + side + "_" + name, inputs[side][name] == inputs["source_pins"][name])
check("image_binding", inputs["image"] == "sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14")
check("wheel_binding", inputs["wheel_sha256"] == "302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33")
check("port_input", inputs["port"] == 18898)

preparation = json.loads(public("preparation-public.json"))
check("preparation_closed_gate", preparation["status"] == "PASS_PREPARATION_ONLY" and preparation["resource_gate"] == "CLOSED")
check("preparation_population", preparation["raw_git_sources"] == 4 and preparation["cold_fixture_denials"] == 2 and preparation["docker_calls"] == 0)
check("preparation_guard", preparation["guard"] == {"spawns": 9, "connects": 0, "blocked": []})
allocation_raw = public("allocation-refresh-public.json")
check("allocation_refresh_present_at_release", allocation_raw == public("allocation-refresh-public.json", RELEASE))
allocation = json.loads(allocation_raw)
check("allocation_scoped_pass", allocation["status"] == "PASS_SCOPED_ALLOCATION_REFRESH" and allocation["subnet"] == "10.254.253.32/28")
check("allocation_no_recorded_overlap_or_mutation", all(allocation[k] is False for k in ("docker_overlap", "route_overlap", "address_overlap")) and allocation["mutations"] == 0)
check("allocation_population", [allocation[k] for k in ("networks", "ipv4_allocations", "host_routes", "host_address_networks")] == [34, 32, 27, 7])
check("allocation_not_reservation", "not a reservation" in allocation["scope"])
release_receipt = git("show", f"{RELEASE}:docs/web-control-centre/installation-preflight-v1.md").decode()
check("release_receipt_one_attempt", "releases **one** attempt" in release_receipt and "--run-reviewed-preflight-and-health" in release_receipt)

live_raw = public("live-public-results.json")
check("live_result_hash", sha256(live_raw).hexdigest() == "c7eac535a3dcf32b39b82ee80b4740dfea0d3ea5be49209298a12de91adacbe7")
live = json.loads(live_raw)
cli = json.loads(public("cli-public-results.json"))
observed = json.loads(public("observed-runtime-public.json"))
check("live_status", live["status"] == "PASS_SCOPED_PREFLIGHT_AND_STARTUP" and live["phase"] == "complete")
check("exact_cli_population", set(cli) == {"preflight-conflict", "preflight-ready", "preflight-occupied"})
expected = [
    ("preflight-conflict", "BLOCKED", "preflight_creation_conflict", 1),
    ("preflight-ready", "PREREQUISITES_VERIFIED", "snapshot_only_review_then_approve", 0),
    ("preflight-occupied", "BLOCKED", "prerequisite_port_failed", 1),
]
check("live_preflight_population_order", [x["name"] for x in live["preflight_cases"]] == [x[0] for x in expected])
for label, outcome, code, exit_code in expected:
    result = cli[label]
    summary = next(x for x in live["preflight_cases"] if x["name"] == label)
    check("cli_summary_" + label, summary == {"name": label, "outcome": outcome, "code": code, "exit": exit_code, "creation_authorized": False})
    check("cli_exact_outcome_" + label, result["outcome"] == outcome and result["code"] == code and result["exit_code"] == exit_code)
    check("cli_strict_false_flags_" + label, all(result[k] is False for k in ("creation_authorized", "resources_created", "health_verified")))
check("conflict_fixed_recovery", cli["preflight-conflict"]["recovery"] == "Check prerequisites and approve creation as separate actions; neither was performed.")
check("snapshot_fixed_recovery", cli["preflight-ready"]["recovery"] == "This snapshot reserves nothing and grants no launch authority. Review and explicitly approve fresh creation; all checks run again.")
check("port_fixed_recovery", cli["preflight-occupied"]["recovery"] == "The requested loopback port is unavailable or unverified. Preserve the listener and use explicit port preparation; no automatic port selection is performed.")
check("occupied_port_phase", cli["preflight-occupied"]["phase"] == "port")
ready = cli["preflight-ready"]
check("snapshot_no_protected_access", ready["protected_first_access_verified"] is False)
expected_plan = {
    "outcome": "PLAN_ONLY", "code": "explicit_named_state_declared", "exit_code": 0,
    "image": inputs["image"], "container": inputs["instance"] + "-management",
    "volume": inputs["instance"] + "-state", "network": inputs["instance"] + "-network",
    "state_target": "/var/lib/nexus", "port": 18898, "url": "http://127.0.0.1:18898",
    "launch_authorized": False, "health_verified": False, "persistence_verified": False,
    "network_subnet": "10.254.253.32/28",
}
check("snapshot_plan_field_for_field", ready["plan"] == expected_plan)
check("snapshot_no_nonce_or_ownership_fields", not {"nonce", "ownership", "token", "container_id"} & ready.keys())
check("http_field_for_field", live["http"] == [{"stage": "P", "name": "health", "status": 200},
                                               {"stage": "P", "name": "protected_boundary", "status": 401}])
check("http_population", live["http_assertions"] == len(live["http"]) == 2)
check("fixture_calls", live["fixture_operations"] == ["Observe", "Stop"] and live["fixture_state_calls"] == 1)
check("zero_private_access_counts", live["private_reader_calls"] == live["token_reads"] == live["login_requests"] == 0)
check("one_start_stop", live["starts"] == live["stops"] == 1)
check("no_product_ownership_or_auth_persistence_promotion", all(live[k] is False for k in ("product_ownership_authority", "adapter_auth_verified", "adapter_persistence_verified")))
check("completion_true_facts", all(live[k] is True for k in ("derived_compose_create_verified", "alternate_port_publication_verified", "final_stopped", "retained_container_volume_network", "no_app_image_build")))
check("parent_guard_field_for_field", live["guard"] == {"spawns": 13, "connects": 2, "blocked": [], "fixture_port_binds": 1})
check("expected_parent_process_count", 3 + 1 + 1 + 1 + 3 + 1 + 3 == live["guard"]["spawns"])
check("metadata_image_matches_plan", observed["image_id"] == expected_plan["image"])
check("metadata_container_id_format", bool(re.fullmatch("[0-9a-f]{64}", observed["container_id"])))
check("metadata_stopped_security", observed["running"] is False and observed["user"] == "10001:10001" and observed["read_only"] is True)
check("metadata_network_binding", (observed["subnet"], observed["gateway"], observed["ipv6"]) == ("10.254.253.32/28", "10.254.253.33", False))
check("metadata_derivative_disclosure", "no extra Docker call or independent observation" in observed["scope"])

tree = ast.parse(recipe_raw)
new_run = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "PreflightJourney")
new_run = next(n for n in new_run.body if isinstance(n, ast.FunctionDef) and n.name == "run")
calls = [n for n in ast.walk(new_run) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
         and isinstance(n.func.value, ast.Name) and n.func.value.id == "self"]
request_args = [tuple(ast.literal_eval(x) for x in n.args) for n in calls if n.func.attr == "request"]
check("driver_exact_http_calls", request_args == [("P", "health", "GET", "/health", 200),
                                                ("P", "protected_boundary", "GET", "/api/configuration", 401)])
check("driver_only_stop_fixture_action", [ast.literal_eval(n.args[0]) for n in calls if n.func.attr == "native"] == ["Stop"])
check("driver_no_old_private_or_auth_run", not {n.func.attr for n in calls} & {"private_state", "login", "persistent", "safe_snapshot", "inventory", "accounts", "configuration"})
check("driver_evidence_absence_oracle_present", 'require(not (ROOT / "creation-evidence").exists(), "preflight_evidence_created")' in recipe_raw.decode())
check("driver_final_bundle_and_identity_oracles_present", all(text in recipe_raw.decode() for text in
      ('require(self.snapshot(False) == self.identity, "final_identity")',
       'files(ROOT / "original") == self.inputs["original"]',
       'files(ROOT / "derived") == self.inputs["derived"]')))

report = {"verdict": "ACCEPT_SCOPED_INSTALLATION_PREFLIGHT_EVIDENCE",
          "source": SOURCE, "release": RELEASE, "success": SUCCESS,
          "status": "PASS_PUBLIC_CONSISTENCY_ONLY", "passed_checks": len(checks),
          "checks": checks, "public_blob_hashes": records,
          "docker_calls": 0, "network_calls": 0, "private_inputs_read": 0,
          "actual_replay": False, "independent_live_observation": False}
(ROOT / "final-public-consistency.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
