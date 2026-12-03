"""Strict evidence controls; these do not simulate product JavaScript."""
import pytest
from scripts.management_conflict_workspace_browser import strict_proof


def test_strict_positive_control():
    assert strict_proof({"reviewed": True, "exact": True}, ("reviewed", "exact"))


@pytest.mark.parametrize("bad", [None, False, 0, 1, "true", {}, []])
def test_missing_false_or_nonboolean_cannot_prove_review(bad):
    assert not strict_proof({"reviewed": bad, "exact": True}, ("reviewed", "exact"))
    assert not strict_proof({"exact": True}, ("reviewed", "exact"))


def test_empty_population_cannot_prove_recovery():
    assert not strict_proof({}, ())
