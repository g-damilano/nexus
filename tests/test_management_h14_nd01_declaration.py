"""H14/ND-01 declaration seam oracle (frozen before implementation).

Semantic oracle for the pure H14/ND-01 declaration and composition seam
(`scripts/management_h14_nd01_declaration.py`, contract
`nexus.h14-nd01-declaration/1`) under DEPLOYMENT-SPECIFICATION.md line 108
(ND-01 gate: no unintended login removal), line 69 (qualified single-owner
loopback mode without routine account gate; host ownership + loopback/origin/
CSRF boundary; no login-free remote admin), and
deployment-profiles-v1.md lines 73-74 (installer code must not consume
`target_access` as a runtime auth switch). Ledger basis:
remaining-slice-ledger-20261209.md:62 (§1 H14 row) and :79 (§2a H14 row).

The H14 config-present runtime leg (actual `nexus.runtime_service` execution,
docker/run-runtime.sh:23-26 -> src/nexus/runtime_service.py:11-28) is declared
GATED with reason `would_attempt_vpn_operation`; guard legs A/B are recorded as
PASS fixed data (count-124) and never re-qualified. The ND-04 posture contract
is consumed read-only: its denials stand. Every readiness/realization/
authority flag is hardcoded False; host qualification PENDING_AUTHORIZATION;
no leg closed, no no-login enablement, no H14 closure.

Oracle areas (frozen):
  1. Authority: every result denies readiness/realization/authorization — all
     FLAGS False, live_posture_changed False, h14_closure_claimed False,
     no_login_enabled_claimed False, host_qualification PENDING_AUTHORIZATION.
  2. Protected server path: DIRECT-SERVER/direct and DIRECT-SERVER/ssh keep
     PROTECTED_PATH_GATE_REQUIRED; no posture projection is composed.
  3. Fixed leg data: the config-present leg is enumerated GATED with reason
     `would_attempt_vpn_operation` and closed False; guard legs A/B recorded
     PASS with requalified_here False.
  4. Posture composition: the trusted-local projection carries the posture
     module's own fail-closed denial (all posture flags False,
     transition_authorized False); remaining obligations carried.
  5. Adversarial inputs: hostile canaries never echoed; unknown inputs
     normalize to fail-closed codes; unsupported pairs BLOCKED.
  6. No host/process/filesystem surface; determinism and non-mutation.
  7. Regression pins: importing/calling this seam does not mutate the posture
     module's flags or the frozen resolver's contract output.
"""
import json

