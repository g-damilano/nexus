"""Pin the reviewed A02-only delta without importing the held viewer prototype."""
from hashlib import sha256
import json
from pathlib import Path

import pytest
from tests.test_management_batch_composition import inverse


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
PROOF = ROOT / "docs/web-control-centre/evidence/a02-integration-v1/projection.json"
PROOF_SHA256 = "2371d15438c2c473e28cdc1b8fd9bf108d288a9b743872202935061adffc1573"


def proof():
    data = PROOF.read_bytes()
    assert sha256(data).hexdigest() == PROOF_SHA256
    return json.loads(data)


def canonical(data):
    return data.replace(b"\r\n", b"\n")


def matches_projection(name, data):
    record = proof()["files"][name]
    data = canonical(data)
    # UI-I: undo only its frozen batch spans before the ORIGINAL A02 hash oracle.
    # The A02 record and every original expected hash/delta remain unchanged.
    if sha256(data).hexdigest() != record["projected_sha256"]:
        try:
            data = inverse(name, data)
        except ValueError:
            return False
    if sha256(data).hexdigest() != record["projected_sha256"]:
        return False
    text = data.decode("utf-8")
    for delta in record["deltas"]:
        if not delta["after"] or text.count(delta["after"]) != 1:
            return False
        text = text.replace(delta["after"], delta["before"], 1)
    return sha256(text.encode("utf-8")).hexdigest() == record["baseline_sha256"]


def test_projection_authority_and_parent_are_explicit():
    record = proof()
    assert record["owner_base"] == "a17a98878955d559cace9d6c516d1fabe74d7a3f"
    assert record["owner_product"] == "ba01a78bfc882ec6282d08186dbf515dddfc49e7"
    assert record["parent"] == "1618dff0dd35660fb909f977015e3cb0152ea0e9"
    assert {name: len(item["deltas"]) for name, item in record["files"].items()} == {
        "app.js": 8, "index.html": 5, "style.css": 1,
    }


@pytest.mark.parametrize("name", ["app.js", "index.html", "style.css"])
def test_only_reviewed_workspace_delta_is_projected(name):
    assert matches_projection(name, (STATIC / name).read_bytes())


@pytest.mark.parametrize("name", ["app.js", "index.html", "style.css"])
def test_changed_workspace_mirrors_are_byte_equal(name):
    assert (STATIC / name).read_bytes() == (ROOT / "nexus/management/static" / name).read_bytes()


@pytest.mark.parametrize("name,before,after", [
    ("app.js", "function restoreEndpointFocus(key, reveal = false)",
     "function restoreEndpointFocus(key, reveal = true)"),
    ("app.js", '["BUTTON", "SUMMARY"].includes(event.target.tagName)',
     '["BUTTON", "SUMMARY", "INPUT"].includes(event.target.tagName)'),
    ("app.js", "restoreEndpointFocus(libraryReturnFocus.selectionKey, true);",
     "restoreEndpointFocus(libraryReturnFocus.selectionKey);"),
    ("style.css", ".nx :is(#editor,#library)", ".nx :is(#editor,#library,#status)"),
    ("style.css", ".nx-endpoint-list {max-height:min(24rem,40dvh)",
     ".nx-endpoint-list {max-height:min(10rem,40dvh)"),
    ("index.html", 'id="editor-review-open" class="nx-btn" type="button"',
     'id="editor-review-open" class="nx-btn" type="submit"'),
])
def test_projection_rejects_undeclared_or_unsafe_deltas(name, before, after):
    data = canonical((STATIC / name).read_bytes()).decode("utf-8")
    assert data.count(before) == 1
    assert not matches_projection(name, data.replace(before, after, 1).encode("utf-8"))


def test_held_viewer_and_startup_changes_are_not_imported():
    app = canonical((STATIC / "app.js").read_bytes()).decode("utf-8")
    assert "const managementEvents =" not in app
    assert "function readManagementEvents(" not in app
    assert "const restoreOwner =" not in app
    assert proof()["files"]["app.js"]["baseline_sha256"] == (
        "9b6f36272ac79b241b5f323f67c86fb45c9f670eaf70f42b4ffe8b400836040c"
    )
