"""Provider custom injection UI slice 7 (2026-12-20): static source contracts
for the in-memory pre-qualification sub-panel wired into the VPN services
section, following the tests/test_provider_transport_wiring.py and
tests/test_inventory_review_ui_contract.py precedent.

Source/evaluator controls only: no browser, render, keyboard, 200% or human
acceptance is claimed or implied here, and installed-app replay remains
pending. The functional route contract is proven separately by
tests/test_provider_custom_injection.py (slice 6); this file pins the UI seam
that consumes it — markup placement and attributes, app.js wiring (select
population from catalog identities, FileReader base64 read with data-URL
prefix stripped, the client-side 128 KiB pre-check, the single POST site with
the exact two-field body, the fixed reason map, the honest-text render
branches), sign-out reset custody, mirror byte equality and frozen-segment
custody. Memory-only: no storage keys, no persistence, no profile-byte echo.
"""
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "nexus" / "management" / "static"
MIRROR = ROOT / "nexus" / "management" / "static"
HTML = (SRC / "index.html").read_text(encoding="utf-8")
APP = (SRC / "app.js").read_text(encoding="utf-8")

# The app.js sub-panel block: from the slice-7 implementation comment (the one
# that follows the consent listener registration, distinct from the state
# comment near the top of the file) to the renderer that immediately follows
# the sub-panel's listener registrations.
BLOCK_START = ("// Provider custom injection slice 7: in-memory pre-qualification sub-panel.\n"
               "// The catalog load populates the service select (catalog identities only;")
BLOCK = APP[APP.index(BLOCK_START):APP.index("function renderProviderList() {")]

SECTION_ID = "provider-custom-injection"
POST_SITE = 'api("/api/provider-custom-injection", "POST"'

# Every fixed nonsecret reason the route can emit (slice-6 server tests + the
# fixed 503 catalog reason). The UI map must cover all of them.
FIXED_REASONS = [
    "profile_too_large",
    "unsupported_encoding",
    "unsupported_control_character",
    "unsupported_directive_encoding",
    "unsupported_escape_syntax",
    "unsupported_quoting",
    "unsafe_directive",
    "unsupported_arguments",
    "unsupported_device",
    "unsupported_protocol",
    "unsupported_remote",
    "unsupported_dependency_syntax",
    "duplicate_credential_directive",
    "empty_inline_block",
    "unsupported_inline_syntax",
    "unterminated_inline_block",
    "unsupported_directive",
    "required_client_directive_missing",
    "certificate_key_pair_incomplete",
    "inline_credential_unsupported",
    "credential_type_mismatch",
    "unknown_provider",
    "invalid_base64",
    "invalid_request_body",
    "invalid_custom_injection_fields",
    "content_encoding_not_supported",
    "provider_catalog_unavailable",
]

# Existing design-system classes only: no style.css edit in this slice.
EXISTING_CLASSES = {
    "nx-stack", "nx-muted", "nx-field", "nx-input", "nx-row", "nx-btn", "nx-note",
}


class SectionParser(HTMLParser):
    """Collect the tags of the custom-injection section with its attributes."""

    def __init__(self):
        super().__init__()
        self.tags = []
        self._depth = 0
        self._capture = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section" and attrs.get("id") == SECTION_ID:
            self._capture = True
            self._depth = 0
        if self._capture:
            self.tags.append((tag, attrs))
            if tag == "section":
                self._depth += 1

    def handle_endtag(self, tag):
        if self._capture and tag == "section":
            self._depth -= 1
            if self._depth == 0:
                self._capture = False


def section_tags():
    parser = SectionParser()
    parser.feed(HTML)
    assert parser.tags, "the custom-injection section is missing from index.html"
    return parser.tags


# ---------------------------------------------------------------- placement

def test_section_lands_inside_provider_catalog_after_the_consent_sub_panel():
    catalog = HTML.index('<section id="provider-catalog"')
    consent = HTML.index('<section id="provider-transport-consent"')
    injection = HTML.index(f'<section id="{SECTION_ID}"')
    editor = HTML.index('<section id="editor"')
    assert catalog < consent < injection < editor
    # The section's own closing tag precedes the editor section: it is the last
    # child of the providers pane's catalog section.
    assert HTML.index("</section>", HTML.index('id="provider-custom-injection-result"')) < editor


