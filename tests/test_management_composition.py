"""Stage02 structural preservation checks; installed behavior is replayed separately."""
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import re

import pytest


STATIC = Path(__file__).resolve().parents[1] / "src/nexus/management/static"


@pytest.mark.parametrize(("name", "expected"), [
    ("servicePresentations", "9d0c314b2cc36ee601aa6d58946cfb064527c8c1e1548f352ff11582bad393c1"),
    ("controlBlocker", "e87ab7132570d82a56b3aa4ced3833d0cd72b9bf9d1181c1a918fe1fa9326978"),
    ("requestControl", "72c3de18bb46cc9880b6e3eab363cd6f1a821cffe95897c9565f051bc9319fb0"),
])
def test_stage02_preserves_baseline_authority_function(name, expected):
    # Policy pin from 2745eeb5 raw-LF source, not a substitute behavior oracle.
    # eventBound is inside the unchanged servicePresentations function.
    text = (STATIC / "app.js").read_text(encoding="utf-8")
    start = re.search(r"^(?:async )?function " + name + r"\(", text, re.M)
    following = re.search(r"^(?:async )?function ", text[start.end():], re.M)
    section = text[start.start():start.end() + following.start()]
    assert hashlib.sha256(section.encode()).hexdigest() == expected


class Elements(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.stack, self.ids, self.texts = [], {}, []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, "Existing controls must not be cloned"
            self.ids[attrs["id"]] = (tag, attrs, tuple(self.stack))
        if tag not in {"input", "meta", "link", "use", "hr", "br"}:
            self.stack.append((tag, attrs.get("id")))

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()

    def handle_data(self, data):
        self.texts.append((data.strip(), tuple(self.stack)))


def test_conceptual_guidance_is_advanced_only_not_normal_context():
    elements = Elements((STATIC / "index.html").read_text(encoding="utf-8"))
    guidance = "Saved intent, runtime lifecycle and service availability are separate evidence."
    matches = [parents for text, parents in elements.texts if text == guidance]
    assert len(matches) == 1
    assert ("section", "advanced-panel") in matches[0]
    assert "hidden" in elements.ids["advanced-panel"][1]
    # Login/expiry messages must stay outside the hidden authorized workspace.
    assert ("div", "workspace") not in elements.ids["message"][2]
    # These actions stay shared by Control and Service status.
    for action in ["refresh", "logout"]:
        assert ("div", "workspace") in elements.ids[action][2]
        assert ("section", "control") not in elements.ids[action][2]
        assert ("section", "status") not in elements.ids[action][2]


@pytest.mark.parametrize("form", ["account-form", "import-form"])
def test_library_uses_existing_single_forms_in_closed_native_disclosure(form):
    ids = Elements((STATIC / "index.html").read_text(encoding="utf-8")).ids
    assert ids["library-tasks"][0] == "details"
    assert "open" not in ids["library-tasks"][1]
    assert ("details", "library-tasks") in ids[form][2]
    assert ("div", "workspace") in ids[form][2]
    assert ("details", "library-tasks") not in ids["services"][2]


@pytest.mark.parametrize("asset", ["app.js", "index.html", "style.css"])
def test_stage02_keeps_root_mirror_exact(asset):
    root = STATIC.parents[3]
    assert (STATIC / asset).read_bytes() == (root / "nexus/management/static" / asset).read_bytes()
