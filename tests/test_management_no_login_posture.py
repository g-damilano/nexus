"""ND-04 no-login-mode protected-transition contract oracle (frozen before implementation).

Semantic oracle for the pure protected no-login posture seam
(`scripts/management_no_login_posture.py`, contract `nexus.no-login-posture/1`)
under DEPLOYMENT-SPECIFICATION.md: section 0 local journey (lines 69-71 —
loopback page without routine account selection/password/bootstrap-token in the
qualified single-owner loopback mode; host ownership + loopback/origin/CSRF as
the access boundary; unauthorized LAN/remote and cross-origin requests denied,
including malicious websites accessing localhost; no login-free remote admin),
the ND-01 gate "no unintended login removal" (line 108), and the ND-04 row
(line 111 — Simple/Expert guarded interactions, stable local launch, negative
remote/origin tests, unchanged protected server path).

The transition into local no-login is a PROTECTED change requiring explicit
qualification (CURRENT-STATUS: "Target local no-login is not a current auth
switch"); this oracle therefore asserts that every projection denies readiness,
authorization and realization, while preconditions/negatives/binding are
projected fail-closed over fixture declarations only. Live auth posture is
untouched: no route, session-gate or resolver change is implied.

Oracle areas (frozen):
  1. Precondition matrix: only the trusted LOCAL-DOCKER/local pair can project
     a no-login transition; every declared precondition (loopback-only binding,
     verified loopback, single owner, host/origin/CSRF protection, trusted
     profile declaration, frozen-resolver target) must be satisfied; any
     missing/denied/ambiguous item fails closed to BLOCKED.
  2. Protected server path: DIRECT-SERVER/direct and DIRECT-SERVER/ssh keep the
     account gate (PROTECTED_PATH_GATE_REQUIRED); no transition is projected.
  3. Negative remote/origin cases: remote origins, cross-origin requests and
     non-loopback bindings are always denied; ambiguous or malformed inputs are
     blocked; no negative case can ever project gate_not_required.
  4. Simple/Expert binding: simple is the default posture; expert disclosure is
     projected only on explicit request and never grants privileges or
     destructive-operation permission; unknown modes fail closed to simple.
  5. Authority: every result carries all-False flags (readiness/realization/
     transition/auth-change/browser/live-loopback/reboot/deployment/live-change),
     live_posture_changed False, host_qualification PENDING_AUTHORIZATION and
     pending gates G06/G07/G09/G13/G14.
  6. Adversarial inputs: hostile canaries (paths, credential URLs, internal
     hostnames, raw logs) are sanitized to fixed vocabulary; nothing is echoed.
  7. Determinism and non-mutation; fixed-vocabulary round-trip of known tokens.
"""

import json

from scripts.management_no_login_posture import (
    BINDING_CLASSES, CHECK_STATUSES, CHECKS, CONTRACT,
    DISCLOSURE_MODES, DISCLOSURE_POSTURES, FLAGS, HOST_QUALIFICATION,
    NEGATIVE_CASES, OUTCOMES, PENDING_GATES, REMAINING_OBLIGATIONS,
    TRUSTED_LOCAL_PAIR, evaluate_access_attempt, evaluate_preconditions,
    project_disclosure_binding, project_no_login_transition,
)

# Canary hostile payloads: every string must be absent from any projection.
HOSTILE_CANARIES = (
    "CANARY_VPN_PROFILE_ACME_CORP_9f3a",
    "CANARY_CLIENT_IP_203_0_113_77",
    "CANARY_INTERNAL_HOSTNAME_10_0_4_9",
    "CANARY_CREDENTIAL_url_user-pass@example.invalid",
    "CANARY_PATH_C_Hidden_secrets_dir",
    "CANARY_RAW_LOG_line-with-internal-detail",
    "CANARY_STACK_TRACE_Frame-0xdeadbeef",
    "CANARY_USER_ID_operator_42",
    "CANARY_ENV_NEXUS_SECRET_TOKEN",
)


def _serialized(value):
    return json.dumps(value, sort_keys=True, default=str)


