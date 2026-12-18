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
    # The nav-services handler focuses this heading (app.js: $("services-collection-title").focus());
    # it must be programmatically focusable WITHOUT becoming a normal tab stop.
    assert title.attrs.get("tabindex") == "-1"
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
    # Settled truthful copy (bounded copy correction 2026-12-14, refined
    # 2026-12-16 toolbar slice): the collection is NOT configured-only — it
    # also contains runtime-only records. Pin the exact truthful subtitle and
    # the search guidance the placeholder carries.
    assert (
        "Saved services and retained runtime records for this installation. "
        "Select a service name for details."
    ) in html
    assert 'placeholder="Name, port or exact endpoint ID"' in html
    app = _app()
    # The scoped view keeps its own installation-wide separation copy.
    assert "installation-wide facts and controls remain in the overview" in app


def test_workspace_shortcuts_is_a_native_details_wrap_of_the_object_rail():
    doc = parse_index()
    details = doc.by_id.get("workspace-shortcuts")
    summary = doc.by_id.get("shortcuts-toggle")
    rail = doc.by_id.get("object-rail")
    assert details is not None and details.tag == "details", \
        "the rail wrapper is a native details disclosure"
    assert "hidden" not in details.attrs, "details closed at rest"
    assert "open" not in details.attrs, "details closed at rest: no open attribute"
    assert summary is not None and summary.tag == "summary"
    assert summary.text == "Quick switch"
    assert "workspace-shortcuts" in summary.ancestors, \
        "the summary is the details wrapper's own disclosure child"
    assert rail is not None and rail.tag == "nav"
    assert "workspace-shortcuts" in rail.ancestors, \
        "the intact object rail lives inside the details wrapper"
    assert "workspace" in rail.ancestors, \
        "the wrapper stays inside the workspace region"


def test_collection_search_and_toolbar_ids_are_markup_ready():
    doc = parse_index()
    toolbar = doc.by_id.get("service-toolbar")
    columns = doc.by_id.get("service-columns")
    search = doc.by_id.get("service-search")
    clear = doc.by_id.get("service-search-clear")
    assert toolbar is not None, "service-toolbar id present on the search row"
    assert columns is not None, "service-columns id present on the grid header"
    assert search is not None and search.attrs.get("type") == "search"
    assert search.attrs.get("placeholder") == "Name, port or exact endpoint ID"
    assert search.attrs.get("aria-describedby") == "service-count", \
        "the count description association is retained"
    assert clear is not None and clear.tag == "button"
    assert clear.attrs.get("type") == "button"
    assert "hidden" in clear.attrs, "clear button starts hidden; wiring is separate"
    assert clear.text.strip() == "Clear search"
    # search and clear share the toolbar row; toolbar and columns sit in the
    # collection region (accessible label association below).
    assert "service-toolbar" in search.ancestors, "search input lives in the toolbar"
    assert "service-toolbar" in clear.ancestors, "clear button lives in the toolbar"
    assert "services-collection" in toolbar.ancestors, "toolbar lives in the collection"
    assert "services-collection" in columns.ancestors, "columns live in the collection"
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert '<label class="nx-v10-service-search-label" for="service-search">Search services</label>' in html, \
        "the visible label targets the search input"
    assert not doc.duplicate_ids, f"no duplicate ids: {doc.duplicate_ids}"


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


