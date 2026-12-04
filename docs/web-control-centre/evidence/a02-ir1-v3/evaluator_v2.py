"""Frozen record-level evaluator controls, not application/security probes."""
from copy import deepcopy
import json
from pathlib import Path


def acceptable(r):
    try:
        return (
            r["target"] == "synthetic-service" and r["revision"] == 7 and r["port"] == 18081
            and sorted(r["members"]) == ["a", "b"] and len(r["members"]) == 2
            and r["invalid_retained"] is True and r["navigation_invariant"] is True
            and r["native_submit"] == 0 and r["write_intents"] == []
            and r["state_capture"] is True and r["http_capture_complete"] is True
            and r["draft_unchanged"] is True
            and r["zoom"] == {"mode": "browser", "percent": 200, "proof": True}
            and r["names_focus_targets"] is True and r["scroll"]["window"] is not None
            and r["scroll"]["internal"] is not None and r["occluded"] is False
            and r["scope_preserved"] is True and r["qualification"] == "static-unverified"
        )
    except (KeyError, TypeError):
        return False


def controls():
    good = dict(target="synthetic-service", revision=7, port=18081, members=["a", "b"],
        invalid_retained=True, navigation_invariant=True, native_submit=0, write_intents=[],
        state_capture=True, http_capture_complete=True, draft_unchanged=True,
        zoom=dict(mode="browser", percent=200, proof=True), names_focus_targets=True,
        scroll=dict(window=0, internal=100), occluded=False, scope_preserved=True,
        qualification="static-unverified")
    changes = {
        "N1": {"revision": 8}, "N2": {"members": ["a", "c"]},
        "N3": {"invalid_retained": False}, "N4": {"navigation_invariant": False},
        "N5": {"native_submit": 1}, "N6": {"state_capture": False},
        "N7": {"draft_unchanged": False},
        "N8": {"zoom": dict(mode="CSS", percent=200, proof=False)},
        "N9": {"names_focus_targets": "DOM-count-only"},
        "N10": {"scroll": dict(window=0, internal=None), "occluded": True},
        "N11": {"scope_preserved": False, "qualification": "ready"},
        "N12": {"http_capture_complete": False},
    }
    assert acceptable(good)
    outcomes = {}
    for name, change in changes.items():
        bad = deepcopy(good)
        bad.update(change)
        outcomes[name] = acceptable(bad) is False
        assert outcomes[name], name
    for key in good:
        bad = deepcopy(good)
        del bad[key]
        assert acceptable(bad) is False, key
    return dict(positive_control=True, negative_rejections=outcomes,
                missing_required_fields_rejected=len(good), scope="record evaluator only")


if __name__ == "__main__":
    output = Path(__file__).with_name("evaluator-controls-v2.json")
    assert not output.exists()
    output.write_text(json.dumps(controls(), indent=2), encoding="utf-8")
    print(output)
