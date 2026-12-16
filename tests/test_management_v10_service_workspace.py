"""V10 selected-service workspace slice 2 — structural contracts (in-process, offline).

The four presentation sections (Overview / Configuration / Route & impact /
Connection evidence) inside ``renderScopedService`` are driven by the existing
joined read model (``servicePresentations()``); the Overview section reuses the
exact ``serviceCard(...)`` builder with the existing request/review/blocker
chain, and the Configuration section reuses ``openEditor(service)`` with the
same disabled policy as the card's Configure action.

Behavioural coverage (zero-HTTP tab switches, panel switching, refresh-preserved
section, selection/sign-out reset, keyboard activation and focus, honest
unavailable evidence copy) lives in the node-vm harness
``docs/web-control-centre/option-b-workspace-harness-20261214.js`` sections 13
and 14. These tests pin the static structural contracts that are guard-safe:
session-bound section state, ARIA tablist wiring, the adjudicated style append
(the committed 17616-byte head is byte-preserved and the append after it is
strictly scoped — see §2 of the receipt), the single-card/single-editor reuse,
and mirror equality. No subprocess, no network, no browser, no DOM engine, no
fixture serving (H9).
"""

from pathlib import Path
import hashlib

from tests.test_public_status_style import (
    REGISTERED_SEGMENTS, _custody_spec, _validate_custody, CustodyError,
)
import re

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

TAB_ORDER = ("overview", "configuration", "evidence", "route")
TAB_LABELS = ("Overview", "Configuration", "Connection evidence", "Route & impact")


def _app() -> str:
    return (STATIC / "app.js").read_text(encoding="utf-8")


def _scoped() -> str:
    """The canonical scoped renderer region, from its declaration to the next function."""
    app = _app()
    start = app.index("function renderScopedService(")
    end = app.index("function restoreEditorOrigin(", start)
    return app[start:end]


def _selector(name: str) -> str:
    app = _app()
    start = app.index(f"function {name}(")
    end = app.index("\nfunction ", start + 1)
    return app[start:end]


# ---------------------------------------------------------------- declaration and session binding


def test_slice_two_assets_are_byte_equal_to_the_nexus_mirror():
    source = hashlib.sha256((STATIC / "app.js").read_bytes()).hexdigest()
    mirror = hashlib.sha256((MIRROR / "app.js").read_bytes()).hexdigest()
    assert source == mirror, "app.js mirror drifted"


def test_section_state_is_declared_once_with_the_locked_order():
    app = _app()
    assert app.count("let workspaceTab = ") == 1
    assert 'let workspaceTab = "overview";' in app
    assert app.count("const workspaceTabs = [") == 1
    start = app.index("const workspaceTabs = [")
    block = app[start:app.index("];", start)]
    # The tab order and labels are the product contract: Overview first, the
    # landed declaration order; the harness pins the same order from the
    # rendered strip.
    positions = [block.index(f'{{key: "{key}", label: "{label}"}}')
                 for key, label in zip(TAB_ORDER, TAB_LABELS)]
    assert positions == sorted(positions), "tab order must follow the landed declaration"


def test_section_switch_is_presentation_only_and_session_bound():
    body = _selector("selectWorkspaceTab")
    assert "if (busy || !session) return;" in body
    # Unknown keys are ignored, never guessed: membership is checked against
    # the locked table, never against rendered DOM or a guessed fallback.
    assert "if (!workspaceTabs.some((tab) => tab.key === key)) return;" in body
    assert "workspaceTab = key;" in body
    # The only render path is the canonical scoped renderer; no other surface
    # is re-rendered and no request is issued for a section switch.
    assert "renderScopedService();" in body
    assert "api(" not in body
    assert "fetch(" not in body


def test_new_selection_resets_the_section_to_overview():
    body = _selector("selectWorkspaceObject")
    # Section state never carries across objects: every new selection starts
    # at Overview, exactly like the existing controlView reset.
    assert 'workspaceTab = "overview";' in body


def test_sign_out_resets_the_section_state():
    app = _app()
    signed_out = app[app.index("function signedOut("):app.index("async function api(")]
    assert 'workspaceTab = "overview";' in signed_out


# ---------------------------------------------------------------- scoped renderer wiring


