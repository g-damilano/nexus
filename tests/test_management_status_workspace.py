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
    body = APP[APP.index("function renderStatus()"):APP.index("async function refresh(")]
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
    # Versioned A07 extension: the original unavailable-only body/hash and its
    # actual first failure are retained. Runtime logs remain unavailable; the
    # actual management-only viewer is now bound to qualified backend evidence.
    from hashlib import sha256
    import json

    html = (ROOT / "src/nexus/management/static/index.html").read_text(encoding="utf-8")
    assert "Runtime and process logs unavailable." in html
    assert "not VPN health, a durable audit or continuous uptime" in html
    assert "Memory holds at most 512 events and is lost on restart" in html
    assert "Live log filters, pause/resume and redacted log export are not delivered." not in html
    ids = document().ids
    for name in ("event-pause", "event-refresh", "event-next", "event-export", "event-clear-service"):
        tag, attrs = ids[name]
        assert tag == "button" and attrs["type"] == "button"
    assert ids["event-since"][1]["type"] == ids["event-until"][1]["type"] == "datetime-local"
    assert ids["event-search"][1]["maxlength"] == "128"
    from tests.test_management_startup_v08 import normalize_startup_restore
    historical = normalize_startup_restore(APP)
    viewer = historical[historical.index("// Management-only read state:"):historical.index('if (session) api("/api/session")')]
    assert '"/api/events/export" : "/api/events", "GET"' in viewer
    assert "eventVisible() && owner === session && epoch === state.epoch" in viewer
    assert '!$("advanced-panel").hidden && !document.hidden' in viewer
    assert "!managementEvents.paused && !managementEvents.dirty" in viewer
    assert "setBusy(" not in viewer  # Reads cannot clear or acquire mutation fences.
    assert "localStorage" not in viewer and "sessionStorage" not in viewer
    assert 'document.addEventListener("visibilitychange", syncManagementEvents)' in viewer
    assert "JSON.stringify(page) !== JSON.stringify(state.page)" in viewer
    proof = json.loads((ROOT / "docs/web-control-centre/evidence/management-events-ui-v1/candidate4-functional.json").read_bytes())
    assert len(proof["task_facts"]) == 12 and all(value is True for value in proof["task_facts"].values())
    assert proof["guard_events"] == [] and proof["page_errors"] == proof["blocked_page_requests"] == 0
    from tests.test_management_startup_v08 import normalize_startup_restore
    from tests.test_workspace_economy import normalize_workspace_economy
    assert sha256(normalize_startup_restore(normalize_workspace_economy(APP)).encode()).hexdigest() == proof["artifact_custody"]["package_sha256"]["nexus/management/static/app.js"]
    assert "/api/logs" not in APP + html
    assert "setInterval" not in APP  # No unbounded interval/probing loop; disclosure-gated timeout only.
