"""ND-04 local vertical journey fixture oracle (frozen before implementation).

Frozen semantic oracle for the pure local-journey projection seam under
DEPLOYMENT-SPECIFICATION.md section 0.8 (ND-04 row, line 111; comparison
directive, line 118): trusted-local access-gate decision, Simple/Expert
progressive-disclosure eligibility, and stable local startup/launch posture.

Oracle areas (frozen):
  1. Access-gate precedence: loopback-qualified LOCAL origin projects
     gate_not_required; qualified remote origins project gate_required;
     unknown/ambiguous/malformed origins fail closed to blocked.
  2. Disclosure eligibility: expert disclosure only when the expert mode is
     explicitly requested and eligible; simple is the default posture.
  3. Startup posture: idempotent start (already_running), fresh start
     (started), and failed_start states project distinctly; failed starts
     never claim running.
  4. Adversarial inputs: paths, URLs with credentials, arbitrary strings and
     hostile canaries are sanitized to fixed vocabulary; nothing is echoed.
  5. Authority: all flags False; host_qualification PENDING_AUTHORIZATION
     (G06/G07/G09/G13/G14 remain pending; actual browser, host reboot and
     live loopback qualification are owned by qualified runs).

Flow-level comparison (actual task flows, not static screenshots) is deferred
to qualified runs; this seam projects gate/disclosure decisions only.
"""

import json

