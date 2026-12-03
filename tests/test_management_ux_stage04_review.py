"""Small stage04 evaluator controls; never simulated JavaScript execution."""
import pytest

from scripts.management_ux_stage04_review_browser import (
    RULES, assess, exact_draft, exact_members, qualify,
)


@pytest.mark.parametrize("name", tuple(RULES))
def test_each_named_oracle_accepts_explicit_positive_control(name):
    assert assess(name, dict.fromkeys(RULES[name], True)) is True


@pytest.mark.parametrize("name,field", [
    ("whole_location_native_exact", "whole_ABC"),
    ("whole_location_native_exact", "native_indeterminate"),
    ("refresh_missing_scope_exact", "new_f_no_growth"),
    ("refresh_missing_scope_exact", "missing_c_retained"),
    ("separate_disclosure_keyboard", "actual_collapse"),
    ("selected_blocked_problem_reachable", "problem_visible_outside_filter"),
    ("canonical_POST_PUT_persisted_exact", "actual_POST"),
    ("canonical_POST_PUT_persisted_exact", "persisted_mixed_AD"),
    ("stale_inventory_draft_and_retained_stop", "prior_stale_label"),
    ("stale_inventory_draft_and_retained_stop", "direct_allowed_Stop"),
    ("duplicate_basename_unknown_single_and_server_reject", "no_false_ready"),
    ("selector_detours_Enter_auth_no_persistence", "no_restore_or_replay"),
])
def test_missing_false_or_nonboolean_proof_never_compensated(name, field):
    facts = dict.fromkeys(RULES[name], True)
    del facts[field]
    assert assess(name, facts) is False
    for wrong in (False, 1, "PASS"):
        facts[field] = wrong
        assert assess(name, facts) is False


@pytest.mark.parametrize("wrong", [
    ["UK:a"],  # Search-visible-only group selection.
    ["UK:a", "UK:b", "UK:c", "UK:f"],  # Silent refresh growth.
    ["UK:a", "UK:b"],  # Missing selected member silently dropped.
    ["UK:a", "UK:b", "UK:c", "UK:c"],  # Duplicate member.
    None,
])
def test_wrong_actual_membership_rejected(wrong):
    assert exact_members(wrong, ["UK:a", "UK:b", "UK:c"]) is False
    assert exact_members(["UK:c", "UK:b", "UK:a"], ["UK:a", "UK:b", "UK:c"]) is True


def test_draft_target_base_port_and_dirty_proof_are_exact():
    expected = dict(id="service-1", port="19123", revision="original-base")
    actual = dict(expected, members=["DE:d", "UK:a"], dirty=True)
    assert exact_draft(actual, expected, ["UK:a", "DE:d"]) is True
    for field, value in [("revision", "latest-unreviewed"), ("port", "19124"),
                         ("id", "peer-service"), ("dirty", 1)]:
        assert exact_draft(dict(actual, **{field: value}), expected, ["UK:a", "DE:d"]) is False


def test_exact_population_allows_no_missing_extra_or_unexecuted_cases():
    names = tuple(RULES)
    assert qualify(dict.fromkeys(names, True), names) is True
    for wrong in (False, None, 1, "PASS"):
        facts = dict.fromkeys(names, True)
        facts[names[0]] = wrong
        with pytest.raises(AssertionError):
            qualify(facts, names)
    for facts, required in [({}, ()), ({}, names), ({"extra": True}, names)]:
        with pytest.raises(AssertionError):
            qualify(facts, required)


def test_selected_blocked_presence_does_not_prove_actual_removal():
    name = "selected_blocked_problem_reachable"
    facts = dict.fromkeys(RULES[name], True)
    assert assess(name, facts) is True
    for missing_or_wrong in (False, None, 1, "PASS"):
        facts["actual_blocked_remove_exact"] = missing_or_wrong
        assert assess(name, facts) is False
    del facts["actual_blocked_remove_exact"]
    assert assess(name, facts) is False
