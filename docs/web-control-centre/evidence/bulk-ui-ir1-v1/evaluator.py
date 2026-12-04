"""Independent guided UI observation evaluator, without application imports."""
import copy

CANARY = "UI_REVIEW_PRIVATE_CANARY"


def evaluate(actual, expected):
    assert actual["observer_attached_before_task"] is True
    assert actual["observer_health"] == ["GET /api/inventory"]
    assert actual["shown_outcomes"] == expected["shown_outcomes"]
    assert actual["files"] == expected["files"]
    assert actual["mutations"] == expected["mutations"]
    assert actual["members"] == expected["members"]
    assert actual["account_assignments"] == []
    assert actual["retry_targets"] == expected["retry_targets"]
    assert actual["claims"] == []
    assert CANARY not in actual["public_sinks"]
    assert actual["ledger_valid"] is True
    assert actual["accepted_retained"] is True
    assert actual["navigation_writes"] == 0
    assert actual["file_refs_cleared"] is True
    assert actual["draft_exact"] is True


def controls():
    wanted = {"shown_outcomes": ["accepted", "blocked"], "files": [
        {"filename": "same.ovpn", "region": "North", "managed": True},
        {"filename": "same.ovpn", "region": "South", "managed": False}],
        "mutations": ["POST /api/profiles/batch"], "members": ["east:alpha"],
        "retry_targets": []}
    good = {**copy.deepcopy(wanted), "observer_attached_before_task": True,
        "observer_health": ["GET /api/inventory"], "account_assignments": [],
        "claims": [], "public_sinks": "safe status", "ledger_valid": True,
        "accepted_retained": True, "navigation_writes": 0,
        "file_refs_cleared": True, "draft_exact": True}
    evaluate(good, wanted)
    for i in range(1, 13):
        bad = copy.deepcopy(good)
        if i == 1:
            bad["shown_outcomes"] = ["accepted", "accepted"]
        elif i == 2:
            bad["files"].reverse()
        elif i == 3:
            bad["retry_targets"] = ["North:same"]
        elif i == 4:
            bad["claims"] = ["Inventory proves operation causality"]
        elif i == 5:
            bad["members"] += ["North:same"]
        elif i == 6:
            bad["public_sinks"] = CANARY
        elif i == 7:
            bad["mutations"] *= 2
        elif i == 8:
            bad["draft_exact"] = False
        elif i == 9:
            bad["accepted_retained"] = False
        elif i == 10:
            bad["ledger_valid"] = False
        elif i == 11:
            bad["observer_health"] = []
        else:
            bad["claims"] = ["DataTransfer proves OS picker, wire loss and genuine zoom"]
        try:
            evaluate(bad, wanted)
        except AssertionError:
            continue
        raise AssertionError(f"Evaluator accepted C{i:02}")
    return {"positive": "PASS", "negatives": {f"C{i:02}": "REJECTED" for i in range(1, 13)}}


if __name__ == "__main__":
    import json
    print(json.dumps(controls(), indent=2))