def test_scoped_renderer_builds_the_tablist_and_every_panel_every_pass():
    scoped = _scoped()
    # Stale/unknown section values render Overview instead of guessing: the
    # active tab is validated against the locked table on every pass.
    assert ('const activeTab = workspaceTabs.some((tab) => tab.key === workspaceTab) '
            '? workspaceTab : "overview";') in scoped
    assert 'tabList.setAttribute("role", "tablist");' in scoped
    assert 'tabButton.setAttribute("role", "tab");' in scoped
    assert 'panel.setAttribute("role", "tabpanel");' in scoped
    assert 'tabButton.setAttribute("aria-selected", String(tab.key === activeTab));' in scoped
    assert 'tabButton.setAttribute("aria-controls", `workspace-panel-${tab.key}`);' in scoped
    assert 'panel.setAttribute("aria-labelledby", `workspace-tab-${tab.key}`);' in scoped
    # Roving tabindex: only the selected tab is tabbable; panels stay focusable.
    assert "tabButton.tabIndex = tab.key === activeTab ? 0 : -1;" in scoped
    assert 'panel.tabIndex = 0;' in scoped
    # Every panel is rebuilt every pass and inactive panels are hidden — the
    # Overview card's open-details state therefore survives section switches.
    assert "if (tab.key !== activeTab) panel.hidden = true;" in scoped


def test_section_keyboard_activation_is_complete():
    scoped = _scoped()
    # Arrow wrap-around plus Home/End; the activated tab receives focus after
    # the re-render so the focus ring never lands on a hidden section.
    for token in ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"):
        assert token in scoped, token
    assert "selectWorkspaceTab(workspaceTabs[target].key);" in scoped
    assert "const rebuilt = [...body.querySelectorAll('[role=\"tab\"]')];" in scoped
    assert "if (rebuilt[target]) rebuilt[target].focus();" in scoped


def test_overview_section_reuses_the_single_existing_card_builder():
    scoped = _scoped()
    app = _app()
    assert app.count("function serviceCard(") == 1
    # The scoped Overview section calls the same builder with the same
    # arguments as before this slice — no duplicated card architecture.
    assert ('serviceCard(selected, presentations.indexOf(selected), openDetails, '
            'installationReasons, "scoped")') in scoped
    # The existing blocker-explanation chain is preserved verbatim.
    assert 'installationControlReasons(presentations, "scoped-control-reason-")' in scoped
    assert "explanation.id = installationReasons.get(reason);" in scoped


def test_configuration_section_reuses_open_editor_with_the_existing_policy():
    scoped = _scoped()
    assert 'const edit = button("Edit configuration", () => openEditor(selected.service));' in scoped
    # Same disabled policy as the card's Configure action — one policy, not two.
    assert "edit.disabled = busy || Boolean(snapshot.unavailable || configurationConflict);" in scoped
    # Runtime-only and legacy identities get explicit uneditable notes; they
    # never offer an editor for a record that does not exist.
    assert "Runtime-only record — no saved service configuration exists to edit." in scoped
    assert "Legacy listener — no saved service identity exists," in scoped


def test_configuration_section_states_saved_revision_and_member_qualification():
    """Slice-2 remediation: the saved desired revision is stated from the real
    record; every exact member carries its existing inventory qualification; a
    member missing from the current library is retained-needs-review, never
    inferred statically valid; runtime-only intent is never labelled as saved
    membership."""
    scoped = _scoped()
    assert 'fact("Saved desired revision",' in scoped
    assert 'typeof selected.service.desired_revision === "number" ? String(selected.service.desired_revision) : "Unknown"' in scoped
    # One qualification path — the existing endpointQualification, not a copy.
    assert "endpoints.find((item) => item.endpoint_id === id)" in scoped
    assert "endpointQualification(record)" in scoped
    assert "missing from the current library — retained, needs review" in scoped
    # The membership label switches for runtime-only records; the saved label
    # is never applied to a process-local retained intent.
    assert ('selected.service.runtimeOnly ? "Retained runtime membership" '
            ': "Saved endpoint membership"') in scoped
    assert ("Retained runtime membership is process-local intent — not a saved "
            "endpoint membership") in scoped


