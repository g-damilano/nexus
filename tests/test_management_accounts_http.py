"""Account HTTP boundaries: real parsing, synthetic secrets, no listening sockets."""
import asyncio
import json
from unittest.mock import patch

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.server import Management, SESSION_HEADER
from tests.test_management_service_control_http import Requests


TARGET = "Synthetic:blocked"
USER = "synthetic-account-username"
PASSWORD = "synthetic-account-password"


def body(revision, **fields):
    return {
        "expected_revision": revision, "endpoint_ids": [TARGET],
        "username": USER, "password": PASSWORD, **fields,
    }


def metadata(response, status=200):
    assert response.status == status, response.text
    for secret in (USER, PASSWORD, "fernet_key_file", "username_encrypted",
                   "password_encrypted", "rollback_token"):
        assert secret not in response.text
    result = json.loads(response.text)
    if status == 200:
        assert set(result) == {
            "configuration_revision", "account_revision", "accounts",
            "state", "live_verification", "runtime_applied",
        }
        assert result["runtime_applied"] is False
        assert result["live_verification"] == "not_run"
        for row in result["accounts"]:
            assert set(row) == {"endpoint_id", "configured"}
            assert row["configured"] is True
    return result


@pytest.mark.parametrize("method", ["GET", "PUT"])
@pytest.mark.parametrize("headers,status", [
    ({SESSION_HEADER: ""}, 401),
    ({"Origin": "https://attacker.invalid"}, 403),
    ({"Host": "localhost:8765"}, 403),
    ({"Sec-Fetch-Site": "cross-site"}, 403),
])
def test_security_before_body_or_mutation(tmp_path, method, headers, status):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    before = state.config_path.read_bytes()

    async def scenario():
        await browser.login(state)
        response = await browser.request(method, "/api/accounts", body("x"), headers=headers)
        assert response.status == status
        browser.payload.readany.assert_not_called()
        assert state.config_path.read_bytes() == before
    asyncio.run(scenario())


@pytest.mark.parametrize("headers", [{"Origin": ""}, {"X-Nexus-CSRF": "wrong"}])
def test_put_requires_origin_and_csrf(tmp_path, headers):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        response = await browser.request("PUT", "/api/accounts", body("x"), headers=headers)
        assert response.status == 403
        browser.payload.readany.assert_not_called()
    asyncio.run(scenario())


def test_save_blocked_explicit_target_restart_cas_no_runtime_side_effect(tmp_path):
    state = prepare_state(tmp_path)
    # Existing credential-requiring profiles remain statically blocked.
    region = state.profiles_path / "Synthetic"
    region.mkdir()
    (region / "blocked.ovpn").write_text(
        "client\ndev tun\nremote synthetic.invalid 1194\nauth-user-pass\n",
        encoding="utf-8",
    )
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        before = metadata(await browser.request("GET", "/api/accounts"))
        inventory = json.loads((await browser.request("GET", "/api/inventory")).text)
        assert any(row["endpoint_id"] == TARGET and row["status"] != "static_valid"
                   for row in inventory["endpoints"])
        services_before = json.loads((await browser.request("GET", "/api/configuration")).text)["services"]
        saved = metadata(await browser.request("PUT", "/api/accounts", body(before["configuration_revision"])))
        assert saved["accounts"] == [{"endpoint_id": TARGET, "configured": True}]
        assert saved["configuration_revision"] != before["configuration_revision"]
        assert saved["account_revision"] != before["account_revision"]
        disk = state.config_path.read_bytes()
        assert USER.encode() not in disk and PASSWORD.encode() not in disk
        metadata(await browser.request("PUT", "/api/accounts", body(before["configuration_revision"])), 409)
        assert state.config_path.read_bytes() == disk
        assert json.loads((await browser.request("GET", "/api/configuration")).text)["services"] == services_before
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
        browser.control.snapshot.assert_not_called()
        restarted = Requests(state)
        # One-time login consumed: authenticate directly with a synthetic capability.
        import time
        with patch("nexus.management.server.Management.session", return_value=(time.time() + 100, "csrf")):
            assert metadata(await restarted.request("GET", "/api/accounts")) == saved
    asyncio.run(scenario())


