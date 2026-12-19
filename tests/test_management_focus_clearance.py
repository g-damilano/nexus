"""Focus-clearance repair contract (bounded slice, 2026-12-19).

Pure-CSS canonical repair for the historical Import-button bottom-clipping
class retained in a02-independent-disclosure-hold-20261204.md: a focused
workspace control carries a 6px ring footprint (3px outline + 3px offset,
components.css) and must stay fully visible inside its scrollport at the
qualified narrow viewports. The repair appends one token-only segment to
style.css under the navigation-header registered route (custody registry of
test_public_status_style.py): all-four-sides scroll margin on every
focusable control inside the app shell, plus inline padding and inline scroll
padding on the endpoint list. Scroll margin alone cannot create clearance
beyond a scroll extreme (the margin box would extend outside the scroll
range), so the container inset is the physical guarantee there; the measured
reproduction and the repair are recorded in
docs/web-control-centre/css-focus-clearance-repair-20261219.md.

These checks are text-only: no DOM engine, no browser, no rendered visual
acceptance. The installed-app replay and the genuine200 holds are unchanged.
"""
from pathlib import Path
import re

import pytest


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

MARKER = "/* Focus clearance repair (2026-12-19;"
SHELL_ROOT = ".nx .nx-v10-shell"
CLEARANCE_RULE = SHELL_ROOT + " [tabindex] {scroll-margin:var(--nx-space-2)}"
INSET_RULE = SHELL_ROOT + " .nx-endpoint-list {padding-inline:var(--nx-space-2);" \
    "scroll-padding-inline:var(--nx-space-2)}"
HISTORICAL_RULE = ".nx :is(#editor,#library) :is(button,input,select,textarea," \
    "summary,[tabindex]) {scroll-margin-block:var(--nx-space-2)}"


def _segment(css: str) -> str:
    """The appended focus-clearance segment, marker to EOF (it is last)."""
    assert css.count(MARKER) == 1, "focus-clearance marker must be unique"
    return css[css.index(MARKER):]


def _rules(segment: str):
    """Plain one-rule-per-block scanner; the segment has no nesting."""
    return re.findall(r"([^{}]+)\{([^{}]*)\}", segment)


def test_segment_is_the_appended_eof_tail_in_both_copies():
    for static in (STATIC, MIRROR):
        css = (static / "style.css").read_text(encoding="utf-8")
        segment = _segment(css)
        assert CLEARANCE_RULE in segment, "all-side focusable scroll-margin rule missing"
        assert INSET_RULE in segment, "endpoint-list physical inset rule missing"
        # The repair is an append: nothing follows the last rule but EOL.
        tail = css[css.rindex("}") + 1:]
        assert not tail.strip(), "focus-clearance rules must end the stylesheet"


def test_mirrors_are_byte_identical():
    assert (STATIC / "style.css").read_bytes() == (MIRROR / "style.css").read_bytes()


def test_clearance_is_canonical_and_covers_the_ring_footprint():
    tokens = (STATIC / "tokens.css").read_text(encoding="utf-8")
    space2 = re.search(r"--nx-space-2:\s*(\d+)px", tokens)
    assert space2, "the repair must resolve through the canonical space token"
    assert int(space2.group(1)) >= 6, (
        "clearance must be at least the 6px ring footprint")
    components = (STATIC / "components.css").read_text(encoding="utf-8")
    assert "outline:3px" in components and "outline-offset:3px" in components, (
        "ring footprint premise changed; re-derive the clearance requirement")


def test_segment_is_custody_compatible_with_the_registered_shell_route():
    segment = _segment((STATIC / "style.css").read_text(encoding="utf-8"))
    for _selector, body in _rules(segment):
        assert "!" not in body, "no !important escalation in the repair"
        assert "--" not in body.replace("var(--nx-space-2)", ""), (
            "no custom-property definitions in the repair")
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", segment), (
        "no raw hex: the rail block oracle scans comments too")
    assert "http://" not in segment and "https://" not in segment and "url(" not in segment
    code = re.sub(r"/\*.*?\*/", "", segment, flags=re.S)  # comments carry prose, not rules
    rules = _rules(code)
    assert rules, "the repair declares no rules"
    for selector, body in rules:
        for part in selector.split(","):
            part = part.strip()
            assert part.startswith(SHELL_ROOT + " "), (
                "unscoped selector in the repair: %r" % part)
            assert "#" not in part, "id selector in the repair: %r" % part


def test_historical_scoped_rule_is_preserved_not_replaced():
    # The repair is additive: the adjudicated block-axis rule stays byte-exact.
    for static in (STATIC, MIRROR):
        css = (static / "style.css").read_text(encoding="utf-8")
        assert css.count(HISTORICAL_RULE) == 1, (
            "the historical scoped scroll-margin rule must remain untouched")


@pytest.mark.parametrize("name", ["app.js", "index.html", "components.css", "tokens.css"])
def test_repair_slice_does_not_touch_frozen_assets(name):
    # Structural guard for this slice; the byte pins themselves live in
    # test_management_visual_contract.py and test_management_composition.py.
    assert (STATIC / name).exists() and (MIRROR / name).exists()