def test_evidence_section_reports_only_bound_fields_and_honest_absence():
    scoped = _scoped()
    # Bound observation facts only, through the existing formatters.
    assert "const record = selected.observation;" in scoped
    assert "availabilityLabel(record)" in scoped
    assert "observationTime(event.observed_at)" in scoped
    assert "record.current_generation" in scoped
    # Remediation: the freshness claim is conditional — a stale/unbound record
    # states "historical or stale; not current availability" and never claims
    # "fresh bound request only" (the renderStatus wording family).
    assert ('selected.availability === "unknown" ? " · historical or stale; '
            'not current availability" : " · fresh bound request only"') in scoped
    # History/incidents/gaps reuse the joined read model's exact slice limits
    # and honest gap wording — no second evidence architecture.
    assert "history.slice(-3)" in scoped
    assert "incidents.slice(-8)" in scoped
    assert "Gaps are unknown, not healthy intervals." in scoped
    assert "Recorded coverage gaps" in scoped
    # Unobserved listener/exit data is stated as absent, never fabricated.
    assert ("Observed listener identity and exit address are not part of the "
            "bound status evidence") in scoped
    assert "nothing is inferred here." in scoped


def test_route_section_states_the_explicit_action_review_boundary():
    scoped = _scoped()
    assert ("Lifecycle state alone is not evidence of availability." in scoped)
    assert "no action has been authorized from this section." in scoped
    # Remediation: the three membership facts stay strictly separate — saved
    # desired, last applied, retained runtime — mirroring the scoped card's
    # detail loop; applied membership is a recorded claim, never observed
    # routing.
    assert '["Saved desired membership", selected.service.runtimeOnly ? null : selected.service],' in scoped
    assert '["Last applied membership", selected.control?.applied],' in scoped
    assert '["Retained runtime membership", selected.control?.retained_intent]' in scoped
    assert "Applied membership is a recorded claim, not observed routing." in scoped
    # Scope limits: only this service's configured listener; device-wide,
    # DNS/domain and fallback behaviour are not established here.
    assert ("Only traffic sent through this service's configured listener is "
            "in scope.") in scoped
    assert 'fact("Device-wide traffic", "Not established.", "nx-muted")' in scoped
    assert 'fact("DNS / domains / fallback", "No verified route policy evidence.", "nx-muted")' in scoped


# ---------------------------------------------------------------- adjudicated style append

TAIL_MARKER = "/* V10 selected-service workspace styles */"
# Head-custody contracts (2026-12-15 portability correction): the committed
# head has two exact representations — LF (git) and CRLF (Windows working
# tree). Literals computed programmatically from the actual HEAD/index/disk
# binaries (TEMP v10-service-eol-probe-20261215) — never hand-typed. The
# contract is chosen from the file's consistent whole-file EOL; a bare CR or
# a mixed form has no contract and is rejected.
HEAD_CONTRACTS = (
    {"name": "LF", "end": 17398, "sha256": "6c549b9252085a52881155268e03216919bcd4b01e8e92c20831e1bbbbf9a9fc"},
    {"name": "CRLF", "end": 17616, "sha256": "7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd"},
)


def _head_contract(data: bytes) -> dict:
    """Choose the head contract from the file's consistent whole-file EOL."""
    lf = data.count(b"\n")
    crlf = data.count(b"\r\n")
    if data.count(b"\r") != crlf:
        raise ValueError("bare CR present: no exact head custody contract")
    if crlf and lf == crlf:
        return HEAD_CONTRACTS[1]
    if lf and not crlf:
        return HEAD_CONTRACTS[0]
    raise ValueError("inconsistent whole-file EOL form: no exact head custody contract")


EXTERNAL_RESOURCES = ("http://", "https://", "@import", "@font-face", "url(",
                      ".woff", ".ttf", "cdn", "fonts.google")


def _tail_rule(css: str, selector: str) -> str:
    """Declaration body of the first rule with this exact selector."""
    start = css.index(selector + " {")
    return css[start + len(selector) + 2:css.index("}", start)]


def _wcag_ratio(foreground: str, background: str) -> float:
    """Pure WCAG 2.x relative-luminance math on token hex values — no browser."""
    def channel(value):
        value /= 255.0
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    def luminance(hex_value):
        r, g, b = (int(hex_value[i:i + 2], 16) for i in (0, 2, 4))
        return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)

    hi, lo = max(luminance(foreground), luminance(background)), \
        min(luminance(foreground), luminance(background))
    return (hi + 0.05) / (lo + 0.05)