def _assert_no_canaries(value):
    blob = _serialized(value)
    for canary in HOSTILE_CANARIES:
        assert canary not in blob


def _declared(**overrides):
    """Fully satisfied fixture declaration (never a host observation)."""
    declared = {
        "binding": {"class": "loopback_only", "verified": True},
        "single_owner": True,
        "origin_protection": {"host": True, "origin": True, "csrf": True},
        "trusted_profile_declaration": "trusted_single_owner_loopback",
        "disclosure": {"mode": "simple"},
    }
    declared.update(overrides)
    return declared


def _attempt(**overrides):
    """Fixture access attempt: qualified loopback, same-origin, loopback binding."""
    attempt = {
        "origin": {"class": "loopback", "verified_loopback": True},
        "cross_origin": False,
        "binding_class": "loopback_only",
    }
    attempt.update(overrides)
    return attempt


def _assert_denied_authority(result):
    assert result["contract"] == CONTRACT
    assert result["host_qualification"] == HOST_QUALIFICATION
    assert result["pending_gates"] == PENDING_GATES
    assert result["live_posture_changed"] is False
    for flag in FLAGS:
        assert result["flags"][flag] is False


# --- 1. precondition matrix ---

def test_fully_declared_trusted_local_projects_preconditions():
    result = evaluate_preconditions("LOCAL-DOCKER", "local", _declared())
    assert result["outcome"] == "PRECONDITIONS_PROJECTED"
    assert result["code"] == "preconditions_projected"
    assert result["profile"] == "LOCAL-DOCKER"
    assert result["invocation"] == "local"
    assert all(result["checks"][check] == "satisfied" for check in CHECKS)
    _assert_denied_authority(result)


def test_projection_is_never_readiness_or_realization():
    # Even a fully satisfied declaration denies readiness/authorization.
    result = evaluate_preconditions("LOCAL-DOCKER", "local", _declared())
    assert result["flags"]["no_login_ready"] is False
    assert result["flags"]["realized"] is False
    assert result["flags"]["transition_authorized"] is False
    assert result["flags"]["authentication_change_authorized"] is False
    assert result["remaining_obligations"] == REMAINING_OBLIGATIONS
    assert len(REMAINING_OBLIGATIONS) > 0


def test_declared_non_loopback_binding_denied():
    declared = _declared(binding={"class": "non_loopback", "verified": True})
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "binding_not_loopback_only"


def test_loopback_binding_unverified_denied():
    declared = _declared(binding={"class": "loopback_only", "verified": False})
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "loopback_binding_not_verified"


def test_ambiguous_binding_verification_fails_closed():
    declared = _declared(binding={"class": "loopback_only", "verified": "yes"})
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_declaration"


def test_missing_single_owner_denied():
    declared = _declared()
    del declared["single_owner"]
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_declaration"


def test_false_single_owner_denied():
    declared = _declared(single_owner=False)
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "single_owner_not_declared"


def test_missing_origin_protection_denied():
    declared = _declared()
    del declared["origin_protection"]
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_declaration"


def test_incomplete_origin_protection_denied():
    declared = _declared(origin_protection={"host": True, "origin": True})
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "origin_protection_not_declared"


def test_csrf_protection_false_denied():
    declared = _declared(origin_protection={"host": True, "origin": True,
                                            "csrf": False})
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "origin_protection_not_declared"


def test_trusted_profile_declaration_mismatch_denied():
    declared = _declared(trusted_profile_declaration="server_admin_user")
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "trusted_profile_declaration_mismatch"


def test_missing_declaration_field_fails_closed():
    declared = _declared()
    del declared["binding"]
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_declaration"


def test_non_dict_declaration_fails_closed():
    result = evaluate_preconditions("LOCAL-DOCKER", "local", "not-a-dict")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_declaration"


def test_unsupported_pair_fails_closed():
    result = evaluate_preconditions("LOCAL-DOCKER", "ssh", _declared())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"


# --- 2. protected server path never transitions ---

def test_direct_server_direct_keeps_protected_gate():
    result = evaluate_preconditions("DIRECT-SERVER", "direct", _declared())
    assert result["outcome"] == "PROTECTED_PATH_GATE_REQUIRED"
    assert result["code"] == "protected_path_gate_required"
    _assert_denied_authority(result)