def test_region_hidden_tracks_destination_and_identity_conjunction():
    """Intentional V10 oracle update (coordinator-authorized, 2026-12-14).

    The pre-V10 predicate ("collection hidden iff workspaceSelection !== null")
    is REPLACED, not relaxed: the presentation destination is the visibility
    authority and the selection is the remembered identity. On the Control
    destination the collection and grid stay visible even while a key is
    remembered (possibly stale), so a remembered service can never hide the
    Control collection; the scoped selected-service body is a Services-
    destination surface only. The prior RED run of the old pin (1 failed,
    6 passed, exit 1) is preserved as
    evidence/v10-interface-slice1-20261214/scope-conflict-evidence.txt; this
    function is the authorized STRONGER conjunction oracle.
    """
    app = _app()
    scoped = _between(app, "function renderScopedService(", "\nfunction restoreEditorOrigin(")
    # Unique scopedView: derived exactly once from navDestination, never
    # rebound anywhere in the renderer or elsewhere in the app.
    declaration = 'const scopedView = navDestination === "services";'
    assert app.count(declaration) == 1, "exactly one scopedView derivation, from navDestination"
    assert declaration in scoped, "the derivation lives in the canonical renderer"
    assert scoped.count("scopedView =") == 1, "scopedView is never rebound inside the renderer"
    # Grid hidden is exactly the conjunction Boolean(selected) && scopedView:
    # the grid's own flag keeps the existing hidden-grid semantics used by the
    # editor focus restore, now gated by the destination.
    grid = '$("services").hidden = Boolean(selected) && scopedView;'
    assert app.count(grid) == 1, "exactly one grid-hidden binding"
    assert grid in scoped, "the grid binding lives in the canonical renderer"
    # Collection hidden is exactly the conjunction workspaceSelection !== null
    # && scopedView: one display unit, hidden only under the Services
    # destination while a selection is active.
    region = '  $("services-collection").hidden = workspaceSelection !== null && scopedView;'
    assert app.count(region) == 1, "exactly one region-hidden binding"
    assert region in scoped, "the region binding lives in the canonical renderer"
    # The destination guard hides the scoped section and clears its body
    # BEFORE the stale-removal branch, so the removal note is a
    # Services-destination surface only and the Control collection stays
    # visible with a stale remembered key.
    guard = scoped.index("if (!scopedView) {")
    removal = scoped.index("if (workspaceSelection && !selected) {")
    assert guard < removal, "the destination guard must precede the removal branch"
    guard_block = scoped[guard:removal]
    assert "section.hidden = true;" in guard_block, "the guard hides the scoped section"
    assert "body.replaceChildren();" in guard_block, "the guard clears the scoped body"
    # The renderer never assigns the selection: precise assignment detector
    # (a single '=' not followed by another '='), not a broad pattern.
    assert not re.search(r"workspaceSelection\s*=(?!=)", scoped), \
        "renderScopedService must not assign workspaceSelection"


def test_library_close_focuses_only_a_visible_surface():
    """Independent review #2 (REVIEW-REPORT-2.md, probe F): the old pin keyed
    the scoped-title focus on workspaceSelection ALONE and checked source order
    only, so it PASSED on the buggy code and enshrined the wrong premise (on
    the Control destination the scoped title is the display-hidden one and the
    collection library button is the visible one). This replacement asserts the
    restoreEditorOrigin visibility guard and the visible fallback ordering.
    The prior RED of the old pin against the fixed source (1 failed, 6 passed,
    exit 1, guard []) is preserved historically in
    evidence/v10-interface-slice1-20261214/scope-library-close-red.txt.
    """
    app = _app()
    closing = _between(app, "function closeLibrary(", "\n// Option B")
    # Scoped-heading focus requires BOTH the retained identity AND the scoped
    # section actually visible after renderWorkspace — never a display-hidden
    # node (the restoreEditorOrigin guard pattern).
    guard = 'else if (workspaceSelection && !$("control-service").hidden) {'
    assert closing.count(guard) == 1, "exactly one visibility-guarded scoped-focus branch"
    scoped_focus = closing.index('$("control-service-title").focus()')
    assert closing.index(guard) < scoped_focus, "the scoped focus sits inside the guarded branch"
    # The selection-alone premise is gone from the branch.
    assert "else if (workspaceSelection) {" not in closing, \
        "no selection-only focus branch remains"
    # Otherwise the visible collection library button is the fallback surface,
    # gated on actual usability (self hidden, container hidden, disabled); if
    # it is not usable the existing visible appbar control takes over — never
    # a hidden panel.
    assert 'const libraryButton = $("library-open");' in closing
    assert 'const usable = collection && !collection.hidden' in closing
    assert '&& !libraryButton.hidden && !libraryButton.disabled;' in closing
    assert '(usable ? libraryButton : $("refresh")).focus();' in closing
    library_tier = closing.index('(usable ? libraryButton : $("refresh"))')
    assert scoped_focus < library_tier, \
        "the guarded scoped focus precedes the library-open fallback"
    # The stale collection-hidden premise comment is corrected, the unguarded
    # library-open focus shape is gone, and exactly three focus targets remain:
    # the editor-origin fallback, the guarded scoped heading, and the usable
    # library-or-appbar fallback. No focus may reach a hidden panel.
    assert "is display-hidden while a" not in closing, \
        "the stale collection-hidden comment is corrected"
    assert '$("library-open").focus()' not in closing, \
        "the unguarded library-open focus shape is gone"
    assert closing.count(".focus()") == 3, \
        "no focus target beyond the three guarded surfaces"


def test_edited_assets_are_byte_equal_to_the_nexus_mirror():
    for name in ("index.html", "app.js"):
        source_hash = hashlib.sha256((STATIC / name).read_bytes()).hexdigest()
        mirror_hash = hashlib.sha256((MIRROR / name).read_bytes()).hexdigest()
        assert source_hash == mirror_hash, f"{name} mirror drifted"