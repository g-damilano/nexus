"""Provider HTTP transport wiring slice 3 (per-provider URL mapping slice 4):
authenticated server seam, consent UI source contract, mirror equality,
purity and frozen-block custody.

Fully mocked and offline: the no-socket Requests harness drives the real
middleware over real request bytes; the transport session factory is never
exercised and no fetch path runs in any test (the offline audit guard blocks
zero events for this run). Synthetic credentials only; no live server contact.
"""
import asyncio
import hashlib
import json
import re
from pathlib import Path
from unittest.mock import patch

import pytest

from nexus.management import server as management_server
from nexus.management.server import SESSION_HEADER
from nexus.providers.acquisition import ARCHIVE_LIMIT, PROFILE_LIMIT
from nexus.providers.http_transport import HttpProviderTransport, OperatorConsentV1
from tests.test_management_service_control_http import PASSWORD, Requests


REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src" / "nexus" / "management"
MIRROR = REPO / "nexus" / "management"
STATIC = SRC / "static"
MIRROR_STATIC = MIRROR / "static"

CATALOG_ROOT = REPO / "src" / "nexus" / "providers"
CATALOG_JSON = CATALOG_ROOT / "catalog.json"
SHIPPED_IDS = ["pia", "protonvpn", "nordvpn", "ivpn", "windscribe", "airvpn", "mullvad"]
# mullvad's ovpn.source is empty (retired), so the catalog-derived allowlist
# carries exactly the six remaining official source hosts, lowercased.
SHIPPED_HOSTS = [
    "account.protonvpn.com", "airvpn.org", "my.nordaccount.com",
    "windscribe.com", "www.ivpn.net", "www.privateinternetaccess.com",
]
CAPS = {"profile_limit": PROFILE_LIMIT, "archive_limit": ARCHIVE_LIMIT}
CONSENT_PATH = "/api/provider-transport/consent"
STATUS_PATH = "/api/provider-transport"

# Frozen app.js blocks, pinned by this slice's pre-edit custody measurement
# (brace-matched function bodies). Any drift fails this slice's contract.
FROZEN_BLOCKS = {
    "servicePresentations":
        "53ec8eb44ebb43f3bd9fae2296549d758461a363d14cfa3770f194e469343c75",
    "controlBlocker":
        "08b6ebbc99439e832a45af39e4356dc280ece1848af7d83a7c184b182ec7bf89",
    "requestControl":
        "55a61586ed932d00e87580adc4819dcdb5f3245d0bef4566e330b83d1b0dde6a",
}


class TransportRequests(Requests):
    """Requests harness that also captures the Management instance."""

    def __init__(self, state, **kwargs):
        self.manager = None
        real = management_server.Management

        def factory(*args, **kw):
            self.manager = real(*args, **kw)
            return self.manager

        with patch.object(management_server, "Management", factory):
            super().__init__(state, **kwargs)


def _frozen_block(app_text, name):
    """Brace-matched top-level function body, pinned from the ``function``
    keyword (the pre-edit custody measurement starts there even for async
    declarations, so the pin excludes the ``async `` prefix)."""
    start = re.search(r"function " + name + r"\(", app_text).start()
    depth = 0
    opened = False
    for index in range(app_text.index("{", start), len(app_text)):
        if app_text[index] == "{":
            depth += 1
            opened = True
        elif app_text[index] == "}":
            depth -= 1
            if opened and depth == 0:
                return app_text[start:index + 1]
    raise AssertionError(f"frozen block {name} is not closed")


# ---------------------------------------------------------------- routes


def test_routes_registered_with_exact_methods(tmp_path):
    browser = TransportRequests(_configured(tmp_path))
    paths = sorted({resource._path for resource in browser.app.router.resources()
                    if hasattr(resource, "_path")  # static resources only;
                    # this slice registers static routes, and the 405 checks
                    # below prove method enforcement on the live router.
                    and "provider-transport" in resource._path})
    # The slice adds exactly these two routes, nothing more.
    assert paths == sorted({STATUS_PATH, CONSENT_PATH})

    async def scenario():
        await browser.login()
        # Method enforcement: each path answers only its registered method
        # (protect runs before routing, so this needs a session).
        assert (await browser.request("POST", STATUS_PATH)).status == 405
        assert (await browser.request("GET", CONSENT_PATH)).status == 405
    asyncio.run(scenario())


