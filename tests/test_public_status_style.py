"""V10 public /status styling packet — static CSS contract (bounded, 2026-12-14).

Text-only inspection of the two style.css copies: no DOM engine, no browser,
no network, no rendered visual acceptance (H9/H12 remain held). Asserts the
appended public-status segment is prefix-scoped to the renderer's body.ps10
class contract, the prefix byte-pin history is preserved except for the single
coordinator-authorized rail active-background rule (teal -> action, contrast
repair), the src/nexus mirror is byte-identical, only canonical tokens are
used (no palette redefinition, no raw hex, no external resources or fonts),
the target layout/accessibility contract (1080px centred content, 760/400
breakpoints, three-track component rows for the renderer's three summary
children, native details disclosure with chevron rotation, visible focus,
skip link, reduced motion, min-width:0 wrapping) is present, and the .ps10
base carries its own body margin reset. Preview-only chrome (scenario
selects, waveform traces, sample tables, fictional services, static dates)
must appear nowhere.
"""
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_CSS = ROOT / "src/nexus/management/static/style.css"
MIRROR_CSS = ROOT / "nexus/management/static/style.css"

# Byte-pin history of the working-tree style.css (both copies, byte-identical).
# HISTORY_* is the original pre-append pin, preserved: the 2026-12-14
# follow-up (coordinator-authorized) changed EXACTLY ONE rule inside that
# prefix — the rail active background var(--nx-teal) -> var(--nx-action)
# (+2 bytes). The segment still begins immediately after the corrected prefix.
HISTORY_PREFIX_LEN = 6287
HISTORY_PREFIX_SHA256 = "6df676ba8966764ec82588e2f0976122f58da6c710866f524504269f23c89d53"
AUTH_RULE_OLD = (b'.nx .nx-v10-item[aria-current="page"] '
                b'{background:var(--nx-teal);font-weight:650;'
                b'box-shadow:inset 3px 0 var(--nx-selected)}')
AUTH_RULE_NEW = (b'.nx .nx-v10-item[aria-current="page"] '
                 b'{background:var(--nx-action);font-weight:650;'
                 b'box-shadow:inset 3px 0 var(--nx-selected)}')
PREFIX_LEN = 6289
PREFIX_SHA256 = "54056d820c79c566de4e5e981d520a6fd7e3b2bcb2a8551b2d917773b8aebe6c"

# Canonical tokens the public segment must resolve colours/layout through.
CANONICAL_TOKENS = (
    "--nx-canvas", "--nx-surface", "--nx-navy", "--nx-line", "--nx-text",
    "--nx-muted", "--nx-action", "--nx-focus",
    "--nx-success", "--nx-success-bg",
    "--nx-warning", "--nx-warning-bg",
    "--nx-danger", "--nx-danger-bg",
    "--nx-info", "--nx-info-bg",
    "--nx-neutral", "--nx-neutral-bg",
    "--nx-control", "--nx-radius", "--nx-radius-sm", "--nx-type-xs",
    "--nx-type-sm", "--nx-type-body", "--nx-motion",
)

# Preview-only classes/markup and demo vocabulary that must not appear in the
# served stylesheet (the renderer never emits them; styling them would be
# fake-fixture surface).
FORBIDDEN_DEMO = (
    "ps-demo", "ps-wave", "ps-trace", "ps-trace-caption", "ps-checks",
    "ps-key", "ps10Scenario", "ps10-active", "publicStatus10",
    "ps10-status-link", "ps10-access-panel", "ps10-open-link",
    "Proxy service", "Design preview", "Illustrative", "scenario",
    "December", "UTC", "latency", "minmax(160px,.9fr)",
)

EXTERNAL_RESOURCES = (
    "http://", "https://", "@import", "@font-face", "url(", ".woff", ".ttf",
    "cdn", "fonts.google",
)


def _segment(data: bytes) -> str:
    """The appended public-status segment (everything after the frozen pin)."""
    return data[PREFIX_LEN:].decode("utf-8")


