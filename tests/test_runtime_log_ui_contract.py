"""LOG-Q UI source contract: static seams over packaged source and root mirror.

This is a source/evaluator control only. H9 viewer qualification is STOPPED:
no browser, render, keyboard, 200% or human acceptance is claimed or implied
here, and installed-app replay remains pending.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"
HTML = (SRC / "index.html").read_text(encoding="utf-8")
APP = (SRC / "app.js").read_text(encoding="utf-8")
STYLE = (SRC / "style.css").read_text(encoding="utf-8")

QUERY_PATH = "/api/runtime-logs/query"
EXPORT_FILENAME = "nexus-runtime-retry-log-query.json"
BODY_KEYS = {"from_utc", "to_utc", "severity", "limit", "export"}
ROW_FIELDS = ("timestamp", "attempt", "dry_run", "execution_context", "severity",
              "kind", "message", "source", "scope", "sequence", "attach_generation")
SNAPSHOT_FIELDS = ("coverage", "retention", "state", "attach_generation", "capacity",
                   "snapshot_limit", "truncated", "oldest_sequence", "latest_sequence",
                   "evicted", "discarded_on_attach", "rejected", "ignored",
                   "observer_failures")
RESULT_FIELDS = ("retrieved_count", "matched_count", "returned_count",
                 "query_truncated", "source_snapshot")


@pytest.mark.parametrize("asset", ["index.html", "app.js", "style.css"])
def test_static_assets_remain_byte_equal_to_root_mirror(asset):
    assert (SRC / asset).read_bytes() == (MIRROR / asset).read_bytes()


def test_blanket_placeholder_replaced_by_scoped_bounded_query_section():
    # The standalone blanket paragraph is gone...
    assert '<p class="nx-muted">Logs unavailable in this installation</p>' not in HTML
    assert "Runtime retry log — bounded query" in HTML
    panel = re.search(r'<section id="advanced-panel".*?</section>', HTML, re.S)
    assert panel and 'id="runtime-log"' in panel.group(0)
    # ...and the product text is truthful about what IS delivered (bounded
    # redacted JSON export) versus what remains explicitly undelivered.
    assert "redacted JSON export" in HTML
    assert "Export current query" in HTML
    for undelivered in ("streaming", "pause and resume", "are not delivered"):
        assert undelivered in HTML
    # The stale blanket claim that redacted export is not delivered is removed.
    assert "redacted log export are not delivered" not in HTML


def test_query_controls_are_labelled_explicit_and_bounded():
    for field in ("runtime-log-from", "runtime-log-to"):
        assert f'<label for="{field}">' in HTML
        assert f'id="{field}"' in HTML
    assert 'id="runtime-log-from"' in HTML and 'maxlength="27"' in HTML
    assert 'id="runtime-log-to"' in HTML and 'maxlength="27"' in HTML
    limit = re.search(r'<input[^>]*id="runtime-log-limit"[^>]*>', HTML)
    assert limit
    assert 'type="number"' in limit.group(0)
    assert 'min="1"' in limit.group(0) and 'max="64"' in limit.group(0)
    assert '<label for="runtime-log-limit">' in HTML
    run = re.search(r'<button[^>]*id="runtime-log-run"[^>]*>', HTML)
    export = re.search(r'<button[^>]*id="runtime-log-export"[^>]*>', HTML)
    assert run and export
    for tag in (run.group(0), export.group(0)):
        assert 'type="button"' in tag
    assert ">Run query</button>" in HTML
    assert ">Export current query</button>" in HTML
    # Export must not be clickable before a successful fresh result exists.
    assert "disabled" in export.group(0)


def test_request_body_is_exactly_the_five_contract_keys():
    body = re.search(r"function runtimeLogQueryBody\(exportRequested\) \{\n(.*?)\n\}", APP, re.S)
    assert body
    section = body.group(1)
    keys = set(re.findall(r"(?:^|[{,])\s*([a-z_]+):", section))
    assert BODY_KEYS <= keys
    assert 'severity: "error"' in section
    assert QUERY_PATH in APP
    assert f'api("{QUERY_PATH}", "POST"' in APP
    # No unsupported capability parameters are sent.
    for unsupported in ("service", "stream", "pause", "resume", "search"):
        assert f"{unsupported}:" not in section


def test_export_uses_fixed_filename_and_existing_download_helper():
    assert EXPORT_FILENAME in APP
    assert "downloadJson(" in APP
    assert "runtimeLogFresh" in APP


def test_export_is_bound_to_immutable_successful_query_and_gated_on_success():
    # Success stores the immutable identity: generation, exact body, result.
    assert "runtimeLogFresh = {generation, body, result}" in APP
    # Bodies are frozen at construction — no shared mutable caller object.
    assert "Object.freeze({from_utc" in APP
    # Export re-sends that exact body with export:true; it never reads the
    # currently edited controls.
    assert "Object.assign({}, runtimeLogFresh.body, {export: true})" in APP
    export_region = APP[APP.index('$("runtime-log-export").addEventListener("click"'):]
    api_pos = export_region.index('api("/api/runtime-logs/query", "POST", Object.assign')
    guard_line = 'if (generation !== runtimeLogGeneration || !session || runtimeLogRequestOwner !== owner) return {outcome: "no-result", reason: "stale"};'
    guard_pos = export_region.index(guard_line)
    shape_pos = export_region.index("if (!runtimeLogResultShapeOk(exportResult))")
    download_pos = export_region.index("downloadJson(exportResult, RUNTIME_LOG_EXPORT_FILENAME)")
    update_pos = export_region.index("runtimeLogFresh.result = exportResult;")
    # Ordering proves the download happens only after the explicit export
    # request succeeded, the generation/session/ownership relevance guard
    # passes and the response shape is safe. A leftover runtimeLogFresh alone
    # is never a download, and a control edit during the pending export
    # (generation bump) blocks the download entirely — standing decision: a
    # stale-labelled file is NOT an accepted alternative to no delivery.
    assert 0 < api_pos < guard_pos < shape_pos < download_pos < update_pos
    # C1: the downloaded file is the ACTUAL export response, never the stored
    # displayed result, and the unsupported server-intent claim is gone.
    assert "downloadJson(runtimeLogFresh.result" not in APP
    assert "records the export intent server-side" not in APP
    # The unauthorized redefining comment and the stale-delivery branch are
    # gone; a diverged generation returns stale BEFORE any delivery.
    assert "still delivered as the file" not in APP
    assert "but the query controls changed after that request was sent" not in APP
    # Displayed snapshot and fresh identity are updated to the actual response
    # after the download, with no alternate diverged-delivery branch.
    assert "runtimeLogFresh.result = exportResult;" in export_region
    assert "renderRuntimeLog(exportResult);" in export_region
    # The generation relevance guard is present in BOTH the export success
    # path and the export catch path, so a late result (success or error)
    # can never overwrite the newer control-change status.
    assert export_region.count(guard_line) == 2
    # Busy/pending returns a typed no-result, never a silent stale download.
    assert 'reason: "busy"' in APP
    # C2: control edits invalidate generation/freshness even during pending;
    # the in-flight response is finished-but-ignored, never silently lost.
    assert 'addEventListener("input"' in APP
    assert "Controls changed since the last successful query" in APP
    assert "Any request already in flight will be ignored when it finishes" in APP
    assert "runtimeLogGeneration += 1;" in APP
    # Request ownership keeps pending cleanup scoped to the request itself
    # (signed-out and newer-request state are preserved).
    assert "runtimeLogRequestOwner" in APP
    assert APP.count("runtimeLogRequestOwner = null") >= 3
    # Locally invalid input clears freshness and blocks the download.
    assert APP.count("runtimeLogFresh = null") >= 2


def test_query_runs_only_on_explicit_user_action():
    # Exactly two call sites: Run query and Export, both behind explicit
    # click handlers; nothing fires on load, navigation or disclosure.
    assert APP.count(f'api("{QUERY_PATH}"') == 2
    assert "setInterval" not in APP
    run_handler = re.search(r'\$\("runtime-log-run"\)\.addEventListener\("click",', APP)
    export_handler = re.search(r'\$\("runtime-log-export"\)\.addEventListener\("click",', APP)
    assert run_handler and export_handler
    assert "runRuntimeLogQuery()" in APP
    # No request fires on page load, navigation or Advanced disclosure.
    disclosure = re.search(r'\$\("advanced"\)\.addEventListener\("change", \(\) => \{.*?\n\}\);', APP, re.S)
    assert disclosure and "runtime" not in disclosure.group(0)


def test_rows_rendered_only_via_textcontent_no_html_interpolation():
    for pattern in ("innerHTML", "insertAdjacentHTML", "document.write", "outerHTML"):
        assert pattern not in APP


def test_stamp_validation_matches_strict_microsecond_utc_contract():
    assert re.search(r"YYYY-MM-DDTHH:MM:SS", APP)
    stamp = re.search(re.escape(r"/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$/"), APP)
    assert stamp
    assert "1970" in APP and "9998" in APP
    # Empty means unbounded; from must not be after to.
    assert "from > to" in APP or "from_utc && to_utc" in APP


def test_session_generation_guard_and_logout_clearance():
    signed_out = re.search(r"function signedOut\(reason = \"expired\"\) \{(.*?)\n\}", APP, re.S)
    assert signed_out
    assert "runtimeLogGeneration += 1" in signed_out.group(1)
    assert "runtime-log-evidence" in signed_out.group(1)
    # A late response from an older generation or after sign-out never repopulates.
    assert "runtimeLogGeneration" in APP
    stale_guard = re.search(r"generation !== runtimeLogGeneration", APP)
    assert stale_guard
    assert "runtimeLogPending" in APP  # duplicate-request prevention


def test_error_paths_show_stale_not_health_and_never_claim_healthy():
    # The runtime-log code region must never assert health or "no failures".
    region = APP[APP.index("function runtimeLogQueryBody"):APP.index("function availabilityState")]
    for phrase in ("healthy", "no failures occurred", "system is healthy"):
        assert phrase not in region.lower()
    # Honest empty-result statement is required.
    assert "not proof of health" in APP


def test_all_contract_fields_are_displayed():
    for field in ROW_FIELDS + SNAPSHOT_FIELDS + RESULT_FIELDS:
        assert field in APP, field


def test_no_secret_persistence_for_export():
    # Export result is held only in an in-memory variable for the current
    # generation; nothing about the query result is written to any storage.
    assert "runtimeLogFresh = null" in APP
    persistence = [line for line in APP.splitlines()
                   if "runtimeLog" in line and ("setItem" in line or "sessionStorage" in line)]
    assert not persistence


def test_no_new_theme_framework_or_assets_introduced():
    # Reuse existing tokens/classes only; no external framework or asset URLs.
    for external in ("cdn.", "unpkg", "jsdelivr", "framework"):
        assert external not in STYLE.lower()
    assert "nx-btn" in HTML and "nx-input" in HTML  # existing component grammar