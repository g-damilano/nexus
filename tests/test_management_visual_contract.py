"""Static adoption contracts only, NOT browser/visual/accessibility qualification.

The parent owns rendered replay, keyboard, zoom, contrast and responsive checks.
These tests protect canonical source custody and intentional integration seams.
"""
from hashlib import sha1
from html.parser import HTMLParser
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import pytest


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
CANONICAL = ROOT / "docs/web-control-centre/design-system"
BLOBS = {
    "tokens.css": "b6857fdc7da4acc1f7a28007498404b3883b61ca",
    "components.css": "cca6ffe49cbe588c63f1f9bdebcd7811e2f0d882",
    "nexus-mark.svg": "04ff014c96e38e0fcf5948eb193d769849ffb54a",
    "icons.svg": "9986cd8c5fd1d7c21e398ba4992d4a22f019848c",
}


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.ids = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if "id" in attrs:
            assert attrs["id"] not in self.ids, f"Duplicate id: {attrs['id']}"
            self.ids[attrs["id"]] = (tag, attrs)


def document():
    result = Document()
    result.feed((STATIC / "index.html").read_text(encoding="utf-8"))
    return result


@pytest.mark.parametrize("name,expected", BLOBS.items())
def test_canonical_assets_exact_bytes_and_pinned_git_text_blob(name, expected):
    content = (STATIC / name).read_bytes()
    assert content == (CANONICAL / name).read_bytes()
    # Git text identity is portable across LF and Windows CRLF checkouts.
    normalized = content.replace(b"\r\n", b"\n")
    assert sha1(b"blob " + str(len(normalized)).encode() + b"\0" + normalized).hexdigest() == expected


def test_all_static_assets_have_exact_root_mirrors():
    assets = {path.name for path in STATIC.iterdir() if path.is_file()}
    assert assets == {"index.html", "app.js", "style.css", *BLOBS}
    for name in assets:
        assert (STATIC / name).read_bytes() == (ROOT / "nexus/management/static" / name).read_bytes()


def test_actual_shell_reuses_components_brand_and_sprite_without_reference_data():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    doc = document()
    assert ("body", {"class": "nx"}) in doc.tags
    styles = [attrs["href"] for tag, attrs in doc.tags if tag == "link" and attrs.get("rel") == "stylesheet"]
    assert styles == ["/components.css", "/style.css"]
    assert any(tag == "img" and attrs.get("src") == "/nexus-mark.svg" for tag, attrs in doc.tags)
    assert ("nav", {"id": "mode-nav", "class": "nx-mode", "aria-label": "Management views", "hidden": None}) in doc.tags
    assert doc.ids["control-tab"][1]["aria-current"] == "page"
    assert doc.ids["status-tab"][1]["href"] == "#status"
    assert "nx-reference" not in html
    assert "reference.html" not in html
    for fictional in ("United Kingdom", "Automatic routing", "localhost:8000", "28 days", "20:04:01"):
        assert fictional not in html
    sprite = ET.fromstring((STATIC / "icons.svg").read_bytes())
    symbols = {node.attrib["id"] for node in sprite}
    for tag, attrs in doc.tags:
        if tag == "use":
            assert attrs["href"].removeprefix("/icons.svg#") in symbols
        if tag == "svg":
            assert attrs["aria-hidden"] == "true"
            assert attrs["focusable"] == "false"


def test_explicit_icon_link_targets_existing_public_static_asset():
    """L48 check 9 / L45 §3.4: without an icon link the browser implicitly requests
    /favicon.ico, and the session gate (server.py's public allowlist) rejects it
    with 401 before login. An explicit icon link to an existing public ASSET
    suppresses that request. Static markup contract only — not a claim of browser
    re-verification."""
    doc = document()
    icons = [attrs for tag, attrs in doc.tags if tag == "link" and attrs.get("rel") == "icon"]
    assert len(icons) == 1
    assert icons[0]["href"] == "/nexus-mark.svg"
    name = icons[0]["href"].removeprefix("/")
    assert (STATIC / name).is_file()  # Exists as a deliverable static asset.
    server = (ROOT / "src/nexus/management/server.py").read_text(encoding="utf-8")
    assert f'"{name}": "image/svg+xml"' in server  # Member of the ASSETS public allowlist.