def test_section_carries_the_settled_markup_contract():
    tags = section_tags()
    by_id = {attrs["id"]: (tag, attrs) for tag, attrs in tags if "id" in attrs}
    assert by_id[SECTION_ID] == (
        "section",
        {"id": SECTION_ID, "class": "nx-stack",
         "aria-labelledby": f"{SECTION_ID}-title"},
    )
    assert by_id[f"{SECTION_ID}-title"] == ("h4", {"id": f"{SECTION_ID}-title"})
    select = by_id[f"{SECTION_ID}-service"]
    assert select[0] == "select"
    assert select[1]["aria-label"] == "VPN service"
    assert "disabled" in select[1]
    file_input = by_id[f"{SECTION_ID}-file"]
    assert file_input[0] == "input"
    assert file_input[1]["type"] == "file"
    assert file_input[1]["accept"] == ".ovpn"
    assert "multiple" not in file_input[1]
    assert "disabled" in file_input[1]
    submit = by_id[f"{SECTION_ID}-submit"]
    assert submit[0] == "button"
    assert submit[1]["type"] == "button"
    assert "disabled" in submit[1]
    result = by_id[f"{SECTION_ID}-result"]
    assert result[0] == "p"
    assert result[1]["role"] == "status"
    assert result[1]["aria-live"] == "polite"
    assert "hidden" in result[1]
    credential = by_id[f"{SECTION_ID}-credential"]
    assert credential[0] == "p"
    assert credential[1]["class"] == "nx-muted"


def test_section_uses_only_existing_design_system_classes():
    for _tag, attrs in section_tags():
        for token in attrs.get("class", "").split():
            assert token in EXISTING_CLASSES, f"new class introduced: {token}"


# ---------------------------------------------------------------- app.js wiring

def test_init_is_chained_after_the_catalog_load_with_the_consent_read():
    assert ("loadProviderCatalog().then((services) => { "
            "loadProviderTransportConsent(services); "
            "initProviderCustomInjection(services); });") in APP


def test_select_is_populated_only_from_catalog_identities():
    assert "function initProviderCustomInjection(services)" in BLOCK
    assert "providerCustomInjectionServices = Array.isArray(services) ? services : null;" in BLOCK
    assert "option.value = row.id;" in BLOCK
    assert "option.textContent = row.name;" in BLOCK
    # Catalog-unavailable state stays disabled and truthful; nothing is retried.
    assert "select.disabled = true;" in BLOCK
    assert ("VPN service catalog unavailable — pre-qualification unavailable. "
            "Nothing was retried.") in BLOCK


def test_credential_hint_reuses_the_existing_catalog_label_map():
    assert "providerCatalogLabel(providerCatalogCredentialLabels, row.credential_type)" in BLOCK
    # No copied label map: the existing map is the single source.
    assert "username_password:" not in BLOCK


def test_file_is_read_in_memory_as_base64_with_the_prefix_stripped():
    assert "reader.readAsDataURL(file)" in BLOCK
    assert 'String(reader.result).replace(/^data:[^;]*;base64,/, "")' in BLOCK
    # Memory-only custody: no storage, no fetch/XHR, no innerHTML in the block.
    for forbidden in ("localStorage", "sessionStorage", "fetch(", "XMLHttpRequest", "innerHTML"):
        assert forbidden not in BLOCK


def test_client_side_128kib_precheck_runs_before_any_request():
    assert "if (file.size > 131072) {" in BLOCK
    assert "File is larger than the 128 KiB limit; it was not checked." in BLOCK
    # The oversized file is never read and never sent: the pre-check returns
    # before the FileReader read and before the single POST site.
    assert BLOCK.index("file.size > 131072") < BLOCK.index("reader.readAsDataURL(file)")
    assert BLOCK.index("file.size > 131072") < BLOCK.index(POST_SITE)


def test_exactly_one_post_site_with_the_exact_two_field_body():
    assert APP.count(POST_SITE) == 1
    assert BLOCK.count(", \"POST\"") == 1
    assert "{provider_id: providerId, profile: encoded}" in BLOCK
    # No other provider route gains a call site in this block.
    assert "api(\"/api/provider-setup" not in BLOCK
    assert "api(\"/api/provider-transport" not in BLOCK
    assert "api(\"/api/provider-catalog" not in BLOCK


def test_submit_guards_busy_session_initialisation_and_pending():
    assert ("if (busy || !session || initialisationMode || providerCustomInjectionPending) return;"
            in BLOCK)
    # The 401 early return mirrors the consent pattern; the session fence does
    # the sign-out, and a superseded session never renders a late result.
    assert "if (error.status === 401) return;" in BLOCK
    assert "if (capability !== session) return;" in BLOCK


