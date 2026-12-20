"""V10 providers layout unit — STAGE A real markup/behaviour oracle (in-process, offline).

This file pins the static contracts of the ONE V10 Providers pane, STAGE A:
real markup plus real behaviour. STAGE A lands:

1. Two static namespace hooks in the markup as structural roots:
   * ``nx-v10-service-providers`` — the providers pane root (``<section
     id="providers">``), mirroring ``nx-v10-service-editor`` on the editor root.
   * ``nx-v10-providers`` — the provider-list container (``#provider-list``).
   These remain inert CSS hooks: no CSS token, no stylesheet rule and no JS
   logic is keyed on their presence in this slice.

2. A real ``renderProviderList`` in ``app.js``: one row wrapper per real DTO
   under a neutral "Provider libraries" heading. Each row carries the library
   identity (name, version, profile count — a count, never a connectivity
   claim), the phase text (only via ``providerPhaseText``) and a "Review
   setup" action wired to the existing ``selectProvider(row.id)``. The row
   wrapper and its children carry the five DYNAMIC Stage-B styling hooks
   (``nx-v10-provider-row``, ``nx-v10-provider-identity``,
   ``nx-v10-provider-library``, ``nx-v10-provider-state``,
   ``nx-v10-provider-action``), emitted by the renderer at render time — they
   are not in the static markup and carry no CSS until STAGE B.

STYLING IS UNCHANGED: no CSS, no token, no frozen oracle and no live/runtime
behaviour change. STAGE B is a separate, later slice; it styles the dynamic
``nx-v10-provider-*`` hooks under the two roots (the selected row's action
node carries the single ``aria-current`` indicator; the row wrapper carries
none). This file therefore pins no CSS and makes no rendered-geometry or
visual-acceptance claim.

Increment 3 (2026-12-15, later session) adds real-provider contracts:

3. A real "Manual import" header button (``#provider-manual-import``,
   canonical ``nx-btn`` only) in the existing providers header, wired to the
   existing gated ``openLibrary("providers", true)`` — no new workflow, no new
   endpoint, no new POST site; its Close returns through the existing
   providers path.
4. A native "About provider libraries" ``<details>`` disclosure (no new
   namespace class) carrying the three concise truths: catalogue/profile
   counts are not connectivity, sample verification covers one approved
   sample endpoint (not every endpoint), and staged credentials are a session
   draft (not a persistent provider account).
5. The row "Review setup" action carries a provider-specific accessible name
   (DOM text via ``setAttribute``, never ``innerHTML``) and, when selected,
   the single ``aria-current`` indicator on the action node itself.

Behavioural replay (boot, empty/unavailable catalogues, pending/uncertain
fences, duplicate removal, stale epoch, leave compensation, late-401,
sign-out) lives in the node harnesses
``docs/web-control-centre/option-b-providers-*-harness-20261214.js``. This
file is guard-safe static source contracts only: no subprocess, no network,
no browser, no DOM engine, no fixture serving. Mirror equality is asserted
because STAGE A edits ``src/nexus/management/static`` with its exact root
mirror.
"""

import re
from pathlib import Path

from tests.test_public_status_style import NAV_MARKER, REGISTERED_SEGMENTS

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

# The two adjudicated STATIC structural hooks — the only new class tokens in
# the providers MARKUP. The five dynamic renderer hooks are a separate,
# JS-emitted set asserted below.
HOOK_CLASSES = ("nx-v10-service-providers", "nx-v10-providers")

# The five DYNAMIC Stage-B styling hooks emitted by renderProviderList in JS.
DYNAMIC_HOOKS = (
    "nx-v10-provider-row",
    "nx-v10-provider-identity",
    "nx-v10-provider-library",
    "nx-v10-provider-state",
    "nx-v10-provider-action",
)

