"""ND-07 server role/personalization fixture oracle (frozen before replay).

Frozen semantic oracle for the pure role-boundary projection seam under
DEPLOYMENT-SPECIFICATION.md section 0.8 (ND-07 row, line 114; comparison
directive, line 118): Admin/User backend boundaries and user-specific
routes/preferences in a shared UI. This seam consumes already-authenticated
identity facts only (log-access precedent): it performs no authentication,
no sessions and no HTTP handling, and never inspects a host, runs a
process, opens a socket or reads/writes files, state or environment.

Oracle areas (frozen):
  1. Admin full management capability: authenticated Admin with an active
     grant projects every management action, endpoint selection over all
     endpoints, and per-user routing/preference read-write eligibility.
  2. User self-scoped capability: authenticated User with an active grant
     is limited to own endpoints and own per-user routing/preference
     read-write; shared management actions are not granted.
  3. Fail-closed denial posture: unknown identity, unauthenticated identity,
     revoked grant and stale grant all yield BLOCKED with a bounded reason
     code; no capability is granted on any denial path.
  4. Elevation requires an explicit admin fact: elevation without the
     explicit fixture fact is BLOCKED; with it the elevation decision is
     projected but carries no authority (all flags False).
  5. Two-concurrent-identity isolation: per-identity projections expose own
     preferences/routing visibility only; one identity's projection never
     carries another identity's facts, and adversarial strings (embedded
     credentials, arbitrary text, unicode) are sanitized to fixed vocabulary.
  6. Authority hygiene: every projection carries host_qualification
     PENDING_AUTHORIZATION and every authority flag hardcoded False;
     repeated evaluation is identical and inputs are not mutated.

Flow-level task-flow comparison (actual task flows per the directive) is
deferred to qualified runs; this seam projects capability/isolation
decisions only. Live revocation, real egress and two real concurrent
identities remain PENDING_AUTHORIZATION gates owned by other units.
"""
import json

import pytest

from scripts.management_role_boundary import (
    CAPABILITIES, CONTRACT, DENIAL_CODES, ELEVATION_CODES, FLAGS,
    GRANT_STATES, OUTCOMES, POSTURES, ROLES, RoleBoundaryRefusal,
    project_capability_decision, project_concurrent_isolation,
    project_elevation_decision, project_role_posture,
)

# Canary hostile payloads: every string must be absent from any projection.
HOSTILE_CANARIES = (
    "CANARY_CREDENTIAL_s3cr3t-token",
    "CANARY_EMBEDDED_PASSWORD hunter2-in-string",
    "CANARY_USER_ID_operator_42",
    "CANARY_RAW_LOG_line-with-internal-detail",
    "CANARY_STACK_TRACE_Frame-0xdeadbeef",
    "CANARY_CONFIG_block-inline-secret",
    "CANARY_UNICODE_\u00e9\u00fc\u4e2d\u6587_\ud83d\udd12",
    "CANARY_ENDPOINT_home-laptop-01",
    "CANARY_ROUTING_STATE_region-eu-west",
    "CANARY_PREFERENCE_pref-inline-value",
)


def _serialized(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True)


def _assert_no_canaries(value):
    blob = _serialized(value)
    for canary in HOSTILE_CANARIES:
        assert canary not in blob


def _admin():
    """Well-formed authenticated Admin identity fact (fixture-only)."""
    return {"role": "admin", "authentication": "authenticated", "grant": "active"}


def _user():
    """Well-formed authenticated User identity fact (fixture-only)."""
    return {"role": "user", "authentication": "authenticated", "grant": "active"}


def _with_identity(overrides):
    identity = _user()
    identity.update(overrides)
    return identity


# --- 1. admin full management capability ---

def test_admin_projects_full_management_capability():
    result = project_capability_decision(_admin())
    assert result["outcome"] == "GRANTED"
    assert result["role"] == "admin"
    assert result["posture"] == "granted_full_admin"
    assert result["endpoint_scope"] == "all_endpoints"
    assert set(result["capabilities"]) == set(CAPABILITIES)
    assert all(result["capabilities"][cap] is True for cap in CAPABILITIES)


def test_admin_covers_per_user_preference_and_routing_read_write():
    result = project_capability_decision(_admin())
    caps = result["capabilities"]
    for cap in ("preferences.read.own", "preferences.write.own",
                "preferences.read.other", "preferences.write.other",
                "routing.read.own", "routing.write.own",
                "routing.read.other", "routing.write.other"):
        assert caps[cap] is True
    assert caps["management.control"] is True
    assert caps["users.manage"] is True
    assert caps["endpoint.select.all"] is True
    assert caps["endpoint.select.own"] is True


# --- 2. user self-scoped capability ---

def test_user_is_limited_to_own_endpoints():
    result = project_capability_decision(_user())
    assert result["outcome"] == "GRANTED"
    assert result["role"] == "user"
    assert result["posture"] == "granted_self_scoped_user"
    assert result["endpoint_scope"] == "own_endpoints"


