"""Synthetic desired-state files and real aiohttp parsing, no sockets/runtime."""
import asyncio
import copy
import json
import os
from unittest.mock import patch

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationError, ConfigurationStore, RevisionConflict
from nexus.runtime_config import RuntimeConfig
from tests.test_management_service_control_http import Requests


ROUTE = "/api/advanced/pool-settings"


def document():
    return {
        "vpn_pool_roles": {
            "*": {"main": 2, "rotation_interval": 90, "future": "private-pool-value"},
            "east": {"main": 3, "backup": 1, "discovery": 1, "rotation_interval": 45},
            "west": 4,
        },
        "port_map": {"9010": "east", "9011": "east", "9012": "missing", "9013": "west"},
        "services": {
            "9010": {"service_id": "mixed", "endpoint_ids": ["east:a", "west:b"],
                     "desired_revision": 3, "applied_revision": 3},
            "9011": {"service_id": "single", "endpoint_ids": ["east:c"],
                     "desired_revision": 2, "applied_revision": 1},
            "9012": {"service_id": "empty", "endpoint_ids": [],
                     "desired_revision": 1, "applied_revision": None},
        },
        "credentials": {"entries": [{"endpoint": "east:a",
                                    "username_encrypted": "opaque-user-bytes",
                                    "password_encrypted": "opaque-password-bytes"}],
                        "fernet_key_file": "never-read-synthetic-key"},
        "future": {"opaque": "private-unknown"},
        "port_redistribution": {},
    }


def make_store(tmp_path, data=None):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(document() if data is None else data), encoding="utf-8")
    return ConfigurationStore(path), path


def edit(store, region="east", **changes):
    return store.edit_advanced_pool_settings(
        expected_revision=store.snapshot()["revision"], region=region, **changes)


def regions(view):
    return {row["region"]: row for row in view["regions"]}


def test_allowlisted_projection_shows_shared_scope_and_canonical_defaults(tmp_path):
    store, path = make_store(tmp_path)
    original = path.read_bytes()
    view = store.advanced_pool_snapshot()
    rows = regions(view)
    assert rows["east"] == {
        "region": "east", "main": 3, "backup": 1, "discovery": 1,
        "rotation_interval": 45, "editable": True,
        "affected_services": [{"port": 9010, "service_id": "mixed"},
                              {"port": 9011, "service_id": "single"}],
    }
    assert rows["*"]["affected_services"] == [{"port": 9012, "service_id": "empty"}]
    assert rows["west"]["affected_services"] == [{"port": 9013, "service_id": None}]
    assert view["revision"] == store.snapshot()["revision"]
    assert view["state"] == "persisted_desired" and view["runtime_applied"] is False
    for secret in ("opaque-user-bytes", "opaque-password-bytes", "never-read-synthetic-key",
                   "private-unknown", "private-pool-value", "credentials", "endpoint_ids"):
        assert secret not in json.dumps(view)
    assert path.read_bytes() == original


def test_edit_preserves_credentials_unknowns_membership_applied_and_untouched_regions(tmp_path):
    data = document()
    store, path = make_store(tmp_path, data)
    result = edit(store, main=5, rotation_interval=12.5)
    saved = json.loads(path.read_bytes())
    expected = copy.deepcopy(data)
    expected["vpn_pool_roles"]["east"].update(main=5, rotation_interval=12.5)
    expected["services"]["9010"]["desired_revision"] = 4
    expected["services"]["9011"]["desired_revision"] = 3
    assert saved == expected
    assert regions(result["snapshot"])["east"]["main"] == 5
    assert result["snapshot"]["runtime_applied"] is False
    # Fresh store sees exactly the same desired settings, without decryption.
    assert ConfigurationStore(path).advanced_pool_snapshot() == result["snapshot"]


def test_wildcard_change_only_revises_fallback_services_including_empty_selection(tmp_path):
    store, path = make_store(tmp_path)
    edit(store, "*", main=4)
    saved = json.loads(path.read_bytes())
    assert saved["services"]["9012"]["desired_revision"] == 2
    assert saved["services"]["9012"]["endpoint_ids"] == []
    assert saved["services"]["9010"]["desired_revision"] == 3
    assert saved["services"]["9011"]["desired_revision"] == 2
    assert saved["vpn_pool_roles"]["*"]["future"] == "private-pool-value"