# Canonical provider pane ids that must survive the layout unit.
PANE_IDS = (
    "providers", "providers-title", "providers-library", "provider-manual-import",
    "provider-refresh",
    "provider-scope", "provider-list", "provider-select", "provider-setup-panel",
    "provider-setup-title", "provider-library-version", "provider-phase",
    "provider-credentials-form", "provider-credential-fields", "provider-username",
    "provider-password", "provider-stage", "provider-test", "provider-complete",
    "provider-cancel", "provider-result",
)


def _html() -> str:
    return (STATIC / "index.html").read_text(encoding="utf-8")


def _app() -> str:
    return (STATIC / "app.js").read_text(encoding="utf-8")


def _providers_section() -> str:
    html = _html()
    start = html.index('<section id="providers"')
    stop = html.index('<section id="editor"', start)
    return html[start:stop]


def _renderer_region() -> str:
    """The renderProviderList region, using the same extraction convention as
    tests/test_management_option_b_providers.py: declaration to the next
    top-level function declaration."""
    app = _app()
    start = app.index("function renderProviderList(")
    stop = app.index("\nfunction cancelProviderDraft(", start)
    return app[start:stop]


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
        assert (STATIC / name).read_bytes() == (MIRROR / name).read_bytes(), \
            f"{name} mirror drifted"


# ---------------------------------------------------------------- static hooks


def test_providers_root_carries_the_service_providers_hook():
    section = _providers_section()
    assert '<section id="providers"' in section
    root = section[section.index('<section id="providers"'):]
    assert "nx-v10-service-providers" in root[:root.index(">")], \
        "providers pane root does not carry the service-providers hook"


def test_provider_list_container_carries_the_providers_hook():
    section = _providers_section()
    assert 'id="provider-list"' in section
    container = section[section.index('id="provider-list"'):]
    assert "nx-v10-providers" in container[:container.index(">")], \
        "provider-list container does not carry the providers hook"


def test_the_two_hooks_are_present_exactly_once_each_in_the_pane():
    section = _providers_section()
    for hook in HOOK_CLASSES:
        assert section.count(hook) == 1, f"{hook} must appear exactly once in the pane"


def test_no_other_v10_token_leaks_into_the_providers_markup():
    section = _providers_section()
    found = set(re.findall(r"nx-v10-[\w-]+", section))
    assert found == set(HOOK_CLASSES), \
        f"unexpected v10 tokens in the providers markup: {sorted(found - set(HOOK_CLASSES))}"


def test_static_hooks_stay_inert_app_js_carries_no_logic_keyed_on_them():
    # The two STATIC hooks are pure CSS anchors: no JS logic is keyed on their
    # presence. The DYNAMIC nx-v10-provider-* hooks are a different set and are
    # asserted separately below.
    app = _app()
    for hook in HOOK_CLASSES:
        assert hook not in app, f"app.js is keyed on the inert static hook {hook}"


def test_static_hooks_are_not_emitted_by_the_renderer():
    # The renderer emits only the five dynamic hooks; the two static roots stay
    # markup-owned.
    region = _renderer_region()
    for hook in HOOK_CLASSES:
        assert hook not in region, f"renderProviderList re-emits the static hook {hook}"


# ---------------------------------------------------------------- dynamic hooks


def test_the_five_dynamic_hooks_are_emitted_once_each_by_the_renderer():
    region = _renderer_region()
    for hook in DYNAMIC_HOOKS:
        assert region.count(hook) == 1, \
            f"dynamic hook {hook} is not emitted exactly once by the renderer"


def test_dynamic_hooks_exist_only_in_js_not_in_the_static_markup():
    html = _html()
    section = _providers_section()
    for hook in DYNAMIC_HOOKS:
        assert hook not in html, f"dynamic hook {hook} leaked into the static markup"
        assert hook not in section, f"dynamic hook {hook} leaked into the providers pane markup"


def test_the_dynamic_hook_set_is_exactly_the_five_adjudicated_tokens():
    # No sixth nx-v10-provider-* token may exist anywhere in JS or markup.
    app = _app()
    found = set(re.findall(r"nx-v10-provider-[\w-]+", app))
    assert found == set(DYNAMIC_HOOKS), \
        f"unexpected dynamic hook tokens: {sorted(found - set(DYNAMIC_HOOKS))}"


