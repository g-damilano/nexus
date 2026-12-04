"""A02 exact presentation delta; historical protection pins remain unchanged."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/web-control-centre/evidence/workspace-economy-v1"
DELTA = json.loads((EVIDENCE / "approved-app-delta-v2.json").read_bytes())


def normalize_workspace_economy(text):
    # Preserve all old pins; remove only the newly authorized literal guard delta.
    from tests.test_workspace_disclosure_guard import normalize_disclosure_guard
    text = normalize_disclosure_guard(text)
    for row in DELTA["function_changes"]:
        assert text.count(row["after"]) == 1, "Missing or changed approved A02 presentation span"
        text = text.replace(row["after"], row["before"], 1)
    for added in DELTA["navigation_additions"]:
        assert text.count(added) == 1, "Missing or altered read-only native navigation"
        text = text.replace(added, "", 1)
    assert sha256(text.encode()).hexdigest() == DELTA["baseline_app_sha256"]
    return text


def test_only_two_approved_presentation_functions_differ_from_repaired_viewer():
    app = (ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    normalize_workspace_economy(app)
    assert {row["name"] for row in DELTA["function_changes"]} == {"renderLibraryTask", "renderEndpoints"}


@pytest.mark.parametrize("mutation", [
    ('if (query) scope.push(', 'if (true) scope.push('),
    ('if (selectedProblems.length) scope.push(', 'if (true) scope.push('),
    ('const owner = session;', 'const owner = null;'),
])
def test_irrelevant_counts_or_any_shared_api_change_cannot_pass_original_source_pins(mutation):
    app = (ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    assert mutation[0] in app
    with pytest.raises(AssertionError):
        normalize_workspace_economy(app.replace(*mutation, 1))


def test_scope_detail_and_native_review_link_do_not_clone_writer_or_overlay():
    from tests.test_management_workspace import structure
    root, ids = structure()
    assert any(tag == "details" for tag, _ in ids["selection-help"][2])
    assert ids["endpoints"][1]["tabindex"] == "0"
    assert ids["endpoints"][1]["role"] == "region"
    assert ids["editor-review"][1]["tabindex"] == "-1"
    assert ids["save"][1]["type"] == "submit"
    html = (root / "src/nexus/management/static/index.html").read_text(encoding="utf-8")
    assert ids["editor-review-open"][1]["type"] == "button"
    assert html.count('id="editor-review-open"') == 1
    style = (root / "src/nexus/management/static/style.css").read_text(encoding="utf-8")
    assert "max-height:min(24rem,40dvh);overflow:auto" in style
    assert "position:sticky" not in style and "position:fixed" not in style
