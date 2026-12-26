"""Frozen oracle: journey gap (b) recorded closure under rec-0015 (RED slice).

Oracle-first: this file pins the target fixed data for gap
``(b) ordinary_install_procedure_composition`` BEFORE the production
declarations are flipped, following the rec-0008 gap-(c) and rec-0011
gap-(d) closure precedents: the closure basis is a recorded product-owner
approval carried as fixed data in ``scripts/management_bootstrap_journey.py``
MISSING_PIECES row (b) (``closed: True`` with ``closure_authority:
"rec-0015"`` and an explicit route-scope declaration), mirrored exactly by
``scripts/management_ordinary_install.py`` JOURNEY_GAP_B.

Route scope (rec-0015): the direct/native server route is composed (the
runbook-qualified 14-step ordinary-install procedure); the local Docker
route composition is NOT composed here and stays recorded as open gap
rec-0016. Row (a) stays open; rows (c) and (d) keep their recorded
rec-0008/rec-0011 closures unchanged.

Invariants that hold in BOTH states (current open-(b) and recorded-closed-(b)):
evaluate_journey refuses every fixture closure claim at every stage,
including an install-stage claim, with BLOCKED gap_closure_unauthorized; a
forged closure authority canary is never echoed; every journey authority
flag and every ordinary-install authority flag — including ``gap_b_closed``
and the top-level ``gap_closed`` — is hardcoded False in every result; the
ordinary-install authority posture stays PENDING_AUTHORIZATION; no host,
network, Docker engine or runtime surface is touched. Pure in-process
text/fixture evaluation only, via scripts/safe_pytest.py.
"""
import json

import pytest

from scripts.management_bootstrap_journey import (
    CONTRACT, FLAGS as JOURNEY_FLAGS, MISSING_PIECES, STAGES, STAGE_EVIDENCE,
    evaluate_journey, journey_contract,
)
from scripts.management_ordinary_install import (
    AUTHORITY, FLAGS as INSTALL_FLAGS, JOURNEY_GAP_B, procedure_projection,
)

# The recorded product-owner per-gap closure approvals (gap-by-gap decisions):
# rec-0008 closed row (c) only; rec-0011 closed row (d) only; rec-0015 closes
# row (b) only, on the direct/native server route as landed. Row (a) remains
# open. No fixture or caller claim may close anything.
CLOSED_GAP_B_AUTHORITY = "rec-0015"
CLOSED_GAP_C_AUTHORITY = "rec-0008"
CLOSED_GAP_D_AUTHORITY = "rec-0011"
RECORDED_AUTHORITIES = (
    CLOSED_GAP_B_AUTHORITY, CLOSED_GAP_C_AUTHORITY, CLOSED_GAP_D_AUTHORITY)

# The exact recorded route scope for row (b): native route composed; the
# local Docker route composition stays open as rec-0016 (NOT composed here).
GAP_B_ROUTE_SCOPE = {
    "direct_native_server": "composed",
    "local_docker": {"status": "open", "gap": "rec-0016"},
}

# The exact target fixed data for MISSING_PIECES row (b).
GAP_B_ROW = {
    "gap": "(b)",
    "name": "ordinary_install_procedure_composition",
    "stage": "install",
    "closed": True,
    "closure_authority": CLOSED_GAP_B_AUTHORITY,
    "route_scope": GAP_B_ROUTE_SCOPE,
}

# The exact target mirror in scripts/management_ordinary_install.py.
JOURNEY_GAP_B_ROW = dict(GAP_B_ROW,
                         journey_module="scripts/management_bootstrap_journey.py")


def observations(**overrides):
    base = {stage: {"evidence": list(STAGE_EVIDENCE[stage])} for stage in STAGES}
    base.update(overrides)
    return base


def journey_read_only_flags(result):
    for field in JOURNEY_FLAGS:
        assert result[field] is False


def install_read_only_flags(result):
    for field in INSTALL_FLAGS:
        assert result["flags"][field] is False


def serialized(result):
    return json.dumps(result, sort_keys=True, default=str)


def gap_b_piece(pieces):
    return next(piece for piece in pieces if piece["gap"] == "(b)")


# --- Fixed data: row (b) closed solely under rec-0015 -------------------------


def test_missing_pieces_gap_b_is_exact_recorded_closure():
    """MISSING_PIECES row (b) is the exact recorded fixed data: closed True
    with closure_authority rec-0015 and the recorded route scope — nothing
    else about the row moves."""
    piece = gap_b_piece(MISSING_PIECES)
    assert piece == GAP_B_ROW


def test_gap_b_route_scope_is_native_composed_docker_open():
    """The route scope declares exactly the rec-0015 decision: the
    direct/native server route is composed; the local Docker route
    composition stays open as rec-0016 and is never claimed composed."""
    scope = gap_b_piece(MISSING_PIECES)["route_scope"]
    assert scope == GAP_B_ROUTE_SCOPE
    assert scope["direct_native_server"] == "composed"
    assert scope["local_docker"]["status"] == "open"
    assert scope["local_docker"]["gap"] == "rec-0016"


