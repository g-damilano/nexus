"""Inventory change-review UI source contract over packaged source and root mirror.

This is a source/evaluator control only. H9 viewer qualification is STOPPED:
no browser, render, keyboard, 200% or human acceptance is claimed or implied
here, and installed-app replay remains pending. The functional behaviour is
proven separately by the NodeVM full-app harness recorded in
docs/web-control-centre/inventory-review-ui-receipt-20261213.md.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"
HTML = (SRC / "index.html").read_text(encoding="utf-8")
APP = (SRC / "app.js").read_text(encoding="utf-8")

BASELINE_PATH = "/api/inventory/baseline"
CHANGES_PATH = "/api/inventory/changes"
CONFLICT_REASON = "inventory_baseline_conflict"


@pytest.mark.parametrize("asset", ["index.html", "app.js", "style.css"])
def test_static_assets_remain_byte_equal_to_root_mirror(asset):
    assert (SRC / asset).read_bytes() == (MIRROR / asset).read_bytes()


def test_review_ui_lives_inside_existing_library_task_only():
    # No new top-level mode, wizard or navigation: the review section is a
    # task inside the existing library section's library-tasks disclosure
    # (position-checked: it lies after library-tasks opens and before the
    # history tools disclosure that follows the library section).
    lib = HTML.index('<section id="library"')
    tasks = HTML.index('<details id="library-tasks"')
    review = HTML.index('id="inventory-review"')
    hist = HTML.index('<details id="history-tools"')
    assert lib < tasks < review < hist
    # Exactly one entry button, inside the existing library action row.
    assert HTML.count('id="library-review"') == 1
    actions = re.search(r'<div id="library-actions".*?</div>', HTML, re.S)
    assert actions and 'id="library-review"' in actions.group(0)
    # No new mode-nav or wizard markup was added for this slice.
    assert "inventory-wizard" not in HTML and "inventory-mode" not in HTML


def test_review_controls_are_labelled_native_and_explicit():
    for button, text in (
        ("inventory-capture", ">Capture baseline</button>"),
        ("inventory-review-run", ">Review changes</button>"),
        ("inventory-baseline-replace", ">Replace baseline</button>"),
        ("inventory-conflict-use-current", ">Use current baseline</button>"),
        ("inventory-conflict-capture-new", ">Capture new baseline</button>"),
        ("inventory-replace-confirm-yes", ">Replace baseline now</button>"),
        ("inventory-replace-confirm-no", ">Cancel replacement</button>"),
    ):
        tag = re.search(rf'<button[^>]*id="{button}"[^>]*>', HTML)
        assert tag, button
        assert 'type="button"' in tag.group(0)
        assert text in HTML
    section = re.search(r'<section id="inventory-review".*?>', HTML)
    assert section and "aria-labelledby" in section.group(0)
    # Review/replace start disabled; capture is the only always-available action.
    run = re.search(r'<button[^>]*id="inventory-review-run"[^>]*>', HTML)
    replace = re.search(r'<button[^>]*id="inventory-baseline-replace"[^>]*>', HTML)
    assert "disabled" in run.group(0) and "disabled" in replace.group(0)
    # Live regions are role=status and start hidden/empty.
    for status_id in ("inventory-review-status", "inventory-baseline-note"):
        tag = re.search(rf'<[^>]+id="{status_id}"[^>]*>', HTML)
        assert tag and 'role="status"' in tag.group(0)
    # The confirm and conflict panels are hidden until explicitly opened.
    for panel in ("inventory-replace-confirm", "inventory-conflict", "inventory-review-results"):
        tag = re.search(rf'<section id="{panel}"[^>]*>', HTML)
        assert tag and "hidden" in tag.group(0), panel


def test_request_bodies_are_exactly_the_contract_keys():
    capture = re.search(r"await api\(INVENTORY_BASELINE_PATH, \"POST\", \{([^}]*)\}\)", APP)
    assert capture and re.findall(r"[a-z_]+:", capture.group(1)) == ["expected_baseline_id:"]
    review = re.search(r"await api\(INVENTORY_CHANGES_PATH, \"POST\", \{([^}]*)\}\)", APP)
    assert review and re.findall(r"[a-z_]+:", review.group(1)) == ["baseline_id:"]
    assert f'INVENTORY_BASELINE_PATH = "{BASELINE_PATH}"' in APP
    assert f'INVENTORY_CHANGES_PATH = "{CHANGES_PATH}"' in APP


def test_api_enrichment_is_bounded_to_inventory_conflicts():
    # The only place current_baseline_id is read from an error body is inside
    # the api() enrichment guard, restricted to the two inventory paths,
    # status 409 and the fixed conflict reason, with shape validation.
    assert APP.count("current_baseline_id") >= 2  # guard read + assignment
    guard = re.search(
        r'if \(\(path === "/api/inventory/baseline" \|\| path === "/api/inventory/changes"\)'
        r'\s*&& response\.status === 409 && value\.reason === "inventory_baseline_conflict"\)',
        APP)
    assert guard
    # Nothing beyond the allowlist copies the field: no other endpoint path
    # may retain it, and non-conflict reasons never do.
    assert f'path === "{BASELINE_PATH}"' in APP or 'path === "/api/inventory/baseline"' in APP
    assert 'value.current_baseline_id' in APP
    assert APP.count("value.current_baseline_id") == 1


def test_baseline_state_is_session_bound_and_never_persisted():
    # Memory-only: no storage write of the baseline id anywhere.
    assert not re.search(r'(localStorage|sessionStorage)[^;\n]*baseline', APP)
    # The active check binds the stored session token exactly.
    active = re.search(r"function inventoryBaselineActive\(\) \{\n(.*?)\n\}", APP, re.S)
    assert active and "inventoryBaseline.session === session" in active.group(1)
    # Sign-out clears the whole review state (single canonical clearing point).
    signed_out = APP.split("function signedOut(", 1)[1].split("\nfunction ", 1)[0]
    for name in ("inventoryBaseline = null", "inventoryConflict = null",
                 "inventoryReplaceConfirm = false", "inventoryReviewPending = false"):
        assert name in signed_out, name
    # Every successful login clears any inherited baseline reference.
    login = APP.split('await api("/api/login"', 1)[1].split("async function", 1)[0]
    assert "inventoryBaseline = null" in login


def test_generation_owner_and_shape_guards_exist():
    # Both actions freeze generation + session at start and re-check owner
    # before any state change (late-response protection).
    for fn in ("captureInventoryBaseline", "reviewInventoryChanges"):
        body = APP.split(f"async function {fn}", 1)[1].split("\nasync function", 1)[0] \
            if f"async function {fn}" in APP else APP.split(f"function {fn}", 1)[1]
        assert "generation !== inventoryReviewGeneration" in body, fn
        assert "sessionAtStart !== session" in body, fn
        assert "inventoryReviewOwner !== owner" in body, fn
    # Successful capture requires a valid opaque id shape before adoption.
    capture = APP.split("async function captureInventoryBaseline", 1)[1]
    assert "INVENTORY_BASELINE_ID_SHAPE.test(result.baseline_id)" in capture
    # Review success requires the exact contract string and full shape gate.
    assert 'result.contract === "nexus.inventory-change-report/1"' in APP
    assert "function inventoryReviewResultShapeOk" in APP


def test_conflict_choices_never_auto_run_requests():
    # Each conflict/confirm/cancel listener settles local state only; no
    # listener body may call api(), captureInventoryBaseline or
    # reviewInventoryChanges directly (no auto-retry, no auto-advance).
    for button in ("inventory-conflict-use-current", "inventory-conflict-capture-new",
                   "inventory-replace-confirm-no"):
        block = APP.split(f'$("{button}").addEventListener("click"', 1)[1].split("\n});", 1)[0]
        assert "api(" not in block, button
        assert "captureInventoryBaseline(" not in block, button
        assert "reviewInventoryChanges(" not in block, button
    # Only the explicit confirm button issues the replace capture, and it
    # passes the captured id as the expected value.
    confirm = APP.split('$("inventory-replace-confirm-yes").addEventListener("click"', 1)[1] \
        .split("\n});", 1)[0]
    assert "captureInventoryBaseline(inventoryBaseline.id)" in confirm


def test_no_prohibited_inferences_or_total_display():
    # Geographic inference, re-appearance and persistent-missing claims are
    # forbidden vocabulary; the UI never invents them.
    for banned in ("reappeared", "still_missing", "geographic", "re-appeared"):
        assert banned not in APP, banned
    # affected_services_total (a (service, endpoint) pair count) is never
    # read or rendered; only per-row saved references or "unknown" appear.
    assert "counts.affected_services_total" not in APP
    assert ".affected_services_total" not in APP
    # Connectivity is always unverified in review rendering.
    assert "Connectivity is unverified" in APP
    # Truncation notices use the exact settled wording: the saved-reference
    # cap text verbatim, and detail_truncated renders counts only while never
    # claiming that zero missing proves no endpoint is missing.
    assert "Saved-reference detail capped; not a complete list" in APP
    assert "counts only" in APP
    assert "No missing endpoint is claimed" in APP


def test_rendering_is_text_content_only():
    # No innerHTML anywhere in the app; review rows are built via the
    # element() helper so server strings can never inject markup.
    assert ".innerHTML" not in APP
    render = APP.split("function renderInventoryReview", 1)[1].split('\n$("inventory-capture")', 1)[0]
    assert "element(" in render


def test_new_buttons_join_global_busy_handling():
    # The setBusy disable list that carries the library buttons must also
    # carry every inventory review button.
    busy_line = re.search(r'for \(const id of \[([^\]]*inventory-capture[^\]]*)\]\) \$\(id\)\.disabled', APP)
    assert busy_line
    ids = busy_line.group(1)
    for button in ("inventory-capture", "inventory-review-run", "inventory-baseline-replace",
                   "inventory-replace-confirm-yes", "inventory-replace-confirm-no", "library-review"):
        assert f'"{button}"' in ids, button


def test_fixed_reason_codes_are_handled_without_echoing_server_text():
    for reason in (CONFLICT_REASON, "inventory_baseline_required",
                   "inventory_baseline_slots_full", "inventory_scan_incomplete"):
        assert f'"{reason}"' in APP, reason
    # Error guidance never interpolates error.message or exception text.
    err_fn = APP.split("function inventoryReviewErrorText", 1)[1].split("\nfunction ", 1)[0]
    assert "error.message" not in err_fn