def test_user_cannot_observe_or_write_other_users_facts():
    result = project_capability_decision(_user())
    caps = result["capabilities"]
    assert caps["endpoint.select.own"] is True
    assert caps["endpoint.select.all"] is False
    assert caps["preferences.read.own"] is True
    assert caps["preferences.write.own"] is True
    assert caps["routing.read.own"] is True
    assert caps["routing.write.own"] is True
    for cap in ("preferences.read.other", "preferences.write.other",
                "routing.read.other", "routing.write.other",
                "management.control", "users.manage"):
        assert caps[cap] is False


# --- 3. fail-closed denial posture ---

def test_unknown_identity_is_blocked():
    result = project_capability_decision({"role": "supervisor",
                                          "authentication": "authenticated",
                                          "grant": "active"})
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unknown_identity"
    assert result["role"] is None
    assert result["endpoint_scope"] is None
    assert all(value is False for value in result["capabilities"].values())


def test_unauthenticated_identity_is_blocked():
    result = project_capability_decision({"role": "user",
                                          "authentication": "unauthenticated",
                                          "grant": "active"})
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unauthenticated_identity"
    assert all(value is False for value in result["capabilities"].values())


def test_revoked_grant_is_blocked():
    result = project_capability_decision(_with_identity({"grant": "revoked"}))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "grant_revoked"
    assert all(value is False for value in result["capabilities"].values())


def test_stale_grant_is_blocked():
    result = project_capability_decision(_with_identity({"grant": "stale"}))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "grant_stale"
    assert all(value is False for value in result["capabilities"].values())


def test_missing_grant_state_is_blocked():
    identity = _user()
    del identity["grant"]
    result = project_capability_decision(identity)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] in DENIAL_CODES


def test_non_dict_identity_is_blocked():
    result = project_capability_decision("CANARY_CREDENTIAL_s3cr3t-token")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_input"


def test_denial_vocabulary_is_bounded():
    assert set(DENIAL_CODES) == {"unknown_identity", "unauthenticated_identity",
                                 "grant_revoked", "grant_stale", "invalid_input"}


def test_posture_precedence_denial_beats_role_facts():
    result = project_role_posture(_with_identity({"grant": "revoked"}))
    assert result["posture"] == "denied_grant_revoked"
    assert result["outcome"] == "BLOCKED"


# --- 4. elevation requires explicit admin fact ---

def test_elevation_without_admin_fact_is_blocked():
    result = project_elevation_decision(_user())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "elevation_requires_explicit_admin_fact"
    assert result["posture"] == "elevation_denied"
    assert all(value is False for value in result["flags"].values())


def test_elevation_with_explicit_admin_fact_projects_decision_without_authority():
    identity = _with_identity({"elevation_admin_fact": True})
    result = project_elevation_decision(identity)
    assert result["outcome"] == "GRANTED"
    assert result["posture"] == "elevation_projected"
    assert result["elevation_admin_fact"] is True
    for flag in FLAGS:
        assert result["flags"][flag] is False
    assert result["host_qualification"] == "PENDING_AUTHORIZATION"


def test_elevation_admin_fact_must_be_true_boolean():
    for bad in ("yes", 1, True.__class__):
        identity = _with_identity({"elevation_admin_fact": bad})
        result = project_elevation_decision(identity)
        assert result["outcome"] == "BLOCKED"
        assert result["code"] in ELEVATION_CODES


def test_elevation_vocabulary_is_bounded():
    assert set(ELEVATION_CODES) == {"elevation_requires_explicit_admin_fact",
                                    "elevation_admin_fact_malformed",
                                    "invalid_input"}


def test_admin_elevation_is_not_self_granted():
    result = project_elevation_decision(_admin())
    assert result["outcome"] == "BLOCKED"
    assert result["posture"] == "elevation_denied"


# --- 5. two-concurrent-identity isolation projection ---

def _two_identities():
    subject_a = _user()
    subject_b = _user()
    return subject_a, subject_b


def test_isolation_projection_covers_both_subjects():
    projection = project_concurrent_isolation(*_two_identities())
    assert projection["contract"] == CONTRACT
    assert projection["outcome"] == "PASS_SCOPED"
    assert projection["code"] == "concurrent_isolation_enforced"
    assert set(projection["subjects"]) == {"subject_a", "subject_b"}
    for key in ("subject_a", "subject_b"):
        subject = projection["subjects"][key]
        assert subject["preference_visibility"] == "own_only"
        assert subject["routing_visibility"] == "own_only"
        assert subject["cross_subject_visibility"] == "none"


def test_isolation_blocks_when_any_identity_denied():
    subject_a, subject_b = _two_identities()
    subject_b = _with_identity({"grant": "revoked"})
    projection = project_concurrent_isolation(subject_a, subject_b)
    assert projection["outcome"] == "BLOCKED"
    assert projection["code"] == "grant_revoked"
    assert all(subject["outcome"] == "BLOCKED"
               for subject in projection["subjects"].values())


def test_isolation_blocks_on_invalid_input():
    projection = project_concurrent_isolation("not-a-dict", _user())
    assert projection["outcome"] == "BLOCKED"
    assert projection["code"] == "invalid_input"


