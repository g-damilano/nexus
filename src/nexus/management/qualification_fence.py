"""ND-05 routing-scope qualification fence: bounded, pure, no caller-text echo.

The server applies this fence behind session authentication and CSRF on the
fenced operation set. Refusals carry a fixed reason-code vocabulary only;
caller-supplied text never appears in a refusal. This module performs no I/O
and holds no state.
"""
from __future__ import annotations

FENCE_CONTRACT = "nexus.routing-scope/1"
ATTESTATION_HEADER = "X-Nexus-Routing-Scope-Attestation"

# The only real authenticated operation boundaries covered by the fence.
FENCED_OPERATIONS = frozenset({
    ("POST", "/api/services"),
    ("PUT", "/api/services"),
    ("POST", "/api/service-control/plan"),
    ("POST", "/api/service-control/action"),
})

REASON_MISSING = "routing_scope_attestation_missing"
REASON_AMBIGUOUS = "routing_scope_attestation_ambiguous"
REASON_INVALID = "routing_scope_attestation_invalid"


def evaluate_attestation(values):
    """Return None only when exactly one line carries the contract value.

    A missing header, repeated lines (even all valid) or any other value each
    map to one bounded reason code. Values are compared, never echoed.
    """
    if not values:
        return REASON_MISSING
    if len(values) > 1:
        return REASON_AMBIGUOUS
    if values[0] != FENCE_CONTRACT:
        return REASON_INVALID
    return None


class FenceRefusal(Exception):
    """Carries one fixed reason code; the caller renders the response."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def check_operation(method, path, values):
    """Return None for allowed operations, a FenceRefusal otherwise.

    Membership is part of the pure decision so endpoints outside the fenced
    set are provably unaffected without a server fixture.
    """
    if (method, path) not in FENCED_OPERATIONS:
        return None
    reason = evaluate_attestation(values)
    return None if reason is None else FenceRefusal(reason)