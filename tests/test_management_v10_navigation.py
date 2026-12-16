"""V10 production navigation slice 1 — structural contracts (in-process, offline).

Behavioural coverage (nav clicks driving showMode/openProviders/openSettings,
no-HTTP-mutation, disclosure open/Escape/Close focus return, selection and
draft invariance) lives in the node-vm harness
``docs/web-control-centre/option-b-workspace-harness-20261214.js`` section 9b;
the independent-review visible-context probes (collection/grid hidden state,
remembered-key retention, rail agreement, stale-key notes) live in its section
9d.
These tests pin the static structural contracts that are guard-safe: rail and
disclosure markup, the separate public status link, presentation-only app.js
wiring (no mutation calls, no draft/session/CAS writes), token-only CSS, the
legacy #control/#status compatibility anchors, and mirror equality. No
subprocess, no network, no browser, no fixture serving.
"""

from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

RAIL_ITEM_IDS = ("nav-control", "nav-services", "nav-providers", "nav-activity", "nav-settings")


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids[attrs["id"]] = (tag, attrs)


def document():
    doc = Document()
    doc.feed((STATIC / "index.html").read_text(encoding="utf-8"))
    return doc


def nav_block():
    """The V10 nav wiring region of app.js, from its marker to the settings listener."""
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    start = script.index("// V10 production navigation")
    end = script.index('$("nav-settings").addEventListener', start)
    end = script.index("});", end) + 3
    return script[start:end]


def css_block():
    style = (STATIC / "style.css").read_text(encoding="utf-8")
    start = style.index("/* V10 production navigation shell")
    return style[start:]


def test_slice_files_mirror_identically():
    for name in ("index.html", "app.js", "style.css"):
        assert (STATIC / name).read_bytes() == (MIRROR / name).read_bytes(), name


def test_rail_markup_and_item_contracts():
    doc = document()
    tag, attrs = doc.ids["workspace-nav"]
    assert tag == "nav" and attrs["aria-label"] == "Main navigation" and "hidden" in attrs
    for item_id in RAIL_ITEM_IDS:
        tag, attrs = doc.ids[item_id]
        assert tag == "button" and attrs["type"] == "button", item_id
        assert "nx-v10-item" in attrs["class"], item_id
    # Control starts as the current page; the rest do not.
    assert doc.ids["nav-control"][1].get("aria-current") == "page"
    for item_id in RAIL_ITEM_IDS[1:]:
        assert "aria-current" not in doc.ids[item_id][1], item_id


def test_public_status_link_is_separate_and_real():
    doc = document()
    tag, attrs = doc.ids["nav-public-status"]
    assert tag == "a"
    # Not the authenticated #status section and not an inert placeholder: the
    # markup carries no href at all (the static asset contract only allows #…
    # or packaged asset paths there), and app.js assigns the real login-free
    # /status route at sign-in (server.py content negotiation returns HTML).
    assert "href" not in attrs
    assert attrs["target"] == "_blank" and "noopener" in attrs["rel"]
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    assert '$("nav-public-status").href = "/status";' in script
    assert 'id="nav-public-status"' not in script  # not fabricated dynamically


def test_menu_disclosure_markup():
    doc = document()
    tag, attrs = doc.ids["nav-menu-toggle"]
    assert tag == "button" and attrs["type"] == "button"
    assert attrs["aria-expanded"] == "false"
    assert attrs["aria-controls"] == "workspace-nav"
    assert "hidden" in attrs  # session-bound: shown by openWorkspace only
    assert "nav-menu-close" in doc.ids


def test_legacy_mode_nav_and_tabs_remain_compatible():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    # The existing pinned contracts are untouched by the rail addition.
    assert '<nav id="mode-nav" class="nx-mode" aria-label="Management views" hidden>' in html
    doc = document()
    assert doc.ids["control-tab"][1]["href"] == "#control"
    assert doc.ids["status-tab"][1]["href"] == "#status"
    assert doc.ids["settings-open"][1]["aria-controls"] == "settings-dialog"
    assert "hidden" in doc.ids["settings-open"][1]


def test_nav_wiring_reuses_existing_views_without_mutations():
    block = nav_block()
    # Presentation-only wiring onto the existing functions.
    assert 'showMode("control", true)' in block  # same semantics as #control-tab
    assert 'showMode("status", true)' in block   # same semantics as #status-tab
    assert "openProviders()" in block
    assert "openSettings()" in block
    # No HTTP at all inside the nav wiring: no api()/fetch calls, no verbs.
    assert "api(" not in block and "fetch(" not in block
    for verb in ("POST", "PUT", "DELETE", "PATCH"):
        assert f'"{verb}"' not in block
    # No draft/session/CAS/selection writes: the rail is not a second owner.
    for token in ("csrf", "expected_revision", "sessionStorage", "localStorage", "draft.values"):
        assert token not in block, token
    # No selection rebinding: only comparisons, never an assignment.
    assert not re.search(r"workspaceSelection\s*=(?!=)", block), "nav must not rebind the selection"
    # Disclosure semantics: Escape close with focus return to the Menu button.
    assert 'event.key === "Escape"' in block
    assert '$("nav-menu-toggle").focus()' in block
    assert 'aria-expanded' in block