def test_reason_map_covers_every_fixed_route_reason_and_falls_back_honestly():
    keys = re.findall(r"^  ([a-z0-9_]+): \"", BLOCK, re.M)
    assert set(FIXED_REASONS) <= set(keys), (
        f"missing fixed reasons: {sorted(set(FIXED_REASONS) - set(keys))}")
    assert "Object.prototype.hasOwnProperty.call(providerCustomInjectionReasons, error.reason)" in BLOCK
    assert '"The profile was not pre-qualified."' in BLOCK


def test_response_validation_requires_the_exact_eight_field_projection():
    for field in ("provider_id", "catalog_version", "sha256", "static_valid",
                  "credential_requirement", "credential_type", "credential_type_match",
                  "reason"):
        assert f"value.{field}" in BLOCK, f"response field {field} is not validated"
    assert "typeof value.static_valid !== \"boolean\"" in BLOCK
    assert "typeof value.credential_type_match !== \"boolean\"" in BLOCK
    assert "value.reason === null || typeof value.reason === \"string\"" in BLOCK


def test_render_uses_honest_fixed_text_only():
    # valid + match, valid + mismatch and invalid each render fixed text; the
    # result is only ever written via textContent (pinned innerHTML-free above
    # and by the v10 providers census).
    assert ("\"Pre-qualified: the profile passed the static check for \" + name" in BLOCK
            or "\"Pre-qualified: the profile passed the static check for \"\n        + name" in BLOCK)
    assert ("does not match this service's account type. Nothing was installed or stored."
            in BLOCK)
    assert "providerCustomInjectionReasonText(\n        {reason: typeof value.reason === \"string\" ? value.reason : \"\"})" in BLOCK
    assert "result.textContent =" in BLOCK
    assert "result.innerHTML" not in BLOCK and "innerHTML" not in BLOCK


# ---------------------------------------------------------------- custody

def test_signout_reset_clears_every_sub_panel_state_in_order():
    reset = APP.index('$("provider-transport-record").disabled = true;')
    select_reset = APP.index('$("provider-select").value = "";', reset)
    segment = APP[reset:select_reset]
    for expected in (
        "providerCustomInjectionServices = null;",
        "providerCustomInjectionPending = false;",
        '$("provider-custom-injection-service").replaceChildren();',
        '$("provider-custom-injection-service").disabled = true;',
        '$("provider-custom-injection-credential").textContent = "";',
        '$("provider-custom-injection-file").value = "";',
        '$("provider-custom-injection-file").disabled = true;',
        '$("provider-custom-injection-submit").disabled = true;',
        '$("provider-custom-injection-result").textContent = "";',
        '$("provider-custom-injection-result").hidden = true;',
    ):
        assert expected in segment, f"sign-out reset missing: {expected}"


def test_static_assets_remain_byte_equal_to_root_mirror():
    for name in ("index.html", "app.js"):
        assert (SRC / name).read_bytes() == (MIRROR / name).read_bytes(), name


def test_frozen_segments_and_the_provider_renderer_boundary_are_intact():
    # The slice-7 block ends before renderProviderList() and contains none of
    # the frozen authority functions (their byte pins live in
    # tests/test_management_composition.py).
    assert BLOCK.endswith('$("provider-custom-injection-submit").addEventListener("click", submitProviderCustomInjection);\n')
    for frozen in ("servicePresentations", "controlBlocker", "requestControl"):
        assert f"function {frozen}(" not in BLOCK
        assert APP.count(f"function {frozen}(") == 1
    # The three sub-panel listeners are registered exactly once each.
    for listener in ('$("provider-custom-injection-file").addEventListener("change"',
                     '$("provider-custom-injection-service").addEventListener("change"',
                     '$("provider-custom-injection-submit").addEventListener("click"'):
        assert APP.count(listener) == 1


def test_new_region_introduces_no_non_ascii_beyond_existing_consent_usage():
    # The new HTML section is pure ASCII; the new app.js block only reuses the
    # em dash already present in the consent sub-panel's honest copy
    # ("VPN service catalog unavailable — consent selection unavailable.").
    # No other encoding surprises ship with this slice.
    html_region = HTML[HTML.index(f'<section id="{SECTION_ID}"'):
                       HTML.index("</section>", HTML.index('id="provider-custom-injection-result"'))]
    assert all(ord(ch) < 128 for ch in html_region)
    assert "VPN service catalog unavailable — consent selection unavailable." in APP
    for ch in set(BLOCK):
        assert ord(ch) < 128 or ch == "—"
