"""Frozen oracle: pure bootstrap journey projection (slice S2, map 2026-12-09 §3).

Counterexamples only. No Docker/network/process/host access; fixture data in,
sanitized declarations out. The projection composes existing landed
declarations (preflight, lifecycle, local-journey, status-projection, FA-*
rows) and enumerates the four §2 missing pieces by name. Gap (b) is closed
fixed data solely under the recorded product-owner approval rec-0015 (native
route composed; local Docker route composition open as rec-0016), gap
(c) solely under the recorded product-owner approval rec-0008 and gap
(d) solely under the recorded product-owner approval rec-0011 (per-gap
decisions, 2026-12-26); row (a) stays open. A fixture or any caller
can never close a piece, even (b), (c) or (d): evaluate_journey refuses every
closure claim with gap_closure_unauthorized at every stage.
"""
import json

import pytest

from scripts.management_bootstrap_journey import (
    CONTRACT, FLAGS, HOST_QUALIFICATION, MISSING_PIECES, STAGES,
    STAGE_EVIDENCE, evaluate_journey, journey_contract,
)
from scripts.management_deployment_lifecycle import lifecycle_contract

PAIRS = (("LOCAL-DOCKER", "local", "local_docker"),
         ("DIRECT-SERVER", "direct", "native_systemd"),
         ("DIRECT-SERVER", "ssh", "native_systemd"))

# The four §2 gaps, named, in map lettering (a)-(d).
GAP_NAMES = (
    "release_build_context_allowlist_audit",
    "ordinary_install_procedure_composition",
    "install_to_first_access_handoff_projection",
    "legacy_path_separation_declaration",
)

# The recorded product-owner per-gap closure approvals (exchange rec-0008,
# rec-0011 and rec-0015, 2026-12-26): gap (b) ordinary_install_procedure_composition
# under rec-0015 only (native route composed; local Docker route composition
# open as rec-0016); gap (c) install_to_first_access_handoff_projection
# under rec-0008 only; gap (d) legacy_path_separation_declaration under
# rec-0011 only. Row (a) remains open; no fixture or caller claim may
# close anything, and the journey completion stays unclaimed until all rows
# close.
CLOSED_GAP_B_AUTHORITY = "rec-0015"
CLOSED_GAP_C_AUTHORITY = "rec-0008"
CLOSED_GAP_D_AUTHORITY = "rec-0011"


def observations(**overrides):
    base = {stage: {"evidence": list(STAGE_EVIDENCE[stage])} for stage in STAGES}
    base.update(overrides)
    return base


def read_only_flags(result):
    for field in FLAGS:
        assert result[field] is False


def serialized(result):
    return json.dumps(result, sort_keys=True, default=str)


@pytest.mark.parametrize("profile,invocation,adapter", PAIRS)
def test_journey_contract_declares_ordered_stages_without_authority(
        profile, invocation, adapter):
    result = journey_contract(profile, invocation)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "CONTRACT_ONLY"
    assert result["code"] == "explicit_profile_resolved"
    assert result["profile"] == profile
    assert result["invocation"] == invocation
    assert result["adapter"] == adapter
    # One ordered journey: install -> first-access -> browser -> service.
    assert result["stages"] == ("install", "first_access", "browser", "service")
    assert STAGES == result["stages"]
    read_only_flags(result)


@pytest.mark.parametrize("profile,invocation",
                         [(p, i) for p, i, _ in PAIRS])
def test_each_stage_references_existing_landed_declarations(profile, invocation):
    result = journey_contract(profile, invocation)
    evidence = result["stage_evidence"]
    assert set(evidence) == set(STAGES)
    # Install composes the canonical profile resolver and lifecycle seam.
    assert "management_deployment_preflight" in evidence["install"]
    assert "management_deployment_lifecycle" in evidence["install"]
    # First access references the separately PASS_SCOPED FA rows and the
    # bootstrap module that never starts the routing runtime.
    for row in ("FA-CHECK", "FA-ISSUE95", "FA-BOOT", "GUI95"):
        assert row in evidence["first_access"]
    assert "src/nexus/management/bootstrap.py" in evidence["first_access"]
    # Browser composes the local-journey and status-projection declarations.
    assert "management_local_journey" in evidence["browser"]
    assert "management_status_projection" in evidence["browser"]
    # Service composes the lifecycle phases and the management entrypoint.
    assert "management_deployment_lifecycle" in evidence["service"]
    assert "docker/entrypoint.sh" in evidence["service"]