@pytest.mark.parametrize("fields", [
    {"endpoint_ids": []}, {"endpoint_ids": ["*"]}, {"endpoint_ids": ["Synthetic:*"]},
    {"endpoint_ids": ["Other:missing"]}, {"endpoint_ids": [TARGET, "Other:missing"]},
    {"endpoint_ids": [TARGET, TARGET]}, {"endpoint_ids": [None]},
    {"endpoint_ids": TARGET}, {"expected_revision": None},
    {"username": ""}, {"password": ""}, {"username": None}, {"password": ["bad"]},
    {"username": "line\nbreak"}, {"password": "x" * 1025},
    {"load_credentials": True}, {"runtime_applied": True}, {"delete": True},
])
def test_invalid_targets_and_fields_preserve_disk(tmp_path, fields):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    before = state.config_path.read_bytes()

    async def scenario():
        await browser.login(state)
        revision = metadata(await browser.request("GET", "/api/accounts"))["configuration_revision"]
        with patch.object(Management, "inventory", return_value=[{"endpoint_id": TARGET, "status": "blocked"}]):
            metadata(await browser.request("PUT", "/api/accounts", body(revision, **fields)), 400)
        assert state.config_path.read_bytes() == before
        browser.control.act.assert_not_called()
    asyncio.run(scenario())


@pytest.mark.parametrize("raw,status,headers", [
    (b"[]", 400, {}), (b"null", 400, {}), (b"{", 400, {}), (b"\xff", 400, {}),
    (b'{"username":"a","username":"b"}', 400, {}),
    (b" " * (16 * 1024 + 1), 413, {}),
    (b"{}", 415, {"Content-Type": "text/plain"}),
])
def test_bounded_unique_json(tmp_path, raw, status, headers):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    before = state.config_path.read_bytes()

    async def scenario():
        await browser.login(state)
        response = await browser.request("PUT", "/api/accounts", raw=raw, headers=headers)
        assert response.status == status
        assert state.config_path.read_bytes() == before
    asyncio.run(scenario())


@pytest.mark.parametrize("section,state_name", [
    ({"entries": [{"endpoint": "*", "username": USER, "password": PASSWORD}]}, "legacy_unmanaged"),
    ("malformed", None),
])
def test_legacy_readonly_malformed_safe(tmp_path, section, state_name):
    state = prepare_state(tmp_path)
    document = json.loads(state.config_path.read_bytes())
    document["credentials"] = section
    state.config_path.write_text(json.dumps(document), encoding="utf-8")
    before = state.config_path.read_bytes()
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", "/api/accounts")
        if state_name:
            value = metadata(response)
            assert value["state"] == state_name and value["accounts"] == []
            revision = value["configuration_revision"]
        else:
            metadata(response, 400)
            import hashlib
            revision = hashlib.sha256(before).hexdigest()
        with patch.object(Management, "inventory", return_value=[{"endpoint_id": TARGET}]):
            metadata(await browser.request("PUT", "/api/accounts", body(revision)), 400)
        assert state.config_path.read_bytes() == before
    asyncio.run(scenario())


def test_save_holds_shared_control_lock_and_allowlists_projection(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    observed = []

    async def scenario():
        await browser.login(state)
        revision = metadata(await browser.request("GET", "/api/accounts"))["configuration_revision"]

        def save(_self, **kwargs):
            observed.append(browser.control.lock.locked())
            return {
                "configuration_revision": "next", "account_revision": "account",
                "accounts": [{"endpoint_id": TARGET, "configured": True, "username": USER}],
                "state": "managed", "password": PASSWORD,
            }
        with patch.object(Management, "inventory", return_value=[{"endpoint_id": TARGET}]), \
                patch("nexus.management.server.AccountStore.save", save):
            metadata(await browser.request("PUT", "/api/accounts", body(revision)))
        assert observed == [True]
    asyncio.run(scenario())


@pytest.mark.parametrize("missing", ["expected_revision", "endpoint_ids", "username", "password"])
def test_all_save_fields_required(tmp_path, missing):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    request = body("revision")
    del request[missing]

    async def scenario():
        await browser.login(state)
        before = state.config_path.read_bytes()
        metadata(await browser.request("PUT", "/api/accounts", request), 400)
        assert state.config_path.read_bytes() == before
    asyncio.run(scenario())


def test_get_projection_and_no_credential_or_delete_http_api(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        with patch("nexus.management.server.AccountStore.snapshot", return_value={
            "configuration_revision": "configuration", "account_revision": "account",
            "accounts": [{"endpoint_id": TARGET, "configured": True, "password": PASSWORD}],
            "state": "managed", "username": USER, "fernet_key_file": "private-key-path",
        }):
            assert metadata(await browser.request("GET", "/api/accounts"))["accounts"] == [
                {"endpoint_id": TARGET, "configured": True},
            ]
        assert (await browser.request("GET", "/api/accounts/load_credentials")).status == 404
        assert (await browser.request("DELETE", "/api/accounts")).status == 405
        assert (await browser.request("POST", "/api/accounts")).status == 405
    asyncio.run(scenario())
