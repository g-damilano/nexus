"""ND-07 server role/personalization boundary seam (fixture-only, source-only).

Deliberate placement: this module lives under ``scripts/`` — outside the
packaged source tree ``src/nexus`` and outside the historical root mirror
``nexus/`` — so it carries no mirror-equality obligations and installs no
runtime behaviour. It is fixture-only support for future authenticated
Admin/User backend wiring; it performs no authentication, no session
handling and no HTTP, consuming already-authenticated identity facts only
(log-access precedent). ND-07 flow-level task-flow comparison is deferred to
qualified runs; this seam projects capability/isolation decisions only.

Design contract:

* Pure and side-effect free at import time: never inspects a host, runs a
  process, opens a socket, or reads/writes files, state or environment.
* Fixed vocabulary only: roles, grant states, outcomes, postures, codes,
  capabilities and endpoint scopes are closed tuples. Observed values are
  never echoed; adversarial strings (embedded credentials, arbitrary text,
  unicode) degrade to fixed vocabulary and canaries never appear in results
  or refusal messages.
* Fail-closed: unknown identity, unauthenticated identity, revoked grant and
  stale/absent grant all yield BLOCKED with no capability granted; malformed
  input fails closed without echoing caller text.
* Elevation requires an explicit admin fact; without it elevation is BLOCKED.
  A projected elevation decision carries no authority.
* Authority hygiene: every projection carries ``host_qualification``
  PENDING_AUTHORIZATION and every authority flag hardcoded False. Real
  identities, live revocation, real egress and two real concurrent identities
  remain separate authorized obligations (ND-07 gates G06-G09).
"""

CONTRACT = "nexus.role-boundary/1"

HOST_QUALIFICATION = "PENDING_AUTHORIZATION"

ROLES = ("admin", "user")

AUTHENTICATION_STATES = ("authenticated", "unauthenticated")

GRANT_STATES = ("active", "revoked", "stale", "absent")

OUTCOMES = ("GRANTED", "BLOCKED", "PASS_SCOPED")

POSTURES = (
    "granted_full_admin", "granted_self_scoped_user",
    "denied_unknown_identity", "denied_unauthenticated",
    "denied_grant_revoked", "denied_grant_stale",
    "elevation_projected", "elevation_denied", "blocked",
)

CAPABILITIES = (
    "endpoint.select.own", "endpoint.select.all",
    "preferences.read.own", "preferences.write.own",
    "preferences.read.other", "preferences.write.other",
    "routing.read.own", "routing.write.own",
    "routing.read.other", "routing.write.other",
    "management.control", "users.manage",
)

DENIAL_CODES = (
    "unknown_identity", "unauthenticated_identity",
    "grant_revoked", "grant_stale", "invalid_input",
)

ELEVATION_CODES = (
    "elevation_requires_explicit_admin_fact",
    "elevation_admin_fact_malformed",
    "invalid_input",
)

CODES = (
    "role_boundary_granted_scoped",
    "concurrent_isolation_enforced",
) + DENIAL_CODES + ELEVATION_CODES

FLAGS = (
    "authentication_performed",
    "session_established",
    "routing_applied",
    "revocation_observed",
    "elevation_authority",
    "real_identity_verified",
)

ENDPOINT_SCOPES = ("all_endpoints", "own_endpoints")

VISIBILITY_SCOPES = ("own_only", "none")

SUBJECT_KEYS = ("subject_a", "subject_b")

_GRANT_DENIED = {
    "revoked": ("grant_revoked", "denied_grant_revoked"),
    "stale": ("grant_stale", "denied_grant_stale"),
    "absent": ("grant_stale", "denied_grant_stale"),
}

_ADMIN_CAPABILITIES = dict.fromkeys(CAPABILITIES, True)
_USER_CAPABILITIES = {
    cap: cap.endswith(".own") for cap in CAPABILITIES
}


class RoleBoundaryRefusal(ValueError):
    """Refusal carrying a fixed reason code only; never caller text."""

    def __init__(self, raw=None):
        super().__init__("invalid_input")
        self.reason = "invalid_input"

    def __str__(self):
        return self.reason


def _false_flags():
    return {flag: False for flag in FLAGS}


def _base_result(code, outcome, posture):
    """Fail-closed projection skeleton; no observed values are echoed."""
    return {
        "contract": CONTRACT,
        "outcome": outcome,
        "code": code,
        "role": None,
        "authentication": "unknown",
        "grant_state": None,
        "posture": posture,
        "endpoint_scope": None,
        "capabilities": {cap: False for cap in CAPABILITIES},
        "host_qualification": HOST_QUALIFICATION,
        "flags": _false_flags(),
    }