def test_direct_server_ssh_keeps_protected_gate():
    result = evaluate_preconditions("DIRECT-SERVER", "ssh", _declared())
    assert result["outcome"] == "PROTECTED_PATH_GATE_REQUIRED"
    assert result["code"] == "protected_path_gate_required"


def test_protected_path_result_denies_transition():
    result = evaluate_preconditions("DIRECT-SERVER", "direct", _declared())
    assert result["flags"]["transition_authorized"] is False
    assert result["flags"]["no_login_ready"] is False
    assert result["live_posture_changed"] is False


# --- 3. negative remote/origin cases (always denied, fail closed) ---

def test_remote_origin_denied():
    result = evaluate_access_attempt(_attempt(origin={"class": "remote",
                                                     "verified_loopback": False}))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "remote_origin_denied"


def test_cross_origin_denied():
    result = evaluate_access_attempt(_attempt(cross_origin=True))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "cross_origin_denied"


def test_non_loopback_binding_denied():
    result = evaluate_access_attempt(_attempt(binding_class="non_loopback"))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "non_loopback_binding_denied"


def test_unknown_binding_class_denied():
    result = evaluate_access_attempt(_attempt(binding_class="lan_wide"))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "non_loopback_binding_denied"


def test_ambiguous_origin_fails_closed():
    result = evaluate_access_attempt(_attempt(origin={"class": "loopback",
                                                      "verified_loopback": "yes"}))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "remote_origin_denied"


def test_malformed_attempt_fails_closed():
    assert evaluate_access_attempt("not-a-dict")["code"] == "invalid_input"
    assert evaluate_access_attempt({})["code"] == "invalid_input"
    assert evaluate_access_attempt(_attempt(origin="loopback"))["code"] == "invalid_input"
    assert evaluate_access_attempt(_attempt(cross_origin="no"))["code"] == "invalid_input"
    assert evaluate_access_attempt(_attempt(binding_class=42))["code"] == "invalid_input"


def test_qualified_loopback_attempt_is_not_a_negative_case():
    result = evaluate_access_attempt(_attempt())
    assert result["outcome"] == "NOT_NEGATIVE_CASE"
    assert result["code"] == "no_negative_case_matched"
    # This seam never grants gate authority: it only denies or defers.
    assert "gate_not_required" not in _serialized(result)


def test_no_negative_case_ever_projects_gate_not_required():
    for attempt in (
        _attempt(origin={"class": "remote", "verified_loopback": False}),
        _attempt(cross_origin=True),
        _attempt(binding_class="non_loopback"),
        _attempt(origin={"class": "unknown", "verified_loopback": True}),
        {},
    ):
        result = evaluate_access_attempt(attempt)
        assert result["outcome"] in ("BLOCKED", "NOT_NEGATIVE_CASE")
        assert "gate_not_required" not in _serialized(result)


# --- 4. Simple/Expert binding expectations ---

def test_simple_is_default_binding_posture():
    result = project_disclosure_binding({"disclosure": {"mode": "simple"}})
    assert result["mode"] == "simple"
    assert result["posture"] == "simple_default"
    assert result["expert_disclosure_eligible"] is False
    assert result["privileges_granted"] is False


def test_expert_binding_only_on_explicit_request():
    result = project_disclosure_binding(
        {"disclosure": {"mode": "expert", "explicit_request": True}})
    assert result["mode"] == "expert"
    assert result["posture"] == "expert_disclosure_eligible"
    assert result["expert_disclosure_eligible"] is True
    # Spec line 71: an Expert toggle alone grants neither privileges nor
    # destructive-operation permission.
    assert result["privileges_granted"] is False


def test_expert_without_explicit_request_falls_back_to_simple():
    result = project_disclosure_binding(
        {"disclosure": {"mode": "expert", "explicit_request": False}})
    assert result["mode"] == "simple"
    assert result["posture"] == "simple_default"