def test_style_css_head_is_preserved_and_the_append_is_strictly_scoped():
    """Adjudicated 2026-12-15 — replaces the earlier self-imposed "zero CSS
    additions" oracle. The committed head (17398 LF / 17616 CRLF bytes)
    is hash-pinned in its own EOL contract and preserved byte-for-byte; the append after it is verified here instead of
    being assumed away. Every tail selector is strictly ``.nx .nx-v10-service-*``
    (``.nx`` is the app-scope ancestor only), canonical tokens only, no palette
    redefinition, no raw hex, no external resources, no ``.ps10`` selector. The
    tail carries the strip geometry: flex-wrap with min-width:0, 44px control
    targets through the canonical token, wrapping labels, the 3px teal active
    underline with the dark --nx-action label (AA against the light canvas, pure
    math), visible focus and reduced motion. Geometry and contrast are source
    intent, not rendered acceptance (H9 held).

    Re-scoped 2026-12-16 (navigation header repair adjudication): the strict
    namespace scan binds to the EXACT original service-tail segment — from the
    adjudicated tail marker to the FIRST registered append marker in the shared
    ordered registry (never a hardcoded duplicate whitelist). Later registered
    segments (collection, editor, providers, navigation header and its
    refinement) are validated against their OWN registry roots through the
    shared whole-file custody helper, so no later segment is ignored and no
    root is blanket-checked against the service prefix. Every original
    assertion is unchanged."""
    src = (STATIC / "style.css").read_bytes()
    assert src == (MIRROR / "style.css").read_bytes(), "style.css mirror drifted"
    contract = _head_contract(src)
    assert len(src[:contract["end"]]) == contract["end"]
    assert hashlib.sha256(src[:contract["end"]]).hexdigest() == contract["sha256"]
    tail_off = src.index(TAIL_MARKER.encode("utf-8"))
    tail_end = src.index(REGISTERED_SEGMENTS[0][0])  # registry markers are bytes
    assert tail_off < tail_end, "service tail must precede the first registered append"
    text = src[tail_off:tail_end].decode("utf-8")
    assert text.startswith(TAIL_MARKER), "append does not begin with the adjudicated marker"
    assert src.count(TAIL_MARKER.encode("utf-8")) == 1, "append marker is not unique in the file"
    assert ".ps10" not in text, "public-segment selector leaked into the append"
    stripped = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    # Strict namespace: nothing in the ORIGINAL tail reaches outside the scoped hooks.
    for part in (m.group(1).strip() for m in re.finditer(r"([^{}]+)\{", stripped)):
        if part.startswith("@media") or part.startswith("@supports"):
            continue
        assert part.startswith(".nx .nx-v10-service-"), f"unscoped selector: {part!r}"
        assert "#" not in part, f"selector with an id in the append: {part!r}"
    assert not re.search(r"--[\w-]+\s*:", stripped), "token redefinition in the append"
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", stripped), "raw hex in the append"
    for token in EXTERNAL_RESOURCES:
        assert token not in text, f"external resource in the append: {token!r}"
    # Whole-file shared custody: every registered append (collection, editor,
    # providers, navigation header + refinement) is validated against its OWN
    # registry root, so nothing after the original tail is ignored or
    # blanket-checked against the service prefix.
    _validate_custody(src, _custody_spec(src))
    # Strip geometry: the four labels wrap instead of overflowing the strip.
    strip = _tail_rule(stripped, ".nx .nx-v10-service-tabs")
    assert "display:flex" in strip and "flex-wrap:wrap" in strip
    assert "min-width:0" in strip
    assert "gap:var(--nx-space-2)" in strip
    # Buttons: 44px control targets and wrappable labels, via canonical tokens.
    button = _tail_rule(stripped, ".nx .nx-v10-service-tabs .nx-btn")
    assert "min-height:var(--nx-control)" in button
    assert "white-space:normal" in button
    assert "min-width:0" in button
    assert "border-bottom:3px solid transparent" in button
    # Active tab: a teal indicator plus dark action text — never an
    # indistinguishable default. Contrast is computed from the pinned tokens.
    active = _tail_rule(stripped, '.nx .nx-v10-service-tabs .nx-btn[aria-current="page"]')
    assert "border-bottom-color:var(--nx-teal)" in active
    assert "color:var(--nx-action)" in active
    tokens = (STATIC / "tokens.css").read_text(encoding="utf-8")
    action = re.search(r"--nx-action:\s*#([0-9A-Fa-f]{6})", tokens).group(1)
    canvas = re.search(r"--nx-canvas:\s*#([0-9A-Fa-f]{6})", tokens).group(1)
    assert action.upper() == "276B65" and canvas.upper() == "F6F8FA"
    assert _wcag_ratio(action, canvas) >= 4.5, "active label fails AA on the canvas"
    # Visible focus and reduced motion.
    assert "outline:3px solid var(--nx-focus)" in \
        _tail_rule(stripped, ".nx .nx-v10-service-tabs .nx-btn:focus-visible")
    motion = text[text.index("@media (prefers-reduced-motion:reduce)"):]
    assert ".nx .nx-v10-service-tabs .nx-btn {transition:none}" in motion