def _configured(path):
    from nexus.management.bootstrap import prepare_state
    return prepare_state(path)


def test_status_route_requires_session(tmp_path):
    browser = TransportRequests(_configured(tmp_path))

    async def scenario():
        anonymous = await browser.request("GET", STATUS_PATH)
        assert anonymous.status == 401
        await browser.login()
        forged = await browser.request("GET", STATUS_PATH,
                                       headers={SESSION_HEADER: "forged"})
        assert forged.status == 401
    asyncio.run(scenario())


def test_consent_route_requires_session_and_csrf(tmp_path):
    browser = TransportRequests(_configured(tmp_path))

    async def scenario():
        body = {"operator_confirmed": True, "allowed_provider_ids": ["pia"]}
        anonymous = await browser.request("POST", CONSENT_PATH, body)
        assert anonymous.status == 401
        await browser.login()
        forged_session = await browser.request("POST", CONSENT_PATH, body,
                                               headers={SESSION_HEADER: "forged"})
        assert forged_session.status == 401
        forged_csrf = await browser.request("POST", CONSENT_PATH, body,
                                            headers={"X-Nexus-CSRF": "wrong"})
        assert forged_csrf.status == 403
        cross_origin = await browser.request("POST", CONSENT_PATH, body,
                                             headers={"Origin": "https://attacker.invalid"})
        assert cross_origin.status == 403
    asyncio.run(scenario())


# ---------------------------------------------------------------- status


def test_status_initial_state_is_empty_read_only_and_stable(tmp_path):
    browser = TransportRequests(_configured(tmp_path))
    before = browser.manager.state.config_path.read_bytes()
    before_catalog = CATALOG_JSON.read_bytes()

    async def scenario():
        await browser.login()
        first = await browser.request("GET", STATUS_PATH)
        assert first.status == 200
        assert json.loads(first.text) == {
            "wired": True, "fetch_enabled": False, "consent": None,
            "allowed_hosts": [], "caps": CAPS,
        }
        second = await browser.request("GET", STATUS_PATH)
        assert second.text == first.text
        assert first.headers["Cache-Control"] == "no-store"
        assert browser.manager.provider_transports == {}
        assert browser.manager.provider_transport_consent is None
    asyncio.run(scenario())
    assert browser.manager.state.config_path.read_bytes() == before
    assert CATALOG_JSON.read_bytes() == before_catalog


def test_status_reports_stored_consent_after_record(tmp_path):
    browser = TransportRequests(_configured(tmp_path))

    async def scenario():
        await browser.login()
        recorded = await browser.request(
            "POST", CONSENT_PATH,
            {"operator_confirmed": True, "allowed_provider_ids": ["pia", "protonvpn"]})
        assert recorded.status == 200
        status = await browser.request("GET", STATUS_PATH)
        assert status.status == 200
        payload = json.loads(status.text)
        assert payload["wired"] is True
        assert payload["fetch_enabled"] is False
        assert payload["consent"] == {
            "operator_confirmed": True,
            "allowed_provider_ids": ["pia", "protonvpn"],
        }
        assert payload["allowed_hosts"] == SHIPPED_HOSTS
        assert payload["caps"] == CAPS
    asyncio.run(scenario())


def test_status_with_stored_consent_but_unreadable_catalog_is_fixed_503(tmp_path, monkeypatch):
    browser = TransportRequests(_configured(tmp_path))
    monkeypatch.setattr(management_server, "PROVIDER_CATALOG_ROOT", tmp_path / "nowhere")

    async def scenario():
        await browser.login()
        # Consent cannot be recorded without the catalog either; simulate a
        # record made while the catalog existed by injecting the state.
        browser.manager.provider_transport_consent = OperatorConsentV1(True, ("pia",))
        response = await browser.request("GET", STATUS_PATH)
        assert response.status == 503
        assert json.loads(response.text) == {
            "error": "Provider catalog unavailable.",
            "reason": "provider_catalog_unavailable",
        }
    asyncio.run(scenario())


# ---------------------------------------------------------------- consent


