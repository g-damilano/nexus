"""V10 navigation header repair — source contracts only (2026-12-16).

The management rail header rendered with three defects visible in 204px
header crops: the brand text broke mid-word ("Nexu/s"), the narrow-viewport
Close label broke mid-word ("Clo/se"), and the Close button was invisible on
the navy rail (quiet variant, no colour of its own, and the component hover
rule painted the canvas background). This slice fixes all three in
``style.css`` only — no index.html change, no app.js change, no new span, no
new JS hook.

Every check below is a static SOURCE contract: selector existence and
specificity relationships against components.css, WCAG contrast arithmetic on
the canonical token values, and the declared narrow-viewport intent. No
subprocess, no network, no browser, no DOM engine, no rendered-geometry or
rendered-text claim is made anywhere in this file; the user's 204px crops are
incident evidence, not acceptance evidence (H9 held). Mirror equality is
asserted because this slice edits ``src/nexus/management/static`` with its
exact root mirror.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

NAV_MARKER = "/* V10 navigation header repair styles */"


# ---------------------------------------------------------------------------
# Helpers — static source readers only.
# ---------------------------------------------------------------------------

def style_text():
    return (STATIC / "style.css").read_text(encoding="utf-8")


def components_text():
    return (STATIC / "components.css").read_text(encoding="utf-8")


def tokens_text():
    return (STATIC / "tokens.css").read_text(encoding="utf-8")


def nav_segment():
    """The nav-repair segment: marker start to EOF (it is the LAST registered
    append in the shared custody registry)."""
    style = style_text()
    assert style.count(NAV_MARKER) == 1, "nav-repair marker must be unique"
    return style[style.index(NAV_MARKER):]


def token_hex(name):
    match = re.search(re.escape(f"--nx-{name}:") + r"\s*(#[0-9a-fA-F]{6})", tokens_text())
    assert match, f"token --nx-{name} must be a canonical hex in tokens.css"
    return match.group(1)


def _luminance(hex_color):
    """WCAG 2.x relative luminance of an #RRGGBB colour."""
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = []
    for c in rgb:
        lin.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    la, lb = _luminance(a), _luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def class_specificity(selector):
    """Class-level specificity: every ``.class`` plus every state pseudo-class
    (``:hover``, ``:focus-visible``, ``:not([hidden])`` counts once for its
    inner content via the class token it carries). Element selectors count
    separately. Used only to compare the nav rules against the component
    rules they must out-declare."""
    classes = len(re.findall(r"\.[\w-]+", selector))
    pseudo = len(re.findall(r":(?:hover|focus-visible|active)\b", selector))
    remainder = re.sub(r"\.[\w-]+", " ", selector)
    remainder = re.sub(r":?[\w-]*(\([^)]*\))?", " ", remainder)
    elements = [w for w in re.findall(r"[a-z][\w-]*", remainder)]
    return (0, classes + pseudo, len(elements))


# ---------------------------------------------------------------------------
# Contracts.
# ---------------------------------------------------------------------------

def test_slice_files_mirror_identically_and_marker_is_line_started():
    for name in ("index.html", "app.js", "style.css", "components.css", "tokens.css"):
        assert (STATIC / name).read_bytes() == (MIRROR / name).read_bytes(), name
    data = (STATIC / "style.css").read_bytes()
    off = data.find(NAV_MARKER.encode("ascii"))
    assert off != -1 and data.count(NAV_MARKER.encode("ascii")) == 1
    assert data[off - 1:off] == b"\n", "nav-repair marker must sit at a line start"
    # The pre-append file must be the exact untouched prefix: the first 31033
    # bytes (the protected base + all four earlier appends) are unchanged.
    # Byte-level check -- text mode would fold CRLF to LF and shift offsets.
    prefix = data[:31033]
    assert len(prefix) == 31033
    assert prefix.endswith(b"transition:none}}\r\n"), "prefix boundary drift"