def test_session_binding_of_nav_and_disclosure():
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    # Signed-in surfaces: both new elements join the existing show/hide lists.
    show = script.index('for (const id of ["workspace", "mode-nav", "advanced-toggle", "settings-open", "workspace-nav", "nav-menu-toggle"]) $(id).hidden = false;')
    hide = script.index('for (const id of ["workspace", "mode-nav", "advanced-toggle", "settings-open", "workspace-nav", "nav-menu-toggle"]) $(id).hidden = true;')
    assert show > 0 and hide > 0
    # Sign-out also resets the disclosure state (no stale open rail).
    signed_out = script.index("function signedOut")
    segment = script[signed_out:script.index("async function api", signed_out)]
    assert "resetWorkspaceNav()" in segment
    # Active-state rendering hangs off the existing render pipeline.
    assert "renderWorkspaceNav();" in script
    # Nav presentation state is session-bound: the destination and the dialog
    # origin never survive sign-out (no stale destination/hidden origin).
    assert "navDestination = \"control\";" in segment
    assert "settingsNavOrigin = null;" in segment
    assert script.count("let navDestination = ") == 1
    assert script.count("let settingsNavOrigin = ") == 1


def test_css_is_token_only_and_responsive():
    block = css_block()
    # Canonical 212px rail width as a composition-local literal (tokens.css is
    # a pinned blob and out of slice scope; no token redefinition allowed).
    assert "grid-template-columns:212px minmax(0,1fr)" in block
    assert not re.search(r"--nx-[\w-]+\s*:", block)  # no token redefinition
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", block)
    assert "var(--nx-navy)" in block and "var(--nx-surface)" in block
    # 44px control-height items via the canonical token.
    assert "min-height:var(--nx-control)" in block
    # Narrow-viewport disclosure: Menu button only on narrow screens, and the
    # closed rail is removed from layout so nothing inside is focusable. The
    # V10 mobile rules live inside the existing final 720px media query so the
    # rail-collapse contract (last 720px block) is preserved.
    assert ".nx-v10-menu {display:none}" in block
    assert ".nx-v10-rail:not(.open) {display:none!important}" in block
    # Re-scoped 2026-12-16 (navigation header repair): this file's css_block()
    # runs to EOF, so an unbounded rindex would bind to the NEW nav-repair 720px
    # block. The original V10 mobile rules live in the nav region bounded by
    # the frozen-head append marker, so the rail-collapse contract is judged
    # against that region -- every existing assertion is unchanged.
    nav_end = block.index("/* Sole append after the frozen 17616-byte head")
    start = block.rindex("@media (max-width:720px)", 0, nav_end)
    media = block[start:block.index("\n}", start)]
    assert "flex-wrap:nowrap" in media  # rail collapse still inside the block
    assert ".nx-v10-menu:not([hidden])" in media
    assert ".nx-v10-close" in media
    # The legacy mode-nav is consolidated into the rail (single visible nav).
    assert ".nx #mode-nav {display:none}" in block


def test_no_preview_or_demo_chrome():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    for forbidden in ("ps10", "previewbar", "fixture", "design-review", "mobileNav"):
        assert forbidden not in html, forbidden


def test_rail_icons_exist_in_sprite():
    import xml.etree.ElementTree as ET
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    symbols = {node.attrib["id"] for node in ET.fromstring((STATIC / "icons.svg").read_bytes())}
    rail = html[html.index('id="workspace-nav"'):html.index('id="nav-menu-toggle"')]
    for href in re.findall(r'/icons\.svg#([\w-]+)', rail):
        assert href in symbols, href


# ------------------------------------------------- coordinator-review repairs