# ---------------------------------------------------------------- renderer contracts


def test_renderer_heads_the_list_with_a_neutral_provider_libraries_heading():
    region = _renderer_region()
    assert 'element("h3", "Provider libraries"' in region, \
        "renderProviderList must head the list with the neutral 'Provider libraries' heading"


def test_renderer_emits_one_row_wrapper_per_real_dto_keyed_by_provider_id():
    region = _renderer_region()
    assert 'rowNode.dataset.providerKey = row.id;' in region
    assert 'node.dataset.providerKey = row.id;' in region, \
        "the Review setup action must carry the same stable provider key"
    assert 'for (const row of rows)' in region, \
        "the renderer must iterate the real DTO rows"


def test_row_identity_reports_version_and_profile_count_as_a_non_connectivity_count():
    region = _renderer_region()
    assert "Library ${row.version} · ${row.profile_count} profiles;" in region
    assert "connectivity is not established by this count." in region, \
        "the row must state explicitly that the count is not a connectivity claim"


def test_row_state_text_comes_only_from_provider_phase_text_except_for_ambiguity():
    region = _renderer_region()
    assert "providerPhaseText(row, pending, uncertain, false)" in region, \
        "phase text must flow through the existing providerPhaseText state machine"
    # The only non-phase row state is the explicit duplicate-identity ambiguity.
    assert "Provider identity ambiguous — duplicate provider id; disabled" in region


def test_review_setup_action_is_wired_to_the_existing_select_provider():
    region = _renderer_region()
    assert 'button("Review setup", () => selectProvider(row.id))' in region, \
        "the row action must be 'Review setup' wired to selectProvider(row.id)"


def test_review_setup_action_carries_a_provider_specific_accessible_name():
    # The visible label repeats across rows, so the accessible name carries
    # the row's library identity as DOM text — setAttribute, never innerHTML,
    # and never an account or connection claim.
    region = _renderer_region()
    assert 'node.setAttribute("aria-label", `Review setup for ${row.name}`);' in region, \
        "the row action must carry the provider-specific accessible name"
    assert "innerHTML" not in region


def test_selected_row_marks_its_action_node_with_aria_current_exactly_once():
    # Row-action contract: the single selected-current indicator sits on the
    # actionable node itself (the prior rail-button contract) — never on both
    # the row wrapper and its child, and never on two nodes at once.
    region = _renderer_region()
    assert 'if (selected) node.setAttribute("aria-current", "true");' in region, \
        "the selected row's action node must carry aria-current"
    assert 'rowNode.setAttribute("aria-current"' not in region, \
        "aria-current must not sit on the row wrapper as well (duplicate parent/child)"


def test_duplicate_rows_are_disabled_with_an_explicit_reason_and_never_selected():
    region = _renderer_region()
    assert "node.disabled = true;" in region
    assert 'node.title = "Provider identity ambiguous — duplicate provider id; disabled";' in region
    # Selection stays guarded by identity uniqueness (selectProvider/change handler).
    assert "if (counts.get(id) !== 1) return;" in _app()


def test_renderer_distinguishes_unavailable_evidence_from_an_empty_catalogue():
    region = _renderer_region()
    assert "Provider setup evidence is unavailable." in region
    assert "no libraries are offered yet" in region, \
        "the empty-catalogue state must be distinct from the unavailable state"
    unavailable_at = region.index("Provider setup evidence is unavailable.")
    empty_at = region.index("no libraries are offered yet")
    assert unavailable_at < empty_at, \
        "unavailable must be reported before (and separately from) the empty state"


