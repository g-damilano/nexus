"""Strict A01 task-fact evaluator, distinct from rendering/extraction."""


def assess(critical, composition):
    if not critical or not composition:
        raise ValueError("missing population")
    if not all(type(v) is bool for v in [*critical.values(), *composition.values()]):
        raise ValueError("non-boolean fact")
    return {
        "critical_pass": all(critical.values()),
        "composition_pass": all(composition.values()),
        "critical_failures": [k for k, v in critical.items() if not v],
        "composition_failures": [k for k, v in composition.items() if not v],
    }


def explanations(actions):
    """One canonical full reason per blocked native action, shareable target."""
    return bool(actions) and all(
        a["present"] is True and a["explained"] is True
        and a["reason"] and a["reason"] in a["description"]
        for a in actions if a["blocked"] is True)


def retained_stop(fact):
    return all(fact.get(k) is True for k in
        ("present", "enabled", "visible", "exact_target", "plan_allowed"))
