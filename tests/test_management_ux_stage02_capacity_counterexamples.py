"""Coordinator review of the independent stage-02 validation capacity.

These are missing-proof negatives, not evidence of a production UI defect.
Keep the expected outcomes when the originating sampler/oracle is repaired.
"""
from scripts.management_ux_stage02_review_browser import (
    assess_continuity,
    assess_library,
)


CONTINUITY = {
    "expected_service": "browser-service",
    "opened_before": True,
    "open_after_expiry": True,
    "open_after_refresh": True,
    "focus_after_expiry": "browser-service",
    "focus_after_refresh": "browser-service",
    "expiry_rerender_observed": True,
    "refresh_rerender_observed": True,
    "exact_configure_focus_after_expiry": True,
    "exact_configure_focus_after_refresh": True,
}


def test_continuity_requires_an_observed_expiry_rerender():
    # A computed availability query can expire without any DOM rerender.
    facts = dict(CONTINUITY, expiry_rerender_observed=False)
    assert assess_continuity(facts) is False


def test_same_service_identity_does_not_prove_exact_action_focus():
    # A summary bearing the same service ID is not the focused Configure action.
    facts = dict(CONTINUITY, exact_configure_focus_after_expiry=False)
    assert assess_continuity(facts) is False


def test_focused_library_entry_does_not_prove_the_task_closed():
    facts = {
        "explicit_entry": True,
        "default_forms_hidden": True,
        "hidden_fields_focusable": False,
        "account_form_reached": True,
        "import_entry_reached": True,
        "returned_to_entry": True,
        "exact_dirty_draft_retained": True,
        "forms_hidden_after_return": False,
    }
    assert assess_library(facts) is False
