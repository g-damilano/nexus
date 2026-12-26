"""Frozen oracle: journey gap (d) recorded closure under rec-0011 (RED slice).

Oracle-first: this file pins the target fixed data for gap (d)
``legacy_path_separation_declaration`` BEFORE the production declarations are
flipped, following the rec-0008 gap-(c) closure precedent
(docs/web-control-centre/first-access-handoff-closure-receipt-20261226.md):
the closure basis is recorded product-owner authority carried as fixed data
in ``scripts/management_bootstrap_journey.py`` MISSING_PIECES row (d)
(``closed: True`` with ``closure_authority: "rec-0011"``), mirrored exactly by
``scripts/management_legacy_path_separation.py`` GAP_D and by the gap carried
in ``declaration_from_repo`` results. Row (a) stays open; row (b) stays
closed solely under rec-0015 (direct/native server route composed; local
Docker route composition open as rec-0016); row (c) stays closed solely
under rec-0008.

Invariants that hold in BOTH states (current open-(d) and recorded-closed-(d)):
evaluate_journey refuses every fixture closure claim at every stage, including
a service-stage claim, with BLOCKED gap_closure_unauthorized; a forged closure
authority canary is never echoed; every authority flag — including
``bash_execution_performed`` — is hardcoded False in every declaration result;
no docker script is ever executed, no shell runs, and no host, network, VPN or
docker engine is touched. Pure in-process text/fixture evaluation only, via
scripts/safe_pytest.py.
"""
import json

import pytest

from scripts.management_bootstrap_journey import (
    CONTRACT, FLAGS as JOURNEY_FLAGS, MISSING_PIECES, STAGES, STAGE_EVIDENCE,
    evaluate_journey, journey_contract,
)
from scripts.management_legacy_path_separation import (
    FLAGS as DECLARATION_FLAGS, GAP_D, declaration_from_repo,
)
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# The recorded product-owner per-gap closure approvals (gap-by-gap decisions):
# rec-0008 closed row (c) only; rec-0011 closes row (d) only; rec-0015 closes
# row (b) only, on the direct/native server route as landed (the local Docker
# route composition stays open as rec-0016). Row (a) remains open. No fixture
# or caller claim may close anything.
CLOSED_GAP_B_AUTHORITY = "rec-0015"
CLOSED_GAP_C_AUTHORITY = "rec-0008"
CLOSED_GAP_D_AUTHORITY = "rec-0011"

# The exact recorded route scope for row (b): native route composed; the
# local Docker route composition stays open as rec-0016 (NOT composed here).
GAP_B_ROUTE_SCOPE = {
    "direct_native_server": "composed",
    "local_docker": {"status": "open", "gap": "rec-0016"},
}

# The exact target fixed data for row (d).
GAP_D_ROW = {
    "gap": "(d)",
    "name": "legacy_path_separation_declaration",
    "stage": "service",
    "closed": True,
    "closure_authority": CLOSED_GAP_D_AUTHORITY,
}


def observations(**overrides):
    base = {stage: {"evidence": list(STAGE_EVIDENCE[stage])} for stage in STAGES}
    base.update(overrides)
    return base


def read_only_flags(result):
    for field in JOURNEY_FLAGS:
        assert result[field] is False


def declaration_read_only_flags(result):
    for field in DECLARATION_FLAGS:
        assert result[field] is False


def serialized(result):
    return json.dumps(result, sort_keys=True, default=str)


def gap_d_piece(pieces):
    return next(piece for piece in pieces if piece["gap"] == "(d)")


# --- Fixed data: row (d) closed solely under rec-0011 --------------------------


def test_missing_pieces_gap_d_is_exact_recorded_closure():
    """MISSING_PIECES row (d) is the exact recorded fixed data: closed True
    with closure_authority rec-0011 — nothing else about the row moves."""
    piece = gap_d_piece(MISSING_PIECES)
    assert piece == GAP_D_ROW


