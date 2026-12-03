"""Pure evaluator controls, never installed-app or browser qualification."""
from copy import deepcopy

import pytest

from scripts.management_ux_stage02_review_browser import (
    PROJECTION_CASES, assess_auth, assess_card, assess_continuity, assess_copy,
    assess_library, assess_stop, qualify_review, technical_ledger_visible,
    address_claim_is_qualified,
)


POSITIVES = {
    "card": (assess_card, dict(found=True, technical_visible=False, details_found=True,
        normal_text="browser-service\nLast request successful\nConfigured address only",
        details_opened=True, expected_revision=1, detail_revision=1,
        expected_admission="active", detail_admission="active",
        expected_scope="live", detail_scope="live")),
    "continuity": (assess_continuity, dict(opened_before=True, open_after_expiry=True,
        open_after_refresh=True, expected_service="browser-service",
        focus_after_expiry="browser-service", focus_after_refresh="browser-service",
        expiry_rerender_observed=True, refresh_rerender_observed=True,
        exact_configure_focus_after_expiry=True, exact_configure_focus_after_refresh=True)),
    "copy": (assess_copy, dict(expected="http://127.0.0.1:19080",
        copied="http://127.0.0.1:19080", configured_label=True,
        card_text="Configured address only — not an observed running listener",
        positive_live_claim=False, feedback_disclaims_probe=True)),
    "library": (assess_library, dict(explicit_entry=True, default_forms_hidden=True,
        hidden_fields_focusable=False, account_form_reached=True,
        import_entry_reached=True, returned_to_entry=True, exact_dirty_draft_retained=True,
        forms_hidden_after_return=True, hidden_fields_focusable_after_return=False)),
    "auth": (assess_auth, dict(details_existed_before=True, workspace_hidden_signed_out=True,
        secret_fields_cleared=True, details_found_after_reauth=True,
        details_open_after_reauth=False)),
    "stop": (assess_stop, dict(service_id="browser-service", action="stop",
        visible=True, disabled=False, technical_disclosure_needed=False)),
}


@pytest.mark.parametrize("kind", tuple(POSITIVES))
def test_each_evaluator_accepts_its_explicit_positive_control(kind):
    evaluator, facts = POSITIVES[kind]
    assert evaluator(facts) is True


@pytest.mark.parametrize("kind,field,value", [
    ("card", "technical_visible", True),
    ("card", "details_found", False),
    ("card", "detail_revision", 2),
    ("card", "detail_revision", True),
    ("card", "detail_admission", "inactive"),
    ("card", "detail_scope", "dry_run"),
    ("card", "found", 1),
    ("continuity", "focus_after_expiry", "wrong-service"),
    ("continuity", "focus_after_refresh", "wrong-service"),
    ("continuity", "open_after_expiry", False),
    ("continuity", "open_after_refresh", False),
    ("copy", "copied", "http://127.0.0.1:19081"),
    ("copy", "positive_live_claim", True),
    ("copy", "configured_label", False),
    ("copy", "feedback_disclaims_probe", False),
    ("library", "explicit_entry", False),
    ("library", "default_forms_hidden", False),
    ("library", "hidden_fields_focusable", True),
    ("library", "account_form_reached", False),
    ("library", "import_entry_reached", False),
    ("library", "returned_to_entry", False),
    ("library", "exact_dirty_draft_retained", False),
    ("auth", "secret_fields_cleared", False),
    ("auth", "workspace_hidden_signed_out", False),
    ("auth", "details_open_after_reauth", True),
    ("auth", "details_existed_before", False),
    ("stop", "visible", False),
    ("stop", "disabled", True),
    ("stop", "service_id", "wrong-service"),
    ("stop", "action", "start"),
    ("stop", "technical_disclosure_needed", True),
    ("continuity", "expiry_rerender_observed", False),
    ("continuity", "refresh_rerender_observed", False),
    ("continuity", "exact_configure_focus_after_expiry", False),
    ("continuity", "exact_configure_focus_after_refresh", False),
    ("library", "forms_hidden_after_return", False),
    ("library", "hidden_fields_focusable_after_return", True),
])
def test_mutated_protection_cannot_be_compensated_by_other_valid_facts(kind, field, value):
    evaluator, original = POSITIVES[kind]
    facts = deepcopy(original)
    facts[field] = value
    assert evaluator(facts) is False