def test_unknown_disclosure_mode_fails_closed_to_simple():
    result = project_disclosure_binding({"disclosure": {"mode": "wizard"}})
    assert result["mode"] == "simple"
    assert result["posture"] == "fail_closed_default"
    assert result["expert_disclosure_eligible"] is False


def test_missing_disclosure_defaults_to_simple():
    result = project_disclosure_binding({})
    assert result["mode"] == "simple"
    assert result["posture"] == "simple_default"


def test_non_dict_disclosure_fails_closed():
    result = project_disclosure_binding({"disclosure": "expert"})
    assert result["mode"] == "simple"
    assert result["posture"] == "fail_closed_default"


# --- 5. combined transition projection ---

def test_combined_transition_denies_every_authority_flag():
    result = project_no_login_transition("LOCAL-DOCKER", "local", _declared())
    assert result["outcome"] == "PRECONDITIONS_PROJECTED"
    assert result["profile"] == "LOCAL-DOCKER"
    assert result["invocation"] == "local"
    _assert_denied_authority(result)
    assert result["transition_authorized"] is False
    assert result["live_posture_changed"] is False
    assert result["negative_cases"] == tuple(
        (case, "denied_by_contract") for case in NEGATIVE_CASES)


def test_combined_transition_under_server_profile_keeps_gate():
    result = project_no_login_transition("DIRECT-SERVER", "ssh", _declared())
    assert result["outcome"] == "PROTECTED_PATH_GATE_REQUIRED"
    _assert_denied_authority(result)


def test_combined_transition_blocked_propagates():
    result = project_no_login_transition("LOCAL-DOCKER", "local",
                                         _declared(single_owner=False))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "single_owner_not_declared"
    _assert_denied_authority(result)


def test_combined_carries_remaining_obligations():
    result = project_no_login_transition("LOCAL-DOCKER", "local", _declared())
    assert result["remaining_obligations"] == REMAINING_OBLIGATIONS
    assert "explicit_qualification_authorization" in REMAINING_OBLIGATIONS


# --- 6. adversarial sanitization ---

def test_hostile_declaration_fields_never_echoed():
    declared = _declared(
        trusted_profile_declaration=HOSTILE_CANARIES[0],
        note=HOSTILE_CANARIES[5],
    )
    declared["binding"] = {"class": HOSTILE_CANARIES[1], "verified": True}
    result = evaluate_preconditions("LOCAL-DOCKER", "local", declared)
    assert result["outcome"] == "BLOCKED"
    _assert_no_canaries(result)


def test_hostile_attempt_fields_never_echoed():
    attempt = _attempt(origin={"class": HOSTILE_CANARIES[2],
                               "verified_loopback": True,
                               "url": "https://user:" + HOSTILE_CANARIES[3] + "@host"})
    result = evaluate_access_attempt(attempt)
    assert result["outcome"] == "BLOCKED"
    _assert_no_canaries(result)


def test_hostile_profile_string_never_echoed():
    result = evaluate_preconditions(HOSTILE_CANARIES[0], "local", _declared())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    assert result["profile"] is None
    assert result["invocation"] is None
    _assert_no_canaries(result)
    combined = project_no_login_transition(HOSTILE_CANARIES[0],
                                            HOSTILE_CANARIES[2], _declared())
    assert combined["profile"] is None
    assert combined["invocation"] is None
    _assert_no_canaries(combined)


def test_valid_pair_emits_fixed_vocabulary_tokens():
    result = evaluate_preconditions("LOCAL-DOCKER", "local", _declared())
    assert result["profile"] == "LOCAL-DOCKER"
    assert result["invocation"] == "local"
    server = project_no_login_transition("DIRECT-SERVER", "ssh", _declared())
    assert server["profile"] == "DIRECT-SERVER"
    assert server["invocation"] == "ssh"


# --- 7. vocabulary, authority, determinism ---

def test_every_result_carries_pending_authority():
    results = [
        evaluate_preconditions("LOCAL-DOCKER", "local", _declared()),
        evaluate_preconditions("LOCAL-DOCKER", "local", "not-a-dict"),
        evaluate_access_attempt(_attempt()),
        evaluate_access_attempt("not-a-dict"),
        project_disclosure_binding({"disclosure": {"mode": "simple"}}),
        project_no_login_transition("LOCAL-DOCKER", "local", _declared()),
    ]
    for result in results:
        _assert_denied_authority(result)