def test_signed_out_shell_collapses_keyed_on_real_hidden_state():
    """Issue 1: the hidden signed-out rail must not leave the main column as
    a 212px slot, and the login screen keeps the brand. Keyed only on the
    real [hidden] DOM state — never a JS class or a second mode."""
    css = css_block()
    # Single column when the rail is hidden (the signed-out state).
    assert ".nx-v10-shell:has(> .nx-v10-rail[hidden]) {grid-template-columns:minmax(0,1fr)}" in css
    # Brand hidden by default so it can never leak into the signed-in shell.
    assert ".nx .nx-v10-brand-appbar {display:none}" in css
    # Brand visible only in the signed-out (rail hidden) state.
    assert ".nx-v10-shell:has(> .nx-v10-rail[hidden]) .nx-v10-brand-appbar {display:flex}" in css
    # Negative oracle: no class-driven signed-out mode in CSS or nav wiring.
    for forbidden in (".signed-out", "nx-signed-out", ".signedout"):
        assert forbidden not in css, forbidden
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    nav = script[script.index("// V10 production navigation"):script.index("function historyResult")]
    assert 'classList.add("signed' not in nav
    assert ".signed-out" not in nav
    # The appbar brand reuses the canonical .nx-brand component and the real
    # mark; it sits in the appbar (always in the DOM), not inside the rail.
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    brand_start = html.index('class="nx-brand nx-v10-brand-appbar"')
    header_start = html.rindex("<header", 0, brand_start)  # the header that holds it
    assert header_start < brand_start
    assert 'src="/nexus-mark.svg"' in html[brand_start:brand_start + 200]
    # The rail keeps its own brand (unchanged composition).
    assert 'class="nx-brand nx-v10-brand"' in html


def test_nav_destination_routes_control_and_services_independently_of_selection():
    """Issue 2 (corrected after the independent review): aria-current follows
    the presentation destination, never the selection; the destination is also
    the visibility authority (see the next test). Control shows the visible
    collection + grid without clearing the remembered selection; Services never
    auto-selects a stale key. Visible-state oracles for these probes live in
    harness section 9d; this test pins the source mechanism only."""
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    nav = script[script.index("// V10 production navigation"):script.index("function historyResult")]
    # Destination state, declared once, session-bound (see session test).
    assert 'navDestination = "control";' in nav  # nav-control handler
    assert 'navDestination = "services";' in nav  # nav-services handler
    # Active state is derived from the destination, not from workspaceSelection.
    assert '"nav-control": mode === "control" && controlView === "overview" && navDestination === "control"' in nav
    assert '"nav-services": mode === "control" && controlView === "overview" && navDestination === "services"' in nav
    # The selection is only compared, never rebound, inside the nav wiring.
    assert not re.search(r"workspaceSelection\s*=(?!=)", nav)
    # selectWorkspaceObject routes a real selection to the Services destination
    # and keeps the old overview semantics for the explicit clear.
    sel = script[script.index("function selectWorkspaceObject("):script.index("function renderObjectRail(")]
    assert 'navDestination = key ? "services" : "control";' in sel
    assert 'if (busy || !session) return;' in sel
    assert 'showMode("control");' in sel
    assert '$("control-service-title").focus();' in sel
    # Services focus target follows the rendered surface, never a hidden node:
    # scoped title when the scoped view is visible, collection title otherwise.
    assert 'if (!scoped.hidden) $("control-service-title").focus();' in nav
    assert 'else if (collection && !collection.hidden) $("services-collection-title").focus();' in nav


def test_destination_is_the_visibility_authority_for_control_and_services():
    """Independent-review repair: navDestination is the PRESENTATION authority
    and workspaceSelection the REMEMBERED identity. renderScopedService shows
    the scoped selected-service body only under the Services destination and
    keeps the collection + grid visible on the Control destination (subject to
    the existing overview/editor/library/mode guards), so a remembered — even
    stale — key never hides the Control collection. renderObjectRail marks
    Overview current on the Control destination and the selected chip current
    only on the Services destination. Neither renderer is a selection owner."""
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    scoped = script[script.index("function renderScopedService("):script.index("function restoreEditorOrigin(")]
    rail = script[script.index("function renderObjectRail("):script.index("function renderScopedService(")]
    # Visibility is keyed on the destination, never on the selection alone.
    assert 'const scopedView = navDestination === "services";' in scoped
    assert '$("services").hidden = Boolean(selected) && scopedView;' in scoped
    assert '$("services-collection").hidden = workspaceSelection !== null && scopedView;' in scoped
    # The destination guard hides the scoped section (and clears its body)
    # BEFORE the removal branch, so the removal note is a Services-destination
    # surface only and the Control collection stays visible with a stale key.
    guard = scoped.index("if (!scopedView) {")
    removal = scoped.index("if (workspaceSelection && !selected) {")
    assert guard < removal, "the destination guard must precede the removal branch"
    guard_block = scoped[guard:removal]
    assert "section.hidden = true;" in guard_block
    assert "body.replaceChildren();" in guard_block
    # Rail current state matches the DISPLAY destination: Overview on Control
    # regardless of the remembered key; the selected chip only on Services.
    assert 'mode === "control" && controlView === "overview" && navDestination === "control"' in rail
    assert 'mode === "control" && controlView === "overview" && navDestination === "services"' in rail
    assert "&& workspaceSelection === key);" in rail
    # Neither renderer assigns the selection: presentation never rebinds it.
    assert not re.search(r"workspaceSelection\s*=(?!=)", scoped)
    assert not re.search(r"workspaceSelection\s*=(?!=)", rail)