CONSENT_REJECTIONS = [
    ({"operator_confirmed": True, "allowed_provider_ids": ["nope"]}, "unknown_provider"),
    ({"operator_confirmed": True, "allowed_provider_ids": ["PIA"]}, "unknown_provider"),
    ({"operator_confirmed": True, "allowed_provider_ids": ["mullvad"]},
     "provider_source_unavailable"),
    ({"operator_confirmed": True, "allowed_provider_ids": ["pia", "mullvad"]},
     "provider_source_unavailable"),
    ({"operator_confirmed": False, "allowed_provider_ids": ["pia"]},
     "operator_confirmation_required"),
    ({"operator_confirmed": 1, "allowed_provider_ids": ["pia"]},
     "operator_confirmation_required"),
    ({"operator_confirmed": True, "allowed_provider_ids": []}, "invalid_consent_fields"),
    ({"operator_confirmed": True, "allowed_provider_ids": "pia"}, "invalid_consent_fields"),
    ({"operator_confirmed": True, "allowed_provider_ids": ["pia", "pia"]},
     "invalid_consent_fields"),
    ({"operator_confirmed": True, "allowed_provider_ids": [1]}, "invalid_consent_fields"),
    ({"operator_confirmed": True, "allowed_provider_ids": [True]}, "invalid_consent_fields"),
    ({"operator_confirmed": True, "allowed_provider_ids": [""]}, "invalid_consent_fields"),
    ({"operator_confirmed": True}, "invalid_consent_fields"),
    ({"allowed_provider_ids": ["pia"]}, "invalid_consent_fields"),
    ({"operator_confirmed": True, "allowed_provider_ids": ["pia"], "extra": 1},
     "invalid_consent_fields"),
    ({}, "invalid_consent_fields"),
]


@pytest.mark.parametrize("body,reason", CONSENT_REJECTIONS)
def test_consent_rejections_are_fixed_and_record_nothing(tmp_path, body, reason):
    browser = TransportRequests(_configured(tmp_path))

    async def scenario():
        await browser.login()
        with patch.object(HttpProviderTransport, "_fetch") as fetch:
            response = await browser.request("POST", CONSENT_PATH, body)
        assert response.status == 400
        assert json.loads(response.text) == {
            "error": "Provider transport consent rejected.", "reason": reason,
        }
        fetch.assert_not_called()
        assert browser.manager.provider_transports == {}
        assert browser.manager.provider_transport_consent is None
        status = await browser.request("GET", STATUS_PATH)
        assert json.loads(status.text)["consent"] is None
        assert json.loads(status.text)["allowed_hosts"] == []
    asyncio.run(scenario())


def test_consent_success_constructs_stores_and_returns_sanitized_state(tmp_path):
    browser = TransportRequests(_configured(tmp_path))
    before_config = browser.manager.state.config_path.read_bytes()
    before_catalog = CATALOG_JSON.read_bytes()

    async def scenario():
        await browser.login()
        with patch.object(HttpProviderTransport, "_fetch") as fetch:
            response = await browser.request(
                "POST", CONSENT_PATH,
                {"operator_confirmed": True,
                 "allowed_provider_ids": ["pia", "protonvpn", "nordvpn", "ivpn",
                                          "windscribe", "airvpn"]})
        assert response.status == 200
        payload = json.loads(response.text)
        assert payload == {
            "ok": True,
            "allowed_provider_ids": ["pia", "protonvpn", "nordvpn", "ivpn",
                                     "windscribe", "airvpn"],
            "allowed_hosts": SHIPPED_HOSTS,
            "caps": CAPS,
        }
        # No URL, credential, password material or body echo in the response.
        assert "https://" not in response.text and "source" not in response.text
        # One transport per allowed provider was constructed and stored in
        # memory for this process, keyed by exactly the allowed ids.
        transports = browser.manager.provider_transports
        assert set(transports) == {"pia", "protonvpn", "nordvpn", "ivpn",
                                   "windscribe", "airvpn"}
        assert all(type(t) is HttpProviderTransport for t in transports.values())
        consent = browser.manager.provider_transport_consent
        assert type(consent) is OperatorConsentV1
        assert consent.operator_confirmed is True
        assert consent.allowed_provider_ids == (
            "pia", "protonvpn", "nordvpn", "ivpn", "windscribe", "airvpn")
        # No fetch path ran: the session factory was never exercised.
        fetch.assert_not_called()
    asyncio.run(scenario())
    assert browser.manager.state.config_path.read_bytes() == before_config
    assert CATALOG_JSON.read_bytes() == before_catalog