def _strip_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _rules(css: str):
    """Yield (selector, body) for every declaration block, descending into
    @media blocks. The segment is one rule per line with consistent nesting,
    so a plain scanner suffices; no CSS engine is involved."""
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
            buf = []  # declaration bodies never leak into the next selector
            if sel.startswith("@media") or sel.startswith("@supports"):
                out.extend(_rules(body))
            else:
                out.append((sel, body))
        else:
            buf.append(ch)
    return out


def test_style_mirror_is_byte_identical():
    assert SRC_CSS.read_bytes() == MIRROR_CSS.read_bytes()


def test_preexisting_style_prefix_is_byte_preserved():
    data = SRC_CSS.read_bytes()
    assert len(data) >= PREFIX_LEN
    assert hashlib.sha256(data[:PREFIX_LEN]).hexdigest() == PREFIX_SHA256
    segment = _segment(data)
    assert segment.startswith("/*")  # the append begins with its own comment
    assert segment.strip()


def test_every_public_rule_is_prefix_scoped_to_ps10():
    data = SRC_CSS.read_bytes()
    segment = _strip_comments(_segment(data))
    rules = _rules(segment)
    assert rules, "the public-status segment declares no rules"
    for sel, _body in rules:
        assert sel, "empty selector"
        for part in sel.split(","):
            part = part.strip()
            assert part.startswith(".ps10"), f"unscoped selector: {part!r}"
            assert ".nx" not in part, f"management-app leak: {part!r}"
            assert "#" not in part, f"id selector in public segment: {part!r}"


def test_segment_never_targets_the_management_app():
    segment = _segment(SRC_CSS.read_bytes())
    assert ".nx" not in segment


def test_no_demo_or_preview_chrome_anywhere_in_the_file():
    text = SRC_CSS.read_text(encoding="utf-8")
    for token in FORBIDDEN_DEMO:
        assert token not in text, f"preview/demo surface leaked into style.css: {token!r}"


def test_no_external_resources_or_fonts():
    segment = _segment(SRC_CSS.read_bytes())
    for token in EXTERNAL_RESOURCES:
        assert token not in segment, f"external resource reference: {token!r}"


def test_canonical_tokens_only_with_no_redefinition_or_hex():
    segment = _segment(SRC_CSS.read_bytes())
    stripped = _strip_comments(segment)
    # No custom-property definitions at all: no --nx redefinition, no new
    # palette/theme variables introduced by this packet.
    assert not re.search(r"--[\w-]+\s*:", stripped), "custom property defined"
    # No raw hex colours (whole-file pin also enforced by the visual contract).
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", segment), "raw hex colour"
    for token in CANONICAL_TOKENS:
        assert f"var({token})" in segment, f"canonical token unused: {token}"


def test_target_layout_contract():
    segment = _segment(SRC_CSS.read_bytes())
    # Centred 1080px content column; nav brand row above it.
    assert "max-width:1080px" in segment
    assert ".ps10 .ps-nav" in segment and ".ps10 .ps-brand" in segment
    # Quiet border, white panels, light canvas.
    assert "background:var(--nx-canvas)" in segment
    assert "background:var(--nx-surface)" in segment
    assert "border:1px solid var(--nx-line)" in segment
    # Unknown-tone hero is the base hero; every projected tone is expressed.
    assert ".ps10 .ps-hero" in segment
    for tone in ("ok", "warn", "bad", "maintenance", "unknown"):
        assert f".ps10 .ps-hero.{tone}" in segment, f"hero tone {tone} missing"
        assert f".ps10 .ps-state.{tone}" in segment, f"state tone {tone} missing"
        assert f".ps10 .ps-count.{tone}" in segment, f"count tone {tone} missing"
    # Three summary children (name, state, chevron) -> three desktop tracks;
    # the preview's four-track waveform layout must not be present.
    assert "grid-template-columns:minmax(175px,1fr) minmax(160px,1fr) 20px" in segment
    # Breakpoints and wrapping.
    assert "@media (max-width:760px)" in segment
    assert "@media (max-width:400px)" in segment
    assert "grid-template-columns:minmax(0,1fr) minmax(0,1fr) 18px" in segment
    assert segment.count("min-width:0") >= 4, "long-string wrapping guards missing"
    assert "overflow-wrap:anywhere" in segment
    # Incidents and footer sections are styled.
    assert ".ps10 .ps-history" in segment and ".ps10 .ps-incident" in segment
    assert ".ps10 .ps-footer" in segment
    # 44px interactive targets via the canonical control token.
    assert "min-height:var(--nx-control)" in segment