def test_static_form_and_navigation_accessibility_structure_not_browser_claim():
    doc = document()
    ids = set(doc.ids)
    for tag, attrs in doc.tags:
        if tag == "label" and "for" in attrs:
            assert attrs["for"] in ids
        for relation in ("aria-labelledby", "aria-describedby"):
            assert set(attrs.get(relation, "").split()) <= ids
        if tag == "input":
            assert attrs.get("type") != "hidden"  # No secret-bearing form state.
            if "pattern" in attrs:
                assert r"\-" in attrs["pattern"]  # Chromium HTML-pattern /v regression.
    assert doc.ids["token"][1]["type"] == "password"
    assert "name" not in doc.ids["token"][1]  # Native fallback cannot put token in URL.
    assert doc.ids["message"][1]["role"] == "status"
    assert doc.ids["endpoint-search"][1]["type"] == "search"
    # L48 check-6 deviation: skip link must land keyboard focus on the main region.
    skip = [attrs for tag, attrs in doc.tags if tag == "a" and attrs.get("class") == "nx-skip"]
    assert len(skip) == 1 and skip[0]["href"] == "#main"
    assert doc.ids["main"][0] == "main" and doc.ids["main"][1].get("tabindex") == "-1"
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert html.index("1 · Choose endpoints") < html.index("2 · Local listener") < html.index("3 · Review and save")


def test_style_is_composition_not_new_palette_and_retains_responsive_baseline():
    style = (STATIC / "style.css").read_text(encoding="utf-8")
    components = (STATIC / "components.css").read_text(encoding="utf-8")
    tokens = (STATIC / "tokens.css").read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", style)
    assert not re.search(r"--nx-[\w-]+\s*:", style)  # No token redefinition.
    assert '@import url("./tokens.css")' in components
    assert "--nx-control: 44px" in tokens
    assert "--nx-page-max: 1120px" in tokens
    assert "(max-width:720px)" in components
    assert "(max-width:720px)" in style
    assert "prefers-reduced-motion:reduce" in components
    assert "overflow-wrap:anywhere" in style
    assert "outline:3px solid var(--nx-focus)" in components
    assert "transition:none!important" in components


def test_client_source_auth_status_and_only_canonical_operation_endpoints():
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert '"X-Nexus-Session": session' in script
    assert '"X-Nexus-CSRF": csrf' in script
    assert 'credentials: "omit"' in script
    # Ordinary/legacy sign-in stays tab-scoped; persistence requires an explicit
    # choice in configured password mode, not unconditional localStorage.
    assert 'const remember = adminPasswordMode && $("remember-device").checked;' in script
    assert '(remember ? localStorage : sessionStorage)' in script
    assert '.setItem("nexus.management.session", session)' in script
    assert 'sessionStorage.removeItem("nexus.management.session")' in script
    assert 'localStorage.removeItem("nexus.management.session")' in script
    tag, attrs = document().ids["remember-device"]
    assert tag == "input" and attrs["type"] == "checkbox" and "checked" not in attrs
    assert 'localStorage.setItem("nexus.management.advanced"' in script
    assert 'api("/api/status")' in script
    assert "statusProjection.services" in script
    assert "History and incident coverage: not collected" in script
    assert 'state === "available" ? "nx-operational"' in script
    assert "nx-operational" not in html  # No static fabricated healthy state.
    assert "scheduleDiagnosticsExpiry" in script
    assert "nx-history" not in html  # No fictional timeline bins.
    assert "innerHTML" not in script  # Inventory/config text stays text.
    assert ".configured_address" in script
    assert "navigator.clipboard.writeText(address)" in script
    assert "Configured address only" in script
    assert not re.search(r"/api/(start|stop|reconnect|logs|import)", script)
    for tag, attrs in document().tags:
        if tag == "button":
            assert attrs.get("id") not in {"start", "stop", "reconnect", "import", "logs"}


