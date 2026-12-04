"""Stage03 source boundaries and counterexamples to exact-draft proof."""
from copy import deepcopy
from html.parser import HTMLParser
from pathlib import Path

import pytest

from scripts.management_workspace_browser import AUTH_PROOFS, auth_boundary_safe, unchanged_pair


PROOF = {"id": "service-one", "port": "19091", "members": ["east:alpha", "west:beta"],
         "revision": "synthetic-base-revision", "target": "service-one", "dirty": True}


def test_exact_authorized_draft_positive():
    assert unchanged_pair(PROOF, deepcopy(PROOF))


@pytest.mark.parametrize("field", tuple(PROOF))
def test_missing_proof_never_proves_continuity(field):
    missing = {k: v for k, v in PROOF.items() if k != field}
    assert not unchanged_pair(missing, deepcopy(missing))
    assert not unchanged_pair(PROOF, missing)


@pytest.mark.parametrize(("field", "replacement"), [
    ("id", "wrong-service"), ("port", "19092"), ("members", ["east:alpha"]),
    ("members", ["east:alpha", "west:beta", "east:other"]),
    ("revision", "new-revision"), ("target", "same-port-different-identity"),
    ("dirty", False),
])
def test_exact_target_fields_members_revision_not_interchangeable(field, replacement):
    changed = deepcopy(PROOF)
    changed[field] = replacement
    assert not unchanged_pair(PROOF, changed)


@pytest.mark.parametrize(("field", "replacement"), [
    ("id", None), ("id", ""), ("port", None), ("port", "0"), ("port", "65536"),
    ("revision", None), ("revision", ""), ("dirty", "true"),
    ("members", []), ("members", None), ("members", ["east:alpha", "east:alpha"]),
    ("members", [""]), ("target", ""),
])
def test_identical_but_invalid_samples_cannot_pass(field, replacement):
    malformed = deepcopy(PROOF)
    malformed[field] = replacement
    assert not unchanged_pair(malformed, deepcopy(malformed))


@pytest.mark.parametrize("sample", [None, {}, [], "", False])
def test_absent_samples_are_not_draft_evidence(sample):
    assert not unchanged_pair(sample, sample)


def test_auth_boundary_requires_all_actual_proofs():
    assert auth_boundary_safe(dict.fromkeys(AUTH_PROOFS, True))


@pytest.mark.parametrize("field", AUTH_PROOFS)
@pytest.mark.parametrize("replacement", [None, False, "true", 1])
def test_auth_boundary_missing_or_partial_proof_rejected(field, replacement):
    proof = dict.fromkeys(AUTH_PROOFS, True)
    proof[field] = replacement
    assert not auth_boundary_safe(proof)
    proof.pop(field)
    assert not auth_boundary_safe(proof)


class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.ids = [], {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, "Do not clone existing editor or task controls"
            self.ids[attrs["id"]] = (tag, attrs, tuple(self.stack))
        if tag not in {"input", "meta", "link", "hr", "br", "use"}:
            self.stack.append((tag, attrs.get("id")))

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()


def structure():
    root = Path(__file__).resolve().parents[1]
    parsed = Structure()
    parsed.feed((root / "src/nexus/management/static/index.html").read_text(encoding="utf-8"))
    return root, parsed.ids


def test_one_editor_form_not_inside_overview_or_library():
    _, ids = structure()
    assert ("section", "editor") in ids["service-form"][2]
    assert ("div", "control-overview") not in ids["service-form"][2]
    assert ("section", "library") not in ids["service-form"][2]
    assert ids["service-form"][0] == "form"
    assert ids["editor-back"][1]["type"] == "button"
    assert ids["save"][1]["type"] == "submit"


def test_resume_and_auth_messages_stay_in_correct_authority_scope():
    _, ids = structure()
    assert ("div", "workspace") in ids["resume-edit"][2]
    assert ("section", "control") not in ids["resume-edit"][2]
    assert ("div", "workspace") not in ids["message"][2]
    assert "hidden" in ids["draft-context"][1]


def test_single_submit_handler_and_field_enter_rule_preserve_button_keyboard():
    root, _ = structure()
    text = (root / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    from tests.test_workspace_disclosure_guard import normalize_disclosure_guard
    text = normalize_disclosure_guard(text)
    assert text.count('$("service-form").addEventListener("submit"') == 1
    assert 'event.key === "Enter" && event.target.tagName !== "BUTTON"' in text
    assert 'controlView !== "editor"' in text
    assert 'if (!draft) { $("save").disabled = true; return; }' in text


@pytest.mark.parametrize("asset", ["app.js", "index.html", "style.css"])
def test_workspace_canonical_root_mirror_equal(asset):
    root, _ = structure()
    assert (root / "src/nexus/management/static" / asset).read_bytes() == (
        root / "nexus/management/static" / asset).read_bytes()