def test_service_tail_negative_fixtures_are_rejected():
    """Custody negatives (2026-12-16, service-workspace re-scope): the shared
    whole-file custody rejects an unregistered unscoped/global nav append --
    its marker is not in the ordered registry, so its rules are judged against
    the preceding navigation segment's own shell root and a bare
    ``.nx-v10-menu`` selector is not shell-scoped -- and a single-byte mutation
    of the frozen head fails the head hash. The live file carrying the
    adjudicated navigation append passes custody today (positive control)."""
    src = (STATIC / "style.css").read_bytes()
    spec = _custody_spec(src)

    def rejected(mutated, target_spec=spec):
        try:
            _validate_custody(mutated, target_spec)
        except CustodyError:
            return
        raise AssertionError("negative fixture was wrongly accepted")

    # (1) Unregistered unscoped/global nav rule appended at EOF: the marker is
    #     not in the ordered registry, so the rule lands inside the navigation
    #     segment (boundary EOF) and is judged against its shell root -- a
    #     bare ``.nx-v10-menu`` rule is not shell-scoped and fails custody.
    unscoped = (src + b"/* V10 unregistered nav probe */\r\n"
                b".nx-v10-menu {display:block}\r\n")
    rejected(unscoped)

    # (2) Old service byte mutation: one mutated byte inside the frozen head
    #     fails the head hash literal and the whole custody check.
    head_end = _head_contract(src)["end"]
    mutated = bytearray(src)
    for off in range(head_end):
        if mutated[off] not in (0x0D, 0x0A, 0x58):  # skip EOL forms and 'X'
            mutated[off] = 0x58  # 'X' -- changes the byte without creating EOL
            break
    else:
        raise AssertionError("no mutable byte in the protected head")
    mutated = bytes(mutated)
    assert mutated != src, "fixture must actually mutate the file"
    assert hashlib.sha256(mutated[:head_end]).hexdigest() != _head_contract(src)["sha256"]
    rejected(mutated)

    # (3) Positive control: the live file with the adjudicated navigation
    #     append passes the shared whole-file custody today.
    _validate_custody(src, spec)


def test_head_custody_accepts_both_exact_representations():
    """Portability fixture (2026-12-15): the working-tree CRLF file and the
    CR-removed LF representation each select their own exact head contract.
    The LF derivation is proven against the LF contract's literals (computed
    from the actual git blob), so neither representation can slip through
    the other's geometry."""
    src = (STATIC / "style.css").read_bytes()
    crlf_contract = _head_contract(src)
    lf = src.replace(b"\r\n", b"\n")
    lf_contract = _head_contract(lf)
    assert lf_contract["name"] == "LF" and crlf_contract["name"] == "CRLF"
    for data, contract in ((lf, lf_contract), (src, crlf_contract)):
        assert len(data[:contract["end"]]) == contract["end"]
        assert hashlib.sha256(data[:contract["end"]]).hexdigest() == contract["sha256"]
    # Wrong-geometry rejection: the CRLF head length/hash must not validate
    # the LF representation, and vice versa.
    assert hashlib.sha256(lf[:crlf_contract["end"]]).hexdigest() != crlf_contract["sha256"]
    assert hashlib.sha256(src[:lf_contract["end"]]).hexdigest() != lf_contract["sha256"]


def test_renderer_uses_the_scoped_service_classes():
    scoped = _scoped()
    assert '"nx-mode nx-v10-service-tabs"' in scoped
    assert '"nx-stack nx-v10-service-panel"' in scoped


def test_no_inner_html_and_no_fixture_tokens_in_the_section_copy():
    app = _app()
    assert "innerHTML" not in app
    for token in ("svc-alpha", "svc-beta", "svc-orphan", "de-fra-01", "nl-ams-01",
                  "sess-fixture", "csrf-fixture", "rev-1"):
        assert token not in app, token
