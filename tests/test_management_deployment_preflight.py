"""Pure preflight seam/evaluator counterexamples. No Docker/network/process."""
from copy import deepcopy

import pytest

from scripts.management_deployment_preflight import (
    STATE, deployment_profile_contract, state_mount_preflight,
)


def plan():
    return [{"type": "volume", "source": "selected-state", "target": STATE, "read_only": False}]


def observed():
    return [{"Type": "volume", "Name": "selected-state", "Destination": STATE, "RW": True}]


def test_positive_declaration_is_not_install_launch_health_or_persistence_proof():
    result = state_mount_preflight(plan())
    assert result["outcome"] == "PASS_DECLARATION_ONLY"
    assert not result["launch_authorized"] and not result["management_ready"]
    assert not result["persistence_verified"]


def test_positive_binding_checks_exact_declared_identity_without_mutation():
    declaration, actual = plan(), observed()
    before = deepcopy((declaration, actual))
    result = state_mount_preflight(declaration, actual)
    assert result["outcome"] == "PASS_BINDING_ONLY"
    assert (declaration, actual) == before
    assert not result["launch_authorized"] and not result["management_ready"]
    assert not result["persistence_verified"]


@pytest.mark.parametrize("declaration,code", [
    ([], "explicit_state_volume_missing"),
    ([{"type": "volume", "source": "selected-state", "target": "/wrong", "read_only": False}],
     "state_destination_mismatch"),
    (None, "invalid_declaration"), ([None], "invalid_declaration"),
    ([{"target": None}], "invalid_declaration"),
])
def test_missing_wrong_or_malformed_declaration_fail_closed(declaration, code):
    assert state_mount_preflight(declaration, observed())["code"] == code


@pytest.mark.parametrize("field,value,code", [
    ("source", "", "explicit_state_volume_missing"),
    ("source", None, "explicit_state_volume_missing"),
    ("source", "/host/private", "explicit_state_volume_missing"),
    ("type", "bind", "state_mount_type_not_qualified"),
    ("read_only", True, "state_volume_not_readwrite"),
    ("read_only", 0, "state_volume_not_readwrite"),
])
def test_canonical_mount_is_not_enough_without_explicit_qualified_state(field, value, code):
    declaration = plan()
    declaration[0][field] = value
    assert state_mount_preflight(declaration)["code"] == code


def test_unrecognized_options_cannot_bypass_capacity_scope():
    declaration = plan()
    declaration[0]["unexpected"] = True
    assert state_mount_preflight(declaration)["code"] == "invalid_state_declaration"
    assert state_mount_preflight(plan(), state_dir="/other")["outcome"] == "BLOCKED"


@pytest.mark.parametrize("target", [STATE, STATE + "/profiles", "/var/lib", "/"])
def test_duplicate_or_shadowed_state_declaration_rejected(target):
    declaration = plan() + [{"type": "volume", "source": "other", "target": target, "read_only": False}]
    assert state_mount_preflight(declaration)["outcome"] == "BLOCKED"


@pytest.mark.parametrize("field,value", [
    ("Type", "bind"), ("Name", "different-or-anonymous"), ("RW", False), ("RW", 1),
])
def test_observed_mount_cannot_replace_declared_volume(field, value):
    actual = observed()
    actual[0][field] = value
    assert state_mount_preflight(plan(), actual)["code"] == "observed_state_volume_mismatch"


@pytest.mark.parametrize("actual", [[], [None], {}, [{"Destination": None}]])
def test_missing_or_malformed_observations_fail_closed(actual):
    assert state_mount_preflight(plan(), actual)["outcome"] == "BLOCKED"


@pytest.mark.parametrize("target", [STATE, STATE + "/profiles", "/var/lib", "/"])
def test_ambiguous_or_shadowed_observed_state_rejected(target):
    actual = observed() + [{"Type": "volume", "Name": "other", "Destination": target, "RW": True}]
    assert state_mount_preflight(plan(), actual)["outcome"] == "BLOCKED"


