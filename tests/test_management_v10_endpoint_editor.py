"""V10 endpoint-editor STAGE A markup/wiring + STAGE B scoped-CSS oracle —
static source contracts (in-process, offline).

This slice adds the real endpoint-editor markup (2-column browse + selection
tray) and its presentation-only section navigation on top of the existing
canonical editor: the same ``#service-form`` with one submit button, the same
fieldsets/IDs, the same frozen base/CAS draft authority and the same recovery
policy. The tray lists every exact draft member — including search-hidden,
missing, stale and blocked ids — with the existing qualification text, and its
Remove control deletes only that id (``draft.dirty = true`` then
``renderEndpoints()``); nothing is replaced, filtered or auto-selected.

STAGE A was markup and wiring only: the new class hooks
(``nx-v10-service-editor``, ``nx-v10-editor-columns``, ``nx-v10-editor-browse``,
``nx-v10-selection-tray``, ``nx-v10-section-nav``) landed as inert structural
hooks. The STAGE B CSS slice (2026-12-15) then styled them in the append-only
service-editor segment of style.css; the scoped-CSS oracle below pins that
landed segment statically (root scoping, two-column grid, sticky tray with a
static fallback, 44px targets, focus, aria-current nav, wrap guards, no
hiding rules). No token, no frozen oracle and no live/runtime behavior is
touched or claimed here — geometry is source intent, not render acceptance.

Behavioural coverage (tray membership, per-id removal, focus fallback, section
nav zero HTTP, draft/CAS/recovery preservation) lives in the node harness
``docs/web-control-centre/option-b-workspace-harness-20261214.js`` section 16.
This file pins only static source contracts: no subprocess, no network, no
browser, no DOM engine, no CSS engine or rendered-geometry claims, no fixture
serving. Mirror equality is asserted because this slice edits
``src/nexus/management/static`` with its exact root mirror.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from tests.test_public_status_style import REGISTERED_SEGMENTS

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

TRAY_HOOK_CLASSES = (
    "nx-v10-service-editor",
    "nx-v10-editor-columns",
    "nx-v10-editor-browse",
    "nx-v10-selection-tray",
    "nx-v10-section-nav",
)

# Canonical editor IDs that must survive the restructure untouched.
PRESERVED_IDS = (
    "editor", "editor-title", "editor-back", "service-form",
    "endpoint-search", "selection-help", "selection-evidence",
    "editor-import", "editor-library", "endpoints",
    "selection-problems", "selection-problems-title", "selection-problem-list",
    "selected-count", "selection-review", "editor-review-open",
    "service-id", "identity-help", "port", "port-help",
    "editor-review", "save-review", "save-blocker",
    "save-observation", "review-updated", "save", "conflict-review",
)

NAV_BUTTON_IDS = (
    "editor-section-endpoints", "editor-section-settings", "editor-section-review",
)


class Structure(HTMLParser):
    """Tag/attribute/ancestor-stack recorder — same discipline as the
    workspace structure tests, extended so descendant checks are possible."""

    def __init__(self):
        super().__init__()
        self.stack = []
        self.ids = {}
        self.elements = []  # (tag, attrs, ancestor stack at start tag)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, "duplicate id in editor markup"
            self.ids[attrs["id"]] = (tag, attrs, tuple(self.stack))
        self.elements.append((tag, attrs, tuple(self.stack)))
        if tag not in {"input", "meta", "link", "hr", "br", "use", "img", "source"}:
            self.stack.append((tag, attrs.get("id"), attrs.get("class", "")))

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                return


def _html() -> str:
    return (STATIC / "index.html").read_text(encoding="utf-8")


def _app() -> str:
    return (STATIC / "app.js").read_text(encoding="utf-8")


def _doc() -> Structure:
    doc = Structure()
    doc.feed(_html())
    return doc


def _has_ancestor(stack, wanted):
    return any(identity == wanted for _tag, identity, _classes in stack)


def _frozen_region(name):
    """Same region extraction as tests/test_management_composition.py: from the
    declaration to the next top-level function declaration."""
    app = _app()
    start = re.search(r"^(?:async )?function " + re.escape(name) + r"\(", app, re.M)
    assert start is not None, f"frozen function {name} is missing"
    following = re.search(r"^(?:async )?function ", app[start.end():], re.M)
    end = start.end() + following.start() if following else len(app)
    return app[start.start():end]


# ---------------------------------------------------------------- mirror equality


def test_app_and_index_mirror_are_byte_equal():
    for name in ("app.js", "index.html"):
        assert (STATIC / name).read_bytes() == (MIRROR / name).read_bytes(), f"{name} mirror drifted"


# ---------------------------------------------------------------- canonical editor surface preserved


def test_canonical_editor_ids_survive_the_restructure():
    doc = _doc()
    for wanted in PRESERVED_IDS:
        assert wanted in doc.ids, f"canonical editor id {wanted} was lost"


def test_single_canonical_form_and_single_submit_inside_the_editor():
    doc = _doc()
    forms = [(tag, attrs) for tag, attrs, stack in doc.elements
             if tag == "form" and _has_ancestor(stack, "editor")]
    assert len(forms) == 1 and forms[0][1].get("id") == "service-form"
    submits = [(tag, attrs) for tag, attrs, stack in doc.elements
               if tag == "button" and attrs.get("type") == "submit"
               and _has_ancestor(stack, "editor")]
    assert len(submits) == 1 and submits[0][1].get("id") == "save"


def test_legend_order_is_unchanged():
    html = _html()
    one = html.index("1 · Choose endpoints")
    two = html.index("2 · Local listener")
    three = html.index("3 · Review and save")
    assert one < two < three


# ---------------------------------------------------------------- 2-column wrapper and tray placement


def test_first_fieldset_holds_the_two_column_wrapper_with_browse_and_tray():
    doc = _doc()
    columns = [(tag, attrs) for tag, attrs, stack in doc.elements
               if "nx-v10-editor-columns" in attrs.get("class", "")
               and _has_ancestor(stack, "editor-section-endpoints-target")]
    assert len(columns) == 1 and columns[0][0] == "div"
    browse = [(tag, attrs) for tag, attrs, stack in doc.elements
              if "nx-v10-editor-browse" in attrs.get("class", "")
              and _has_ancestor(stack, "editor-section-endpoints-target")]
    assert len(browse) == 1
    asides = [(tag, attrs) for tag, attrs, stack in doc.elements
              if tag == "aside" and "nx-v10-selection-tray" in attrs.get("class", "")
              and _has_ancestor(stack, "editor-section-endpoints-target")]
    assert len(asides) == 1
    # The browse column keeps the existing search/endpoint-list surface, and
    # neither of them sits inside the tray.
    assert _has_ancestor(doc.ids["endpoint-search"][2], "editor-section-endpoints-target")
    assert _has_ancestor(doc.ids["endpoints"][2], "editor-section-endpoints-target")
    assert not _has_ancestor(doc.ids["endpoint-search"][2], "editor-selection-tray")
    assert not _has_ancestor(doc.ids["endpoints"][2], "editor-selection-tray")


def test_tray_is_an_aside_inside_the_first_fieldset_with_problems_and_review():
    doc = _doc()
    tag, attrs, stack = doc.ids["editor-selection-tray"]
    assert tag == "aside"
    assert "nx-v10-selection-tray" in attrs.get("class", "")
    assert attrs.get("aria-label") == "Selected endpoints"
    assert _has_ancestor(stack, "editor-section-endpoints-target")
    # Both existing review surfaces live inside the tray, not in the browse column.
    assert _has_ancestor(doc.ids["selection-problems"][2], "editor-selection-tray")
    assert _has_ancestor(doc.ids["selection-review"][2], "editor-selection-tray")
    assert _has_ancestor(doc.ids["selected-count"][2], "editor-selection-tray")
    # No nested form or fieldset inside the tray — the single canonical form stays.
    nested = [(tag, attrs) for tag, attrs, anc in doc.elements
              if tag in {"form", "fieldset"} and _has_ancestor(anc, "editor-selection-tray")]
    assert not nested


def test_selection_review_ul_is_always_visible_not_inside_details():
    doc = _doc()
    review_stack = doc.ids["selection-review"][2]
    assert not any(tag == "details" for tag, _identity, _classes in review_stack)
    # The old disclosure summary is gone: the tray list is always visible.
    assert "Review exact selection" not in _html()


def test_editor_ancestor_carries_the_v10_service_editor_hook():
    doc = _doc()
    _tag, attrs, _stack = doc.ids["editor"]
    assert "nx-v10-service-editor" in attrs.get("class", "")


# ---------------------------------------------------------------- presentation-only section navigation


def test_section_nav_has_three_presentation_only_buttons_with_real_targets():
    doc = _doc()
    navs = [(tag, attrs) for tag, attrs, stack in doc.elements
            if tag == "nav" and attrs.get("id") == "editor-sections"]
    assert len(navs) == 1
    assert navs[0][1].get("aria-label") == "Service editor sections"
    buttons = {attrs.get("id"): attrs for tag, attrs, stack in doc.elements if tag == "button"}
    for wanted in NAV_BUTTON_IDS:
        assert wanted in buttons, f"section nav button {wanted} is missing"
        attrs = buttons[wanted]
        assert attrs.get("type") == "button"
        assert "href" not in attrs  # focus/scroll only: no navigation target, zero HTTP
        target = attrs.get("data-editor-section-target")
        assert target in doc.ids, f"section target {target} is missing"


def test_section_targets_are_focusable_and_inside_the_editor():
    doc = _doc()
    assert doc.ids["editor-section-endpoints-target"][1].get("tabindex") == "-1"
    assert doc.ids["editor-section-settings-target"][1].get("tabindex") == "-1"
    assert doc.ids["editor-review"][1].get("tabindex") == "-1"
    for wanted in ("editor-section-endpoints-target", "editor-section-settings-target", "editor-review"):
        assert _has_ancestor(doc.ids[wanted][2], "editor")


def test_aria_current_location_starts_on_endpoints_only():
    doc = _doc()
    current = [attrs.get("id") for _tag, attrs, _stack in doc.elements
               if attrs.get("aria-current") == "location"]
    assert current == ["editor-section-endpoints"]


def test_no_fake_progress_or_step_chrome_in_the_editor():
    html = _html()
    editor_html = html[html.index('id="editor"'):html.index('id="library"')]
    for forbidden in ("step-progress", "progress-", "fake"):
        assert forbidden not in editor_html


# ---------------------------------------------------------------- app.js wiring contracts


def test_tray_remove_is_per_id_explicit_and_dirty_marking():
    app = _app()
    start = app.index("function updateReview()")
    body = app[start:app.index("\nfunction renderEndpoints(", start)]
    assert "for (const id of selected)" in body
    assert "remove.dataset.selectionKey = `tray-remove:${id}`;" in body
    assert 'remove.setAttribute("aria-label", `Remove ${id} from selection tray`);' in body
    # Exact existing removal semantics: delete only this id, mark dirty, re-render.
    assert "draft.selected.delete(id);" in body
    assert "draft.dirty = true;" in body
    assert "renderEndpoints();" in body
    # The existing qualification text is reused, never replaced by new wording.
    assert "qualification(records.get(id))" in body


def test_tray_remove_keys_are_distinct_from_problem_list_keys():
    app = _app()
    assert app.count("`tray-remove:${id}`") == 1
    assert app.count("`remove:${id}`") == 1  # the pre-existing problem-list key only


def test_endpoint_focus_key_registry_covers_the_tray():
    app = _app()
    start = app.index("function endpointFocusKey()")
    body = app[start:app.index("\nfunction ", start + 1)]
    assert '$("selection-review").contains(active)' in body


def test_section_nav_wiring_is_presentation_only():
    app = _app()
    start = app.index("// V10 editor section navigation")
    wiring = app[start:app.index('$("endpoint-search").addEventListener("input", renderEndpoints);', start)]
    assert "api(" not in wiring and "fetch(" not in wiring
    assert '"location"' in wiring
    # aria-current="location" is written only by the editor section nav.
    assert app.count('aria-current", "location"') == 1


def test_frozen_control_regions_stay_outside_the_new_hooks():
    for name in ("servicePresentations", "controlBlocker", "requestControl"):
        region = _frozen_region(name)
        for hook in ("tray-remove", "editor-section", "selection-review", "nx-v10"):
            assert hook not in region, f"frozen {name} region absorbed the {hook} hook"


def test_single_save_submit_path_is_unchanged():
    html = _html()
    editor_html = html[html.index('id="editor"'):html.index('id="library"')]
    assert editor_html.count('type="submit"') == 1
    app = _app()
    assert 'id="save"' in html
    assert app.count('$("save").disabled') >= 1


# ---------------------------------------------------------------- STAGE B scoped-CSS oracle (append-only editor segment)


EDITOR_CSS_MARKER = "/* V10 service editor layout styles */"
EDITOR_ROOT = ".nx .nx-v10-service-editor"


def _declared_rules(css: str, media: str = ""):
    """(selector, body, media) for every declaration block, descending into
    @media/@supports blocks. One rule per line with consistent nesting, so a
    plain scanner suffices; no CSS engine is involved."""
    out = []
    stack = []  # (selector, open_index)
    buf = []
    for i, ch in enumerate(css):
        if ch == "{":
            stack.append(("".join(buf).strip(), i))
            buf = []
        elif ch == "}":
            sel, opening = stack.pop()
            body = css[opening + 1:i]
            buf = []
            if sel.startswith("@media") or sel.startswith("@supports"):
                out.extend(_declared_rules(body, sel))
            else:
                out.append((sel, body, media))
        else:
            buf.append(ch)
    return out


def _editor_segment(text: str) -> str:
    """The append-only service-editor segment: from its unique marker to the
    NEXT registered segment marker in the shared custody registry (or EOF when
    no registered marker follows), comments stripped. The marker must be
    unique. Only trailing whitespace is trimmed for the rule-termination
    check; a non-whitespace junk tail still fails. Raw bytes are never
    normalized."""
    assert text.count(EDITOR_CSS_MARKER) == 1, "editor segment marker must be unique"
    start = text.index(EDITOR_CSS_MARKER)
    end = len(text)
    for marker, _root, _label in REGISTERED_SEGMENTS:
        pos = text.find(marker.decode("ascii"), start + len(EDITOR_CSS_MARKER))
        if pos != -1:
            end = min(end, pos)
    stripped = re.sub(r"/\*.*?\*/", "", text[start:end], flags=re.S)
    assert stripped.rstrip().endswith("}"), "editor segment must end with a rule, not junk"
    return stripped


def test_new_hooks_are_styled_by_the_scoped_editor_segment():
    """STAGE B oracle (2026-12-15): the five hooks are styled ONLY inside the
    append-only service-editor segment of style.css — every rule scoped to the
    editor root, no id selectors, no token redefinition, no raw hex — and the
    segment carries the adjudicated layout intent: the root overrides the
    .nx-form 680px measure (width:100%; max-width:none); a desktop two-column
    grid (wide browse + bounded tray) with a sticky, always-visible tray; a
    single-column static-tray fallback at <=900px; 44px control targets via
    --nx-control; visible :focus-visible outline; the real focus-jump section
    nav with aria-current="location" carrying dark action text and an
    underline (no wizard chrome, no fake progress); min-width:0/overflow-wrap
    wrapping guards; and no rule that hides fieldsets, selected members or
    disabled controls. Geometry is source intent, not render acceptance
    (H9 held)."""
    style = (STATIC / "style.css").read_text(encoding="utf-8")
    # The hooks are styled nowhere else: components.css keeps zero hook surface.
    components = (STATIC / "components.css").read_text(encoding="utf-8")
    for hook in TRAY_HOOK_CLASSES:
        assert f".{hook}" not in components, f"{hook} leaked into components.css"
    # The mirror carries the identical editor segment.
    mirror = (MIRROR / "style.css").read_text(encoding="utf-8")
    assert mirror[mirror.index(EDITOR_CSS_MARKER):] == style[style.index(EDITOR_CSS_MARKER):], \
        "mirror editor segment drifted"

    stripped = _editor_segment(style)
    rules = _declared_rules(stripped)
    assert rules, "the editor segment declares no rules"
    bodies = {}
    for sel, body, media in rules:
        assert sel, "empty selector in the editor segment"
        for part in sel.split(","):
            part = part.strip()
            assert part == EDITOR_ROOT or part.startswith(EDITOR_ROOT + " "), \
                f"unscoped editor rule: {part!r}"
            assert "#" not in part, f"id selector in the editor segment: {part!r}"
        assert "display:none" not in body and "visibility:hidden" not in body, \
            f"editor segment hides content: {sel!r}"
        assert not re.search(r"--[\w-]+\s*:", body), f"token redefinition: {sel!r}"
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", body), f"raw hex: {sel!r}"
        bodies.setdefault((sel, media), body)

    def rule(selector, media=""):
        assert (selector, media) in bodies, f"editor rule missing: {selector!r} ({media!r})"
        return bodies[(selector, media)]

    # Root: overrides the .nx-form 680px measure so the editor can span wide.
    root = rule(EDITOR_ROOT)
    assert "width:100%" in root and "max-width:none" in root, "root .nx-form override missing"
    assert "min-width:0" in root
    # Desktop two-column grid: wide browse column + bounded tray column.
    columns = rule(f"{EDITOR_ROOT} .nx-v10-editor-columns")
    assert "display:grid" in columns
    assert "grid-template-columns:minmax(0,1fr) minmax(240px,30%)" in columns, \
        "two-column grid geometry missing"
    assert "align-items:start" in columns and "min-width:0" in columns
    assert "min-width:0" in rule(f"{EDITOR_ROOT} .nx-v10-editor-columns > *"), \
        "grid children lack the min-width:0 wrap guard"
    assert "display:grid" in rule(f"{EDITOR_ROOT} .nx-v10-editor-browse")
    # Sticky always-visible tray on desktop; the list is never hidden.
    tray = rule(f"{EDITOR_ROOT} .nx-v10-selection-tray")
    assert "position:sticky" in tray and "display:grid" in tray
    # <=900px: single column, static (non-sticky) tray.
    narrow = "@media (max-width:900px)"
    assert "grid-template-columns:minmax(0,1fr)" in rule(f"{EDITOR_ROOT} .nx-v10-editor-columns", narrow), \
        "single-column fallback missing at <=900px"
    assert "position:static" in rule(f"{EDITOR_ROOT} .nx-v10-selection-tray", narrow), \
        "tray must not stay sticky when the layout stacks"
    # Section nav: real wrapping focus-jump buttons, 44px targets.
    nav = rule(f"{EDITOR_ROOT} .nx-v10-section-nav")
    assert "display:flex" in nav and "flex-wrap:wrap" in nav
    nav_btn = rule(f"{EDITOR_ROOT} .nx-v10-section-nav .nx-btn")
    assert "min-height:var(--nx-control)" in nav_btn, "44px control token missing on nav buttons"
    assert "min-width:0" in nav_btn and "white-space:normal" in nav_btn
    current = rule(f'{EDITOR_ROOT} .nx-v10-section-nav .nx-btn[aria-current="location"]')
    assert "color:var(--nx-action)" in current and "text-decoration:underline" in current, \
        "aria-current location treatment missing (dark action text + underline)"
    # Tray buttons and review list: 44px targets, wrap guards, visible focus.
    tray_btn = rule(f"{EDITOR_ROOT} .nx-v10-selection-tray .nx-btn")
    assert "min-height:var(--nx-control)" in tray_btn, "44px control token missing on tray buttons"
    review_li = rule(f"{EDITOR_ROOT} .nx-v10-selection-tray .nx-review li")
    assert "overflow-wrap:anywhere" in review_li and "min-width:0" in review_li, \
        "long-id wrapping guards missing in the tray list"
    for selector in (f"{EDITOR_ROOT} .nx-v10-section-nav .nx-btn:focus-visible",
                     f"{EDITOR_ROOT} .nx-v10-selection-tray .nx-btn:focus-visible"):
        assert "outline:3px solid var(--nx-focus)" in rule(selector), \
            f"visible focus outline missing: {selector!r}"
    # Reduced motion: the editor's own transitions are honoured.
    reduced = "@media (prefers-reduced-motion:reduce)"
    assert "transition:none" in rule(f"{EDITOR_ROOT} .nx-btn", reduced)


def test_editor_segment_boundary_is_the_next_registered_marker_not_eof():
    """Boundary fixture (2026-12-15): the editor segment ends at the NEXT
    REGISTERED marker (or EOF when none follows), never at EOF. Pure
    in-memory fixtures — no production read or rewrite, no xfail/skip. The
    boundary registry is the shared custody registry from
    tests.test_public_status_style, not a duplicated literal list."""
    providers_marker = next(
        marker.decode("ascii")
        for marker, _root, label in REGISTERED_SEGMENTS
        if label == "provider-workspace"
    )
    editor_body = (
        f"{EDITOR_CSS_MARKER}\r\n"
        f"{EDITOR_ROOT} {{width:100%;max-width:none}}\r\n"
        f"{EDITOR_ROOT} .nx-v10-editor-columns {{display:grid}}\r\n"
    )
    providers_body = (
        f"{providers_marker}\r\n"
        f".nx .nx-v10-service-providers {{display:block}}\r\n"
    )

    # Editor-only: the segment runs to EOF.
    solo = _editor_segment(editor_body)
    # Editor + registered providers append across a CRLF/trailing-whitespace
    # boundary: the SAME editor rules are extracted — the providers marker and
    # its rules are not part of the editor segment.
    appended = _editor_segment(editor_body + "\r\n\r\n" + providers_body)
    assert _declared_rules(appended) == _declared_rules(solo), \
        "a registered providers append must not change the editor rules"
    assert "nx-v10-service-providers" not in appended, \
        "provider selector leaked into the editor segment"

    # An UNREGISTERED marker comment does NOT truncate: the body after it
    # stays in the segment (its rules remain part of the editor segment).
    continued = _editor_segment(
        editor_body + "/* not-a-registered-marker */\r\n"
        + f"{EDITOR_ROOT} .nx-btn {{min-height:var(--nx-control)}}\r\n"
    )
    selectors = [sel for sel, _body, _media in _declared_rules(continued)]
    assert f"{EDITOR_ROOT} .nx-btn" in selectors, \
        "an unregistered marker must not truncate the editor body"

    # Negative: arbitrary non-whitespace junk before the registered providers
    # marker still FAILS the rule-termination check.
    with pytest.raises(AssertionError):
        _editor_segment(editor_body + "\r\njunk\r\n" + providers_marker + "\r\n")
    # Negative: junk at EOF (no registered successor) still FAILS.
    with pytest.raises(AssertionError):
        _editor_segment(editor_body + "\r\nJUNK")