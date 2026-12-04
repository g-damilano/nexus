"""Only explicit Close opts into native reveal; old raw app pins remain exact."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHANGES = [
    ("function restoreEndpointFocus(key, reveal = false) {",
     "function restoreEndpointFocus(key) {"),
    ('  if (node && !node.disabled && node.getClientRects().length) node.focus({preventScroll: !reveal});\n'
     '  else $("endpoint-search").focus({preventScroll: !reveal});',
     '  if (node && !node.disabled && node.getClientRects().length) node.focus({preventScroll: true});\n'
     '  else $("endpoint-search").focus({preventScroll: true});'),
    ("restoreEndpointFocus(libraryReturnFocus.selectionKey, true);",
     "restoreEndpointFocus(libraryReturnFocus.selectionKey);"),
]


def normalize_context_return(text):
    for new, old in CHANGES:
        assert text.count(new) == 1, "Missing or changed explicit-return focus span"
        text = text.replace(new, old, 1)
    prior = json.loads((ROOT / "docs/web-control-centre/evidence/workspace-economy-v1/package-candidate5.json").read_bytes())
    assert sha256(text.encode()).hexdigest() == prior["package_sha256"]["nexus/management/static/app.js"]
    return text


def test_only_three_declared_focus_spans_change_candidate5_app():
    normalize_context_return((ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8"))


@pytest.mark.parametrize("before,after", [
    ("reveal = false", "reveal = true"),
    ("restoreEndpointFocus(focusKey);", "restoreEndpointFocus(focusKey, true);"),
    ("restoreEndpointFocus(key);", "restoreEndpointFocus(key, true);"),
    ('!key || busy || !draft || !session || mode !== "control" || controlView !== "editor"',
     '!key || !draft || !session || mode !== "control" || controlView !== "editor"'),
    ("item.dataset.selectionKey === key", "true"),
    ("node.focus({preventScroll: !reveal})", "node.focus({preventScroll: false})"),
    ('$("endpoint-search").focus({preventScroll: !reveal})', '$("endpoint-search").focus({preventScroll: false})'),
])
def test_default_allcaller_busy_identity_or_no_scroll_regressions_rejected(before, after):
    app = (ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    assert before in app
    with pytest.raises(AssertionError):
        normalize_context_return(app.replace(before, after, 1))


def test_only_explicit_context_return_reveals_ordinary_callers_keep_default():
    app = (ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    normalize_context_return(app)
    assert app.count("restoreEndpointFocus(libraryReturnFocus.selectionKey, true);") == 1
    assert app.count("restoreEndpointFocus(focusKey);") == 1
    assert app.count("restoreEndpointFocus(key);") == 1
    assert 'if (!key || busy || !draft || !session || mode !== "control" || controlView !== "editor") return;' in app