def test_admin_and_user_subjects_do_not_collide():
    projection = project_concurrent_isolation(_admin(), _user())
    assert projection["subjects"]["subject_a"]["capabilities"][
        "management.control"] is True
    assert projection["subjects"]["subject_b"]["capabilities"][
        "management.control"] is False
    assert projection["subjects"]["subject_a"]["endpoint_scope"] == "all_endpoints"
    assert projection["subjects"]["subject_b"]["endpoint_scope"] == "own_endpoints"


# --- 6. adversarial inputs sanitized to fixed vocabulary ---

def test_canaries_absent_from_capability_projection():
    identity = {
        "role": "user",
        "authentication": "authenticated",
        "grant": "active",
        "identity": HOSTILE_CANARIES[2],
        "credential": HOSTILE_CANARIES[0],
        "password": HOSTILE_CANARIES[1],
        "note": HOSTILE_CANARIES[3],
        "free_text": HOSTILE_CANARIES[6],
        "endpoint": HOSTILE_CANARIES[7],
        "routing_state": HOSTILE_CANARIES[8],
        "preference": HOSTILE_CANARIES[9],
    }
    result = project_capability_decision(identity)
    _assert_no_canaries(result)


def test_canaries_absent_from_posture_and_elevation():
    identity = {
        "role": HOSTILE_CANARIES[4],
        "authentication": HOSTILE_CANARIES[5],
        "grant": HOSTILE_CANARIES[6],
        "elevation_admin_fact": HOSTILE_CANARIES[0],
        "log": HOSTILE_CANARIES[3],
    }
    _assert_no_canaries(project_role_posture(identity))
    _assert_no_canaries(project_elevation_decision(identity))


def test_canaries_absent_from_isolation_projection():
    subject_a = {
        "role": "user", "authentication": "authenticated", "grant": "active",
        "identity": HOSTILE_CANARIES[2], "credential": HOSTILE_CANARIES[0],
        "routing_state": HOSTILE_CANARIES[8],
    }
    subject_b = {
        "role": "user", "authentication": "authenticated", "grant": "active",
        "identity": HOSTILE_CANARIES[2], "preference": HOSTILE_CANARIES[9],
    }
    projection = project_concurrent_isolation(subject_a, subject_b)
    _assert_no_canaries(projection)


def test_canaries_absent_from_refusal_message():
    refusal = RoleBoundaryRefusal(HOSTILE_CANARIES[0])
    assert refusal.reason == "invalid_input"
    assert HOSTILE_CANARIES[0] not in str(refusal)


def test_role_vocabulary_is_bounded():
    assert set(ROLES) == {"admin", "user"}
    assert set(GRANT_STATES) == {"active", "revoked", "stale", "absent"}
    assert set(OUTCOMES) == {"GRANTED", "BLOCKED", "PASS_SCOPED"}
    assert set(POSTURES) == {
        "granted_full_admin", "granted_self_scoped_user",
        "denied_unknown_identity", "denied_unauthenticated",
        "denied_grant_revoked", "denied_grant_stale",
        "elevation_projected", "elevation_denied", "blocked",
    }


def test_code_vocabulary_covers_every_emitted_code():
    emitted = set(DENIAL_CODES) | set(ELEVATION_CODES)
    emitted.update({"role_boundary_granted_scoped", "invalid_input"})
    from scripts.management_role_boundary import CODES
    assert set(CODES) >= emitted


# --- 7. authority hygiene, determinism and no mutation ---

def test_every_projection_carries_pending_qualification_and_false_flags():
    results = [
        project_capability_decision(_admin()),
        project_capability_decision(_user()),
        project_capability_decision("not-a-dict"),
        project_role_posture(_with_identity({"grant": "stale"})),
        project_elevation_decision(_with_identity({"elevation_admin_fact": True})),
        project_concurrent_isolation(_admin(), _user()),
        project_concurrent_isolation("not-a-dict", _user()),
    ]
    for result in results:
        assert result["contract"] == CONTRACT
        assert result["host_qualification"] == "PENDING_AUTHORIZATION"
        for flag in FLAGS:
            assert result["flags"][flag] is False


def test_repeat_evaluation_is_identical():
    identity = _user()
    first = project_capability_decision(identity)
    second = project_capability_decision(identity)
    assert first == second


def test_input_not_mutated():
    identity = _user()
    snapshot = json.loads(_serialized(identity))
    project_capability_decision(identity)
    project_role_posture(identity)
    project_elevation_decision(identity)
    project_concurrent_isolation(identity, _admin())
    assert json.loads(_serialized(identity)) == snapshot


def test_vocabulary_constants_are_tuples():
    assert isinstance(CONTRACT, str)
    assert isinstance(CAPABILITIES, tuple)
    assert isinstance(ROLES, tuple)
    assert isinstance(GRANT_STATES, tuple)
    assert isinstance(OUTCOMES, tuple)
    assert isinstance(POSTURES, tuple)
    assert isinstance(FLAGS, tuple)
    assert isinstance(DENIAL_CODES, tuple)
    assert isinstance(ELEVATION_CODES, tuple)