@pytest.mark.parametrize("profile,invocation", [
    (None, "local"), ("LOCAL-DOCKER", None), ("LOCAL-DOCKER", "ssh"),
    ("SERVER-DOCKER", "ssh"),
])
def test_unknown_pairs_are_rejected_without_escalation(profile, invocation):
    result = journey_contract(profile, invocation)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    read_only_flags(result)


@pytest.mark.parametrize("profile,invocation",
                         [(p, i) for p, i, _ in PAIRS[:1]])
def test_missing_pieces_name_all_four_gaps_with_recorded_c_closure(
        profile, invocation):
    result = journey_contract(profile, invocation)
    pieces = result["missing_pieces"]
    assert len(pieces) == 4
    assert tuple(piece["name"] for piece in pieces) == GAP_NAMES
    by_letter = {piece["gap"]: piece for piece in pieces}
    # Map lettering: (a)+(b) install, (c) first-access, (d) service.
    assert by_letter["(a)"]["stage"] == "install"
    assert by_letter["(b)"]["stage"] == "install"
    assert by_letter["(c)"]["stage"] == "first_access"
    assert by_letter["(d)"]["stage"] == "service"
    # Exact closure state: (b) closed under rec-0015 with the recorded route
    # scope, (c) closed under rec-0008 and (d) closed under rec-0011; row
    # (a) stays open with no closure authority.
    assert by_letter["(a)"]["closed"] is False
    assert by_letter["(b)"]["closed"] is True
    assert by_letter["(b)"]["closure_authority"] == CLOSED_GAP_B_AUTHORITY
    assert by_letter["(b)"]["route_scope"] == {
        "direct_native_server": "composed",
        "local_docker": {"status": "open", "gap": "rec-0016"},
    }
    assert by_letter["(d)"]["closed"] is True
    assert by_letter["(d)"]["closure_authority"] == CLOSED_GAP_D_AUTHORITY
    assert by_letter["(c)"]["closed"] is True
    assert by_letter["(c)"]["closure_authority"] == CLOSED_GAP_C_AUTHORITY
    # No other row may carry a closure authority.
    assert "closure_authority" not in by_letter["(a)"]
    # Closure basis is pinned: exactly the three recorded closures, rec-0015
    # for (b), rec-0008 for (c) and rec-0011 for (d), and nothing else.
    closed = [piece for piece in pieces if piece["closed"] is True]
    assert sorted(piece["gap"] for piece in closed) == ["(b)", "(c)", "(d)"]
    for piece in closed:
        assert piece["closure_authority"] in (
            CLOSED_GAP_B_AUTHORITY, CLOSED_GAP_C_AUTHORITY,
            CLOSED_GAP_D_AUTHORITY)
    # The serialized projection may only carry the three recorded closures.
    assert serialized(result).lower().count('"closed": true') == 3


def test_missing_piece_enumeration_is_independent_of_evaluation():
    composed = evaluate_journey(observations(), "LOCAL-DOCKER", "local")
    declared = journey_contract("LOCAL-DOCKER", "local")
    assert composed["outcome"] == "OK"
    # A fully consistent fixture does not close, hide or reorder the gaps.
    assert composed["missing_pieces"] == declared["missing_pieces"]
    assert tuple(piece["name"] for piece in composed["missing_pieces"]) == GAP_NAMES
    by_letter = {piece["gap"]: piece for piece in composed["missing_pieces"]}
    # The recorded rec-0015, rec-0008 and rec-0011 closures are mirrored
    # exactly; nothing else moves.
    assert by_letter["(b)"]["closed"] is True
    assert by_letter["(b)"]["closure_authority"] == CLOSED_GAP_B_AUTHORITY
    assert by_letter["(c)"]["closed"] is True
    assert by_letter["(c)"]["closure_authority"] == CLOSED_GAP_C_AUTHORITY
    assert by_letter["(d)"]["closed"] is True
    assert by_letter["(d)"]["closure_authority"] == CLOSED_GAP_D_AUTHORITY
    assert by_letter["(a)"]["closed"] is False
    assert "closure_authority" not in by_letter["(a)"]


@pytest.mark.parametrize("profile,invocation",
                         [(p, i) for p, i, _ in PAIRS[:1]])
def test_consistent_fixture_composes_without_authority(profile, invocation):
    result = evaluate_journey(observations(), profile, invocation)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "OK"
    assert result["code"] == "journey_projection_composed"
    assert result["stages"] == STAGES
    assert result["host_qualification"] == HOST_QUALIFICATION
    read_only_flags(result)


@pytest.mark.parametrize("profile,invocation", [
    (None, "local"), ("LOCAL-DOCKER", "ssh"), ("SERVER-DOCKER", "direct"),
])
def test_evaluate_rejects_unsupported_pairs_fail_closed(profile, invocation):
    result = evaluate_journey(observations(), profile, invocation)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    read_only_flags(result)


