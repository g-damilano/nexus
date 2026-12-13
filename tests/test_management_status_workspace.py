"""Stage07 source seams and strict evaluator controls, not browser execution."""
from pathlib import Path

import pytest

from scripts.management_ux_oracles import qualify_cases
from tests.test_management_visual_contract import document

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("bad", [False, None, 0, 1, "true", [], {}])
def test_critical_task_gate_never_accepts_false_or_truthy_nonboolean(bad):
    with pytest.raises(AssertionError, match="Critical UX cases failed"):
        qualify_cases({"actual_preservation": True, "missing_or_wrong_evidence": bad})


def test_original_baseline_false_facts_remain_collectible_not_acceptance():
    facts = {"canonical_backup_works": True, "focused_task_missing": False}
    assert qualify_cases(facts, baseline=True) == ["focused_task_missing"]
    with pytest.raises(AssertionError):
        qualify_cases(facts)


def test_status_aggregate_reuses_bound_service_presentation_not_raw_status_health():
    body = APP[APP.index("function renderStatus()"):APP.index("async function refresh()")]
    assert "servicePresentations()" in body
    assert "counts[presentation.availability]++" in body
    assert "availabilityState(service)" in body
    assert 'element("details")' in body
    assert "openDetails.has" in body
    assert "preventScroll: true" in body
    assert "scrollTo(position.x, position.y)" in body
    assert 'history.slice(-3)' in body
    assert "for (const item of history)" in body
    assert 'appendControlState(technical, control)' in body


def test_contextual_status_navigation_never_sends_plan_action_or_creates_editor():
    body = APP[APP.index("function statusServiceControls("):APP.index("function statusSampleText(")]
    assert "controlView = \"overview\"" in body
    assert 'showMode("control")' in body
    assert "dataset.controlServiceId" in body
    assert "Installation-wide diagnostic history" in body
    for forbidden in ("api(", "requestControl(", "openEditor(", "draft =", "draft.selected"):
        assert forbidden not in body


def test_recovery_uses_existing_controls_and_explicit_focused_native_tasks():
    ids = document().ids
    for name in ("history-repair-open", "history-archives-open", "history-task-back",
                 "history-close", "history-capacity-action", "history-return-repair"):
        tag, attrs = ids[name]
        assert tag == "button" and attrs["type"] == "button"
    assert "hidden" in ids["history-repair-task"][1]
    assert "hidden" in ids["history-archive-task"][1]
    assert "hidden" in ids["history-capacity-action"][1]
    assert 'if (busy || !session) return;' in APP
    assert 'error.message !== "history_evidence_capacity_reached"' in APP
    for path in ("/api/history/backup", "/api/history/preview", "/api/history/confirm",
                 "/api/history/cancel", "/api/history/archives/list",
                 "/api/history/archives/export", "/api/history/archives/preview",
                 "/api/history/archives/confirm"):
        assert f'api("{path}"' in APP
    assert "{export_token: token, saved_copy_confirmed: true}" in APP
    assert "{preview_token: token}" in APP
    assert 'element("p", `SHA-256: ${value.sha256}`' in APP


def test_logs_unavailable_is_plain_truth_not_unimplemented_fake_control():
    html = (ROOT / "src/nexus/management/static/index.html").read_text(encoding="utf-8")
    # Narrow semantic correction (2026-12-13): the bounded runtime-log UI now
    # delivers a redacted query export, so the old blanket "redacted log export
    # are not delivered" sentence is stale product text. Require the delivered
    # bounded query/export truth and the explicitly undelivered capabilities.
    assert "Runtime retry log — bounded query" in html
    assert "Export current query" in html
    assert "redacted JSON export" in html  # delivered bounded export, stated truthfully
    for undelivered in ("streaming", "pause and resume", "are not delivered"):
        assert undelivered in html
    assert "redacted log export are not delivered" not in html  # stale claim removed
    assert 'api("/api/runtime-logs/query"' in APP
    assert "/api/logs" not in APP + html
    assert "setInterval" not in APP  # No active diagnostic polling/probing added.