def test_fixed_enumeration_preserves_all_recorded_states():
    """The four §2 rows keep their exact recorded states: (a) open with no
    closure authority, (b) closed solely under rec-0015, (c) closed solely
    under rec-0008, (d) closed solely under rec-0011. Exactly three rows are
    closed and no other row carries any authority token."""
    assert len(MISSING_PIECES) == 4
    by_letter = {piece["gap"]: piece for piece in MISSING_PIECES}
    assert sorted(by_letter) == ["(a)", "(b)", "(c)", "(d)"]
    assert by_letter["(a)"]["closed"] is False
    assert "closure_authority" not in by_letter["(a)"]
    assert by_letter["(b)"] == GAP_B_ROW
    assert by_letter["(c)"]["closed"] is True
    assert by_letter["(c)"]["closure_authority"] == CLOSED_GAP_C_AUTHORITY
    assert by_letter["(d)"]["closed"] is True
    assert by_letter["(d)"]["closure_authority"] == CLOSED_GAP_D_AUTHORITY
    closed = [piece for piece in MISSING_PIECES if piece["closed"] is True]
    assert sorted(piece["gap"] for piece in closed) == ["(b)", "(c)", "(d)"]
    for piece in closed:
        assert piece["closure_authority"] in RECORDED_AUTHORITIES


@pytest.mark.parametrize("profile,invocation", [
    ("LOCAL-DOCKER", "local"),
    ("DIRECT-SERVER", "direct"),
    ("DIRECT-SERVER", "ssh"),
])
def test_journey_projection_mirrors_the_recorded_gap_states(profile, invocation):
    """Both journey declarations carry the fixed rows verbatim; the serialized
    projection carries exactly the three recorded closures and nothing else."""
    result = journey_contract(profile, invocation)
    assert result["missing_pieces"] == list(MISSING_PIECES)
    assert gap_b_piece(result["missing_pieces"]) == GAP_B_ROW
    assert serialized(result).lower().count('"closed": true') == 3


# --- Mirror consistency: JOURNEY_GAP_B -----------------------------------------


def test_journey_gap_b_constant_mirrors_the_recorded_closure():
    """scripts/management_ordinary_install.JOURNEY_GAP_B carries the same row
    identity, the same recorded closure state and the same route scope as
    MISSING_PIECES row (b), plus its journey_module reference."""
    assert JOURNEY_GAP_B == JOURNEY_GAP_B_ROW
    assert JOURNEY_GAP_B["closed"] is True
    assert JOURNEY_GAP_B["closure_authority"] == CLOSED_GAP_B_AUTHORITY
    assert JOURNEY_GAP_B["route_scope"] == GAP_B_ROUTE_SCOPE


def test_projection_carries_the_recorded_gap_b_mirror_with_no_authority():
    """The ordinary-install projection carries the recorded gap (b) mirror
    while every authority/enablement/readiness flag — including
    ``gap_b_closed`` and the top-level ``gap_closed`` — stays False and the
    authority posture stays PENDING_AUTHORIZATION."""
    result = procedure_projection()
    assert result["journey_gap"] == JOURNEY_GAP_B
    assert result["authority"] == AUTHORITY == "PENDING_AUTHORIZATION"
    install_read_only_flags(result)
    assert "gap_b_closed" in INSTALL_FLAGS
    assert result["flags"]["gap_b_closed"] is False
    assert result["gap_closed"] is False
    assert result["host_contacted"] is False
    assert result["runtime_changed"] is False


# --- Fail-closed invariants: fixture claims never close anything ---------------


@pytest.mark.parametrize("stage", STAGES)
def test_unauthorized_closure_claim_is_blocked_at_every_stage(stage):
    """A fixture closure claim — including an install-stage claim that points
    at the now-recorded row (b) — is refused with BLOCKED
    gap_closure_unauthorized; the fixed enumeration is never altered by the
    claim, and no claim payload is echoed."""
    observed = observations()
    observed[stage]["missing_piece_closed"] = True
    observed[stage]["closure_authority"] = "CANARY_FORGED_AUTHORITY"
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "gap_closure_unauthorized"
    assert result["contract"] == CONTRACT
    journey_read_only_flags(result)
    assert "CANARY_FORGED_AUTHORITY" not in serialized(result)
    # The module-level fixed data is exactly the recorded states, unchanged:
    # (a) open, (b) rec-0015, (c) rec-0008, (d) rec-0011 — closed by record
    # only.
    assert gap_b_piece(MISSING_PIECES) == GAP_B_ROW
    by_letter = {piece["gap"]: piece for piece in MISSING_PIECES}
    assert by_letter["(a)"]["closed"] is False
    assert by_letter["(c)"]["closure_authority"] == CLOSED_GAP_C_AUTHORITY
    assert by_letter["(d)"]["closure_authority"] == CLOSED_GAP_D_AUTHORITY


def test_composed_projection_never_claims_unrecorded_closure():
    """A fully consistent fixture composes OK but the projection carries
    exactly the recorded fixed rows — no new closure, no authority, no
    route-scope expansion beyond the recorded rec-0015 scope."""
    result = evaluate_journey(observations(), "DIRECT-SERVER", "direct")
    assert result["outcome"] == "OK"
    assert result["missing_pieces"] == list(MISSING_PIECES)
    assert gap_b_piece(result["missing_pieces"])["route_scope"] == GAP_B_ROUTE_SCOPE
    journey_read_only_flags(result)
    assert serialized(result).lower().count('"closed": true') == 3