import scripts.management_deployment_preflight as resolver_module
import scripts.management_h14_nd01_declaration as declaration_module
import scripts.management_no_login_posture as posture_module
from scripts.management_h14_nd01_declaration import (
    CODES, CONTRACT, FLAGS, H14_GUARD_LEGS, H14_OPEN_OBLIGATIONS,
    HOST_QUALIFICATION, LEDGER_REFERENCES, OUTCOMES, PAIRS,
    SPEC_GATE_REFERENCES, declaration,
)
from scripts.management_no_login_posture import (
    FLAGS as POSTURE_FLAGS, PENDING_GATES, REMAINING_OBLIGATIONS,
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


def _assert_denied_authority(result):
    assert result["contract"] == CONTRACT
    assert result["host_qualification"] == HOST_QUALIFICATION
    assert result["host_qualification"] == "PENDING_AUTHORIZATION"
    assert result["pending_gates"] == PENDING_GATES
    assert result["live_posture_changed"] is False
    assert result["h14_closure_claimed"] is False
    assert result["no_login_enabled_claimed"] is False
    for flag in FLAGS:
        assert result["flags"][flag] is False


# --- 1. authority: never readiness, never realization ---

def test_local_declaration_is_never_readiness_or_realization():
    result = declaration("LOCAL-DOCKER", "local")
    assert result["outcome"] == "DECLARATION_COMPOSED"
    assert result["code"] == "declaration_composed"
    for flag in ("no_login_ready", "realized", "transition_authorized",
                 "authentication_change_authorized", "h14_leg_closed"):
        assert result["flags"][flag] is False
    assert result["no_login_enabled_claimed"] is False
    assert result["h14_closure_claimed"] is False
    assert result["remaining_obligations"] == REMAINING_OBLIGATIONS


def test_server_declarations_are_never_readiness_or_realization():
    for profile, invocation in (("DIRECT-SERVER", "direct"),
                                ("DIRECT-SERVER", "ssh")):
        result = declaration(profile, invocation)
        assert result["outcome"] == "PROTECTED_PATH_GATE_REQUIRED"
        for flag in FLAGS:
            assert result["flags"][flag] is False


def test_every_result_carries_denied_authority():
    results = [
        declaration("LOCAL-DOCKER", "local"),
        declaration("DIRECT-SERVER", "direct"),
        declaration("DIRECT-SERVER", "ssh"),
        declaration("LOCAL-DOCKER", "ssh"),
        declaration("not-a-profile", "local"),
        declaration(None, None),
    ]
    for result in results:
        _assert_denied_authority(result)


# --- 2. protected server path never transitions ---

def test_direct_server_direct_keeps_protected_gate():
    result = declaration("DIRECT-SERVER", "direct")
    assert result["outcome"] == "PROTECTED_PATH_GATE_REQUIRED"
    assert result["code"] == "protected_path_gate_required"
    assert "posture_projection" not in result
    _assert_denied_authority(result)


def test_direct_server_ssh_keeps_protected_gate():
    result = declaration("DIRECT-SERVER", "ssh")
    assert result["outcome"] == "PROTECTED_PATH_GATE_REQUIRED"
    assert result["code"] == "protected_path_gate_required"
    _assert_denied_authority(result)


# --- 3. fixed leg data: config-present leg gated, guard legs PASS ---

def test_config_present_leg_is_gated_with_vpn_reason():
    assert len(H14_OPEN_OBLIGATIONS) == 1
    leg = H14_OPEN_OBLIGATIONS[0]
    assert leg["leg"] == "config_present_runtime"
    assert leg["status"] == "GATED"
    assert leg["reason"] == "would_attempt_vpn_operation"
    assert leg["closed"] is False
    assert "docker/run-runtime.sh:23-26" in leg["source"]
    assert "src/nexus/runtime_service.py:11-28" in leg["source"]
    assert leg["closure_authority"] == \
        "separate_live_authority_plus_vpn_safe_config"


def test_gated_leg_travels_with_every_result():
    for profile, invocation in (("LOCAL-DOCKER", "local"),
                                ("DIRECT-SERVER", "direct")):
        result = declaration(profile, invocation)
        assert result["h14_open_obligations"] == H14_OPEN_OBLIGATIONS
        blob = _serialized(result["h14_open_obligations"])
        assert "would_attempt_vpn_operation" in blob


def test_guard_legs_a_and_b_are_pass_fixed_data_not_requalified():
    assert len(H14_GUARD_LEGS) == 2
    legs = {leg["leg"]: leg for leg in H14_GUARD_LEGS}
    assert legs["A"]["name"] == "missing_config_guard"
    assert legs["A"]["source"] == "docker/run-runtime.sh:8-11"
    assert legs["A"]["status"] == "PASS"
    assert legs["A"]["evidence"] == "count-124"
    assert legs["B"]["name"] == "regions_dir_guard"
    assert legs["B"]["source"] == "docker/run-runtime.sh:15-21"
    assert legs["B"]["status"] == "PASS"
    assert legs["B"]["evidence"] == "count-124"
    for leg in H14_GUARD_LEGS:
        assert leg["requalified_here"] is False
    result = declaration("LOCAL-DOCKER", "local")
    assert result["h14_guard_legs"] == H14_GUARD_LEGS


def test_ledger_and_spec_references_are_fixed_data():
    assert LEDGER_REFERENCES == (
        "docs/web-control-centre/remaining-slice-ledger-20261209.md:62",
        "docs/web-control-centre/remaining-slice-ledger-20261209.md:79",
    )
    assert SPEC_GATE_REFERENCES == (
        "docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md:108",
    )
    result = declaration("LOCAL-DOCKER", "local")
    assert result["ledger_references"] == LEDGER_REFERENCES
    assert result["spec_gate_references"] == SPEC_GATE_REFERENCES


# --- 4. posture composition is read-only and fail-closed ---

def test_local_posture_projection_carries_posture_denial():
    result = declaration("LOCAL-DOCKER", "local")
    projection = result["posture_projection"]
    assert projection["outcome"] == "BLOCKED"
    assert projection["code"] == "invalid_declaration"
    assert result["posture_outcome"] == "BLOCKED"
    assert result["posture_code"] == "invalid_declaration"
    # The posture module's own authority denials stand in the composition.
    for flag in POSTURE_FLAGS:
        assert projection["flags"][flag] is False
    assert projection["transition_authorized"] is False
    assert projection["live_posture_changed"] is False
    assert projection["host_qualification"] == "PENDING_AUTHORIZATION"
    assert projection["remaining_obligations"] == REMAINING_OBLIGATIONS


def test_posture_composition_never_enables_no_login():
    result = declaration("LOCAL-DOCKER", "local")
    blob = _serialized(result)
    # No truthy no-login enablement token anywhere in the projection.
    assert '"no_login_enabled": true' not in blob
    assert result["no_login_enabled_claimed"] is False
    assert result["flags"]["transition_authorized"] is False
    assert result["flags"]["no_login_ready"] is False
    projection = result["posture_projection"]
    assert projection["flags"]["no_login_ready"] is False
    assert projection["transition_authorized"] is False


# --- 5. adversarial sanitization and fail-closed normalization ---

def test_hostile_profile_string_never_echoed():
    result = declaration(HOSTILE_CANARIES[0], HOSTILE_CANARIES[2])
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    assert result["profile"] is None
    assert result["invocation"] is None
    _assert_no_canaries(result)


def test_hostile_invocation_never_echoed():
    result = declaration("LOCAL-DOCKER", HOSTILE_CANARIES[5])
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    _assert_no_canaries(result)


def test_non_string_inputs_normalize_to_fail_closed_codes():
    for profile, invocation in ((None, None), (42, "local"), ("LOCAL-DOCKER", 42),
                                ([], {}), (True, False)):
        result = declaration(profile, invocation)
        assert result["outcome"] == "BLOCKED"
        assert result["code"] in ("invalid_input",
                                  "unsupported_profile_or_invocation")
        assert result["code"] in CODES
        _assert_no_canaries(result)


def test_valid_pairs_emit_fixed_vocabulary_tokens():
    result = declaration("LOCAL-DOCKER", "local")
    assert result["profile"] == "LOCAL-DOCKER"
    assert result["invocation"] == "local"
    server = declaration("DIRECT-SERVER", "ssh")
    assert server["profile"] == "DIRECT-SERVER"
    assert server["invocation"] == "ssh"


# --- 6. unsupported profile/invocation fails closed ---

def test_unsupported_pair_fails_closed():
    result = declaration("LOCAL-DOCKER", "ssh")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    _assert_denied_authority(result)


def test_unknown_profile_fails_closed():
    result = declaration("DIRECT-SERVER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    _assert_denied_authority(result)


# --- 7. vocabulary, surface, determinism ---

def test_vocabulary_constants_are_bounded():
    assert CONTRACT == "nexus.h14-nd01-declaration/1"
    assert set(OUTCOMES) == {"DECLARATION_COMPOSED",
                             "PROTECTED_PATH_GATE_REQUIRED", "BLOCKED"}
    assert isinstance(CODES, tuple) and len(CODES) == 4
    assert set(CODES) == {"declaration_composed",
                          "protected_path_gate_required",
                          "unsupported_profile_or_invocation",
                          "invalid_input"}
    assert isinstance(FLAGS, tuple) and len(FLAGS) == 8
    assert PAIRS == (("LOCAL-DOCKER", "local"), ("DIRECT-SERVER", "direct"),
                     ("DIRECT-SERVER", "ssh"))
    assert HOST_QUALIFICATION == "PENDING_AUTHORIZATION"


def test_module_exposes_no_host_or_process_surface():
    surface = set(dir(declaration_module))
    for forbidden in ("subprocess", "socket", "system", "popen", "requests",
                      "urlopen", "shutil"):
        assert forbidden not in surface


def test_repeat_declaration_is_identical_and_inputs_not_mutated():
    first = declaration("LOCAL-DOCKER", "local")
    second = declaration("LOCAL-DOCKER", "local")
    assert first == second
    server_first = declaration("DIRECT-SERVER", "direct")
    server_second = declaration("DIRECT-SERVER", "direct")
    assert server_first == server_second


# --- 8. regression pins: imported modules are not mutated ---

def test_posture_module_flags_unchanged_after_declaration():
    posture_flags_before = tuple(posture_module.FLAGS)
    posture_qualification_before = posture_module.HOST_QUALIFICATION
    gates_before = tuple(posture_module.PENDING_GATES)
    obligations_before = tuple(posture_module.REMAINING_OBLIGATIONS)
    trusted_pair_before = posture_module.TRUSTED_LOCAL_PAIR

    declaration("LOCAL-DOCKER", "local")
    declaration("DIRECT-SERVER", "direct")

    assert tuple(posture_module.FLAGS) == posture_flags_before
    assert posture_module.HOST_QUALIFICATION == posture_qualification_before
    assert tuple(posture_module.PENDING_GATES) == gates_before
    assert tuple(posture_module.REMAINING_OBLIGATIONS) == obligations_before
    assert posture_module.TRUSTED_LOCAL_PAIR == trusted_pair_before


def test_resolver_contract_unchanged_after_declaration():
    contract_before = dict(resolver_module.deployment_profile_contract(
        "LOCAL-DOCKER", "local"))
    server_before = dict(resolver_module.deployment_profile_contract(
        "DIRECT-SERVER", "ssh"))

    declaration("LOCAL-DOCKER", "local")
    declaration("DIRECT-SERVER", "ssh")

    assert dict(resolver_module.deployment_profile_contract(
        "LOCAL-DOCKER", "local")) == contract_before
    assert dict(resolver_module.deployment_profile_contract(
        "DIRECT-SERVER", "ssh")) == server_before


def test_seam_reference_helpers_are_read_only():
    # The read-only reference helpers return fixed data and never mutate.
    assert declaration_module.posture_flag_vocabulary() == tuple(
        posture_module.FLAGS)
    assert declaration_module.posture_host_qualification() == \
        posture_module.HOST_QUALIFICATION
    # Calling them changes nothing in either module.
    assert tuple(posture_module.FLAGS) == tuple(
        declaration_module.posture_flag_vocabulary())
