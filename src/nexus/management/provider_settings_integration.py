"""Settings-surface composition over qualified provider-setup snapshots.

Read-only consumer of the ProviderSetup API: composes snapshot rows into
Settings-surface state decisions (phase labels, Continue gating, action
flags) mirroring the semantics of the managed static surface. Synthetic
fixtures only; no network, no live provider, no credential persistence, no
silent default or routing-scope changes.
"""
from __future__ import annotations

from nexus.management.provider_setup import ProviderSetupError


PHASE_LABELS = {
    "credentials_required": "Enter this provider's service login.",
    "sample_required": "Credentials staged. Test one sample before continuing.",
    "sample_testing": "Testing one sample; full setup has not started.",
    "sample_verified": "Sample verification succeeded in simulation only.",
    "credentials_rejected": "The sample verifier rejected the service credentials.",
    "network_error": "Sample network failure; login is not verified.",
    "tunnel_error": "Sample tunnel failure; login is not verified.",
    "unsupported_profile": "Unsupported sample profile; login is not verified.",
    "cleanup_unconfirmed": "Sample cleanup is unconfirmed. New tests are blocked.",
    "setup_unconfirmed": "Setup outcome is unconfirmed. Reconciliation is required.",
    "setup_simulated": "Setup handoff simulated. No durable provider account or VPN connection was created.",
    "cancelling": "Cancellation requested; waiting for sample cleanup.",
    "cancelled": "Provider setup cancelled; staged credentials cleared.",
    "library_changed": "The library changed. Stage credentials and test again.",
    "account_state_changed": "Canonical account state changed. Stage credentials and test again.",
    "account_or_library_changed": "Account or library inputs changed. Stage credentials and test again.",
    "expired": "Provider setup expired.",
    "unavailable": "No qualified sample verifier is available.",
}

UNCERTAIN_LABEL = "Request outcome unconfirmed. Refresh status before another action."
DIRTY_LABEL = "New credentials are not staged; they have not been tested."
PENDING_LABEL = "Provider setup request in progress; no automatic retry."
UNKNOWN_LABEL = "Provider state is unknown."

CONTINUE_GATES = ("focus", "enabled", "no_dirty_fields", "no_pending_operation",
                  "sample_verified", "proof_current")


class ContinueBlocked(Exception):
    """Raised when the four-case entry flow gates Continue activation."""

    def __init__(self, blocked_by):
        super().__init__("Continue activation is gated.")
        self.blocked_by = tuple(blocked_by)


def phase_label(row, *, cleanup_hold=False, dirty=False, pending=False, uncertain=False):
    """Phase-label precedence mirroring the Settings surface (app.js 384-388)."""
    if uncertain:
        return UNCERTAIN_LABEL
    if row.get("setup_hold"):
        return PHASE_LABELS["setup_unconfirmed"]
    if cleanup_hold:
        return PHASE_LABELS["cleanup_unconfirmed"]
    if dirty:
        return DIRTY_LABEL
    if pending:
        return PENDING_LABEL
    return PHASE_LABELS.get(row["phase"], UNKNOWN_LABEL)


def continue_gate(row, *, focus, enabled, dirty, pending):
    """All four entry-case gates plus proof currency, collected exhaustively."""
    blocked_by = []
    if focus is not True:
        blocked_by.append("focus")
    if enabled is not True:
        blocked_by.append("enabled")
    if dirty:
        blocked_by.append("no_dirty_fields")
    if pending:
        blocked_by.append("no_pending_operation")
    if row["phase"] != "sample_verified":
        blocked_by.append("sample_verified")
    if row["can_complete"] is not True:
        blocked_by.append("proof_current")
    return {"allowed": not blocked_by, "blocked_by": tuple(blocked_by)}


def action_flags(row, *, focus, enabled, dirty, pending):
    """Action availability mirroring the Settings surface (app.js 389-392).

    Cancel stays available while pending or dirty; the remaining actions fold
    focus, enabled, dirty and pending with the backend capability flags.
    """
    available = focus is True and enabled is True
    blocked = bool(dirty) or bool(pending) or not available
    return {
        "credential_fields_enabled": bool(row["can_stage"]) and not bool(pending),
        "test_enabled": bool(row["can_test"]) and not blocked,
        "complete_enabled": bool(row["can_complete"]) and not blocked,
        "cancel_enabled": row["can_cancel"] is True,
    }


def primary_action(row, *, focus, enabled, dirty, pending):
    """Primary action derived from the row only (app.js 393, row-derived).

    Overrides gate availability but never re-derive the primary action:
    staged rows point at complete/test, unstaged rows at stage. Dirty input
    is expressed through DIRTY_LABEL and the no_dirty_fields gate instead of
    re-deriving the primary action, so decisions stay comparable before and
    after an in-flight override resolves.
    """
    if not row["credentials_staged"]:
        return "stage"
    return "complete" if row["can_complete"] else "test"


def provider_decision(row, *, focus, enabled, dirty, pending, cleanup_hold=False, uncertain=False):
    """One Settings-surface decision composed from a snapshot row."""
    gate = continue_gate(row, focus=focus, enabled=enabled, dirty=dirty, pending=pending)
    return {
        "id": row["id"],
        "phase": row["phase"],
        "phase_label": phase_label(row, cleanup_hold=cleanup_hold, dirty=dirty,
                                   pending=pending, uncertain=uncertain),
        "revision": row["revision"],
        "credentials_staged": row["credentials_staged"],
        "setup_hold": row["setup_hold"],
        "gate": gate,
        "actions": action_flags(row, focus=focus, enabled=enabled, dirty=dirty, pending=pending),
        "primary_action": primary_action(row, focus=focus, enabled=enabled,
                                         dirty=dirty, pending=pending),
    }


def settings_decisions(setup, owner):
    """One decision per snapshot row, preserving catalogue order."""
    snapshot = setup.snapshot(owner)
    return [provider_decision(row, focus=True, enabled=True, dirty=False, pending=False,
                              cleanup_hold=snapshot["cleanup_hold"])
            for row in snapshot["providers"]]


def map_error(error):
    """Map a setup failure without ever echoing exception text."""
    if isinstance(error, ProviderSetupError):
        reason = error.reason
        return {"error": reason, "status": error.status,
                "conflict": reason == "provider_setup_changed",
                "outcome_unconfirmed": False}
    return {"error": None, "status": None, "conflict": False, "outcome_unconfirmed": True}


def activation_revision(setup, owner, provider, *, focus, enabled, dirty, pending):
    """Four-case entry flow: gate Continue activation, then hand back the revision.

    Blocked activation sends nothing and leaves backend state unchanged; when
    all gates pass the current revision is returned to the caller.
    """
    snapshot = setup.snapshot(owner)
    row = next((p for p in snapshot["providers"] if p["id"] == provider), None)
    if row is None:
        raise ContinueBlocked(CONTINUE_GATES)
    gate = continue_gate(row, focus=focus, enabled=enabled, dirty=dirty, pending=pending)
    if not gate["allowed"]:
        raise ContinueBlocked(gate["blocked_by"])
    return row["revision"]