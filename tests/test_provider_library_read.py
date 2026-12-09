"""Authenticated read seam for /api/provider-library. Synthetic data only; no network, VPN or live state."""
import asyncio
import hashlib
import json
from pathlib import Path

from nexus.management.bootstrap import prepare_state
from nexus.management.provider_setup import ProviderSetup
from nexus.management.server import SESSION_HEADER
from nexus.providers.library import ProviderLibrary
from tests.test_management_service_control_http import Requests


REPO = Path(__file__).resolve().parents[1]
PROFILE = b"client\ndev tun\nremote synthetic.invalid 1198\nauth-user-pass\n"


def _manifest_bytes(provider="synthetic-alpha", version="2026.12.06.2"):
    manifest = {
        "schema": 1, "provider_id": provider, "name": "Synthetic Alpha",
        "version": version, "format": "openvpn", "profile_count": 1,
        "source": {"repository": "example/synthetic", "commit": "0" * 40,
                   "archive_sha256": "0" * 64},
        "redistribution_terms": "synthetic read seam fixture",
        "compatibility": "qualification_required", "live_verification": "not_run",
        "profiles": [{"path": "openvpn/synthetic/sample.ovpn", "region": "synthetic",
                      "filename": "sample.ovpn",
                      "sha256": hashlib.sha256(PROFILE).hexdigest()}],
    }
    return json.dumps(manifest, sort_keys=True).encode()


def _library(tmp_path, *, index_bytes=None, manifest_bytes=None):
    """Filesystem-backed synthetic library: no PIA data, no shipped-collection edits."""
    root = tmp_path / "library"
    (root / "synthetic-alpha").mkdir(parents=True)
    raw_manifest = manifest_bytes if manifest_bytes is not None else _manifest_bytes()
    (root / "synthetic-alpha" / "manifest.json").write_bytes(raw_manifest)
    if index_bytes is None:
        index_bytes = json.dumps({
            "schema": 1, "library_version": "2026.12.06.2",
            "providers": [{"id": "synthetic-alpha",
                           "manifest_sha256": hashlib.sha256(raw_manifest).hexdigest()}],
        }).encode()
    (root / "index.json").write_bytes(index_bytes)
    return ProviderLibrary(root)


def _factory(library):
    def build(accounts):
        return ProviderSetup(library, accounts)
    return build


def test_provider_library_requires_local_session(tmp_path):
    state = prepare_state(tmp_path)
    library = _library(tmp_path)
    browser = Requests(state, provider_setup_factory=_factory(library))

    async def scenario():
        anonymous = await browser.request("GET", "/api/provider-library")
        assert anonymous.status == 401
        await browser.login(state)
        forged = await browser.request("GET", "/api/provider-library",
                                       headers={SESSION_HEADER: "forged"})
        assert forged.status == 401
    asyncio.run(scenario())


def test_shipped_catalogue_is_empty_and_field_set_is_exact(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    shipped = json.loads((REPO / "src" / "nexus" / "providers" / "index.json").read_text())
    mirror = json.loads((REPO / "nexus" / "providers" / "index.json").read_text())
    assert shipped["library_version"] == mirror["library_version"]
    assert shipped["providers"] == []

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", "/api/provider-library")
        assert response.status == 200
        payload = json.loads(response.text)
        assert set(payload) == {"providers", "library_version"}
        assert payload == {"providers": [], "library_version": shipped["library_version"]}
    asyncio.run(scenario())


def test_populated_catalogue_rows_match_contract_exactly(tmp_path):
    state = prepare_state(tmp_path)
    library = _library(tmp_path)
    browser = Requests(state, provider_setup_factory=_factory(library))

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", "/api/provider-library")
        assert response.status == 200
        payload = json.loads(response.text)
        assert set(payload) == {"providers", "library_version"}
        assert payload["library_version"] == "2026.12.06.2"
        assert len(payload["providers"]) == 1
        row = payload["providers"][0]
        assert set(row) == {"id", "name", "version", "profile_count"}
        assert row == {"id": "synthetic-alpha", "name": "Synthetic Alpha",
                       "version": "2026.12.06.2", "profile_count": 1}
    asyncio.run(scenario())


def test_invalid_index_returns_fixed_503_mapping(tmp_path):
    state = prepare_state(tmp_path)
    library = _library(tmp_path, index_bytes=b"{not json")
    browser = Requests(state, provider_setup_factory=_factory(library))

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", "/api/provider-library")
        assert response.status == 503
        assert json.loads(response.text) == {
            "error": "Provider library unavailable.",
            "reason": "provider_library_unavailable",
        }
    asyncio.run(scenario())


def test_missing_library_version_returns_fixed_503_mapping(tmp_path):
    state = prepare_state(tmp_path)
    index_bytes = json.dumps({"schema": 1, "providers": []}).encode()
    library = _library(tmp_path, index_bytes=index_bytes)
    browser = Requests(state, provider_setup_factory=_factory(library))

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", "/api/provider-library")
        assert response.status == 503
        assert json.loads(response.text) == {
            "error": "Provider library unavailable.",
            "reason": "provider_library_unavailable",
        }
    asyncio.run(scenario())


def test_changed_manifest_returns_fixed_503_mapping(tmp_path):
    state = prepare_state(tmp_path)
    library = _library(tmp_path, manifest_bytes=b"{}")
    browser = Requests(state, provider_setup_factory=_factory(library))

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", "/api/provider-library")
        assert response.status == 503
        assert json.loads(response.text) == {
            "error": "Provider library unavailable.",
            "reason": "provider_library_unavailable",
        }
    asyncio.run(scenario())


def test_read_seam_has_no_side_effects(tmp_path):
    state = prepare_state(tmp_path)
    library = _library(tmp_path)
    browser = Requests(state, provider_setup_factory=_factory(library))
    before_config = state.config_path.read_bytes()
    before_index = (tmp_path / "library" / "index.json").read_bytes()
    before_manifest = (tmp_path / "library" / "synthetic-alpha" / "manifest.json").read_bytes()

    async def scenario():
        await browser.login(state)
        first = await browser.request("GET", "/api/provider-library")
        second = await browser.request("GET", "/api/provider-library")
        assert first.status == second.status == 200
        assert first.text == second.text
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
        browser.control.snapshot.assert_not_called()
    asyncio.run(scenario())
    assert state.config_path.read_bytes() == before_config
    assert (tmp_path / "library" / "index.json").read_bytes() == before_index
    assert (tmp_path / "library" / "synthetic-alpha" / "manifest.json").read_bytes() == before_manifest


def test_read_response_carries_no_store_and_nosniff(tmp_path):
    state = prepare_state(tmp_path)
    library = _library(tmp_path)
    browser = Requests(state, provider_setup_factory=_factory(library))

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", "/api/provider-library")
        assert response.status == 200
        assert response.headers["Cache-Control"] == "no-store"
        assert response.headers["X-Content-Type-Options"] == "nosniff"
    asyncio.run(scenario())