def test_renderer_issues_no_post_or_operation_dispatch():
    # Listing is presentation-only: the renderer region contains no api() call
    # and no provider-operation dispatch; POSTs, retries and evidence flags all
    # live outside the renderer (the three adjudicated POST sites are pinned
    # below).
    region = _renderer_region()
    assert "api(" not in region, "renderProviderList must not call api()"
    assert 'api("/api/provider-setup"' not in region, "renderProviderList must not touch the provider API"
    assert "providerOperation(" not in region, "renderProviderList must not dispatch provider operations"


def test_focus_falls_back_to_the_provider_select_or_the_heading_never_body():
    region = _renderer_region()
    assert 'const target = restored || (select.disabled ? $("providers-title") : select);' in region
    assert "if (target && !target.disabled) target.focus({preventScroll: true});" in region


# ---------------------------------------------------------------- preserved surface


def test_canonical_provider_ids_survive_the_layout_unit():
    html = _html()
    for wanted in PANE_IDS:
        assert f'id="{wanted}"' in html, f"canonical provider id {wanted} was lost"


def test_providers_pane_order_is_preserved_before_the_editor():
    html = _html()
    assert (html.index('id="control-service"')
            < html.index('<section id="providers"')
            < html.index('<section id="editor"'))


def test_providers_pane_topology_is_unchanged():
    # STAGE A adds no new form, fieldset, submit button or list inside the
    # static pane: the single credential form and its one submit button stay.
    # Increment 3 adds exactly one header button (#provider-manual-import) and
    # one native <details> disclosure — no form, fieldset or submit changes.
    # Slice 3 (provider transport wiring) adds exactly one non-submit button,
    # #provider-transport-record, inside the informational consent sub-panel;
    # the form/submit/list counts stay untouched.
    # Slice 7 (custom-injection UI) adds exactly one non-submit button,
    # #provider-custom-injection-submit, inside the catalog's custom
    # pre-qualification sub-panel; the form/submit/list counts stay untouched.
    # Slice 10 (catalog update evaluation UI) adds exactly one non-submit
    # button, #provider-catalog-update-submit, inside the catalog's evaluation
    # sub-panel; the form/submit/list counts stay untouched.
    section = _providers_section()
    forms = re.findall(r'<form[^>]*>', section)
    assert len(forms) == 1 and 'id="provider-credentials-form"' in forms[0]
    submits = re.findall(r'<button[^>]*type="submit"[^>]*>', section)
    assert len(submits) == 1 and 'id="provider-stage"' in submits[0]
    buttons = re.findall(r'<button[^>]*>', section)
    assert len(buttons) == 10, f"static pane button count drifted: {len(buttons)}"


def test_no_inner_html_anywhere_in_app_js():
    assert "innerHTML" not in _app()


def test_provider_mutation_surface_stays_at_three_post_sites():
    # STAGE A's renderer adds no POST site: the only /api/provider-setup POST
    # sites remain the cancel compensation, the staged operation and the late
    # reconciliation.
    app = _app()
    posts = re.findall(r'api\("/api/provider-setup",\s*"POST"', app)
    assert len(posts) == 3, f"provider POST site count drifted: {len(posts)}"
    assert app.count('api("/api/provider-setup")') >= 1  # the gated GET read


def test_provider_action_listeners_are_preserved():
    app = _app()
    for listener in (
        '$("provider-refresh").addEventListener("click", loadProviderSetup);',
        '$("providers-library").addEventListener("click", () => openLibrary("providers"));',
        '$("provider-test").addEventListener("click", () => providerOperation("sample"));',
        '$("provider-complete").addEventListener("click", () => providerOperation("complete"));',
        '$("provider-cancel").addEventListener("click", () => providerOperation("cancel"));',
    ):
        assert listener in app, f"provider listener missing: {listener}"