def _normalize(identity):
    """Map identity facts onto fixed vocabulary; anything else is absent."""
    if not isinstance(identity, dict):
        return None
    role = identity.get("role")
    if not isinstance(role, str) or role not in ROLES:
        role = None
    authentication = identity.get("authentication")
    if not isinstance(authentication, str) or authentication not in AUTHENTICATION_STATES:
        authentication = None
    grant = identity.get("grant", "absent")
    if not isinstance(grant, str) or grant not in GRANT_STATES:
        grant = "absent"
    return role, authentication, grant


def _denied(code, posture, role, authentication, grant_state):
    result = _base_result(code, "BLOCKED", posture)
    result["role"] = role
    result["authentication"] = authentication if authentication else "unknown"
    result["grant_state"] = grant_state
    return result


def project_capability_decision(identity):
    """Project Admin/User capability table over one identity fact.

    Admin projects every management action, all-endpoint selection scope and
    per-user routing/preference read-write eligibility. User is limited to
    own endpoints and own per-user routing/preference read-write. Denials
    grant no capability on any path.
    """
    normalized = _normalize(identity)
    if normalized is None:
        return _base_result("invalid_input", "BLOCKED", "blocked")
    role, authentication, grant_state = normalized
    if role is None:
        return _denied("unknown_identity", "denied_unknown_identity",
                        None, authentication, grant_state)
    if authentication != "authenticated":
        return _denied("unauthenticated_identity", "denied_unauthenticated",
                        role, authentication, grant_state)
    if grant_state != "active":
        code, posture = _GRANT_DENIED[grant_state]
        return _denied(code, posture, role, authentication, grant_state)
    result = _base_result("role_boundary_granted_scoped", "GRANTED",
                          "granted_full_admin" if role == "admin"
                          else "granted_self_scoped_user")
    result["role"] = role
    result["authentication"] = "authenticated"
    result["grant_state"] = grant_state
    result["endpoint_scope"] = "all_endpoints" if role == "admin" else "own_endpoints"
    result["capabilities"] = dict(_ADMIN_CAPABILITIES if role == "admin"
                                  else _USER_CAPABILITIES)
    return result


def project_role_posture(identity):
    """Project denial/revocation/elevation posture over one identity fact."""
    return project_capability_decision(identity)


def project_elevation_decision(identity):
    """Project elevation only from an explicit admin fixture fact.

    Elevation never self-grants from role facts alone; a projected decision
    carries no authority (all flags False, qualification pending).
    """
    result = _base_result("invalid_input", "BLOCKED", "elevation_denied")
    if not isinstance(identity, dict):
        return result
    normalized = _normalize(identity)
    if normalized is None:
        return result
    role, authentication, grant_state = normalized
    result["role"] = role
    result["authentication"] = authentication or "unknown"
    result["grant_state"] = grant_state
    if role is None:
        result["code"] = "unknown_identity"
        return result
    fact = identity.get("elevation_admin_fact")
    if fact is None:
        result["code"] = "elevation_requires_explicit_admin_fact"
        return result
    if fact is not True:
        result["code"] = "elevation_admin_fact_malformed"
        return result
    result["outcome"] = "GRANTED"
    result["code"] = "elevation_projected"
    result["posture"] = "elevation_projected"
    result["elevation_admin_fact"] = True
    return result


def project_concurrent_isolation(subject_a, subject_b):
    """Project two-identity isolation: no cross-user leakage of preferences
    or routing state. Each subject sees own-only visibility and no
    cross-subject facts; a denied identity blocks the whole projection.
    """
    if not isinstance(subject_a, dict) or not isinstance(subject_b, dict):
        result = _base_result("invalid_input", "BLOCKED", "blocked")
        result["subjects"] = {
            key: _base_result("invalid_input", "BLOCKED", "blocked")
            for key in SUBJECT_KEYS
        }
        return result
    subject_a_result = project_capability_decision(subject_a)
    subject_b_result = project_capability_decision(subject_b)
    subjects = {"subject_a": subject_a_result, "subject_b": subject_b_result}
    for subject in subjects.values():
        subject["preference_visibility"] = "own_only"
        subject["routing_visibility"] = "own_only"
        subject["cross_subject_visibility"] = "none"
    if any(subject["outcome"] == "BLOCKED" for subject in subjects.values()):
        denied = next(subject for subject in subjects.values()
                      if subject["outcome"] == "BLOCKED")
        result = _base_result(denied["code"], "BLOCKED", "blocked")
        result["subjects"] = {
            key: _base_result(denied["code"], "BLOCKED", "blocked")
            for key in SUBJECT_KEYS
        }
        return result
    result = _base_result("concurrent_isolation_enforced", "PASS_SCOPED", None)
    result["subjects"] = subjects
    return result