def test_healthy_http_cannot_substitute_for_explicit_state_declaration():
    # Docker may inject a healthy anonymous state volume; do not reconstruct a
    # user declaration from that observation and call it an installer contract.
    actual = observed()
    actual[0]["Name"] = "a" * 64
    assert state_mount_preflight([], actual)["outcome"] == "BLOCKED"


def test_rejection_never_echoes_untrusted_private_values():
    declaration = plan()
    declaration[0]["source"] = "/PRIVATE_TOKEN/key"
    assert "PRIVATE_TOKEN" not in str(state_mount_preflight(declaration))


@pytest.mark.parametrize("profile,invocation,adapter,state,owner,docker", [
    ("LOCAL-DOCKER", "local", "local_docker", "/var/lib/nexus", "container_uid_10001", True),
    ("DIRECT-SERVER", "direct", "native_systemd", "/var/lib/nexus-management", "nexus-management", False),
    ("DIRECT-SERVER", "ssh", "native_systemd", "/var/lib/nexus-management", "nexus-management", False),
])
def test_profile_contract_resolves_explicit_packaging_without_granting_authority(
    profile, invocation, adapter, state, owner, docker,
):
    result = deployment_profile_contract(profile, invocation)
    assert result["outcome"] == "CONTRACT_ONLY"
    assert result["adapter"] == adapter and result["state_directory"] == state
    assert result["state_owner"] == owner and result["docker_required"] is docker
    for field in ("launch_authorized", "authentication_change_authorized", "migration_authorized",
                  "management_ready", "routing_verified"):
        assert result[field] is False
    assert result["current_access"] == "protected_bootstrap_or_configured_administrator"
    assert result["routing_scope"] == "explicit_selected_traffic_only"
    assert result["routing_mechanism"] == "requires_platform_qualification"
    assert "actual_selected_traffic" in result["required_gates"]
    assert "state_preserving_lifecycle" in result["required_gates"]


@pytest.mark.parametrize("profile,invocation", [
    (None, "local"), ([], "direct"), ({}, "ssh"), (True, "direct"),
    ("LOCAL-DOCKER", None), ("LOCAL-DOCKER", "ssh"), ("LOCAL-DOCKER", "direct"),
    ("DIRECT-SERVER", "local"), ("SERVER-DOCKER", "ssh"), ("", ""),
    ("local-docker", "local"), ("DIRECT-SERVER", "/PRIVATE_TOKEN/command"),
])
def test_ambiguous_or_unqualified_profile_cannot_choose_policy_or_echo_inputs(profile, invocation):
    result = deployment_profile_contract(profile, invocation)
    assert result["outcome"] == "BLOCKED"
    assert "profile" not in result and "adapter" not in result
    assert result["authentication_change_authorized"] is False
    assert "PRIVATE_TOKEN" not in str(result)


def test_direct_and_ssh_share_native_contract_not_different_installations():
    direct = deployment_profile_contract("DIRECT-SERVER", "direct")
    ssh = deployment_profile_contract("DIRECT-SERVER", "ssh")
    assert direct.pop("invocation") == "direct" and ssh.pop("invocation") == "ssh"
    assert direct == ssh
    assert direct["target_access"] == "authenticated_admin_user"
    assert direct["target_status"] == "login_free_sanitized"
    assert "server_roles_and_ingress_identity" in direct["required_gates"]


def test_local_target_never_removes_existing_authentication_or_grants_expert_privileges():
    result = deployment_profile_contract("LOCAL-DOCKER", "local")
    assert result["target_access"] == "qualified_single_owner_loopback"
    assert result["disclosure"] == "simple_expert"
    assert "local_no_login" in result["required_gates"]
    assert result["authentication_change_authorized"] is False
    assert result["migration_authorized"] is False
    result["shared_state"] = ()
    assert "credential.key" in deployment_profile_contract("LOCAL-DOCKER", "local")["shared_state"]