@pytest.mark.parametrize("rotation", [0, -1, 0.25])
def test_rotation_retains_legacy_disable_and_fractional_semantics(tmp_path, rotation):
    store, path = make_store(tmp_path)
    edit(store, rotation_interval=rotation)
    # Runtime parser unchanged; remove opaque credentials before pure parsing.
    data = json.loads(path.read_bytes())
    data.pop("credentials")
    assert RuntimeConfig.from_dict(data).vpn_pool_roles["east"].rotation_interval == rotation


def test_numeric_region_main_stays_numeric_and_rotation_expands_equivalently(tmp_path):
    store, path = make_store(tmp_path)
    edit(store, "west", main=6)
    assert json.loads(path.read_bytes())["vpn_pool_roles"]["west"] == 6
    result = edit(store, "west", rotation_interval=10)
    assert json.loads(path.read_bytes())["vpn_pool_roles"]["west"] == {
        "main": 6, "rotation_interval": 10}
    assert regions(result["snapshot"])["west"]["backup"] == 1
    assert regions(result["snapshot"])["west"]["discovery"] == 1


def test_noop_preserves_exact_bytes_revision_and_prior_rollback(tmp_path):
    store, path = make_store(tmp_path)
    original = path.read_bytes()
    changed = edit(store, main=5)
    before = path.read_bytes()
    noop = edit(store, main=5, rotation_interval=45)
    assert path.read_bytes() == before
    assert noop["rollback_token"] is None
    assert noop["snapshot"] == changed["snapshot"]
    store.rollback(expected_revision=changed["snapshot"]["revision"],
                   rollback_token=changed["rollback_token"])
    assert path.read_bytes() == original


@pytest.mark.parametrize("changes", [
    {}, {"main": True}, {"main": 0}, {"main": -1}, {"main": 2.5}, {"main": "3"},
    {"rotation_interval": True}, {"rotation_interval": "3"}, {"rotation_interval": None},
    {"rotation_interval": float("nan")}, {"rotation_interval": float("inf")},
    {"rotation_interval": 10**400},
])
def test_invalid_values_never_write(tmp_path, changes):
    store, path = make_store(tmp_path)
    before = path.read_bytes()
    with pytest.raises(ConfigurationError):
        edit(store, **changes)
    assert path.read_bytes() == before


@pytest.mark.parametrize("roles", [
    {"east": {"main": 2, "backup": 2}}, {"east": {"main": 2, "discovery": 0}},
    {"east": {"main": 2, "ports": {"9010": 5}}},
    {"east": {"main": 2, "port_roles": {"9010": 5}}},
    {" east ": 2}, {"": 2}, {"east": {"rotation_interval": "private-invalid"}},
    {"east": {"rotation_interval": float("nan")}}, ["private-invalid"],
])
def test_malformed_advanced_state_fails_closed_with_secret_free_errors(tmp_path, roles):
    data = document()
    data["vpn_pool_roles"] = roles
    store, path = make_store(tmp_path, data)
    before = path.read_bytes()
    with pytest.raises(ConfigurationError) as error:
        store.advanced_pool_snapshot()
    assert "private-invalid" not in str(error.value)
    with pytest.raises(ConfigurationError):
        edit(store, main=5)
    assert path.read_bytes() == before


@pytest.mark.parametrize("data", [{}, {"vpn_pool_roles": {}}, {"vpn_pool_roles": {"west": 4}}])
def test_inherited_defaults_are_read_only_without_silent_materialization(tmp_path, data):
    store, path = make_store(tmp_path, data)
    before = path.read_bytes()
    assert regions(store.advanced_pool_snapshot())["*"]["editable"] is False
    with pytest.raises(ConfigurationError, match="read-only"):
        edit(store, "*", main=4)
    assert path.read_bytes() == before


def test_whole_document_cas_and_atomic_failure_preserve_bytes(tmp_path, monkeypatch):
    store, path = make_store(tmp_path)
    revision = store.advanced_pool_snapshot()["revision"]
    path.write_bytes(path.read_bytes() + b"\n")
    before = path.read_bytes()
    with pytest.raises(RevisionConflict):
        store.edit_advanced_pool_settings(expected_revision=revision, region="east", main=5)
    assert path.read_bytes() == before
    with patch.object(os, "replace", side_effect=OSError("private-path")):
        with pytest.raises(ConfigurationError, match="atomically"):
            edit(store, main=5)
    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]


