"""Option B workspace slice — structural contracts (in-process, offline).

Behavioural coverage (boot through the real api()/refresh()/renderers, object
rail selection, scoped service rendering, ambiguous identity, selection
removal, stale-vs-fresh 401 session binding) lives in the node-vm harness
``docs/web-control-centre/option-b-workspace-harness-20261214.js``. That harness
runs directly via the agent shell because ``scripts/safe_pytest.py`` blocks
``subprocess.Popen`` under the audit guard (repo precedent: in-process-only
tests under the guard, e.g. tests/test_start_docker_credential.py). This file
pins the static structural contracts that are guard-safe and collectable with
the frozen population: mirror equality, id/aria contracts, asset-set closure,
session-bound selection hygiene, token-only styling, and the unchanged api()
surface. No subprocess, no network, no browser, no fixture serving.
"""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

# The authorized static asset set; no new assets may appear.
ASSETS = {
    "index.html", "app.js", "style.css", "tokens.css", "components.css",
    "nexus-mark.svg", "icons.svg",
}


def _src(rel: str) -> str:
    return (STATIC / rel).read_text(encoding="utf-8")


def _between(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    stop = text.index(end, begin + len(start))
    return text[begin:stop]


# ---------------------------------------------------------------- asset set

def test_static_asset_set_is_exactly_the_seven_files():
    for directory in (STATIC, MIRROR):
        assert sorted(p.name for p in directory.iterdir()) == sorted(ASSETS)


def test_all_static_assets_are_byte_equal_mirrors():
    for name in sorted(ASSETS):
        assert (STATIC / name).read_bytes() == (MIRROR / name).read_bytes(), name


# ---------------------------------------------------------------- index.html

def test_index_html_object_rail_contracts():
    html = _src("index.html")
    assert '<nav id="object-rail" class="nx-object-rail" aria-label="Workspace objects" hidden></nav>' in html
    # The rail must sit inside the workspace, before the control section, and
    # the existing mode-nav id/aria contracts are untouched.
    assert html.index('id="workspace"') < html.index('id="object-rail"') < html.index('<section id="control"')
    assert '<nav id="mode-nav" class="nx-mode" aria-label="Management views" hidden>' in html
    assert 'id="control-tab"' in html and 'id="status-tab"' in html


def test_index_html_scoped_service_section_contracts():
    html = _src("index.html")
    assert '<section id="control-service" class="nx-stack" aria-labelledby="control-service-title" hidden>' in html
    assert '<h2 id="control-service-title" tabindex="-1">Selected service</h2>' in html
    assert '<p id="control-service-context" class="nx-muted" aria-live="polite"></p>' in html
    assert '<button id="control-service-clear" class="nx-btn nx-btn-quiet" type="button">Back to overview</button>' in html
    assert '<div id="control-service-body" class="nx-stack"></div>' in html
    # Installation-wide vs service context is explicitly labelled.
    assert "Service context only. Installation-wide facts and controls remain in the overview above." in html
    # Placement: overview first, then the scoped section, then the editor.
    assert (html.index('id="control-overview"')
            < html.index('id="control-service"')
            < html.index('<section id="editor"'))


def test_editor_step_order_preserved():
    html = _src("index.html")
    one = html.index("1 · Choose endpoints")
    two = html.index("2 · Local listener")
    three = html.index("3 · Review and save")
    assert one < two < three


def test_index_html_references_only_existing_assets():
    html = _src("index.html")
    for match in re.finditer(r'(?:href|src)="([^"]+)"', html):
        value = match.group(1)
        if value.startswith("#"):
            continue
        path = value.split("#", 1)[0]
        assert path.lstrip("/") in ASSETS, value


# ---------------------------------------------------------------- app.js

def test_app_js_option_b_functions_exist_exactly_once():
    js = _src("app.js")
    for name in ("selectionKeys", "railButton", "selectWorkspaceObject",
                 "renderObjectRail", "renderScopedService"):
        assert js.count(f"function {name}(") == 1, name
    assert js.count("function serviceCard(") == 1
    assert js.count("function installationControlReasons(") == 1


def test_workspace_selection_is_declared_and_session_bound():
    js = _src("app.js")
    assert "let workspaceSelection = null;" in js
    signed_out = _between(js, "function signedOut(", "\nasync function api(")
    # Selection clears with the session, and both Option B surfaces re-render
    # with their evidence (no stale session-derived entries after sign-out).
    assert "workspaceSelection = null;" in signed_out
    assert "renderObjectRail();" in signed_out
    assert "renderScopedService();" in signed_out
    workspace = _between(js, "function renderWorkspace(", "\n// Option B")
    assert "renderObjectRail();" in workspace
    assert "renderScopedService();" in workspace


def test_select_workspace_object_blocks_busy_and_signed_out():
    js = _src("app.js")
    body = _between(js, "function selectWorkspaceObject(", "\nfunction renderObjectRail(")
    assert "if (busy || !session) return;" in body
    # Selection returns to the control overview and focuses the scoped title.
    assert 'controlView = "overview";' in body
    assert 'showMode("control");' in body
    assert '$("control-service-title").focus();' in body


def test_selection_identity_follows_existing_uniqueness_rule():
    js = _src("app.js")
    body = _between(js, "function selectionKeys(", "\nfunction railButton(")
    # Runtime-only objects bind to their own runtime identity, never to a
    # saved config; saved services bind to service id; anonymous legacy ports
    # bind only while the port is unique.
    assert "if (service.runtimeOnly) return `runtime|${service.service_id}`;" in body
    assert "if (service.service_id) return `saved|${service.service_id}`;" in body
    assert "anonymousPorts.get(service.port) === 1 ? `legacy|${service.port}` : null" in body
    rail = _between(js, "function renderObjectRail(", "\nfunction renderScopedService(")
    assert "identity ambiguous" in rail
    assert "node.disabled = true;" in rail


def test_removal_is_explicit_and_never_auto_selects():
    js = _src("app.js")
    assert ("The selected service is no longer available or its identity is "
            "no longer unique. Nothing was selected automatically.") in js


def test_rail_global_entries_reuse_existing_renderers():
    js = _src("app.js")
    rail = _between(js, "function renderObjectRail(", "\nfunction renderScopedService(")
    # Providers is a first-class workspace opener (approved behavior change:
    # the settings dialog is now global-only); library and status reuse the
    # existing openers; no parallel architecture is introduced.
    assert 'railButton("Providers", openProviders,' in rail
    assert "openLibrary()" in rail
    assert 'showMode("status", true)' in rail
    assert "openEditor()" in rail


def test_no_inner_html_anywhere_in_app_js():
    assert "innerHTML" not in _src("app.js")


def test_no_fixture_or_product_hardcodes_in_app_js():
    js = _src("app.js")
    for token in ("svc-alpha", "svc-beta", "svc-orphan", "de-fra-01",
                  "nl-ams-01", "sess-fixture", "csrf-fixture", "rev-1",
                  "9001", "9002", "10.20.0.5", "10.20.0.6"):
        assert token not in js, token


def test_api_surface_unchanged():
    js = _src("app.js")
    assert '"X-Nexus-Session": session' in js
    # 401 sign-out stays bound to the exact session that sent the request.
    assert "if (response.status === 401 && session === sentSession) signedOut();" in js
    assert 'const sentSession = session;' in js
    # Configuration protocol header set is unchanged.
    assert '["/api/configuration", "/api/services"].includes(path)' in js
    assert '"X-Nexus-Configuration-Protocol": "incarnation-v1"' in js


def test_scoped_reason_prefix_is_isolated_from_overview():
    js = _src("app.js")
    scoped = _between(js, "function renderScopedService(", "\nfunction restoreEditorOrigin(")
    assert 'installationControlReasons(presentations, "scoped-control-reason-")' in scoped
    assert 'idPrefix = "installation-control-reason-"' in js


def test_scoped_section_guard_precedes_removal_branch():
    # F1 repair: the mode/controlView guard must run BEFORE the stale-selection
    # removal branch, so the scoped section stays hidden in editor/library mode
    # and the removal note only returns on overview re-entry.
    js = _src("app.js")
    body = _between(js, "function renderScopedService(", "\nfunction restoreEditorOrigin(")
    guard = body.index('if (controlView !== "overview" || mode !== "control") {')
    removal = body.index("if (workspaceSelection && !selected) {")
    assert guard < removal, "the mode/controlView guard must precede the removal branch"
    guard_block = body[guard:removal]
    assert "section.hidden = true;" in guard_block
    assert "body.replaceChildren();" in guard_block


def test_object_rail_captures_and_restores_focus():
    # F2 repair: focus inside the rail is captured before replaceChildren and
    # restored by presentation key; the fallback is the Overview entry, never
    # <body>. Capture must happen before the rebuild clears the rail.
    js = _src("app.js")
    rail = _between(js, "function renderObjectRail(", "\nfunction renderScopedService(")
    assert "rail.contains(document.activeElement)" in rail
    assert "const focusKey = focused?.dataset.presentationKey;" in rail
    assert "node.dataset.presentationKey === focusKey && !node.disabled" in rail
    assert "const target = restored || overview;" in rail
    assert "target.focus({preventScroll: true});" in rail
    assert rail.index("rail.contains(document.activeElement)") < rail.index("rail.replaceChildren();")


def test_selection_keys_fail_closed_on_duplicate_saved_and_runtime_ids():
    # F3 repair: saved and runtime ids are counted; any duplicate makes every
    # matching entry ambiguous (null key), matching the legacy port rule. The
    # rail renders the disabled chip with an explicit reason in title/aria-label.
    js = _src("app.js")
    body = _between(js, "function selectionKeys(", "\nfunction railButton(")
    assert "const identityCounts = new Map();" in body
    assert "if (identity && identityCounts.get(identity) > 1) return null;" in body
    rail = _between(js, "function renderObjectRail(", "\nfunction renderScopedService(")
    assert "Service identity ambiguous — duplicate service id; disabled" in rail
    assert "Runtime identity ambiguous — duplicate runtime service id; disabled" in rail
    assert "node.title = reason;" in rail
    assert 'node.setAttribute("aria-label", reason);' in rail


# ---------------------------------------------------------------- style.css

def test_style_css_rail_block_is_token_only_with_control_height():
    css = _src("style.css")
    block = css[css.index("/* Option B object rail"):]  # rail block runs to EOF
    assert ".nx-object-rail" in block
    # 44px control height via the canonical token.
    assert "min-height:var(--nx-control)" in block
    # Selection state is aria-current, styled with canonical tokens only.
    assert '.nx-object-item[aria-current="true"]' in block
    assert "var(--nx-navy)" in block and "var(--nx-surface)" in block
    assert "font-weight:650" in block
    # No raw hex colours inside the new block.
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", block)


def test_style_css_rail_collapses_at_720px_preserving_order():
    css = _src("style.css")
    # Re-scoped 2026-12-16 (navigation header repair adjudication): the rail
    # collapse block is the last 720px media query INSIDE THE PROTECTED HEAD;
    # an earlier pre-existing 720px block covers the top bar only. The search
    # region is bounded by the adjudicated service-workspace append marker --
    # stable, exact and unique (hash-custodied at the frozen-head boundary).
    # Later registered appends (collection, editor, providers, navigation
    # header repair and refinement) each carry their own blocks; an unbounded
    # rindex would bind to them. Every assertion below is unchanged.
    head = css[:css.index("/* V10 selected-service workspace styles */")]
    start = head.rindex("@media (max-width:720px)")
    media = css[start:css.index("\n}", start)]
    assert "flex-wrap:nowrap" in media
    assert "overflow-x:auto" in media
    assert "scrollbar-gutter:stable" in media
    assert ".nx-object-rail .nx-object-item" in media
    assert "flex:0 0 auto" in media