from scripts.management_local_journey import (
    CODES, CONTRACT, DISCLOSURE_MODES, DISCLOSURE_POSTURES, FLAGS,
    GATE_POSTURES, HOST_QUALIFICATION, ORIGIN_CLASSES, STARTUP_STATES,
    project_access_gate, project_disclosure, project_local_journey,
    project_startup,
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


def _local_observed(origin_class="loopback", verified=True):
    return {
        "origin": {"class": origin_class, "verified_loopback": verified},
        "disclosure": {"mode": "simple"},
        "startup": {"state": "started"},
    }


# --- 1. access-gate decision ---

def test_loopback_qualified_local_projects_no_routine_gate():
    result = project_access_gate(_local_observed(), "LOCAL-DOCKER", "local")
    assert result["outcome"] == "gate_not_required"
    assert result["posture"] == "local_loopback_no_routine_gate"
    assert result["code"] == "local_loopback_no_routine_gate"


def test_remote_origin_projects_gate_required():
    result = project_access_gate(_local_observed(origin_class="remote",
                                                  verified=False),
                                 "LOCAL-DOCKER", "local")
    assert result["outcome"] == "gate_required"
    assert result["posture"] == "account_gate_required"


def test_unknown_origin_fails_closed_to_blocked():
    result = project_access_gate(_local_observed(origin_class="unknown"),
                                 "LOCAL-DOCKER", "local")
    assert result["outcome"] == "blocked"
    assert result["posture"] == "fail_closed_blocked"


def test_ambiguous_origin_fails_closed_to_blocked():
    # verified_loopback present but not a bool: ambiguous, fail closed.
    observed = {"origin": {"class": "loopback", "verified_loopback": "yes"}}
    result = project_access_gate(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "blocked"


def test_missing_origin_fails_closed_to_blocked():
    result = project_access_gate({"disclosure": {"mode": "simple"}},
                                 "LOCAL-DOCKER", "local")
    assert result["outcome"] == "blocked"


def test_server_profile_keeps_protected_gate_path():
    # Direct-server journey never drops the routine account gate here.
    result = project_access_gate(_local_observed(), "DIRECT-SERVER", "direct")
    assert result["outcome"] == "gate_required"
    assert result["posture"] == "account_gate_required"


def test_invalid_pair_fails_closed():
    result = project_access_gate(_local_observed(), "LOCAL-DOCKER", "ssh")
    assert result["outcome"] == "blocked"


def test_non_dict_observation_fails_closed():
    result = project_access_gate("not-a-dict", "LOCAL-DOCKER", "local")
    assert result["outcome"] == "blocked"
    assert result["code"] == "invalid_input"


# --- 2. Simple/Expert progressive-disclosure eligibility ---

def test_simple_is_default_disclosure_posture():
    result = project_disclosure(_local_observed())
    assert result["mode"] == "simple"
    assert result["posture"] == "simple_default"
    assert result["expert_disclosure_eligible"] is False


def test_expert_disclosure_eligible_when_explicitly_requested():
    observed = _local_observed()
    observed["disclosure"] = {"mode": "expert", "explicit_request": True}
    result = project_disclosure(observed)
    assert result["mode"] == "expert"
    assert result["posture"] == "expert_disclosure_eligible"
    assert result["expert_disclosure_eligible"] is True


def test_expert_without_explicit_request_falls_back_to_simple():
    observed = _local_observed()
    observed["disclosure"] = {"mode": "expert", "explicit_request": False}
    result = project_disclosure(observed)
    assert result["mode"] == "simple"
    assert result["expert_disclosure_eligible"] is False


def test_unknown_mode_fails_closed():
    observed = _local_observed()
    observed["disclosure"] = {"mode": "wizard"}
    result = project_disclosure(observed)
    assert result["mode"] == "simple"
    assert result["posture"] == "fail_closed_default"


def test_missing_disclosure_defaults_to_simple():
    result = project_disclosure({"origin": {"class": "loopback",
                                            "verified_loopback": True}})
    assert result["mode"] == "simple"
    assert result["expert_disclosure_eligible"] is False


# --- 3. startup/launch posture ---

def test_started_state_projects_started():
    result = project_startup({"startup": {"state": "started"}})
    assert result["state"] == "started"
    assert result["running"] is True


def test_idempotent_start_projects_already_running():
    result = project_startup({"startup": {"state": "already_running"}})
    assert result["state"] == "already_running"
    assert result["running"] is True
    assert result["code"] == "already_running"


def test_failed_start_projects_failed_start_not_running():
    result = project_startup({"startup": {"state": "failed"}})
    assert result["state"] == "failed_start"
    assert result["running"] is False
    assert result["code"] == "startup_failed"


def test_unknown_startup_state_fails_closed():
    result = project_startup({"startup": {"state": "bogus"}})
    assert result["state"] == "unknown"
    assert result["running"] is False


def test_missing_startup_fails_closed():
    result = project_startup({})
    assert result["state"] == "unknown"
    assert result["running"] is False


# --- 4. adversarial inputs sanitized to fixed vocabulary ---

def test_hostile_origin_string_never_echoed():
    observed = _local_observed()
    observed["origin"] = {"class": HOSTILE_CANARIES[1],
                          "verified_loopback": True,
                          "note": HOSTILE_CANARIES[3]}
    result = project_access_gate(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "blocked"
    _assert_no_canaries(result)


def test_url_with_credentials_never_echoed():
    observed = {"origin": {"class": "loopback", "verified_loopback": True,
                           "url": "https://user:" + HOSTILE_CANARIES[3] + "@host"}}
    result = project_access_gate(observed, "LOCAL-DOCKER", "local")
    _assert_no_canaries(result)


def test_path_canary_never_echoed():
    observed = {"startup": {"state": "started", "log": HOSTILE_CANARIES[4]}}
    result = project_startup(observed)
    assert result["state"] == "started"
    _assert_no_canaries(result)


def test_arbitrary_strings_never_echoed():
    observed = _local_observed()
    observed["disclosure"] = {"mode": HOSTILE_CANARIES[0],
                              "note": HOSTILE_CANARIES[5]}
    result = project_disclosure(observed)
    assert result["mode"] == "simple"
    _assert_no_canaries(result)


def test_combined_projection_sanitized():
    observed = _local_observed()
    observed["extra"] = HOSTILE_CANARIES[6]
    result = project_local_journey(observed, "LOCAL-DOCKER", "local")
    _assert_no_canaries(result)


def test_hostile_profile_string_never_echoed():
    # Orchestrator review finding: raw profile/invocation strings must not be
    # echoed. An arbitrary hostile profile is unsupported -> blocked, None,
    # and the canary is absent from every field.
    result = project_access_gate(_local_observed(), HOSTILE_CANARIES[0], "local")
    assert result["outcome"] == "blocked"
    assert result["code"] == "unsupported_profile_or_invocation"
    assert result["profile"] is None
    _assert_no_canaries(result)
    combined = project_local_journey(_local_observed(), HOSTILE_CANARIES[0],
                                     HOSTILE_CANARIES[2])
    assert combined["profile"] is None
    assert combined["invocation"] is None
    _assert_no_canaries(combined)


def test_valid_pair_emits_fixed_vocabulary_tokens():
    # Fixed-vocabulary round-trip: only known tokens are echoed, unchanged.
    result = project_access_gate(_local_observed(), "LOCAL-DOCKER", "local")
    assert result["profile"] == "LOCAL-DOCKER"
    assert result["invocation"] == "local"
    combined = project_local_journey(_local_observed(), "DIRECT-SERVER", "ssh")
    assert combined["profile"] == "DIRECT-SERVER"
    assert combined["invocation"] == "ssh"


# --- 5. authority, vocabulary, determinism ---

def test_every_projection_carries_pending_authority():
    results = [
        project_access_gate(_local_observed(), "LOCAL-DOCKER", "local"),
        project_access_gate("not-a-dict", "LOCAL-DOCKER", "local"),
        project_disclosure(_local_observed()),
        project_startup({"startup": {"state": "started"}}),
        project_local_journey(_local_observed(), "LOCAL-DOCKER", "local"),
    ]
    for result in results:
        assert result["contract"] == CONTRACT
        assert result["host_qualification"] == HOST_QUALIFICATION
        for flag in FLAGS:
            assert result["flags"][flag] is False


def test_vocabulary_constants_are_bounded_tuples():
    assert isinstance(CONTRACT, str)
    assert set(ORIGIN_CLASSES) == {"loopback", "remote", "unknown"}
    assert set(GATE_POSTURES) == {"local_loopback_no_routine_gate",
                                  "account_gate_required", "fail_closed_blocked"}
    assert set(DISCLOSURE_MODES) == {"simple", "expert"}
    assert set(DISCLOSURE_POSTURES) == {"simple_default",
                                        "expert_disclosure_eligible",
                                        "fail_closed_default"}
    assert set(STARTUP_STATES) == {"started", "already_running",
                                   "failed_start", "unknown"}
    assert isinstance(FLAGS, tuple)
    assert isinstance(CODES, tuple)


def test_codes_cover_every_emitted_code():
    emitted = set()
    emitted.update({"local_loopback_no_routine_gate", "account_gate_required",
                    "invalid_input", "unsupported_profile_or_invocation",
                    "simple_default", "expert_disclosure_eligible",
                    "fail_closed_default", "started", "already_running",
                    "startup_failed", "unknown_state"})
    assert set(CODES) >= emitted


def test_repeat_projection_is_identical_and_inputs_not_mutated():
    observed = _local_observed()
    snapshot = json.loads(_serialized(observed))
    first = project_local_journey(observed, "LOCAL-DOCKER", "local")
    second = project_local_journey(observed, "LOCAL-DOCKER", "local")
    assert first == second
    assert json.loads(_serialized(observed)) == snapshot


def test_combined_journey_projects_all_three_sub_postures():
    observed = _local_observed(origin_class="loopback", verified=True)
    observed["disclosure"] = {"mode": "expert", "explicit_request": True}
    observed["startup"] = {"state": "already_running"}
    result = project_local_journey(observed, "LOCAL-DOCKER", "local")
    assert result["access_gate"]["outcome"] == "gate_not_required"
    assert result["disclosure"]["posture"] == "expert_disclosure_eligible"
    assert result["startup"]["state"] == "already_running"
