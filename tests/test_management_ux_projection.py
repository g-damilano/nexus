"""Test the case-result gate; installed browser scenarios qualify product behavior."""
import pytest

from scripts.management_ux_oracles import qualify_cases


def test_all_explicit_true_results_pass():
    assert qualify_cases({"identity": True, "retained_stop": True}) == []


@pytest.mark.parametrize("result", [False, None, 1, "PASS", {}, []])
def test_no_false_missing_truthy_or_unexecuted_result_can_close_case(result):
    with pytest.raises(AssertionError, match="identity"):
        qualify_cases({"identity": result, "other_case": True})


def test_one_critical_failure_is_not_compensated_by_other_successes():
    results = {str(i): True for i in range(100)}
    results["wrong_selection"] = False
    with pytest.raises(AssertionError, match="wrong_selection"):
        qualify_cases(results)


def test_empty_population_is_not_a_pass_even_in_baseline_mode():
    with pytest.raises(AssertionError, match="No UX cases"):
        qualify_cases({}, baseline=True)


def test_baseline_negatives_remain_explicit_and_unchanged():
    results = {"identity": False, "retained_stop": True}
    assert qualify_cases(results, baseline=True) == ["identity"]
    assert results == {"identity": False, "retained_stop": True}