def test_manual_import_header_button_is_real_and_opens_the_existing_library_import():
    # Increment 3: the header button is real markup with canonical classes
    # only, and its handler is EXACTLY the existing gated openLibrary path
    # with the import task — no new workflow function, no new endpoint.
    section = _providers_section()
    assert '<button id="provider-manual-import" class="nx-btn" type="button">Manual import</button>' in section, \
        "the providers header must carry the real Manual import button"
    app = _app()
    assert '$("provider-manual-import").addEventListener("click", () => openLibrary("providers", true));' in app, \
        "the Manual import handler must be the existing openLibrary('providers', true) path"
    assert app.count("function openLibrary(") == 1, "Manual import must not add a new library workflow"
    # The library Close already returns to the providers view through the
    # existing origin path; the pinned closeLibrary/providers branch stays.
    assert 'else if (libraryOrigin === "providers") {' in app


def test_about_provider_libraries_disclosure_is_native_and_truthful():
    # Increment 3: a native <details> disclosure in the pane — no new
    # namespace class — carrying the three concise truths, consistent with
    # the renderer's row notes.
    section = _providers_section()
    assert "<details><summary>About provider libraries</summary>" in section, \
        "the pane must carry the native About provider libraries disclosure"
    assert "not connectivity" in section, "the disclosure must state counts are not connectivity"
    assert "one approved sample endpoint, not every endpoint" in section, \
        "the disclosure must scope sample verification to one approved sample endpoint"
    assert "session draft" in section and "not a persistent provider account" in section, \
        "the disclosure must state staged credentials are a session draft, not a persistent account"
    start = section.index("<details><summary>About provider libraries</summary>")
    disclosure = section[start:section.index("</details>", start)]
    for token in re.findall(r'class="([^"]+)"', disclosure):
        for name in token.split():
            assert not name.startswith("nx-v10-"), \
                f"the disclosure must not introduce a new namespace class: {name}"


def test_epoch_and_session_fences_are_preserved():
    app = _app()
    guard = "if (view !== providerViewEpoch || request !== providerFetchEpoch || capability !== session) return;"
    assert app.count(guard) >= 2  # success path and catch path of loadProviderSetup
    assert "providerViewEpoch++;" in app
    signed_out = app[app.index("function signedOut("):app.index("async function api(")]
    assert "providerProjection = null;" in signed_out
    assert "providersViewActive = false;" in signed_out


def test_frozen_authority_regions_stay_outside_the_new_hooks():
    for name in ("servicePresentations", "controlBlocker", "requestControl"):
        region = _frozen_region(name)
        for hook in HOOK_CLASSES + DYNAMIC_HOOKS:
            assert hook not in region, f"frozen {name} region absorbed the {hook} hook"


# ---------------------------------------------------------------- STAGE B scoped-CSS oracle (append-only providers segment)


PROVIDERS_CSS_MARKER = "/* V10 provider workspace styles */"
PROVIDERS_ROOT = ".nx .nx-v10-service-providers"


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


def _provider_segment(text: str) -> str:
    """The append-only providers segment: from its unique marker to the NEXT
    registered segment marker in the shared custody registry (or EOF when no
    registered marker follows), comments stripped. The marker must be unique;
    the segment must end with a rule (no junk tail). Re-scoped 2026-12-16
    (navigation header repair): the segment now ends at the registered
    navigation-header marker instead of at EOF, so nav-rooted rules can never
    leak into the providers oracle; every existing provider assertion is
    unchanged."""
    assert text.count(PROVIDERS_CSS_MARKER) == 1, "providers segment marker must be unique"
    start = text.index(PROVIDERS_CSS_MARKER)
    end = len(text)
    for marker, _root, _label in REGISTERED_SEGMENTS:
        pos = text.find(marker.decode("ascii"), start + len(PROVIDERS_CSS_MARKER))
        if pos != -1:
            end = min(end, pos)
    stripped = re.sub(r"/\*.*?\*/", "", text[start:end], flags=re.S)
    assert stripped.rstrip().endswith("}"), "providers segment must end with a rule, not junk"
    return stripped


