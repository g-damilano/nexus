"""Provider catalog update evaluation UI slice 10 (2026-12-20): static-file
shape contracts for the candidate-catalog evaluation sub-panel wired into the
VPN services section, following the tests/test_provider_custom_injection_ui.py
and tests/test_provider_transport_wiring.py precedent.

Static-file shape only: no browser, render, keyboard, 200% or human
acceptance is claimed or implied here, and installed-app replay remains
pending. The functional route contract is proven separately by
tests/test_provider_catalog_update_route.py (slice 9); this file pins the UI
seam that consumes it - markup placement and attributes inside
#provider-catalog, app.js wiring (file.arrayBuffer read, 32 KiB-chunk base64
conversion, the single CSRF POST site with the exact one-field body, the
fixed reason and refusal maps, the text-node-only report render), the
sign-out reset custody, mirror byte equality, frozen-segment custody, the
untouched style.css/server.py custody pins and the bundled-catalog integrity.
Evaluation only: applying a catalog update remains a custody act (a reviewed
commit); no live server contact, no network, no subprocess.
"""
import hashlib
import re
from pathlib import Path

from nexus.providers.catalog import catalog
from tests.test_provider_transport_wiring import FROZEN_BLOCKS, _frozen_block

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "nexus" / "management" / "static"
MIRROR = ROOT / "nexus" / "management" / "static"
HTML = (SRC / "index.html").read_text(encoding="utf-8")
APP = (SRC / "app.js").read_text(encoding="utf-8")

SECTION_ID = "provider-catalog-update"
POST_SITE = 'api("/api/provider-catalog-update", "POST"'

# The app.js slice-10 implementation block: from its implementation comment
# (inserted right after the consent listener registration and before the
# slice-7 comment) to the slice-7 comment that follows its listener
# registrations. The two-line anchor is unique to the implementation block;
# the state-variable comment near the top shares only its first line.
BLOCK10_START = ("// Provider catalog update evaluation slice 10: candidate-catalog evaluation\n"
                 "// sub-panel inside the VPN services section")
BLOCK10_END = "// Provider custom injection slice 7: in-memory pre-qualification sub-panel.\n"
BLOCK10 = APP[APP.index(BLOCK10_START):APP.index(BLOCK10_END, APP.index(BLOCK10_START))]

# Every fixed nonsecret 400 reason the slice-9 route can emit, plus the fixed
# 503 catalog reason. The UI map must cover all of them.
FIXED_REASONS = [
    "content_encoding_not_supported",
    "candidate_too_large",
    "invalid_request_body",
    "invalid_base64",
    "invalid_catalog_update_fields",
    "provider_catalog_unavailable",
]
# The report-level fixed refusal enum from the slice-8 evaluation seam.
FIXED_REFUSALS = ["candidate_unreadable", "candidate_invalid", "version_not_newer"]

# Existing design-system classes only: no style.css edit in this slice.
EXISTING_CLASSES = {
    "nx-stack", "nx-muted", "nx-field", "nx-input", "nx-row", "nx-btn", "nx-note",
}

# Custody pins measured at slice 10 pre-edit (both trees identical, and equal
# to the committed HEAD blobs which this slice does not touch): style.css git
# blob 302fa06ea4fd7b1b36cab91ecc93c983c93db873 in src and mirror.
STYLE_SHA256 = "4c2e119f96999405e1153903ec1f25731aa7bb486eaca4f5b61562f01b0769e8"
SHIPPED_VERSION = "2026.12.20.1"
SHIPPED_IDS = ["pia", "protonvpn", "nordvpn", "ivpn", "windscribe", "airvpn", "mullvad"]


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _section_html():
    start = HTML.index(f'<section id="{SECTION_ID}"')
    depth, index = 0, start
    while index < len(HTML):
        open_at = HTML.find("<section", index)
        close_at = HTML.find("</section>", index)
        if close_at == -1:
            raise AssertionError("unbalanced section markup")
        if open_at != -1 and open_at < close_at:
            depth += 1
            index = open_at + 1
        else:
            depth -= 1
            index = close_at + len("</section>")
            if depth == 0:
                return HTML[start:index]
    raise AssertionError("unbalanced section markup")


# ---------------------------------------------------------------- markup shape


def test_section_exists_with_the_settled_id_and_labelledby():
    section = _section_html()
    assert section.startswith(
        f'<section id="{SECTION_ID}" class="nx-stack" '
        f'aria-labelledby="{SECTION_ID}-title">')
    assert f'<h4 id="{SECTION_ID}-title">Catalog update evaluation</h4>' in section