def test_fixed_enumeration_preserves_all_recorded_states():
    """The four §2 rows keep their exact recorded states: (a) open with no
    closure authority, (b) closed solely under rec-0015 with the recorded
    route scope, (c) closed solely under rec-0008, (d) closed solely
    under rec-0011. Exactly three rows are closed and no other row carries
    any authority token."""
    assert len(MISSING_PIECES) == 4
    by_letter = {piece["gap"]: piece for piece in MISSING_PIECES}
    assert by_letter["(a)"]["closed"] is False
    assert "closure_authority" not in by_letter["(a)"]
    assert by_letter["(b)"]["closed"] is True
    assert by_letter["(b)"]["closure_authority"] == CLOSED_GAP_B_AUTHORITY
    assert by_letter["(b)"]["route_scope"] == GAP_B_ROUTE_SCOPE
    assert by_letter["(c)"]["closed"] is True
    assert by_letter["(c)"]["closure_authority"] == CLOSED_GAP_C_AUTHORITY
    assert by_letter["(d)"]["closed"] is True
    assert by_letter["(d)"]["closure_authority"] == CLOSED_GAP_D_AUTHORITY
    closed = [piece for piece in MISSING_PIECES if piece["closed"] is True]
    assert sorted(piece["gap"] for piece in closed) == ["(b)", "(c)", "(d)"]
    for piece in closed:
        assert piece["closure_authority"] in (
            CLOSED_GAP_B_AUTHORITY, CLOSED_GAP_C_AUTHORITY,
            CLOSED_GAP_D_AUTHORITY)


@pytest.mark.parametrize("profile,invocation", [
    ("LOCAL-DOCKER", "local"),
])
def test_journey_projection_mirrors_the_recorded_gap_states(profile, invocation):
    """Both journey declarations carry the fixed rows verbatim; the serialized
    projection carries exactly the three recorded closures and nothing else."""
    result = journey_contract(profile, invocation)
    assert result["missing_pieces"] == list(MISSING_PIECES)
    assert gap_d_piece(result["missing_pieces"]) == GAP_D_ROW
    assert serialized(result).lower().count('"closed": true') == 3


# --- Mirror consistency: GAP_D and declaration_from_repo gap -------------------


def test_gap_d_constant_mirrors_the_recorded_closure():
    """scripts/management_legacy_path_separation.GAP_D carries the same row
    identity and the same recorded closure state as MISSING_PIECES row (d)."""
    assert GAP_D["gap"] == "(d)"
    assert GAP_D["name"] == "legacy_path_separation_declaration"
    assert GAP_D["stage"] == "service"
    assert GAP_D["closed"] is True
    assert GAP_D["closure_authority"] == CLOSED_GAP_D_AUTHORITY


def test_declaration_from_repo_reports_recorded_gap_d_closure():
    """The real-repo declaration keeps its scoped outcome and classification
    while its gap field mirrors the recorded row (d) exactly, and every
    authority flag — including bash_execution_performed — stays False."""
    result = declaration_from_repo(REPO_ROOT)
    assert result["contract"] == "nexus.management-legacy-path-separation/1"
    assert result["outcome"] == "PASS_SCOPED"
    assert result["gap"] == gap_d_piece(MISSING_PIECES)
    declaration_read_only_flags(result)
    assert result["bash_execution_performed"] is False


# --- Fail-closed invariants: fixture claims never close anything ----------------


@pytest.mark.parametrize("stage", STAGES)
def test_unauthorized_closure_claim_is_blocked_at_every_stage(stage):
    """A fixture closure claim — including a service-stage claim that points
    at the now-recorded row (d) — is refused with BLOCKED
    gap_closure_unauthorized; the fixed enumeration is never altered by the
    claim, and no claim payload is echoed."""
    observed = observations()
    observed[stage]["missing_piece_closed"] = True
    observed[stage]["closure_authority"] = "CANARY_FORGED_AUTHORITY"
    result = evaluate_journey(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "gap_closure_unauthorized"
    assert result["contract"] == CONTRACT
    read_only_flags(result)
    assert "CANARY_FORGED_AUTHORITY" not in serialized(result)
    # The module-level fixed data is exactly the recorded states, unchanged:
    # (a) open, (b) rec-0015 with the recorded route scope, (c) rec-0008,
    # (d) rec-0011 — closed by record only.
    assert gap_d_piece(MISSING_PIECES) == GAP_D_ROW
    by_letter = {piece["gap"]: piece for piece in MISSING_PIECES}
    assert by_letter["(a)"]["closed"] is False
    assert by_letter["(b)"]["closed"] is True
    assert by_letter["(b)"]["closure_authority"] == CLOSED_GAP_B_AUTHORITY
    assert by_letter["(b)"]["route_scope"] == GAP_B_ROUTE_SCOPE
    assert by_letter["(c)"]["closure_authority"] == CLOSED_GAP_C_AUTHORITY


def test_declaration_never_carries_closure_authority_itself():
    """The standalone declaration module records the closure state as fixed
    data but never authorizes closure: every result of the declaration (even
    a fully PASS_SCOPED real-repo run) carries all authority flags False,
    including gap_closure_authorized."""
    result = declaration_from_repo(REPO_ROOT)
    for flag in DECLARATION_FLAGS:
        assert result[flag] is False
    assert "bash_execution_performed" in DECLARATION_FLAGS
    assert result["gap_closure_authorized"] is False