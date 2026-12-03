"""Small pure oracle controls; not installed browser/candidate qualification."""
from copy import deepcopy

import pytest

from scripts.management_ux_stage03_review_browser import (
    CAPACITY_PROOFS, DRAFTS, RULES, assess_capacity, evaluate_case, exact_draft, qualify,
)

EXPECTED = dict(id="browser-service", port="19123", members=["east:alpha", "west:beta"],
                revision="synthetic-base-revision", dirty=True)


def positive(name):
    facts = dict.fromkeys(RULES[name], True)
    facts.update({key: deepcopy(EXPECTED) for key in DRAFTS.get(name, ())})
    return facts


@pytest.mark.parametrize("name", tuple(RULES))
def test_named_oracle_has_an_explicit_positive_control(name):
    assert evaluate_case(name, positive(name), EXPECTED) is True


@pytest.mark.parametrize("name,field", [
    ("focused_single_editor", "one_submit_handler"),
    ("focused_single_editor", "one_form"),
    ("status_library_back_resume_exact_draft", "back_observed"),
    ("status_library_back_resume_exact_draft", "resume_exact_editor_focus"),
    ("rejected_incompatible_and_cancel_keep_draft", "cancel_decision_observed"),
    ("explicit_discard_exact_origin", "exact_origin_focus"),
    ("search_enter_never_saves", "no_service_mutation"),
    ("navigation_has_no_mutation", "no_non_auth_mutation"),
    ("navigation_has_no_mutation", "no_storage_url_console_leak"),
    ("failed_save_refresh_preserves_without_retry", "real_server_500"),
    ("real_409_preserved_and_fenced_without_retry", "save_fenced"),
    ("expiry_clears_protected_draft_secrets_preview_with_notice", "signedout_protected_values_cleared"),
    ("expiry_clears_protected_draft_secrets_preview_with_notice", "loss_notice"),
    ("direct_retained_stop_during_failed_reads", "stop_visible_enabled_exact"),
    ("back_stop_resume_preserves_exact_draft", "cancel_exact_stop_focus"),
])
def test_missing_actual_proof_cannot_be_compensated(name, field):
    facts = positive(name)
    del facts[field]
    assert evaluate_case(name, facts, EXPECTED) is False
    facts[field] = 1
    assert evaluate_case(name, facts, EXPECTED) is False


@pytest.mark.parametrize("field,value", [
    ("members", ["east:alpha"]),
    ("members", ["east:alpha", "west:beta", "west:extra"]),
    ("port", "19124"),
    ("revision", "latest-not-reviewed"),
    ("id", "other-service"),
    ("dirty", 1),
])
def test_exact_draft_does_not_accept_loss_widening_rebase_or_wrong_target(field, value):
    actual = deepcopy(EXPECTED)
    actual[field] = value
    assert exact_draft(actual, EXPECTED) is False
    name = "status_library_back_resume_exact_draft"
    facts = positive(name)
    facts["after_resume"] = actual
    assert evaluate_case(name, facts, EXPECTED) is False


def test_unknown_or_missing_draft_is_not_evidence():
    assert exact_draft(None, EXPECTED) is False
    assert exact_draft({}, {}) is False
    name = "real_409_preserved_and_fenced_without_retry"
    facts = positive(name)
    facts.pop("after_refresh")
    assert evaluate_case(name, facts, EXPECTED) is False


def test_hidden_stop_wrong_focus_and_unreviewed_mutation_are_rejected():
    for name, field in [
        ("direct_retained_stop_during_failed_reads", "stop_visible_enabled_exact"),
        ("direct_retained_stop_during_failed_reads", "cancel_exact_stop_focus"),
        ("navigation_has_no_mutation", "no_non_auth_mutation"),
    ]:
        facts = positive(name)
        facts[field] = False
        assert evaluate_case(name, facts, EXPECTED) is False


def test_population_requires_every_exact_strict_pass():
    names = tuple(RULES)
    assert qualify(dict.fromkeys(names, True), names) is True
    for bad in (False, None, 1, "PASS"):
        values = dict.fromkeys(names, True)
        values[names[0]] = bad
        with pytest.raises(AssertionError):
            qualify(values, names)
    for values, required in [({}, ()), ({}, names), ({"extra": True}, names)]:
        with pytest.raises(AssertionError):
            qualify(values, required)


def test_JS_capacity_oracle_has_an_explicit_positive_control():
    assert assess_capacity(dict.fromkeys(CAPACITY_PROOFS, True)) is True


def test_JS_capacity_requires_attempt_rejection_and_partial_draft_detection():
    for key in CAPACITY_PROOFS:
        facts = dict.fromkeys(CAPACITY_PROOFS, True)
        del facts[key]
        assert assess_capacity(facts) is False
        facts[key] = 1
        assert assess_capacity(facts) is False
