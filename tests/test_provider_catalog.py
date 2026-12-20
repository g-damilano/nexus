"""Provider catalog slice 1: reader strictness, authenticated route, purity.

Synthetic fixtures and the bundled metadata ledger only; no network, no VPN,
no live state. Reader tests write mutated copies of the shipped catalog into
tmp_path; route tests exercise the real middleware over the bundled catalog.
"""
import asyncio
import json
from pathlib import Path

import pytest

from nexus.management import server as management_server
from nexus.management.bootstrap import prepare_state
from nexus.management.server import SESSION_HEADER
from nexus.providers.catalog import CatalogError, catalog
from tests.test_management_service_control_http import Requests


REPO = Path(__file__).resolve().parents[1]
CATALOG_ROOT = REPO / "src" / "nexus" / "providers"
MIRROR_ROOT = REPO / "nexus" / "providers"
SHIPPED_IDS = ["pia", "protonvpn", "nordvpn", "ivpn", "windscribe", "airvpn", "mullvad"]
SHIPPED_VERSION = "2026.12.20.1"
SERVICE_KEYS = {"id", "name", "website", "credential_type", "ovpn", "notes"}
OVPN_KEYS = {"availability", "source_kind", "source", "distribution"}


def _shipped():
    return json.loads((CATALOG_ROOT / "catalog.json").read_text(encoding="utf-8"))


def _root(tmp_path, raw):
    """Write catalog bytes under tmp_path and return the fixture root."""
    root = tmp_path / "catalog-root"
    root.mkdir(exist_ok=True)
    (root / "catalog.json").write_bytes(raw)
    return root


def _variant(tmp_path, **top):
    """Shipped ledger with top-level replacements (None deletes the key)."""
    value = _shipped()
    for key, replacement in top.items():
        if replacement is None:
            del value[key]
        else:
            value[key] = replacement
    return _root(tmp_path, json.dumps(value).encode())


# ---------------------------------------------------------------- reader

def test_reader_accepts_shipped_catalog():
    value = catalog(CATALOG_ROOT)
    assert set(value) == {"services", "catalog_version"}
    assert value["catalog_version"] == SHIPPED_VERSION
    assert [row["id"] for row in value["services"]] == SHIPPED_IDS
    for row in value["services"]:
        assert set(row) == SERVICE_KEYS
        assert set(row["ovpn"]) == OVPN_KEYS


def test_reader_rejects_wrong_schema(tmp_path):
    with pytest.raises(CatalogError):
        catalog(_variant(tmp_path, schema=2))


def test_reader_rejects_duplicate_ids(tmp_path):
    value = _shipped()
    value["services"].append(dict(value["services"][0]))
    with pytest.raises(CatalogError):
        catalog(_root(tmp_path, json.dumps(value).encode()))


@pytest.mark.parametrize("bad_id", ["Bad", "1pia", "", "a" * 41, "pi a", "-pia", "pia!", 5])
def test_reader_rejects_bad_id_grammar(tmp_path, bad_id):
    value = _shipped()
    value["services"][0]["id"] = bad_id
    with pytest.raises(CatalogError):
        catalog(_root(tmp_path, json.dumps(value).encode()))


@pytest.mark.parametrize("missing", ["id", "name", "website", "credential_type", "ovpn", "notes"])
def test_reader_rejects_missing_required_field(tmp_path, missing):
    value = _shipped()
    del value["services"][0][missing]
    with pytest.raises(CatalogError):
        catalog(_root(tmp_path, json.dumps(value).encode()))


@pytest.mark.parametrize("bad_version", ["2026.12.20", "2026.12.20.0", "2026.12.20.01",
                                         "202612.20.1", "x", ""])
def test_reader_rejects_bad_version_grammar(tmp_path, bad_version):
    with pytest.raises(CatalogError):
        catalog(_variant(tmp_path, catalog_version=bad_version))


def test_reader_rejects_oversize_file(tmp_path):
    # The size cap fires at read time, before any parsing: a valid ledger
    # padded past 64 KiB with an unknown key must still be refused.
    value = _shipped()
    value["padding"] = "x" * (64 * 1024)
    assert len(json.dumps(value).encode()) > 64 * 1024
    with pytest.raises(CatalogError):
        catalog(_root(tmp_path, json.dumps(value).encode()))


def test_reader_rejects_non_utf8_bytes(tmp_path):
    with pytest.raises(CatalogError):
        catalog(_root(tmp_path, b"\xff\xfe\xfa\x00" + json.dumps(_shipped()).encode()))


def test_reader_rejects_utf8_bom(tmp_path):
    with pytest.raises(CatalogError):
        catalog(_root(tmp_path, b"\xef\xbb\xbf" + json.dumps(_shipped()).encode()))