def test_native_disclosure_focus_and_reduced_motion():
    segment = _segment(SRC_CSS.read_bytes())
    # Native details/summary disclosure, marker removed, chevron rotation.
    assert "list-style:none" in segment
    assert "::-webkit-details-marker" in segment
    assert ".ps10 .ps-component[open] .ps-chevron" in segment
    assert "transform:rotate(90deg)" in segment
    # Visible focus for links and summaries (native elements, no JS).
    assert ":focus-visible" in segment
    assert "outline:3px solid var(--nx-focus)" in segment
    assert ".ps10 .ps-component summary:focus-visible" in segment
    # Skip link lands on the main region and is visible on focus.
    assert ".ps10 .ps-skip" in segment
    assert "position:absolute" in segment
    assert ".ps10 .ps-skip:focus" in segment
    # Reduced motion honoured for the disclosure animation.
    assert "@media (prefers-reduced-motion:reduce)" in segment
    assert "transition:none" in segment
    # Decorative SVG dimensions are set; currentColor drives the strokes.
    assert ".ps10 .ps-hero-icon svg" in segment
    assert ".ps10 .ps-chevron" in segment
    assert "background:currentColor" in segment


def test_hidden_state_and_status_semantics_are_kept():
    segment = _segment(SRC_CSS.read_bytes())
    assert "[hidden]" in segment and "display:none!important" in segment
    # The dot never stands alone: tone colour rides with textual state rules.
    assert ".ps10 .ps-state" in segment


def test_prefix_history_single_authorized_rule_change():
    """The original prefix pin is preserved except for the one coordinator-
    authorized rule: rail active background teal -> action (+2 bytes)."""
    data = SRC_CSS.read_bytes()
    # Undo the authorized rule; the historical prefix pin must reappear.
    assert data.count(AUTH_RULE_NEW) == 1
    rebuilt = data.replace(AUTH_RULE_NEW, AUTH_RULE_OLD, 1)
    assert rebuilt.index(b"/* V10 public /status styling packet") == HISTORY_PREFIX_LEN
    assert hashlib.sha256(rebuilt[:HISTORY_PREFIX_LEN]).hexdigest() == HISTORY_PREFIX_SHA256
    # And forward: the historical prefix plus that single rule is the current
    # prefix, byte-exactly (no other prefix bytes changed).
    assert rebuilt[:HISTORY_PREFIX_LEN].replace(AUTH_RULE_OLD, AUTH_RULE_NEW, 1) == data[:PREFIX_LEN]
    assert hashlib.sha256(data[:PREFIX_LEN]).hexdigest() == PREFIX_SHA256


def test_ps10_base_resets_body_margin():
    """Regression (static, not render acceptance): the renderer's real body
    class is ps10, and the components.css margin:0 reset is scoped to .nx
    only — without its own reset the browser default 8px outer margin would
    break the full-width brand bar and canvas. The .ps10 base rule therefore
    carries margin:0 and min-width:0 itself."""
    server = (ROOT / "src/nexus/management/server.py").read_text(encoding="utf-8")
    assert '<body class="ps10">' in server, "renderer body class contract changed"
    components = (ROOT / "src/nexus/management/static/components.css").read_text(encoding="utf-8")
    assert ".ps10" not in components, "components.css must not target the public body"
    assert ".nx {color:var(--nx-text);background:var(--nx-canvas);font:400 var(--nx-type-body)/1.5 var(--nx-font);margin:0;min-width:0" in components
    base = [line for line in _segment(SRC_CSS.read_bytes()).splitlines()
            if line.startswith(".ps10 {")]
    assert len(base) == 1, "exactly one .ps10 base rule"
    assert "margin:0" in base[0] and "min-width:0" in base[0], "body reset missing on .ps10 base"