def test_section_carries_the_exact_child_controls_with_their_settled_attributes():
    section = _section_html()
    assert ('<div class="nx-field"><label for="provider-catalog-update-file">'
            'Candidate catalog (.json)</label><input id="provider-catalog-update-file" '
            'class="nx-input" type="file" accept=".json,application/json" disabled></div>') in section
    assert ('<div class="nx-row"><button id="provider-catalog-update-submit" '
            'class="nx-btn" type="button" disabled>Evaluate candidate</button></div>') in section
    assert ('<p id="provider-catalog-update-result" class="nx-note" role="status" '
            'aria-live="polite" hidden></p>') in section


def test_section_is_nested_inside_the_catalog_after_custom_injection():
    catalog_at = HTML.index('<section id="provider-catalog"')
    injection_at = HTML.index('id="provider-custom-injection"')
    section_at = HTML.index(f'<section id="{SECTION_ID}"')
    assert catalog_at < injection_at < section_at, \
        "the evaluation sub-panel must live inside #provider-catalog, after the " \
        "custom-injection sub-panel"
    section = _section_html()
    assert section.endswith("</section>")
    # The catalog section's own close follows the new sub-panel's close.
    catalog_close = HTML.index("</section>", section_at + len(section))
    assert catalog_close > section_at + len(section)
    assert catalog_close < HTML.index('<section id="editor"')


def test_new_section_uses_existing_classes_only_and_starts_fully_disabled():
    section = _section_html()
    for token in re.findall(r'class="([^"]+)"', section):
        for name in token.split():
            assert name in EXISTING_CLASSES, \
                f"the new section must reuse existing classes only: {name}"
    assert "disabled" in section  # every control starts disabled (input + button)
    controls = re.findall(r"<(?:input|button)[^>]*>", section)
    assert len(controls) == 2 and all("disabled" in control for control in controls)
    # No form, no fetch/download surface, no links, no .ovpn or .json byte claims.
    assert "<form" not in section and "<a" not in section and "href=" not in section


def test_new_markup_region_is_pure_ascii():
    assert all(ord(ch) < 128 for ch in _section_html())


# ---------------------------------------------------------------- app.js wiring


def test_handler_exists_with_the_slice7_guard_and_pending_fence_pattern():
    assert "async function evaluateProviderCatalogUpdate(" in BLOCK10
    assert "if (busy || !session || initialisationMode || providerCatalogUpdatePending) return;" in BLOCK10
    assert 'providerCatalogUpdatePending = true;' in BLOCK10
    assert 'providerCatalogUpdatePending = false;' in BLOCK10
    # The shared-session capability fence guards read, encode and response.
    assert BLOCK10.count("capability !== session") >= 4


def test_read_path_uses_array_buffer_and_chunked_base64_conversion():
    assert "const buffer = await file.arrayBuffer();" in BLOCK10
    assert "const bytes = new Uint8Array(buffer);" in BLOCK10
    assert "for (let offset = 0; offset < bytes.length; offset += 32768) {" in BLOCK10
    assert "binary += String.fromCharCode(...bytes.subarray(offset, offset + 32768));" in BLOCK10
    assert "btoa(binary)" in BLOCK10
    # No FileReader and no data-URL prefix handling in this slice's read path.
    assert "FileReader" not in BLOCK10 and "readAsDataURL" not in BLOCK10


def test_single_post_site_with_the_exact_one_field_body_through_the_csrf_api_path():
    assert BLOCK10.count(POST_SITE) == 1, \
        "the evaluation route must have exactly one POST site"
    assert '{candidate: btoa(binary)}' in BLOCK10, \
        "the body must be exactly {\"candidate\": <base64 str>}"
    # The handler uses the shared api() helper, which is the single site that
    # attaches the X-Nexus-CSRF header (and the session header) to every
    # mutation - the same custody path the slice-3/6/7 POSTs use.
    api_region = APP[APP.index("async function api("):APP.index("function showMode(")]
    assert '"X-Nexus-CSRF": csrf' in api_region


def test_error_handling_mirrors_the_slice7_fetch_contract():
    # 401 rides the existing session fence (the api() helper signs out; the
    # handler returns without echoing); every other failure renders fixed text
    # from the fixed reason map, never server error text.
    assert "if (error.status === 401) return;" in BLOCK10
    assert "result.textContent = providerCatalogUpdateReasonText(error);" in BLOCK10
    assert "error.message" not in BLOCK10 and "error.stack" not in BLOCK10
    for reason in FIXED_REASONS:
        assert f"{reason}:" in BLOCK10, f"fixed reason map missing {reason}"
    assert "Object.prototype.hasOwnProperty.call(providerCatalogUpdateReasons, error.reason)" in BLOCK10


