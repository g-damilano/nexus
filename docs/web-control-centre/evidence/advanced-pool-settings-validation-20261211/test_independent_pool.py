"""Held-out file/in-process witnesses; no application listener or runtime."""
import asyncio
import hashlib
import json
import os
from unittest.mock import AsyncMock, Mock

from aiohttp.test_utils import make_mocked_request
from multidict import CIMultiDict
import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.server import SESSION_HEADER
from nexus.runtime_config import RuntimeConfig
from tests.test_management_advanced_pool_settings import document, make_store, regions, ROUTE
from tests.test_management_service_control_http import Requests


@pytest.mark.parametrize("region", ["*", "west"])
@pytest.mark.parametrize("changes", [{"main": 7}, {"rotation_interval": -2.5}])
def test_numeric_mapping_equivalence_and_precise_affected_revision(tmp_path, region, changes):
    data = document()
    data["vpn_pool_roles"]["*"] = 2
    data["services"]["9013"] = {
        "service_id": "west", "endpoint_ids": ["east:a"],
        "desired_revision": 5, "applied_revision": 4, "future": {"opaque": "keep"},
    }
    store, path = make_store(tmp_path, data)
    revision = store.advanced_pool_snapshot()["revision"]
    result = store.edit_advanced_pool_settings(
        expected_revision=revision, region=region, **changes)
    saved = json.loads(path.read_bytes())
    runtime_data = dict(saved)
    runtime_data.pop("credentials")
    runtime = RuntimeConfig.from_dict(runtime_data)
    for key, row in regions(result["snapshot"]).items():
        assert {name: row[name] for name in ("main", "backup", "discovery", "rotation_interval")} == runtime.vpn_pool_roles[key].to_dict()
    affected = "9012" if region == "*" else "9013"
    for key, original in data["services"].items():
        expected = dict(original)
        if key == affected:
            expected["desired_revision"] += 1
        assert saved["services"][key] == expected
    assert saved["credentials"] == data["credentials"]
    assert result["snapshot"]["revision"] == hashlib.sha256(path.read_bytes()).hexdigest()


def test_nonempty_regions_without_wildcard_reuse_runtime_synthesized_default(tmp_path):
    data = document()
    del data["vpn_pool_roles"]["*"]
    store, path = make_store(tmp_path, data)
    assert regions(store.advanced_pool_snapshot())["*"]["main"] == 1
    before = data["services"]["9012"]
    store.edit_advanced_pool_settings(
        expected_revision=store.snapshot()["revision"], region="west", rotation_interval=10)
    saved = json.loads(path.read_bytes())
    assert "*" not in saved["vpn_pool_roles"]
    assert saved["services"]["9012"] == before


@pytest.mark.parametrize("changed", [False, True])
def test_snapshot_revision_attributes_exact_observed_or_committed_bytes(tmp_path, monkeypatch, changed):
    store, path = make_store(tmp_path)
    original = path.read_bytes()
    revision = hashlib.sha256(original).hexdigest()
    external = b'{"future":"external-synthetic"}'
    captured = []
    if changed:
        replace = os.replace

        def race(source, destination):
            captured.append(source.read_bytes() if hasattr(source, "read_bytes") else open(source, "rb").read())
            replace(source, destination)
            path.write_bytes(external)

        monkeypatch.setattr(os, "replace", race)
    else:
        project = store._pool_snapshot

        def race(content, data):
            result = project(content, data)
            path.write_bytes(external)
            return result

        monkeypatch.setattr(store, "_pool_snapshot", race)
    result = store.edit_advanced_pool_settings(
        expected_revision=revision, region="east", main=5 if changed else 3)
    assert path.read_bytes() == external
    expected = captured[0] if changed else original
    assert result["snapshot"]["revision"] == hashlib.sha256(expected).hexdigest()
    assert regions(result["snapshot"])["east"]["main"] == (5 if changed else 3)
    assert (result["rollback_token"] is None) is (not changed)


@pytest.mark.parametrize("method", ["GET", "PUT"])
def test_duplicate_session_rejected_before_body_and_response_headers_retained(tmp_path, method):
    state = prepare_state(tmp_path)
    state.config_path.write_text(json.dumps(document()), encoding="utf-8")

    async def scenario():
        client = Requests(state)
        await client.login(state)
        before = state.config_path.read_bytes()
        payload = Mock()
        payload.readany = AsyncMock(side_effect=[b"{}", b""])
        headers = CIMultiDict([
            ("Host", "127.0.0.1:8765"), ("Origin", "http://127.0.0.1:8765"),
            (SESSION_HEADER, client.session), (SESSION_HEADER.lower(), "ambiguous"),
            ("X-Nexus-CSRF", client.csrf), ("Content-Type", "application/json"),
        ])
        request = make_mocked_request(method, ROUTE, headers=headers, app=client.app, payload=payload)
        response = await client.app._handle(request)
        assert response.status == 400
        payload.readany.assert_not_called()
        assert response.headers["Cache-Control"] == "no-store"
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["X-Frame-Options"] == "DENY"
        assert response.headers["Referrer-Policy"] == "no-referrer"
        assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
        assert state.config_path.read_bytes() == before
        client.control.act.assert_not_called()
        client.control.plan.assert_not_called()
        client.control.snapshot.assert_not_called()

    asyncio.run(scenario())