def _wcag_contrast(hex_a: str, hex_b: str) -> float:
    """Pure WCAG 2.x relative-luminance contrast math; no browser, no render."""
    def channel(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    def luminance(h):
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
    la, lb = luminance(hex_a), luminance(hex_b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def test_rail_active_background_contrast_repair():
    """The nav rail's active item keeps white body text (--nx-surface) on a
    token background. The lighter accent --nx-teal (#398B83) fails 4.5:1 with
    white and is forbidden for ordinary white text by the design README; the
    authorized repair uses the canonical dark --nx-action (#276B65). Pure
    math, not browser proof."""
    tokens = (ROOT / "src/nexus/management/static/tokens.css").read_text(encoding="utf-8")
    teal = re.search(r"--nx-teal:\s*#([0-9A-Fa-f]{6})", tokens).group(1)
    action = re.search(r"--nx-action:\s*#([0-9A-Fa-f]{6})", tokens).group(1)
    surface = re.search(r"--nx-surface:\s*#([0-9A-Fa-f]{6})", tokens).group(1)
    assert teal.upper() == "398B83" and action.upper() == "276B65"
    assert _wcag_contrast(surface, teal) < 4.5, "old teal background should fail AA with white"
    assert _wcag_contrast(surface, action) >= 4.5, "repaired background must meet AA with white"
    css = SRC_CSS.read_text(encoding="utf-8")
    # Positive: the active background is the canonical dark action token.
    assert AUTH_RULE_NEW.decode("utf-8") in css
    # Negative oracle: the lighter teal is never the white-text active
    # background anywhere in the file.
    assert 'aria-current="page"] {background:var(--nx-teal)' not in css
    # No token redefinition was introduced by the repair.
    assert not re.search(r"--nx-(teal|action)\s*:", css)


def test_overflow_comment_is_intent_not_render_claim():
    """The narrow-layout comment states wrapping intent and records that it
    is not render-verified (H9 held); no rendered 'never overflows' claim."""
    segment = _segment(SRC_CSS.read_bytes())
    assert "never overflows" not in segment, "unverified render claim in comment"
    assert "wraps without horizontal overflow down to 320px" in segment
    assert "not render-verified" in segment


def test_skip_link_meets_44px_control_target():
    """The protected 44px interactive-target token applies to the skip link
    as well (no waiver for it): the existing rule carries
    min-height:var(--nx-control) with a proper inline-flex display box, the
    focus offscreen/show behaviour is preserved, and the accessible href
    lands on the renderer's main region in the existing DOM."""
    segment = _segment(SRC_CSS.read_bytes())
    base = [line for line in segment.splitlines()
            if line.startswith(".ps10 .ps-skip {")]
    assert len(base) == 1, "exactly one .ps10 .ps-skip base rule"
    rule = base[0]
    assert "min-height:var(--nx-control)" in rule, "44px control token missing on skip link"
    assert "display:inline-flex" in rule and "align-items:center" in rule, \
        "inline-flex display box missing on skip link"
    assert "#" not in rule, "raw hex in skip rule"
    # Focus offscreen/show behaviour preserved (revealed by :focus top shift).
    assert "top:-100px" in rule
    assert ".ps10 .ps-skip:focus {top:var(--nx-space-4)}" in segment
    # Accessible href against the existing rendered DOM (read-only renderer).
    server = (ROOT / "src/nexus/management/server.py").read_text(encoding="utf-8")
    assert '<a href="#ps10Main" class="ps-skip">' in server
    assert 'id="ps10Main" tabindex="-1"' in server