def test_final_cas_recheck_prevents_external_clobber(tmp_path, monkeypatch):
    store, path = make_store(tmp_path)
    fsync = os.fsync
    external = b'{"future":"external-private"}'

    def race(fd):
        fsync(fd)
        path.write_bytes(external)

    monkeypatch.setattr(os, "fsync", race)
    with pytest.raises(RevisionConflict):
        edit(store, main=5)
    assert path.read_bytes() == external
    assert list(tmp_path.iterdir()) == [path]

def test_success_projection_is_committed_candidate_not_later_external_writer(tmp_path, monkeypatch):
    store, path = make_store(tmp_path)
    replace = os.replace
    external = b'{"future":"later-external-private"}'

    def race(source, destination):
        replace(source, destination)
        path.write_bytes(external)

    monkeypatch.setattr(os, "replace", race)
    result = edit(store, main=5)
    assert regions(result["snapshot"])["east"]["main"] == 5
    assert path.read_bytes() == external
    with pytest.raises(RevisionConflict):
        store.rollback(expected_revision=result["snapshot"]["revision"],
                       rollback_token=result["rollback_token"])


def test_http_real_parser_save_reload_cas_no_runtime_actions_or_rollback_leak(tmp_path):
    state = prepare_state(tmp_path)
    state.config_path.write_text(json.dumps(document()), encoding="utf-8")

    async def scenario():
        client = Requests(state)
        await client.login(state)
        response = await client.request("GET", ROUTE)
        assert response.status == 200
        before = json.loads(response.text)
        body = {"expected_revision": before["revision"], "region": "east", "main": 5,
                "rotation_interval": 30}
        response = await client.request("PUT", ROUTE, body)
        assert response.status == 200, response.text
        after = json.loads(response.text)
        assert regions(after)["east"]["main"] == 5
        assert after["runtime_applied"] is False
        assert "rollback_token" not in after
        assert json.loads((await client.request("GET", ROUTE)).text) == after
        assert (await client.request("PUT", ROUTE, body)).status == 409
        client.control.act.assert_not_called()
        client.control.plan.assert_not_called()
        client.control.snapshot.assert_not_called()
        assert not (state.directory / "runtime.json").exists()

    asyncio.run(scenario())


@pytest.mark.parametrize("method", ["GET", "PUT"])
@pytest.mark.parametrize("headers,status", [
    ({"X-Nexus-Session": ""}, 401),
    ({"Host": "evil.invalid"}, 403),
    ({"Origin": "https://evil.invalid"}, 403),
])
def test_http_existing_security_precedes_body_and_preserves_file(tmp_path, method, headers, status):
    from nexus.management.server import SESSION_HEADER

    state = prepare_state(tmp_path)

    async def scenario():
        client = Requests(state)
        await client.login(state)
        values = {SESSION_HEADER: ""} if "X-Nexus-Session" in headers else headers
        before = state.config_path.read_bytes()
        response = await client.request(method, ROUTE, {}, headers=values)
        assert response.status == status
        client.payload.readany.assert_not_called()
        assert state.config_path.read_bytes() == before

    asyncio.run(scenario())


def test_http_csrf_required_and_request_fields_strict(tmp_path):
    state = prepare_state(tmp_path)
    state.config_path.write_text(json.dumps(document()), encoding="utf-8")

    async def scenario():
        client = Requests(state)
        await client.login(state)
        before = state.config_path.read_bytes()
        body = {"expected_revision": ConfigurationStore(state.config_path).snapshot()["revision"],
                "region": "east", "main": 5}
        assert (await client.request("PUT", ROUTE, body,
                                     headers={"X-Nexus-CSRF": "wrong"})).status == 403
        for extra in ({"backup": 2}, {"discovery": 2}, {"port": 9010},
                      {"endpoint_ids": ["west:z"]}, {"credentials": {}}):
            assert (await client.request("PUT", ROUTE, {**body, **extra})).status == 400
        for raw in (b'{"region":"east","region":"west"}',
                    b'{"expected_revision":"x","region":"east","rotation_interval":NaN}',
                    b'{"expected_revision":"x","region":"east","rotation_interval":Infinity}'):
            response = await client.request("PUT", ROUTE, raw=raw)
            assert response.status == 400
        assert state.config_path.read_bytes() == before
        client.control.act.assert_not_called()

    asyncio.run(scenario())
