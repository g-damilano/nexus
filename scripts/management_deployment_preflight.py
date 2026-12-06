"""Pure deployment contract/preflight seam, not an installer or access policy.

Profile resolution describes target requirements, never actual trust/readiness.
The future Docker adapter must supply the USER'S mount plan separately from
Docker's observed mounts. Image-injected anonymous volumes are not declarations.
Only the canonical named-volume mount candidate is covered; bind/custom-state
adapters need separate qualification. No process, filesystem, network or mutation.
"""
import re


STATE = "/var/lib/nexus"


def deployment_profile_contract(profile, invocation):
    """Resolve declared ND-01 intent only; never inspect or authorize a host.

    No caller-supplied trust, authentication or routing claims are accepted.
    Local no-login is a future qualification gate, not an access-policy switch.
    Direct and SSH are transports of the same native server transaction.
    """
    result = {
        "contract": "nexus.deployment-profile/1",
        "outcome": "BLOCKED",
        "code": "unsupported_profile_or_invocation",
        "launch_authorized": False,
        "authentication_change_authorized": False,
        "migration_authorized": False,
        "management_ready": False,
        "routing_verified": False,
    }
    if not isinstance(profile, str) or not isinstance(invocation, str):
        return result
    if (profile, invocation) not in {
        ("LOCAL-DOCKER", "local"), ("DIRECT-SERVER", "direct"), ("DIRECT-SERVER", "ssh"),
    }:
        return result
    local = profile == "LOCAL-DOCKER"
    return dict(
        result, outcome="CONTRACT_ONLY", code="explicit_profile_resolved",
        profile=profile, invocation=invocation,
        adapter="local_docker" if local else "native_systemd",
        docker_required=local,
        state_directory=STATE if local else "/var/lib/nexus-management",
        state_owner="container_uid_10001" if local else "nexus-management",
        current_access="protected_bootstrap_or_configured_administrator",
        target_access="qualified_single_owner_loopback" if local else "authenticated_admin_user",
        disclosure="simple_expert" if local else "role_scoped",
        target_status="login_free_sanitized" if not local else "local_service_status",
        routing_scope="explicit_selected_traffic_only",
        routing_mechanism="requires_platform_qualification",
        protected_paths=("management", "ssh", "local_network", "unrelated_workloads", "existing_dns"),
        shared_state=("instance-id", "credential.key", "configuration.json", "profiles",
                      "admin-password-required", "admin-auth.json"),
        required_gates=(
            ("single_owner_loopback_access", "local_no_login", "simple_expert", "docker_host_startup")
            if local else
            ("native_direct_ssh_lifecycle", "server_roles_and_ingress_identity", "sanitized_status", "native_reboot")
        ) + ("topology_dns_firewall_coexistence", "actual_selected_traffic", "state_preserving_lifecycle"),
    )


def state_mount_preflight(declared, observed=None, *, state_dir=STATE):
    """Check declaration/binding only, never infer health or launch permission."""
    result = {"outcome": "BLOCKED", "code": "", "launch_authorized": False,
              "management_ready": False, "persistence_verified": False}

    def blocked(code):
        return dict(result, code=code)

    if state_dir != STATE:
        return blocked("custom_state_directory_not_qualified")
    if not isinstance(declared, list) or not all(isinstance(m, dict) for m in declared):
        return blocked("invalid_declaration")
    if any(not isinstance(m.get("target"), str) for m in declared):
        return blocked("invalid_declaration")
    at_state = [m for m in declared if m["target"] == STATE]
    if not at_state:
        return blocked("state_destination_mismatch" if declared else "explicit_state_volume_missing")
    if len(at_state) != 1:
        return blocked("ambiguous_state_mount")
    if any(m["target"] != STATE and (STATE.startswith(m["target"].rstrip("/") + "/")
            or m["target"].startswith(STATE + "/")) for m in declared):
        return blocked("state_mount_shadowed")
    mount = at_state[0]
    if set(mount) != {"type", "source", "target", "read_only"}:
        return blocked("invalid_state_declaration")
    if mount["type"] != "volume":
        return blocked("state_mount_type_not_qualified")
    source = mount["source"]
    if not isinstance(source, str) or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", source) is None:
        return blocked("explicit_state_volume_missing")
    if mount["read_only"] is not False:
        return blocked("state_volume_not_readwrite")
    if observed is None:
        return dict(result, outcome="PASS_DECLARATION_ONLY", code="explicit_named_state_declared")
    if not isinstance(observed, list) or not all(isinstance(m, dict) for m in observed):
        return blocked("invalid_mount_observation")
    if any(not isinstance(m.get("Destination"), str) for m in observed):
        return blocked("invalid_mount_observation")
    actual = [m for m in observed if m["Destination"] == STATE]
    if len(actual) != 1:
        return blocked("observed_state_mount_missing_or_ambiguous")
    if any(m["Destination"] != STATE and (STATE.startswith(m["Destination"].rstrip("/") + "/")
            or m["Destination"].startswith(STATE + "/")) for m in observed):
        return blocked("observed_state_mount_shadowed")
    actual = actual[0]
    if (actual.get("Type") != "volume" or actual.get("Name") != source
            or actual.get("RW") is not True):
        return blocked("observed_state_volume_mismatch")
    return dict(result, outcome="PASS_BINDING_ONLY", code="declared_named_state_bound")
