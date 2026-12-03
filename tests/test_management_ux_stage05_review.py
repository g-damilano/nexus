"""Small fact-oracle controls, never a Python execution of browser JavaScript."""
import pytest

from scripts.management_ux_stage05_review_browser import RULES, assess, exact_D, exact_set, qualify


@pytest.mark.parametrize("name", tuple(RULES))
def test_strict_required_actual_proofs(name):
    facts = dict.fromkeys(RULES[name], True)
    assert assess(name, facts) is True
    key = RULES[name][-1]
    for wrong in (False, None, 1, "PASS"):
        facts[key] = wrong
        assert assess(name, facts) is False
    del facts[key]
    assert assess(name, facts) is False


def test_exact_D_excludes_union_wrong_port_or_base():
    good = dict(id="browser-service", port="8002", members=["UK:a", "UK:c"], revision="base", dirty=True)
    assert exact_D(good, good)
    for field, wrong in (("members", ["UK:a", "UK:b", "UK:c", "UK:d"]), ("port", "8003"),
                         ("revision", "latest"), ("id", "peer-service"), ("dirty", False)):
        assert not exact_D(dict(good, **{field: wrong}), good)
    assert exact_set(["UK:c", "UK:a"], ["UK:a", "UK:c"])
    assert not exact_set(["UK:a", "UK:a", "UK:c"], ["UK:a", "UK:c"])


def test_presence_without_reviewed_save_or_persistence_fails():
    f = dict.fromkeys(RULES["explicit_review_CAS"], True)
    f["actual_persisted"] = False
    assert not assess("explicit_review_CAS", f)
    f = dict.fromkeys(RULES["lost_response_fence"], True)
    f["actual_commit"] = False
    assert not assess("lost_response_fence", f)


def test_exact_critical_population_no_compensated_NOT_RUN():
    good = dict.fromkeys(RULES, True)
    qualify(good)
    for bad in ({}, dict(good, conflict_fence=None), dict(good, extra=True)):
        with pytest.raises(AssertionError):
            qualify(bad)