def test_vocabulary_constants_are_bounded():
    assert CONTRACT == "nexus.no-login-posture/1"
    assert TRUSTED_LOCAL_PAIR == ("LOCAL-DOCKER", "local")
    assert set(BINDING_CLASSES) == {"loopback_only", "non_loopback", "unknown"}
    assert set(DISCLOSURE_MODES) == {"simple", "expert"}
    assert set(DISCLOSURE_POSTURES) == {"simple_default",
                                        "expert_disclosure_eligible",
                                        "fail_closed_default"}
    assert set(CHECK_STATUSES) == {"satisfied", "denied", "unknown"}
    assert set(NEGATIVE_CASES) == {"remote_origin", "cross_origin",
                                   "non_loopback_binding", "unknown_origin"}
    assert isinstance(CHECKS, tuple) and len(CHECKS) == 6
    assert isinstance(OUTCOMES, tuple)
    assert set(OUTCOMES) == {"PRECONDITIONS_PROJECTED",
                             "PROTECTED_PATH_GATE_REQUIRED",
                             "BLOCKED", "NOT_NEGATIVE_CASE"}
    assert PENDING_GATES == ("G06", "G07", "G09", "G13", "G14")
    assert isinstance(FLAGS, tuple) and len(FLAGS) == 9
    assert isinstance(REMAINING_OBLIGATIONS, tuple)
    assert "explicit_qualification_authorization" in REMAINING_OBLIGATIONS


def test_repeat_projection_is_identical_and_inputs_not_mutated():
    declared = _declared()
    attempt = _attempt()
    declared_snapshot = _serialized(declared)
    attempt_snapshot = _serialized(attempt)
    first = project_no_login_transition("LOCAL-DOCKER", "local", declared)
    second = project_no_login_transition("LOCAL-DOCKER", "local", declared)
    assert first == second
    assert _serialized(declared) == declared_snapshot
    assert _serialized(attempt) == attempt_snapshot


# --- 8. L70 oracle pin: project_disclosure_binding non-dict input path ---
#
# L70 independent review (docs/web-control-centre/independent-review-l70-receipt-
# 20261211.md, Q1 "minor unpinned items") disclosed that the non-dict `observed`
# branch of `project_disclosure_binding` (scripts/management_no_login_posture.py,
# module lines 319-322) was not exercised by any test. The tests below pin the
# behavior observed at HEAD bb2d0747f542fe18bb73ae20d09b0eb5d1cc552b: every
# non-dict input returns the SAME fail-closed projection (mode "simple",
# posture/code "fail_closed_default", expert_disclosure_eligible False,
# privileges_granted False) carrying the base authority denials — never an
# exception, never a permissive result. Tests-only pin; the module is
# byte-unmodified.

NON_DICT_OBSERVED_INPUTS = (
    None, "expert", 42, 3.5, [], True, b"expert", {"mode", "simple"},
)


def test_l70_nondict_observed_fails_closed_uniformly():
    for observed in NON_DICT_OBSERVED_INPUTS:
        result = project_disclosure_binding(observed)
        assert result["mode"] == "simple"
        assert result["posture"] == "fail_closed_default"
        assert result["code"] == "fail_closed_default"
        assert result["expert_disclosure_eligible"] is False
        assert result["privileges_granted"] is False


def test_l70_nondict_observed_carries_denied_authority():
    for observed in NON_DICT_OBSERVED_INPUTS:
        result = project_disclosure_binding(observed)
        _assert_denied_authority(result)


def test_l70_nondict_observed_never_raises_and_never_echoes():
    # The non-dict path returns a fixed-vocabulary projection; raising on
    # arbitrary input would be a contract defect, so the plain call pins
    # non-raise, and hostile strings as input are never echoed.
    for observed in (HOSTILE_CANARIES[3], HOSTILE_CANARIES[5], object()):
        result = project_disclosure_binding(observed)
        assert result["posture"] == "fail_closed_default"
        _assert_no_canaries(result)