def test_reader_rejects_duplicate_json_keys(tmp_path):
    raw = json.dumps(_shipped()).replace('"schema": 1', '"schema": 1, "schema": 1', 1)
    with pytest.raises(CatalogError):
        catalog(_root(tmp_path, raw.encode()))


def test_reader_rejects_empty_source_when_not_retired(tmp_path):
    value = _shipped()
    value["services"][0]["ovpn"]["availability"] = "official_download"
    value["services"][0]["ovpn"]["source"] = ""
    with pytest.raises(CatalogError):
        catalog(_root(tmp_path, json.dumps(value).encode()))


def test_reader_rejects_non_https_urls(tmp_path):
    value = _shipped()
    value["services"][0]["website"] = "http://www.privateinternetaccess.com"
    with pytest.raises(CatalogError):
        catalog(_root(tmp_path, json.dumps(value).encode()))


def test_reader_rejects_missing_file(tmp_path):
    with pytest.raises(CatalogError):
        catalog(tmp_path / "nowhere")


# ---------------------------------------------------------------- route

def test_catalog_route_requires_local_session(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        anonymous = await browser.request("GET", "/api/provider-catalog")
        assert anonymous.status == 401
        await browser.login()
        forged = await browser.request("GET", "/api/provider-catalog",
                                       headers={SESSION_HEADER: "forged"})
        assert forged.status == 401
    asyncio.run(scenario())


def test_authenticated_catalog_route_matches_shipped_ledger(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    shipped = _shipped()

    async def scenario():
        await browser.login()
        response = await browser.request("GET", "/api/provider-catalog")
        assert response.status == 200
        payload = json.loads(response.text)
        assert set(payload) == {"services", "catalog_version"}
        assert payload["catalog_version"] == SHIPPED_VERSION
        assert payload["services"] == shipped["services"]
    asyncio.run(scenario())


def test_missing_catalog_maps_to_fixed_503(tmp_path, monkeypatch):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    monkeypatch.setattr(management_server, "PROVIDER_CATALOG_ROOT", tmp_path / "nowhere")

    async def scenario():
        await browser.login()
        response = await browser.request("GET", "/api/provider-catalog")
        assert response.status == 503
        assert json.loads(response.text) == {
            "error": "Provider catalog unavailable.",
            "reason": "provider_catalog_unavailable",
        }
    asyncio.run(scenario())


def test_catalog_response_headers_and_no_side_effects(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    before_config = state.config_path.read_bytes()
    before_catalog = (CATALOG_ROOT / "catalog.json").read_bytes()

    async def scenario():
        await browser.login()
        first = await browser.request("GET", "/api/provider-catalog")
        second = await browser.request("GET", "/api/provider-catalog")
        assert first.status == second.status == 200
        assert first.text == second.text
        assert first.headers["Cache-Control"] == "no-store"
        assert first.headers["X-Content-Type-Options"] == "nosniff"
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
        browser.control.snapshot.assert_not_called()
    asyncio.run(scenario())
    assert state.config_path.read_bytes() == before_config
    assert (CATALOG_ROOT / "catalog.json").read_bytes() == before_catalog


# ---------------------------------------------------------------- purity

def test_shipped_catalog_is_pure_metadata():
    raw = (CATALOG_ROOT / "catalog.json").read_bytes()
    assert len(raw) <= 64 * 1024
    assert not raw.startswith(b"\xef\xbb\xbf")
    # No key material, no config bytes, no certificate or client blocks: the
    # ledger may name OpenVPN availability in prose but never carry content.
    for marker in (b"-----BEGIN", b"BEGIN CERTIFICATE", b"END CERTIFICATE",
                   b"client\ndev", b"auth-user-pass", b"remote ", b"cipher ",
                   b"<ca>", b"<cert>", b"<key>", b"PRIVKEY", b"secret",
                   b"password=", b"private-key"):
        assert marker.lower() not in raw.lower(), f"metadata ledger carries {marker!r}"
    value = json.loads(raw)
    assert set(value) == {"schema", "catalog_version", "services"}
    for row in value["services"]:
        assert set(row) == SERVICE_KEYS
        assert set(row["ovpn"]) == OVPN_KEYS
        assert row["ovpn"]["source"] == "" or row["ovpn"]["source"].startswith("https://")


def test_catalog_mirror_is_byte_identical():
    for name in ("catalog.json", "catalog.py"):
        assert (CATALOG_ROOT / name).read_bytes() == (MIRROR_ROOT / name).read_bytes(), \
            f"{name} mirror drifted from the packaged source"