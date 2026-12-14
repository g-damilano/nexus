"""Option B display-scope contract: the service collection is ONE display unit.

Structural pins only (markup shape, region containment, preserved semantics,
mirror equality). Behaviour (hidden-state transitions, focus safety, removed/
ambiguous selection) is pinned by the VM harness:
docs/web-control-centre/option-b-scope-harness-20261214.js.
"""
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
             "link", "meta", "param", "source", "track", "wbr"}


class ElementRecord:
    __slots__ = ("tag", "attrs", "ancestors", "text")

    def __init__(self, tag, attrs, ancestors):
        self.tag = tag
        self.attrs = dict(attrs)
        self.ancestors = ancestors  # tuple of ancestor ids, outermost first
        self.text = ""


class DocumentParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # list of (tag, id, ElementRecord)
        self.by_id = {}          # id -> ElementRecord (first occurrence)
        self.duplicate_ids = []
        self._buffer = None

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        element_id = attr_map.get("id", "")
        record = ElementRecord(tag, attr_map,
                               tuple(i for (_, i, _) in self.stack if i))
        if element_id:
            if element_id in self.by_id:
                self.duplicate_ids.append(element_id)
            else:
                self.by_id[element_id] = record
        if tag not in VOID_TAGS:
            self.stack.append((tag, element_id, record))
        self._buffer = record

    def handle_startendtag(self, tag, attrs):
        attr_map = dict(attrs)
        element_id = attr_map.get("id", "")
        record = ElementRecord(tag, attr_map,
                               tuple(i for (_, i, _) in self.stack if i))
        if element_id:
            if element_id in self.by_id:
                self.duplicate_ids.append(element_id)
            else:
                self.by_id[element_id] = record

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            stacked_tag, _, _ = self.stack[index]
            if stacked_tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        if self._buffer is not None and self.stack:
            self._buffer.text += data


def parse_index():
    parser = DocumentParser()
    parser.feed((STATIC / "index.html").read_text(encoding="utf-8"))
    return parser


def _app():
    return (STATIC / "app.js").read_text(encoding="utf-8")


def _between(text, start, end):
    beginning = text.index(start) + len(start)
    return text[beginning:text.index(end, beginning)]


def test_collection_region_is_a_labelled_section_starting_hidden():
    doc = parse_index()
    record = doc.by_id.get("services-collection")
    assert record is not None, "services-collection region exists"
    assert record.tag == "section"
    assert record.attrs.get("aria-labelledby") == "services-collection-title"
    assert "hidden" in record.attrs, "region starts hidden; renderScopedService reveals it"
    title = doc.by_id.get("services-collection-title")
    assert title is not None and title.tag == "h2"
    assert "Your services" in title.text
    assert not doc.duplicate_ids, f"no duplicate ids: {doc.duplicate_ids}"


def test_collection_wraps_heading_controls_and_grid_as_one_unit():
    doc = parse_index()
    for child_id in ("services", "library-open", "add-service", "services-collection-title"):
        record = doc.by_id.get(child_id)
        assert record is not None, child_id
        assert "services-collection" in record.ancestors, \
            f"{child_id} must live inside the collection region"
    overview = doc.by_id["control-overview"]
    collection = doc.by_id["services-collection"]
    assert "control-overview" in collection.ancestors, \
        "collection region belongs to the control overview"
    scoped = doc.by_id["control-service"]
    assert "services-collection" not in scoped.ancestors, \
        "the scoped selected-service section stays outside the collection"


def test_collection_copy_distinguishes_installation_wide_from_scoped():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    # Settled truthful copy (bounded copy correction 2026-12-14): the collection
    # is NOT configured-only — it also contains runtime-only records the UI
    # labels "No saved desired service". Pin the exact truthful subtitle.
    assert (
        "Saved service configuration and retained runtime records for this "
        "installation. Select a service in the rail for its scoped context."
    ) in html
    app = _app()
    # The scoped view keeps its own installation-wide separation copy.
    assert "installation-wide facts and controls remain in the overview" in app


def test_collection_classes_exist_in_the_design_system_stylesheets():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    section = html[html.index('id="services-collection"'):]
    section = section[:section.index("</section>")]
    styles = (STATIC / "style.css").read_text(encoding="utf-8") + \
        (STATIC / "components.css").read_text(encoding="utf-8")
    classes = set()
    for match in re.finditer(r'class="([^"]+)"', section):
        classes.update(match.group(1).split())
    assert classes, "the new markup uses existing design-system classes"
    for name in classes:
        assert f".{name}" in styles, f"undefined class .{name} in the collection region"


def test_region_hidden_tracks_selection_inside_render_scoped_service():
    app = _app()
    region = '  $("services-collection").hidden = workspaceSelection !== null;'
    assert app.count(region) == 1, "exactly one region-hidden binding, reusing workspaceSelection"
    scoped = _between(app, "function renderScopedService(", "\nfunction restoreEditorOrigin(")
    assert region.strip() in scoped, "the binding lives in renderScopedService"
    # Preserved grid semantics: the grid's own hidden flag stays Boolean(selected)
    # (existing hidden-grid semantics used by the editor focus restore).
    assert app.count('$("services").hidden = Boolean(selected);') == 1
    assert '$("services").hidden = Boolean(selected);' in scoped


def test_library_close_never_focuses_a_display_hidden_collection_button():
    app = _app()
    closing = _between(app, "function closeLibrary(", "\n// Option B")
    assert "else if (workspaceSelection)" in closing
    scoped_focus = closing.index('$("control-service-title").focus()')
    library_focus = closing.index('$("library-open").focus()')
    assert scoped_focus < library_focus, \
        "with a selection active the scoped title is focused instead of library-open"


def test_edited_assets_are_byte_equal_to_the_nexus_mirror():
    for name in ("index.html", "app.js"):
        source_hash = hashlib.sha256((STATIC / name).read_bytes()).hexdigest()
        mirror_hash = hashlib.sha256((MIRROR / name).read_bytes()).hexdigest()
        assert source_hash == mirror_hash, f"{name} mirror drifted"