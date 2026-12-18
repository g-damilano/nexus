"""SL-5a (2026-12-18): governed Simple/Expert disclosure contract — static source
contracts only, following the tests/test_provider_setup.py SL-3 precedent (lines
362-446). This slice partially advances O-GUIDE-4 (provider-settings-obligations-map-
20261209.md:162-164, :241-245); full O-GUIDE-4 closure is NOT claimed here.

Scope: the existing persistent Advanced disclosure (#advanced + #advanced-toggle,
localStorage["nexus.management.advanced"], advancedPreference()/showAdvanced(),
renderAdvanced()) IS the governed Expert presentation preference. Simple remains
the default Control overview. No new storage keys, no gating-logic change, no new
api() call sites, no permission changes, no style.css edits; app.js is unchanged
by this slice. The behavioural replay lives in
docs/web-control-centre/sl5a-disclosure-harness-20261218.js.
"""
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "nexus" / "management" / "static"
MIRROR = ROOT / "nexus" / "management" / "static"

# The SL-5a framing note added inside #advanced-panel (index.html). Pinned as
# exact copy so later slices cannot silently dilute the contract clauses.
FRAMING_NOTE = (
    '<p class="nx-muted">Expert view reveals detailed service health, the saved '
    "revision ledger, the bounded runtime retry log and runtime lifecycle controls. "
    "It grants no additional privileges, does not change routing or permissions and "
    "is not the Admin/User authorization level. Normal controls remain available "
    "without it.</p>"
)
EXISTING_PRIVILEGE_SENTENCE = (
    "Explicit local display preference, not an additional privilege level."
)


def _sources():
    return ((SRC / "app.js").read_text(encoding="utf-8"),
            (SRC / "index.html").read_text(encoding="utf-8"))


class Elements(HTMLParser):
    """Same duplicate-id + parent-stack pattern as
    tests/test_management_composition.py:28-47."""

    def __init__(self, text):
        super().__init__()
        self.stack, self.ids, self.texts = [], {}, []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, "Duplicate id introduced by SL-5a"
            self.ids[attrs["id"]] = (tag, attrs, tuple(self.stack))
        if tag not in {"input", "meta", "link", "use", "hr", "br"}:
            self.stack.append((tag, attrs.get("id")))

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()

    def handle_data(self, data):
        self.texts.append((data.strip(), tuple(self.stack)))


def test_sl5_expert_framing_note_is_inside_the_advanced_panel():
    _, html = _sources()
    assert FRAMING_NOTE in html, "The SL-5a framing note must ship verbatim"
    elements = Elements(html)
    # The note is a single text node whose parent chain carries the advanced
    # panel — it is part of the disclosed Expert surface, never the overview.
    matches = [parents for text, parents in elements.texts
               if text.startswith("Expert view reveals detailed service health")]
    assert len(matches) == 1
    assert ("section", "advanced-panel") in matches[0]
    assert ("div", "control-overview") not in matches[0]
    # The pre-existing privilege sentence is untouched (additive slice).
    assert html.count(EXISTING_PRIVILEGE_SENTENCE) == 1
    assert "not an additional privilege level" in html


def test_sl5_advanced_panel_and_toggle_are_hidden_until_disclosed():
    _, html = _sources()
    elements = Elements(html)
    # (b) #advanced-panel stays hidden by default in the shipped markup; the
    # existing composition pin (test_management_composition.py:56) keeps its
    # guidance sentence, so both oracles must hold together.
    tag, attrs, parents = elements.ids["advanced-panel"]
    assert tag == "section"
    assert "hidden" in attrs
    # The #advanced-toggle control keeps its existing discoverable labeled
    # contract: a label wrapping the #advanced checkbox with visible text,
    # hidden only until openWorkspace() reveals it (no id/handler renamed).
    label_tag, label_attrs, label_parents = elements.ids["advanced-toggle"]
    assert label_tag == "label"
    assert "hidden" in label_attrs
    assert 'class="nx-check"' in html
    assert ('<label id="advanced-toggle" class="nx-check" hidden>'
            '<input id="advanced" type="checkbox">Advanced</label>') in html
    # aria-labelledby of the panel still resolves to the existing heading.
    assert attrs.get("aria-labelledby") == "advanced-title"


def test_sl5_expert_surfaces_stay_inside_disclosed_surfaces():
    _, html = _sources()
    elements = Elements(html)
    ids = elements.ids
    # The saved-revision ledger and the runtime retry log live inside the
    # hidden advanced panel, never in the normal Control-overview layout.
    for identity in ("advanced-services", "runtime-log"):
        parents = ids[identity][2]
        assert ("section", "advanced-panel") in parents, identity
        assert ("div", "control-overview") not in parents, identity
    # The diagnostic history tools live inside the separate Service status
    # view, behind their own closed <details> disclosure — again not in the
    # Control-overview layout.
    assert ids["history-tools"][0] == "details"
    assert "open" not in ids["history-tools"][1]
    assert ("section", "status") in ids["history-tools"][2]
    assert ("div", "control-overview") not in ids["history-tools"][2]


def test_sl5_normal_layout_keeps_no_raw_revision_ledger():
    app, html = _sources()
    # (d) Static normal layout: the control-overview markup region carries no
    # revision ledger or expert surface. The region runs from the overview
    # div's start to its close, which precedes the control-service section.
    start = html.index('<div id="control-overview"')
    end = html.index('<section id="control-service"', start)
    overview = html[start:end]
    for marker in ("revision", "Desired:", "recorded applied", "Runtime retry log",
                   'id="advanced-services"', 'id="runtime-log"', 'id="history-tools"'):
        assert marker not in overview, marker
    # The revision ledger copy is confined to renderAdvanced(), rendered only
    # into the hidden panel's #advanced-services ledger.
    ledger = app[app.index("function renderAdvanced() {"):]
    ledger = ledger[:ledger.index("\nconst RUNTIME_LOG_STAMP")]
    assert "Desired:" in ledger and "recorded applied:" in ledger
    assert ledger.count('$("advanced-services")') >= 3
    # Accepted existing state is pinned, not weakened: the service-card details
    # disclosure row and the technical history strip keep their exact revision
    # copy (both are existing accepted surfaces, unchanged by this slice).
    assert 'Desired revision: ${row.desired?.desired_revision ?? "none"}' in app
    assert '· saved revision ${item.desired_revision}' in app
    assert 'element("summary", "Service details")' in app


def test_sl5_disclosure_adds_no_new_storage_or_request_sites():
    app, _ = _sources()
    # One existing persistence site and key; no new localStorage keys and no
    # sessionStorage writes anywhere in the packaged source.
    assert app.count('localStorage.setItem("nexus.management.advanced"') == 1
    assert app.count('localStorage.getItem("nexus.management.advanced"') == 1
    assert "sessionStorage.setItem" not in app
    keys = set(re.findall(r"(?:localStorage|sessionStorage)\.(?:get|set|remove)Item\(\"([^\"]+)\"", app))
    assert keys == {"nexus.management.session", "nexus.management.advanced"}
    # No new api() call sites for the disclosure contract itself.
    assert app.count('api("/api/runtime-logs/query"') == 2


def test_sl5_changed_assets_are_mirror_equal():
    # (e) Mirror equality of the surfaces this slice may touch, verified on
    # worktree bytes here; git blob-hash equality is recorded in the receipt
    # (core.autocrlf normalizes line endings inside the blobs).
    for name in ("app.js", "index.html"):
        assert (SRC / name).read_bytes() == (MIRROR / name).read_bytes(), name