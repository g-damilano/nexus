"""Pure expert preflight seam, NOT an installer, launcher or application policy.

The future adapter must supply the USER'S declared mount plan separately from
Docker's observed mounts. Image-injected anonymous volumes are not declarations.
Only the canonical named-volume candidate is covered; bind/custom-state adapters
need separate qualification. No process, filesystem, network or mutation here.
"""
import re


STATE = "/var/lib/nexus"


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