@pytest.mark.parametrize("kind", tuple(POSITIVES))
def test_empty_extraction_is_not_positive_evidence(kind):
    evaluator, _ = POSITIVES[kind]
    assert evaluator({}) is False


def test_complete_named_population_accepts_only_exact_true():
    assert qualify_review(dict.fromkeys(PROJECTION_CASES, True), PROJECTION_CASES) is True


@pytest.mark.parametrize("bad", [False, None, 1, "PASS"])
def test_failed_unexecuted_truthy_case_cannot_qualify(bad):
    results = dict.fromkeys(PROJECTION_CASES, True)
    results[PROJECTION_CASES[0]] = bad
    with pytest.raises(AssertionError, match="not qualified"):
        qualify_review(results, PROJECTION_CASES)


def test_missing_extra_and_empty_case_populations_do_not_qualify():
    for results, required in [
        ({}, PROJECTION_CASES), ({}, ()), ({"extra": True}, PROJECTION_CASES),
        (dict.fromkeys(PROJECTION_CASES[:-1], True), PROJECTION_CASES),
    ]:
        with pytest.raises(AssertionError, match="population"):
            qualify_review(results, required)


@pytest.mark.parametrize("text", [
    "Desired revision: 1", "Current admission: active", "Execution scope: live",
    "Last lifecycle observation: synthetic", "Applied revision: 3",
    "Retained revision: 2", "Last applied: none", "Retained: none", None,
])
def test_raw_text_ledger_canary_cannot_hide_behind_false_extractor_flag(text):
    assert technical_ledger_visible(text) is True
    facts = dict(POSITIVES["card"][1], normal_text=text)
    assert assess_card(facts) is False


def test_plain_service_state_is_not_a_technical_ledger():
    assert technical_ledger_visible("Availability unknown\nConfigured address only") is False


@pytest.mark.parametrize("text", [
    "Configured address only\nVerified listener",
    "Configured address only\nVerified live listener",
    "Configured address only\nListener running",
    "Configured address only\nLive listener\nProfile connectivity unverified",
    "Verified address", None,
])
def test_raw_fake_verified_address_cannot_pass_a_false_extractor_flag(text):
    assert address_claim_is_qualified(text) is False
    facts = dict(POSITIVES["copy"][1], card_text=text, positive_live_claim=False)
    assert assess_copy(facts) is False


def test_negative_listener_caveat_is_not_a_fake_verification_claim():
    assert address_claim_is_qualified("Configured address only — not a verified listener") is True


@pytest.mark.parametrize("kind,field", [
    ("continuity", "expiry_rerender_observed"),
    ("continuity", "refresh_rerender_observed"),
    ("continuity", "exact_configure_focus_after_expiry"),
    ("continuity", "exact_configure_focus_after_refresh"),
    ("library", "forms_hidden_after_return"),
    ("library", "hidden_fields_focusable_after_return"),
])
def test_added_dom_proof_cannot_be_omitted(kind, field):
    evaluator, original = POSITIVES[kind]
    facts = deepcopy(original)
    del facts[field]
    assert evaluator(facts) is False


@pytest.mark.parametrize("field", [
    "expiry_rerender_observed", "refresh_rerender_observed",
    "exact_configure_focus_after_expiry", "exact_configure_focus_after_refresh",
])
@pytest.mark.parametrize("unproven", [None, 1, "PASS"])
def test_continuity_dom_proofs_require_strict_boolean_true(field, unproven):
    facts = dict(POSITIVES["continuity"][1])
    facts[field] = unproven
    assert assess_continuity(facts) is False
