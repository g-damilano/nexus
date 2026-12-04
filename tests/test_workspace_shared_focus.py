"""One scoped scroll-margin addition; historical whole-CSS bytes stay pinned."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RULE = ".nx :is(#editor,#library) :is(button,input,select,textarea,summary,[tabindex]) {scroll-margin-block:var(--nx-space-2)}\n"
STYLE = (ROOT / "src/nexus/management/static/style.css").read_text(encoding="utf-8")


def normalize_shared_clearance(style):
    assert style.count(RULE) == 1, "Missing or changed scoped native-clearance rule"
    old = style.replace(RULE, "", 1)
    prior = json.loads((ROOT / "docs/web-control-centre/evidence/workspace-economy-v1/package-candidate4.json").read_bytes())
    assert sha256(old.encode()).hexdigest() == prior["package_sha256"]["nexus/management/static/style.css"]
    return old


def test_only_literal_clearance_differs_no_layout_dimension_or_theme_change():
    normalize_shared_clearance(STYLE)


@pytest.mark.parametrize("bad", [
    "",
    RULE.replace(":is(#editor,#library) ", ""),
    RULE.replace("var(--nx-space-2)", "0"),
    RULE.replace("}", ";height:40px}"),
    RULE.replace("#editor,#library", "#editor,#library,#status"),
])
def test_removed_global_zero_layout_or_status_widened_rule_rejected(bad):
    with pytest.raises(AssertionError):
        normalize_shared_clearance(STYLE.replace(RULE, bad, 1))


def test_scope_matches_existing_native_workspace_targets_and_canonical_ring():
    from tests.test_management_workspace import structure
    _, ids = structure()
    assert ids["editor"][0] == ids["library"][0] == "section"
    for name in ("editor-import", "editor-library", "save", "library-close", "library-overview"):
        assert ids[name][0] == "button"
    assert ids["endpoint-search"][0] == ids["port"][0] == "input"
    assert ids["endpoints"][1]["tabindex"] == "0"
    assert ids["editor-review"][1]["tabindex"] == "-1"
    tokens = (ROOT / "src/nexus/management/static/tokens.css").read_text(encoding="utf-8")
    components = (ROOT / "src/nexus/management/static/components.css").read_text(encoding="utf-8")
    assert "--nx-space-2: 8px" in tokens
    assert "outline:3px solid var(--nx-focus);outline-offset:3px" in components