def test_consent_maps_each_provider_to_its_own_catalog_source_url(tmp_path):
    """Slice 4: one transport per allowed provider, each bound to its OWN
    catalog ``ovpn.source`` URL (slice 3 used a single placeholder URL for
    all providers). The URLs are the catalog's official page/directory
    pointers, not verified direct artifact endpoints. No fetch authority is
    created or exercised by the mapping."""
    browser = TransportRequests(_configured(tmp_path))
    catalog = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    expected = {row["id"]: row["ovpn"]["source"] for row in catalog["services"]}
    allowed = ["pia", "protonvpn", "nordvpn", "ivpn", "windscribe", "airvpn"]

    async def scenario():
        await browser.login()
        with patch.object(HttpProviderTransport, "_fetch") as fetch:
            response = await browser.request(
                "POST", CONSENT_PATH,
                {"operator_confirmed": True, "allowed_provider_ids": allowed})
        assert response.status == 200
        transports = browser.manager.provider_transports
        # Exactly one transport per allowed provider, keyed by provider id.
        assert set(transports) == set(allowed)
        for pid, transport in transports.items():
            # Each transport carries its OWN provider's catalog source URL
            # as both sample and release URL (unchanged slice-2 interface).
            assert transport._sample_url == expected[pid]
            assert transport._release_url == expected[pid]
        # The per-provider mapping gives six distinct URLs here (no shared
        # placeholder); mullvad is absent because its source is unusable.
        assert len({transport._sample_url for transport in transports.values()}) \
            == len(allowed)
        # No fetch authority is created or exercised by the mapping.
        fetch.assert_not_called()
    asyncio.run(scenario())


def test_consent_is_process_local_and_replaced_by_a_new_record(tmp_path):
    browser = TransportRequests(_configured(tmp_path))

    async def scenario():
        await browser.login()
        first = await browser.request(
            "POST", CONSENT_PATH,
            {"operator_confirmed": True, "allowed_provider_ids": ["pia"]})
        assert first.status == 200
        second = await browser.request(
            "POST", CONSENT_PATH,
            {"operator_confirmed": True, "allowed_provider_ids": ["ivpn"]})
        assert second.status == 200
        status = await browser.request("GET", STATUS_PATH)
        payload = json.loads(status.text)
        assert payload["consent"]["allowed_provider_ids"] == ["ivpn"]
        assert browser.manager.provider_transport_consent.allowed_provider_ids == ("ivpn",)
        # The second consent replaces the WHOLE per-provider transport dict:
        # the old provider's key is gone, only the new allowed provider remains.
        assert set(browser.manager.provider_transports) == {"ivpn"}
        assert "pia" not in browser.manager.provider_transports
        # A fresh process (new app) records nothing: state is per-process.
        fresh = TransportRequests(_configured(tmp_path / "fresh"))
        await fresh.login()
        empty = await fresh.request("GET", STATUS_PATH)
        assert json.loads(empty.text)["consent"] is None
        # A fresh process also starts with an empty per-provider transport dict.
        assert fresh.manager.provider_transports == {}
        assert fresh.manager.provider_transport_consent is None
    asyncio.run(scenario())


def test_consent_route_without_catalog_is_fixed_503(tmp_path, monkeypatch):
    browser = TransportRequests(_configured(tmp_path))
    monkeypatch.setattr(management_server, "PROVIDER_CATALOG_ROOT", tmp_path / "nowhere")

    async def scenario():
        await browser.login()
        response = await browser.request(
            "POST", CONSENT_PATH,
            {"operator_confirmed": True, "allowed_provider_ids": ["pia"]})
        assert response.status == 503
        assert json.loads(response.text) == {
            "error": "Provider catalog unavailable.",
            "reason": "provider_catalog_unavailable",
        }
        assert browser.manager.provider_transports == {}
    asyncio.run(scenario())


# ---------------------------------------------------------------- UI source contract


def test_consent_panel_markup_is_informational_only():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    catalog = html.index('id="provider-catalog"')
    panel = html.index('id="provider-transport-consent"')
    section_end = html.index("</section>", html.index('id="provider-transport-record"'))
    assert catalog < panel, "the consent sub-panel must live inside the catalog section"
    region = html[panel:section_end]
    # Informational only: no fetch buttons, no download links, no .ovpn bytes.
    assert "<a" not in region and "href=" not in region
    assert ".ovpn" not in region.lower()
    assert "download" not in region.lower().replace("downloads nothing", "")
    for identity in ("provider-transport-status", "provider-transport-services",
                     "provider-transport-record", "provider-transport-result"):
        assert f'id="{identity}"' in html
    # The record button starts disabled and is a plain button, not a submit.
    button = region[region.index('id="provider-transport-record"'):]
    assert 'type="button"' in button and 'disabled' in button
    assert "<form" not in region


