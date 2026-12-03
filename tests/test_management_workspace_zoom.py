"""Counterexamples for the focused zoom evidence evaluator."""
from copy import deepcopy
import asyncio

import pytest

from scripts.management_workspace_zoom import qualify_views, verify_asset


def proof():
    rows = []
    for factor in (1, 2):
        for view in ("editor", "library"):
            rows.append({
                "factor": factor, "view": view,
                "metrics": {"cssZoom": "1", "bodyZoom": "1", "visualScale": 1,
                            "outerWidth": 1440, "outerHeight": 900,
                            "innerWidth": 1440 / factor, "innerHeight": 800 / factor,
                            "devicePixelRatio": factor},
                "task_visible": True, "other_task_hidden": True,
                "focus_inside_task": True, "dirty_draft_preserved": True,
                "no_mutation_attempts": True,
                "layout": {"pageOverflow": False,
                           "controls": [{"name": "Save", "target44": True}]},
                "screenshot_sha256": "a" * 64,
            })
    return rows


def test_complete_focused_zoom_proof():
    assert qualify_views(proof())


@pytest.mark.parametrize("observed", ["a" * 64, "b" * 64, None])
def test_asset_boundary_rejects_changed_or_missing_hash(observed):
    class ReadOnlyCDP:
        async def evaluate(self, expression):
            assert "fetch('/app.js')" in expression
            assert "crypto.subtle.digest" in expression
            return observed

    if observed == "a" * 64:
        asyncio.run(verify_asset(ReadOnlyCDP(), "a" * 64))
    else:
        with pytest.raises(ValueError):
            asyncio.run(verify_asset(ReadOnlyCDP(), "a" * 64))


@pytest.mark.parametrize("field", [
    "task_visible", "other_task_hidden", "focus_inside_task",
    "dirty_draft_preserved", "no_mutation_attempts",
])
@pytest.mark.parametrize("value", [False, None, 1, "true"])
def test_each_task_obligation_is_strict(field, value):
    rows = proof()
    rows[3][field] = value
    with pytest.raises(ValueError):
        qualify_views(rows)


@pytest.mark.parametrize("case", [
    "missing", "duplicate", "overflow", "unnamed", "small-target",
    "no-controls", "no-image", "css-scale", "pinch", "ignored-zoom",
    "window-resize", "boolean-factor", "invalid-image-hash",
])
def test_missing_and_proxy_evidence_rejected(case):
    rows = deepcopy(proof())
    if case == "missing":
        rows.pop()
    elif case == "duplicate":
        rows[3] = deepcopy(rows[2])
    elif case == "overflow":
        rows[3]["layout"]["pageOverflow"] = True
    elif case == "unnamed":
        rows[3]["layout"]["controls"][0]["name"] = " "
    elif case == "small-target":
        rows[3]["layout"]["controls"][0]["target44"] = False
    elif case == "no-controls":
        rows[3]["layout"]["controls"] = []
    elif case == "no-image":
        rows[3]["screenshot_sha256"] = ""
    elif case == "css-scale":
        rows[3]["metrics"]["cssZoom"] = "2"
    elif case == "pinch":
        rows[3]["metrics"]["visualScale"] = 2
    elif case == "ignored-zoom":
        rows[3]["metrics"]["devicePixelRatio"] = 1
    elif case == "window-resize":
        rows[3]["metrics"]["outerWidth"] = 720
    elif case == "boolean-factor":
        rows[0]["factor"] = True
    elif case == "invalid-image-hash":
        rows[3]["screenshot_sha256"] = "x" * 64
    with pytest.raises(ValueError):
        qualify_views(rows)