def test_provider_hooks_are_styled_by_the_scoped_providers_segment():
    """STAGE B oracle (2026-12-15): the two static hooks and the five dynamic
    renderer hooks are styled ONLY inside the append-only providers segment of
    style.css — every rule scoped to ``.nx .nx-v10-service-providers``
    descendants only, no id selectors, no token redefinition, no raw hex, no
    external resources, and no ``nx-v10-*`` hook beyond the adjudicated seven
    — and the segment carries the adjudicated layout intent: root
    single-panel collapse within the provider root only; wrapping quiet
    header; white list surface; desktop three-track row (identity min-width:0,
    readable phase state, end-aligned action) with quiet dividers; 44px
    control targets via ``--nx-control``; selected-row ``aria-current="true"``
    on the action node with dark action text plus the selected background
    (phase state stays neutral — no connected-tone policy); canonical small
    metadata font and line height; <=900px stacks the row; <=520px wraps the header
    button; visible :focus-visible outline; reduced-motion honoured. Geometry
    is source intent, not render acceptance (H9 held)."""
    style = (STATIC / "style.css").read_text(encoding="utf-8")
    # The hooks are styled nowhere else: components.css keeps zero hook surface.
    components = (STATIC / "components.css").read_text(encoding="utf-8")
    for hook in HOOK_CLASSES + DYNAMIC_HOOKS:
        assert hook not in components, f"hook {hook} leaked into components.css"
    # Mirror equality for the whole providers segment.
    mirror = (MIRROR / "style.css").read_text(encoding="utf-8")
    assert mirror[mirror.index(PROVIDERS_CSS_MARKER):] == style[style.index(PROVIDERS_CSS_MARKER):], \
        "providers segment differs between src and mirror"
    stripped = _provider_segment(style)
    rules = _declared_rules(stripped)
    assert rules, "the providers segment declares no rules"
    bodies = {}
    for sel, body, media in rules:
        assert sel, "empty selector in the providers segment"
        for part in sel.split(","):
            part = part.strip()
            assert part == PROVIDERS_ROOT or part.startswith(PROVIDERS_ROOT + " "), \
                f"unscoped provider rule: {part!r}"
            assert "#" not in part, f"id selector in the providers segment: {part!r}"
        assert "display:none" not in body and "visibility:hidden" not in body, \
            f"providers segment hides content: {sel!r}"
        assert not re.search(r"--[\w-]+\s*:", body), f"token redefinition: {sel!r}"
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", body), f"raw hex: {sel!r}"
        assert "url(" not in body and "@import" not in body, f"external resource: {sel!r}"
        bodies.setdefault((sel, media), body)
    # No unadjudicated hook: only the adjudicated seven appear in the rules.
    found = set(re.findall(r"nx-v10-[\w-]+", stripped))
    assert found <= set(HOOK_CLASSES + DYNAMIC_HOOKS), \
        f"providers segment introduces an unadjudicated hook: {sorted(found - set(HOOK_CLASSES + DYNAMIC_HOOKS))}"
    # No connected-tone policy anywhere in the rules (comments excluded).
    for tone in ("green", "--nx-ok", "--nx-good", "--nx-success", "--nx-online"):
        assert tone not in stripped, \
            f"connected-tone policy leaked into the providers segment: {tone!r}"

    def rule(selector, media=""):
        assert (selector, media) in bodies, f"provider rule missing: {selector!r} ({media!r})"
        return bodies[(selector, media)]

    # Root: single-panel collapse ONLY within the provider root.
    root = rule(PROVIDERS_ROOT)
    assert "padding:0" in root and "border:0" in root, "root panel collapse missing"
    assert "min-width:0" in root
    # Quiet header row: wrapping, canonical button, 44px target.
    header = rule(f"{PROVIDERS_ROOT} > .nx-row")
    assert "flex-wrap:wrap" in header and "min-width:0" in header
    header_btn = rule(f"{PROVIDERS_ROOT} > .nx-row .nx-btn")
    assert "min-height:var(--nx-control)" in header_btn, \
        "44px control token missing on the header button"
    assert "min-width:0" in header_btn and "white-space:normal" in header_btn
    # White list surface with the canonical radius.
    lst = rule(f"{PROVIDERS_ROOT} .nx-v10-providers")
    assert "display:grid" in lst and "background:var(--nx-surface)" in lst
    assert "border-radius:var(--nx-radius-lg)" in lst and "min-width:0" in lst
    # Desktop three-track row: identity min-width:0, readable state, end action.
    row = rule(f"{PROVIDERS_ROOT} .nx-v10-provider-row")
    assert "display:grid" in row
    assert "grid-template-columns:minmax(0,1fr) minmax(0,1fr) auto" in row, \
        "three-track row geometry missing"
    assert "align-items:start" in row and "min-width:0" in row
    assert "border-top:1px solid var(--nx-line)" in row, "quiet row divider missing"
    first = rule(f"{PROVIDERS_ROOT} .nx-v10-provider-row:first-of-type")
    assert "border-top:0" in first, "first row must not carry the divider"
    identity = rule(f"{PROVIDERS_ROOT} .nx-v10-provider-identity")
    assert "min-width:0" in identity and "overflow-wrap:anywhere" in identity
    library = rule(f"{PROVIDERS_ROOT} .nx-v10-provider-library")
    assert "font-size:var(--nx-type-sm)" in library and "line-height:1.5" in library, \
        "metadata must carry the canonical small type and keep the line height"
    assert "font:inherit" not in library, \
        "provider-library metadata must not reset the font shorthand"
    state = rule(f"{PROVIDERS_ROOT} .nx-v10-provider-state")
    assert "min-width:0" in state
    assert "color:" not in state and "background" not in state, \
        "phase state must stay neutral — no tone policy"
    action = rule(f"{PROVIDERS_ROOT} .nx-v10-provider-action")
    assert "justify-self:end" in action and "min-width:0" in action
    action_btn = rule(f"{PROVIDERS_ROOT} .nx-v10-provider-action .nx-btn")
    assert "min-height:var(--nx-control)" in action_btn, \
        "44px control token missing on the row action"
    # Selected row: aria-current="true" sits on the ACTION node — dark action
    # text plus the selected background; never a wrapper indicator.
    selected = rule(f'{PROVIDERS_ROOT} .nx-v10-provider-action .nx-btn[aria-current="true"]')
    assert "color:var(--nx-action)" in selected and "background:var(--nx-selected)" in selected, \
        "selected-row treatment missing on the action node"
    # Visible focus on every focusable provider control.
    for selector in (f"{PROVIDERS_ROOT} > .nx-row .nx-btn:focus-visible",
                     f"{PROVIDERS_ROOT} .nx-v10-provider-action .nx-btn:focus-visible"):
        assert "outline:3px solid var(--nx-focus)" in rule(selector), \
            f"visible focus outline missing: {selector!r}"
    # Readable width and the quiet native About disclosure.
    assert "max-width:var(--nx-form-max)" in rule(f"{PROVIDERS_ROOT} .nx-field")
    assert "min-height:var(--nx-control)" in rule(f"{PROVIDERS_ROOT} > details summary")
    about = rule(f"{PROVIDERS_ROOT} > details > p")
    assert "font-size:var(--nx-type-sm)" in about and "color:var(--nx-muted)" in about
    # <=900px: the row stacks to a single track.
    assert "grid-template-columns:minmax(0,1fr)" in \
        rule(f"{PROVIDERS_ROOT} .nx-v10-provider-row", "@media (max-width:900px)"), \
        "row stacking missing at <=900px"
    # <=520px: the header button wraps instead of forcing horizontal overflow.
    assert "flex:1 1 auto" in \
        rule(f"{PROVIDERS_ROOT} > .nx-row .nx-btn", "@media (max-width:520px)"), \
        "header-button wrap missing at <=520px"
    # Reduced motion: transitions are honoured.
    assert "transition:none" in \
        rule(f"{PROVIDERS_ROOT} .nx-btn", "@media (prefers-reduced-motion:reduce)")