def test_consent_panel_js_uses_fenced_single_post_and_sign_out_reset():
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "providerTransportFetchEpoch++;" in script
    # Success and catch paths share the dedicated epoch/session fence.
    assert script.count(
        "request !== providerTransportFetchEpoch || capability !== session") >= 2
    assert 'api("/api/provider-transport")' in script
    assert 'api("/api/provider-transport/consent", "POST"' in script
    assert "operator_confirmed: true" in script
    # No fetch/download surface in the consent handlers: no object URLs, no
    # download attribute or method call, no .ovpn byte references, no
    # innerHTML. Word-boundary regex so honest copy ("downloads nothing")
    # is not mistaken for the download attribute/method.
    consent_js = script[script.index("const providerTransportReasons"):
                        script.index('addEventListener("click", recordProviderTransportConsent)')]
    for forbidden in ("revokeObjectURL", "innerHTML", "href", ".ovpn"):
        assert forbidden not in consent_js
    assert not re.search(r"\bdownload\b", consent_js), \
        "the consent handlers must not carry a download surface"
    signed_out = script[script.index("function signedOut("):
                        script.index("async function api(")]
    assert "providerTransportServices = null;" in signed_out
    assert '"provider-transport-record"' in signed_out


# ---------------------------------------------------------------- custody


@pytest.mark.parametrize("asset", ["server.py", "static/app.js", "static/index.html"])
def test_changed_assets_remain_byte_equal_to_root_mirror(asset):
    assert (SRC / asset).read_bytes() == (MIRROR / asset).read_bytes()


@pytest.mark.parametrize(("name", "expected"), sorted(FROZEN_BLOCKS.items()))
def test_frozen_app_blocks_are_byte_unchanged(name, expected):
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert hashlib.sha256(_frozen_block(app, name).encode()).hexdigest() == expected


@pytest.mark.parametrize("path", [
    SRC / "server.py", STATIC / "index.html",
    REPO / "tests" / "test_provider_transport_wiring.py",
])
def test_new_and_changed_files_carry_no_live_or_credential_content(path):
    text = path.read_text(encoding="utf-8")
    # Assembled so this test file itself does not embed the live address or a
    # key-material header.
    live_address = "192.168." + "1.16"
    key_header = "-----" + "BEGIN"
    assert live_address not in text, "live server address leaked into the slice"
    assert key_header not in text, "key material leaked into the slice"
    assert not re.search(r"(?:password|passwd|secret)\s*[:=]\s*[\"'][^\"']{6,}[\"']", text), \
        "credential-like literal assignment in the slice"


def test_app_js_consent_regions_carry_no_live_or_credential_content():
    # Whole-file purity for app.js is owned by the frozen-block pins and the
    # existing contract tests; this slice's added regions get the same scan.
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    live_address = "192.168." + "1.16"

    def between(start_marker, end_marker):
        start = script.index(start_marker)
        end = script.index(end_marker, start) + len(end_marker)
        return script[start:end]

    regions = [
        # state declarations
        between("let providerTransportFetchEpoch = 0;",
                "let providerTransportServices = null;"),
        # consent panel logic, ending at the listener registration
        between("const providerTransportReasons",
                '$("provider-transport-record").addEventListener("click", '
                "recordProviderTransportConsent);"),
        # sign-out reset lines
        between("providerTransportFetchEpoch++;",
                '$("provider-transport-record").disabled = true;'),
    ]
    for region in regions:
        assert live_address not in region
        assert ("-----" + "BEGIN") not in region
        assert not re.search(
            r"(?:password|passwd|secret)\s*[:=]\s*[\"'][^\"']{6,}[\"']", region), \
            "credential-like literal assignment in the consent regions"


def test_new_server_handler_region_never_references_credentials():
    server = (SRC / "server.py").read_text(encoding="utf-8")
    region = server[server.index("async def provider_transport(request):"):
                    server.index("async def inventory(request):")]
    lowered = region.lower()
    # "nonsecret" is the honest disclosure word, not credential material.
    for forbidden in ("password", "credential", "cookie", "authorization"):
        assert forbidden not in lowered, f"handler region references {forbidden}"
    assert "secret" not in lowered.replace("nonsecret", "")