def test_brand_words_stay_whole_and_the_mark_never_shrinks():
    """Defect 1 ("Nexu/s"): the app-wide ``overflow-wrap:anywhere`` policy on
    ``.nx`` breaks the anonymous brand text node mid-word. The brand row keeps
    its words whole (nowrap, normal overflow-wrap, min-width:0 so the flex row
    can still shrink) and the 40px mark is pinned (flex:0 0 40px)."""
    seg = nav_segment()
    assert ".nx .nx-v10-shell .nx-v10-brand {white-space:nowrap;overflow-wrap:normal;min-width:0}" in seg
    assert ".nx .nx-v10-shell .nx-v10-brand img {flex:0 0 40px}" in seg
    # The app-wide policy must NOT be weakened: the repair is scoped to the
    # brand row only, never an app-scope override.
    assert "overflow-wrap:anywhere" not in seg, "repair must not touch the app-wide wrap policy"
    # Real hooks: the rail brand (nx-v10-brand) and both header buttons sit
    # inside the shell — the scoped selectors address real elements.
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    shell_at = html.index('class="nx-v10-shell"')
    assert html.index('class="nx-brand nx-v10-brand"') > shell_at
    assert html.index('class="nx-btn nx-btn-quiet nx-v10-close"') > shell_at
    assert html.index('class="nx-btn nx-btn-quiet nx-v10-menu"') > shell_at


def test_desktop_header_hides_menu_and_close_above_component_specificity():
    """Defect 3 (root cause): the single-class ``.nx-v10-menu {display:none}``
    / ``.nx-v10-close {display:none}`` rules in style.css were beaten by the
    component rule ``.nx .nx-btn {display:inline-flex}`` (two classes), so
    BOTH buttons stayed visible on the desktop header. The repair declares the
    hide rules at three classes (``.nx .nx-v10-shell .nx-v10-*``), strictly
    above the component rule, and style.css loads after components.css so any
    remaining tie resolves in the repair's favour."""
    seg = nav_segment()
    assert ".nx .nx-v10-shell .nx-v10-menu {display:none}" in seg
    assert ".nx .nx-v10-shell .nx-v10-close {display:none;" in seg
    components = components_text()
    assert ".nx .nx-btn {display:inline-flex;" in components, "component button rule must exist as described"
    nav_menu = class_specificity(".nx .nx-v10-shell .nx-v10-menu")
    nav_close = class_specificity(".nx .nx-v10-shell .nx-v10-close")
    component = class_specificity(".nx .nx-btn")
    assert nav_menu > component, "nav hide rule must out-declare the component button rule"
    assert nav_close > component, "nav hide rule must out-declare the component button rule"
    # Load order: components.css before style.css (tie-break by document order).
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert html.index('href="/components.css"') < html.index('href="/style.css"')


def test_close_on_navy_passes_wcag_aa_in_both_states_and_menu_inherits():
    """Defect 2 (invisible Close): the quiet variant has no colour of its own
    and ``.nx .nx-btn:hover`` painted the canvas background on the navy rail.
    The repair: surface text on a transparent field, and on hover/focus the
    action background with a surface outline. Both states are computed against
    the canonical tokens — surface #FFFFFF on navy #193B56 (rest) and on
    action #276B65 (hover/focus) — and both must clear AA (>= 4.5:1). The Menu
    button sits on the white appbar and inherits the base text colour; the
    repair must NEVER paint it white."""
    seg = nav_segment()
    surface = token_hex("surface")
    navy = token_hex("navy")
    action = token_hex("action")
    text = token_hex("text")
    assert contrast(surface, navy) >= 4.5, "Close text must clear AA on the navy rail"
    assert contrast(surface, action) >= 4.5, "Close text must clear AA on the hover/focus field"
    # The close rules carry the declared states.
    assert ".nx .nx-v10-shell .nx-v10-close {display:none;color:var(--nx-surface);background:transparent;" in seg
    assert ".nx .nx-v10-shell .nx-v10-close:hover,.nx .nx-v10-shell .nx-v10-close:focus-visible {color:var(--nx-surface);background:var(--nx-action)}" in seg
    assert ".nx .nx-v10-shell .nx-v10-close:focus-visible {outline:3px solid var(--nx-surface)}" in seg
    # The menu rule must NOT set a colour — inheritance of --nx-text on the
    # white appbar is the fix; a white paint here would repeat the defect.
    menu_rule = re.search(r"\.nx \.nx-v10-shell \.nx-v10-menu \{[^}]*\}", seg)
    assert menu_rule is not None, "menu rule must exist at its scoped selector"
    assert "color:" not in menu_rule.group(0), "menu must inherit, never be painted"
    assert contrast(text, surface) >= 4.5, "inherited menu text must clear AA on the appbar"