def test_report_render_is_text_node_only_and_covers_the_fixed_report_enum():
    assert "function renderProviderCatalogUpdateReport(value, result) {" in BLOCK10
    assert "result.replaceChildren();" in BLOCK10
    assert "document.createTextNode(lines[index])" in BLOCK10
    assert "createElement(\"br\")" in BLOCK10
    # No HTML parse of server text anywhere in the new block, and no
    # assignment to the result's innerHTML (the whole-file innerHTML ban is
    # pinned by the v10 providers census).
    assert "innerHTML" not in BLOCK10
    assert 'provider-catalog-update-result").innerHTML' not in APP
    # The candidate file's content, name and size are never rendered.
    assert "file.name" not in BLOCK10 and "file.size" not in BLOCK10
    # Report-level fixed refusal enum rendered only from the fixed map.
    for refusal in FIXED_REFUSALS:
        assert f"{refusal}:" in BLOCK10, f"refusal map missing {refusal}"
    assert "providerCatalogUpdateRefusalText(value.refusal_reason)" in BLOCK10
    # The eight fixed report fields all feed the render.
    for field in ("accepted", "current_version", "candidate_version", "added",
                  "removed", "changed", "distribution_changes", "refusal_reason"):
        assert f"value.{field}" in BLOCK10


def test_response_validation_checks_the_exact_eight_field_shape():
    for expected in (
        'typeof value.accepted !== "boolean"',
        'typeof value.current_version !== "string"',
        'value.candidate_version === null || typeof value.candidate_version === "string"',
        "!Array.isArray(value.added) || !Array.isArray(value.removed)",
        "!Array.isArray(value.changed) || !Array.isArray(value.distribution_changes)",
        'value.refusal_reason === null || typeof value.refusal_reason === "string"',
        "Catalog update evidence is unavailable.",
    ):
        assert expected in BLOCK10, f"response validation missing: {expected}"


def test_submit_gating_change_and_click_listeners_are_wired_exactly_once():
    assert '$("provider-catalog-update-file").addEventListener("change", providerCatalogUpdateState);' in APP
    assert '$("provider-catalog-update-submit").addEventListener("click", evaluateProviderCatalogUpdate);' in APP
    assert APP.count('addEventListener("change", providerCatalogUpdateState)') == 1
    assert APP.count('addEventListener("click", evaluateProviderCatalogUpdate)') == 1
    # The gating expression mirrors the custom-injection state gate.
    assert ('$("provider-catalog-update-submit").disabled = busy || providerCatalogUpdatePending || !session\n'
            '    || initialisationMode || $("provider-catalog-update-file").files.length === 0;') in BLOCK10


def test_init_gates_the_file_control_on_catalog_availability_and_session():
    assert "function initProviderCatalogUpdate(services) {" in BLOCK10
    assert "file.disabled = !(Array.isArray(services) && services.length > 0) || !session;" in BLOCK10
    # Wired into the openProviders catalog-load chain after the slice-7 init.
    assert ("initProviderCustomInjection(services); initProviderCatalogUpdate(services);"
            in APP)


def test_signout_reset_clears_every_new_element_state():
    reset = APP.index('$("provider-transport-record").disabled = true;')
    select_reset = APP.index('$("provider-select").value = "";', reset)
    segment = APP[reset:select_reset]
    for expected in (
        "providerCatalogUpdatePending = false;",
        '$("provider-catalog-update-file").value = "";',
        '$("provider-catalog-update-file").disabled = true;',
        '$("provider-catalog-update-submit").disabled = true;',
        '$("provider-catalog-update-result").textContent = "";',
        '$("provider-catalog-update-result").hidden = true;',
    ):
        assert expected in segment, f"sign-out reset missing: {expected}"


def test_new_app_js_region_carries_no_live_or_credential_content():
    live_address = "192.168." + "1.16"
    assert live_address not in BLOCK10
    assert ("-----" + "BEGIN") not in BLOCK10
    assert not re.search(r"(?:password|passwd|secret)\s*[:=]\s*[\"'][^\"']{6,}[\"']", BLOCK10)


# ---------------------------------------------------------------- custody


def test_static_assets_remain_byte_equal_to_root_mirror():
    for name in ("index.html", "app.js"):
        assert (SRC / name).read_bytes() == (MIRROR / name).read_bytes(), name


def test_style_css_is_untouched_and_mirror_equal():
    for path in (SRC / "style.css", MIRROR / "style.css"):
        assert _sha256(path) == STYLE_SHA256, f"{path} drifted in this slice"


def test_server_py_is_untouched_and_mirror_equal():
    src_server = ROOT / "src" / "nexus" / "management" / "server.py"
    mirror_server = ROOT / "nexus" / "management" / "server.py"
    assert src_server.read_bytes() == mirror_server.read_bytes()


def test_frozen_segments_are_byte_unchanged():
    for name, expected in sorted(FROZEN_BLOCKS.items()):
        assert hashlib.sha256(_frozen_block(APP, name).encode()).hexdigest() == expected, \
            f"frozen segment {name} drifted"


def test_bundled_catalog_is_intact():
    value = catalog(ROOT / "src" / "nexus" / "providers")
    assert value["catalog_version"] == SHIPPED_VERSION
    assert [row["id"] for row in value["services"]] == SHIPPED_IDS
    assert len(value["services"]) == 7