def test_control_review_has_native_modal_structure_and_named_explicit_buttons():
    """Markup adoption, not proof of focus trapping or functional safety."""
    doc = document()
    tag, attrs = doc.ids["control-dialog"]
    assert tag == "dialog"
    assert attrs["aria-labelledby"] == "control-review-title"
    assert attrs["aria-describedby"] == "control-review-help"
    for identity in ("control-confirm", "control-cancel"):
        tag, attrs = doc.ids[identity]
        assert tag == "button" and attrs["type"] == "button"
    assert "control-review" in doc.ids
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'api("/api/service-control")' in script
    assert 'api("/api/service-control/plan", "POST", body)' in script
    assert 'api("/api/service-control/action", "POST", body)' in script
    assert "dataset.controlServiceId" in script
    assert "dataset.controlAction" in script


def test_settings_is_a_real_named_dialog_without_replacing_primary_modes():
    doc = document()
    tag, attrs = doc.ids["settings-open"]
    assert tag == "button" and attrs["aria-controls"] == "settings-dialog"
    assert attrs["aria-haspopup"] == "dialog" and "hidden" in attrs
    tag, attrs = doc.ids["settings-dialog"]
    assert tag == "dialog" and attrs["aria-labelledby"] == "settings-title"
    for identity in ("settings-import", "settings-accounts", "settings-close"):
        tag, attrs = doc.ids[identity]
        assert tag == "button" and attrs["type"] == "button"
    assert "control-tab" in doc.ids and "status-tab" in doc.ids
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'settingsLibrary("import")' in script
    assert 'settingsLibrary("accounts")' in script
    assert 'showMode(settingsReturnMode)' in script
    assert 'Automatic provider-specific retrieval is not available yet' in (STATIC / "index.html").read_text()


def test_provider_setup_is_named_gated_and_explicit_about_synthetic_scope():
    doc = document()
    assert doc.ids["provider-select"][0] == "select"
    assert "disabled" in doc.ids["provider-credential-fields"][1]
    assert doc.ids["provider-password"][1]["type"] == "password"
    assert doc.ids["provider-password"][1]["autocomplete"] == "off"
    for identity in ("provider-test", "provider-complete"):
        assert "disabled" in doc.ids[identity][1]
    script = (STATIC / "app.js").read_text()
    assert 'api("/api/provider-setup"' in script
    assert 'row.can_complete !== true' in script and 'row.can_test !== true' in script
    assert 'Simulation only: no real VPN login' in script
    assert 'view !== providerViewEpoch' in script
    assert '$("provider-credentials-form").reset()' in script


def test_draft_membership_is_explicit_and_not_derived_from_filtered_dom():
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "selected: new Set(service ? (service.endpoint_ids || []) : [])" in script
    assert "endpoint_ids: [...draft.selected]" in script
    assert "querySelectorAll('input[name=" not in script
    assert "locationBox.indeterminate =" in script
    assert "for (const item of valid)" in script
    assert "draft.selected.add(item.endpoint_id)" in script
    assert "draft.selected.delete(item.endpoint_id)" in script
    assert "Missing saved members" in script
    assert "draft.revision !== snapshot.revision" in script
    assert "expected_revision: draft.revision" in script
    assert 'if (error.status === 409) draft.stale = true' in script
    assert "Refresh never adds members" in (STATIC / "index.html").read_text(encoding="utf-8")
    assert "ports.add(Number(location.port" in script
    assert "while (names.has(" in script
    assert "while (port <= 65535 && ports.has(port))" in script
    assert "querySelectorAll(\"fieldset\")" in script
    assert "beforeunload" in script


def test_profile_import_is_separate_from_service_form_and_not_activation():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    assert document().ids["import-file"][1]["type"] == "file"
    assert document().ids["import-file"][1]["accept"] == ".ovpn"
    assert html.index('id="import-form"') > html.index('</form>', html.index('id="service-form"'))
    assert 'api("/api/profiles", "POST"' in script
    assert "content_base64: btoa(binary)" in script
    assert "file.size > 1024 * 1024" in script
    assert "Your service selection is unchanged" in script
    assert "Nothing was overwritten" in script
    assert "Account editing" in html


def test_import_recovery_distinguishes_unconfirmed_and_imported_intent():
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "Import was not confirmed. Sign in again and refresh inventory before retrying." in script
    assert "Sign in again and refresh evidence; do not repeat the import." in script
    assert "Inventory refreshed. Imported profiles remain unselected" in script
    close = script[script.index("function closeEditor("):script.index("function qualification(")]
    assert '$("return-to-selection").hidden = true' in close