def test_page_change_nav_handlers_guard_busy():
    """Issue 3: every page-change nav handler refuses work while busy; the
    disclosure Close stays available (it is not a page change)."""
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    nav = script[script.index("// V10 production navigation"):script.index("function historyResult")]
    # Extract each nav listener body and require the busy/session guard.
    for item_id in ("nav-control", "nav-services", "nav-providers", "nav-activity", "nav-settings"):
        start = nav.index(f'$("{item_id}").addEventListener')
        body = nav[start:nav.index("});", start)]
        assert "if (busy || !session) return;" in body, item_id
    # The menu Close handler must NOT carry the busy guard: closing the
    # disclosure is always allowed (a comment may mention busy; the guard may not).
    start = nav.index('$("nav-menu-close").addEventListener')
    close_body = nav[start:nav.index("});", start)]
    assert "if (busy || !session) return;" not in close_body
    # The comment documents the honest HTTP claim: no unintended MUTATION;
    # the providers GET/cancel-compensation exception is stated, not hidden.
    assert "MUTATION" in nav
    assert "cancellation compensation" in nav


def test_settings_dialog_focus_origin_is_never_a_hidden_rail_element():
    """Issue 4: closing the settings dialog restores focus to a visible
    origin — the Menu button when opened from the narrow-viewport disclosure,
    the rail item on a wide viewport — and falls back to the appbar control
    when no visible origin was recorded. Escape while the dialog is open must
    not close an unrelated surface."""
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    nav = script[script.index("// V10 production navigation"):script.index("function historyResult")]
    # Origin recorded from the disclosure state BEFORE the rail closes, in the
    # same handler (not a stale global read).
    start = nav.index('$("nav-settings").addEventListener')
    body = nav[start:nav.index("});", start)]
    assert 'settingsNavOrigin = workspaceNavOpen ? $("nav-menu-toggle") : $("nav-settings");' in body
    assert body.index("settingsNavOrigin =") < body.index("resetWorkspaceNav();")
    # Close handler: visible origin only, hidden elements never focused.
    close_handler = script[script.index('$("settings-dialog").addEventListener("close"'):]
    handler_body = close_handler[:close_handler.index("});")]
    assert "if (origin && !origin.hidden) origin.focus();" in handler_body
    assert '$("settings-open").focus();' in handler_body  # visible fallback
    assert "settingsNavOrigin = null;" in handler_body    # origin consumed once
    # The window Escape handler is gated on the disclosure only: while the
    # settings dialog owns the screen it must not close anything else.
    assert 'event.key === "Escape" && workspaceNavOpen && session' in nav


def test_navigation_header_repair_narrow_rules_are_shell_scoped():
    """Navigation header repair (2026-12-16): the new nav-repair segment keeps
    the narrow-viewport disclosure contracts -- the Menu button shows ONLY
    inside ``@media (max-width:720px)`` and ONLY when not [hidden], Close shows
    ONLY inside the open rail (inheriting the existing
    ``.nx-v10-rail:not(.open) {display:none!important}`` layout removal), and
    both keep 44px targets with unwrapped labels. Source intent only; no
    rendered-geometry claim."""
    style = (STATIC / "style.css").read_text(encoding="utf-8")
    mirror = (MIRROR / "style.css").read_text(encoding="utf-8")
    marker = "/* V10 navigation header repair styles */"
    assert style.count(marker) == 1, "nav-repair marker must be unique"
    segment = style[style.index(marker):]
    assert mirror[mirror.index(marker):] == segment, "nav-repair segment mirror drift"
    start = segment.index("@media (max-width:720px)")
    media = segment[start:segment.index("\n}", start)]
    assert ".nx .nx-v10-shell .nx-v10-menu:not([hidden]) {display:inline-flex}" in media
    assert ".nx .nx-v10-shell .nx-v10-rail.open .nx-v10-close {display:inline-flex}" in media
    assert ".nx .nx-v10-shell .nx-v10-rail.open .nx-v10-menu" in media
    assert "min-height:var(--nx-control)" in media
    assert "white-space:nowrap" in media
    # No Menu/Close display rule may appear in the media block outside the
    # [hidden]/.open gates -- a bare display rule here would resurrect the
    # desktop-visibility defect at narrow widths.
    for line in media.splitlines():
        if ".nx-v10-menu" in line or ".nx-v10-close" in line:
            assert ":not([hidden])" in line or ".nx-v10-rail.open" in line, line
    # Desktop hide rules sit ABOVE the media block, at specificity 3.
    above = segment[:start]
    assert ".nx .nx-v10-shell .nx-v10-menu {display:none}" in above
    assert ".nx .nx-v10-shell .nx-v10-close {display:none;" in above