@pytest.mark.parametrize("observed", [
    None, "journey", 7, [], {1: {}}, {"install": {}},
])
def test_evaluate_rejects_malformed_input(observed):
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] in ("invalid_observation", "insufficient_observation")
    read_only_flags(result)


def test_evaluate_fails_closed_on_unknown_stage():
    observed = observations()
    observed["shutdown"] = {"evidence": []}
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unknown_journey_stage"
    read_only_flags(result)


@pytest.mark.parametrize("missing", STAGES)
def test_evaluate_fails_closed_on_missing_stage(missing):
    observed = observations()
    del observed[missing]
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "insufficient_observation"
    assert result["missing_stages"] == (missing,)
    read_only_flags(result)


@pytest.mark.parametrize("stage", STAGES)
def test_evidence_must_match_landed_declarations_exactly(stage):
    observed = observations()
    observed[stage]["evidence"] = list(STAGE_EVIDENCE[stage])[:-1]
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "stage_evidence_mismatch"
    read_only_flags(result)


@pytest.mark.parametrize("evidence", ["install", None, 3, {}])
def test_malformed_evidence_is_rejected(evidence):
    observed = observations()
    observed["install"]["evidence"] = evidence
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_observation"
    read_only_flags(result)


@pytest.mark.parametrize("stage", STAGES)
def test_fixture_cannot_claim_a_gap_closed_at_any_stage(stage):
    # Inverted probe: even for the recorded closures (b) under rec-0015,
    # (c) under rec-0008 and (d) under rec-0011 — fixed data — a fixture
    # closure claim is never accepted; evaluate_journey stays fail-closed at
    # every stage.
    observed = observations()
    observed[stage]["missing_piece_closed"] = True
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "gap_closure_unauthorized"
    read_only_flags(result)
    # A blocked composition never fabricates or alters closure either: the
    # module-level enumeration is exactly the recorded fixed data.
    for piece in MISSING_PIECES:
        if piece["gap"] == "(b)":
            assert piece["closed"] is True
            assert piece["closure_authority"] == CLOSED_GAP_B_AUTHORITY
        elif piece["gap"] == "(c)":
            assert piece["closed"] is True
            assert piece["closure_authority"] == CLOSED_GAP_C_AUTHORITY
        elif piece["gap"] == "(d)":
            assert piece["closed"] is True
            assert piece["closure_authority"] == CLOSED_GAP_D_AUTHORITY
        else:
            assert piece["closed"] is False
            assert "closure_authority" not in piece


@pytest.mark.parametrize("stage", STAGES)
def test_fixture_closure_claim_payload_is_never_echoed(stage):
    # Closure-claim payloads (including hostile text and gap lettering)
    # never appear in any result, blocked or composed.
    observed = observations()
    observed[stage]["missing_piece_closed"] = True
    observed[stage]["closure_authority"] = "CANARY_FORGED_AUTHORITY"
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "gap_closure_unauthorized"
    assert "CANARY_FORGED_AUTHORITY" not in serialized(result)


def test_stage_entries_must_be_dicts():
    observed = observations()
    observed["browser"] = "gate_required"
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_observation"
    read_only_flags(result)


def test_observed_values_are_never_echoed():
    hostile = "/etc/shadow token=secret-value C:\\Users\\private regions\\eu-de"
    observed = observations()
    observed["install"]["note"] = hostile
    observed["install"]["evidence"] = list(STAGE_EVIDENCE["install"])
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "OK"
    assert hostile not in serialized(result)
    assert "secret-value" not in serialized(result)


def test_hostile_stage_key_is_rejected_without_echo():
    observed = observations()
    observed["../../etc/passwd"] = {"evidence": []}
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unknown_journey_stage"
    assert "passwd" not in serialized(result)


def test_journey_contract_matches_lifecycle_composition():
    # The install-stage composition must agree with the canonical lifecycle
    # seam for the same resolved pair (no drift between the two declarations).
    for profile, invocation, _adapter in PAIRS:
        journey = journey_contract(profile, invocation)
        lifecycle = lifecycle_contract(profile, invocation)
        assert journey["outcome"] == lifecycle["outcome"] == "CONTRACT_ONLY"
        assert journey["adapter"] == lifecycle["adapter"]


def test_module_exposes_no_host_or_process_surface():
    import scripts.management_bootstrap_journey as module
    surface = set(dir(module))
    for forbidden in ("subprocess", "socket", "system", "popen", "requests",
                      "urlopen", "shutil"):
        assert forbidden not in surface