def test_provider_name_is_emphasized_and_metadata_uses_canonical_small_type():
    """Typography fidelity repair (2026-12-15): the STAGE B contract's "keeps
    existing muted font" was not fulfilled by ``font:inherit`` — the shorthand
    reset the size to the 16px body value, overriding ``.nx-muted``'s canonical
    small type. The corrected rules: the row-name direct span is emphasized
    (weight 650, canonical navy token, min-width:0) and the provider-library
    metadata line carries the explicit canonical small type while keeping the
    muted colour (via the existing ``nx-muted`` class), line-height 1.5 and
    wrapping. The no-``font:inherit`` check is scoped to the provider-library
    rule only — there is no general inherit ban elsewhere."""
    style = (STATIC / "style.css").read_text(encoding="utf-8")
    mirror = (MIRROR / "style.css").read_text(encoding="utf-8")
    assert mirror[mirror.index(PROVIDERS_CSS_MARKER):] == style[style.index(PROVIDERS_CSS_MARKER):], \
        "providers segment mirror drift"
    bodies = {}
    for sel, body, media in _declared_rules(_provider_segment(style)):
        bodies.setdefault((sel, media), body)
    name = bodies.get((f"{PROVIDERS_ROOT} .nx-v10-provider-identity > span", ""))
    assert name is not None, "provider name span rule missing from the providers segment"
    assert "font-weight:650" in name, "provider name must be emphasized (weight 650)"
    assert "color:var(--nx-navy)" in name, "provider name must carry the canonical navy token"
    assert "min-width:0" in name, "provider name span must not force track overflow"
    library = bodies.get((f"{PROVIDERS_ROOT} .nx-v10-provider-library", ""))
    assert library is not None, "provider library metadata rule missing"
    assert "font-size:var(--nx-type-sm)" in library, \
        "metadata must carry the explicit canonical small type"
    assert "font:inherit" not in library, \
        "provider-library metadata must not reset the font shorthand"
    assert "line-height:1.5" in library and "overflow-wrap:anywhere" in library, \
        "metadata must keep the line height and wrapping"
    assert "color:" not in library, \
        "metadata muted colour stays with the existing nx-muted class"