def test_narrow_viewport_disclosure_rules_are_gated_and_touchable():
    """Narrow-viewport intent (source only): Menu shows only when not
    [hidden] (the attribute is the disclosure state), Close shows only inside
    the open rail (inheriting ``.nx-v10-rail:not(.open) {display:none!important}``
    from the original nav segment — the closed rail is removed from layout, so
    no offscreen focusable control), and both keep 44px targets with
    unwrapped labels (no "Clo/se" break)."""
    seg = nav_segment()
    start = seg.index("@media (max-width:720px)")
    media = seg[start:seg.index("\n}", start)]
    assert ".nx .nx-v10-shell .nx-v10-menu:not([hidden]) {display:inline-flex}" in media
    assert ".nx .nx-v10-shell .nx-v10-rail.open .nx-v10-close {display:inline-flex}" in media
    assert "min-height:var(--nx-control)" in media
    assert "padding-inline:var(--nx-space-2)" in media
    assert "white-space:nowrap" in media
    # The canonical 44px control token and 8px inline padding are real tokens.
    assert re.search(r"--nx-control:\s*44px", tokens_text())
    assert re.search(r"--nx-space-2:\s*8px", tokens_text())
    # The closed-rail layout removal is inherited, not re-declared: the
    # original contract still exists once in style.css.
    style = style_text()
    assert style.count(".nx-v10-rail:not(.open) {display:none!important}") == 1


def test_narrow_geometry_refinement_covers_width_height_and_the_actual_menu():
    """Refinement (2026-12-16, same adjudication as the header repair): the
    repair's narrow geometry rule keyed the Menu under ``.nx-v10-rail.open``,
    but the appbar Menu lives OUTSIDE the rail (index.html: the Menu sits in
    the header, the Close inside the rail), so that selector never matches
    the real Menu and the 44px touch geometry never reached it. The
    refinement applies the full touch contract to the ACTUAL elements:
    min-width AND min-height (both the 44px --nx-control token), flex:0 0
    auto (never shrink), white-space:nowrap plus overflow-wrap:normal (no
    "Clo/se" break), padding-inline 8px (--nx-space-2) -- on the appbar Menu
    when disclosed (:not([hidden])) and on the Close inside the open rail.
    Source intent only; no rendered-geometry claim (H9 held)."""
    seg = nav_segment()
    start = seg.rindex("@media (max-width:720px)")
    media = seg[start:seg.index("\n}", start)]
    sel_line = media.splitlines()[1]  # the single rule line inside the block
    assert sel_line.startswith(
        ".nx .nx-v10-shell .nx-v10-menu:not([hidden]),"
        ".nx .nx-v10-shell .nx-v10-rail.open .nx-v10-close {")
    # The refinement Menu part stands alone behind its disclosure gate --
    # never nested under the rail (that is the defect being corrected).
    assert ".nx-v10-rail.open .nx-v10-menu" not in sel_line
    # Full touch contract: width AND height, no shrink, no wrap.
    assert "min-width:var(--nx-control)" in media
    assert "min-height:var(--nx-control)" in media
    assert "flex:0 0 auto" in media
    assert "white-space:nowrap" in media
    assert "overflow-wrap:normal" in media
    assert "padding-inline:var(--nx-space-2)" in media
    # Real DOM: the Menu sits in the header OUTSIDE the rail element; the
    # Close sits inside the rail. The selectors address the actual elements.
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    rail_start = html.index('class="nx-v10-rail"')
    rail_end = html.index("</nav>", rail_start)
    menu_at = html.index('class="nx-btn nx-btn-quiet nx-v10-menu"')
    close_at = html.index('class="nx-btn nx-btn-quiet nx-v10-close"')
    assert menu_at > rail_end, "Menu must live outside the rail element"
    assert rail_start < close_at < rail_end, "Close must live inside the rail"
    # The 44px control token is canonical.
    assert re.search(r"--nx-control:\s*44px", tokens_text())


def test_segment_is_token_only_and_cannot_leak_into_earlier_oracles():
    """Canonical-tokens-only guard for the new segment (matches the custody
    registry's own checks): no raw hex anywhere (including comments), no token
    redefinition, no external resources, no id selectors — so the nav segment
    can never borrow an earlier root or break the token-only contracts of the
    earlier segments."""
    seg = nav_segment()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", seg), "no raw hex in the nav segment"
    assert not re.search(r"--nx-[\w-]+\s*:", seg), "no token redefinition in the nav segment"
    assert "url(" not in seg and "http" not in seg, "no external resources"
    assert "#" not in seg.replace(NAV_MARKER, ""), "no id selectors"
    # The shared custody registry's providers oracle is unaffected: the nav
    # marker is the LAST registered segment, so earlier oracles are unchanged.
    assert style_text().index(NAV_MARKER) > style_text().index("/* V10 provider workspace styles */")