def test_provider_segment_boundary_is_the_next_registered_marker():
    """Boundary proof (2026-12-16, navigation header repair): the providers
    segment ends at the NEXT registered marker in the shared custody registry
    -- the navigation-header marker -- never at EOF. The scanned segment
    carries no nav-rooted rule and none of the navigation hooks; the
    successor marker sits after the providers marker, exactly once, at a line
    start. Pure boundary proof; no provider oracle assertion is relaxed."""
    style = (STATIC / "style.css").read_text(encoding="utf-8")
    p_off = style.index(PROVIDERS_CSS_MARKER)
    successors = [style.find(m.decode("ascii"), p_off + len(PROVIDERS_CSS_MARKER))
                  for m, _root, _label in REGISTERED_SEGMENTS]
    successors = [pos for pos in successors if pos != -1]
    assert successors, "the providers segment must have a registered successor"
    segment = _provider_segment(style)
    assert ".nx .nx-v10-shell" not in segment, "nav-rooted rule leaked into the providers segment"
    for hook in ("nx-v10-brand", "nx-v10-close", "nx-v10-menu"):
        assert hook not in segment, f"navigation hook leaked into the providers segment: {hook}"
    nav_off = successors[0]
    assert nav_off > p_off, "the registered successor must follow the providers marker"
    assert style.count(NAV_MARKER.decode("ascii")) == 1, "navigation marker must be unique"
    assert style[nav_off - 1] == "\n", "navigation marker must sit at a line start"
    # The successor segment is the navigation-header entry of the shared
    # registry -- taken from the registry, never re-declared here.
    nav_entry = next(entry for entry in REGISTERED_SEGMENTS if entry[0] == NAV_MARKER)
    assert nav_entry[1] == ".nx .nx-v10-shell", "registry root for the navigation segment"