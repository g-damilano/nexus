"""Managed-auth opt-in is syntax onboarding, not credentials or live authority."""
import asyncio
import json
from unittest.mock import patch

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.server import Management, MAX_PROFILE_REQUEST, SESSION_HEADER
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry
from tests.test_management_profile_upload import PROFILE, Requests, upload


MANAGED = PROFILE + b"auth-user-pass\n"
TARGET = "Test Region:endpoint"


def decoded(response, status=200):
    assert response.status == status, response.text
    for secret in ("PRIVATE", "onboarding-user", "onboarding-password",
                   "fernet_key_file", "username_encrypted", "password_encrypted"):
        assert secret not in response.text
    return json.loads(response.text)


def test_old_hold_optin_account_configuration_exact_service_and_blocked_start(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    original = state.config_path.read_bytes()

    async def scenario():
        await browser.login(state)
        decoded(await browser.request("POST", "/api/profiles", upload(MANAGED)), 422)
        assert not list(state.profiles_path.rglob("*.ovpn"))
        imported = decoded(await browser.request(
            "POST", "/api/profiles", upload(MANAGED, credential_mode="managed")), 201)
        assert imported["profile"] == {
            "endpoint_id": TARGET, "region": "Test Region", "status": "static_valid",
            "connectivity": "unverified", "credential_requirement": "managed_account",
        }
        assert state.config_path.read_bytes() == original
        path = state.profiles_path / "Test Region" / "endpoint.ovpn"
        assert path.read_bytes() == MANAGED
        decoded(await browser.request(
            "POST", "/api/profiles", upload(MANAGED, credential_mode="managed")), 409)
        assert path.read_bytes() == MANAGED
        inventory = decoded(await browser.request("GET", "/api/inventory"))["endpoints"]
        assert inventory[0]["credential_requirement"] == "managed_account"
        assert inventory[0]["account_state"] == "required"
        account = decoded(await browser.request("GET", "/api/accounts"))
        saved = decoded(await browser.request("PUT", "/api/accounts", {
            "expected_revision": account["configuration_revision"],
            "endpoint_ids": [TARGET], "username": "onboarding-user",
            "password": "onboarding-password",
        }))
        disk = state.config_path.read_bytes()
        assert b"onboarding-user" not in disk and b"onboarding-password" not in disk
        assert b"password_encrypted" in disk
        row = decoded(await browser.request("GET", "/api/inventory"))["endpoints"][0]
        assert (row["account_state"], row["status"], row["connectivity"]) == (
            "configured", "static_valid", "unverified")
        service = decoded(await browser.request("POST", "/api/services", {
            "expected_revision": saved["configuration_revision"], "service_id": "onboarded",
            "port": 8123, "endpoint_ids": [TARGET],
        }))
        assert service["services"][0]["endpoint_ids"] == [TARGET]
        control = decoded(await browser.request("GET", "/api/service-control"))
        plan = decoded(await browser.request("POST", "/api/service-control/plan", {
            "service_id": "onboarded", "action": "start",
            "expected_configuration_revision": control["configuration_revision"],
            "expected_control_revision": control["control_revision"],
        }))
        assert plan["allowed"] is False
        assert control["runtime_binding"] != "configured"
    asyncio.run(scenario())


@pytest.mark.parametrize("suffix", [
    b"up /untrusted\n", b"auth-user-pass credentials.txt\n",
    b"askpass\n", b"askpass key.txt\n", b"auth-user-pass\n",
    b"auth-user-pass one two\n",
])
def test_unsafe_still_held_without_dependency_read_or_configuration_change(tmp_path, suffix):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    before = state.config_path.read_bytes()
    # File-auth paths must be rejected before dependency content is inspected.
    async def scenario():
        await browser.login(state)
        with patch("nexus.utilities.profile_inventory.ProfileInventory._dependency",
                   side_effect=AssertionError("must not access credential file")):
            response = await browser.request(
                "POST", "/api/profiles", upload(MANAGED + suffix, credential_mode="managed"))
        decoded(response, 422)
        assert not list(state.profiles_path.rglob("*.ovpn"))
        assert state.config_path.read_bytes() == before
    asyncio.run(scenario())


@pytest.mark.parametrize("mode", [None, True, False, 1, "", "Managed", "live", [], {}])
def test_mode_exact_string_only(tmp_path, mode):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        decoded(await browser.request(
            "POST", "/api/profiles", upload(MANAGED, credential_mode=mode)), 400)
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


@pytest.mark.parametrize("field", ["authorization", "proof", "runtime_factory", "live", "replace"])
def test_optin_does_not_accept_authority_or_extra_fields(tmp_path, field):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        decoded(await browser.request("POST", "/api/profiles", upload(
            MANAGED, credential_mode="managed", **{field: True})), 400)
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


@pytest.mark.parametrize("headers,status", [
    ({SESSION_HEADER: ""}, 401), ({"Origin": "https://other.invalid"}, 403),
    ({"X-Nexus-CSRF": ""}, 403),
])
def test_security_precedes_managed_body(tmp_path, headers, status):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        response = await browser.request("POST", "/api/profiles",
            upload(MANAGED, credential_mode="managed"), headers=headers)
        assert response.status == status
        browser.payload.readany.assert_not_called()
    asyncio.run(scenario())


def test_body_limits_still_apply(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        raw = json.dumps(upload(MANAGED, credential_mode="managed")).encode()
        decoded(await browser.request("POST", "/api/profiles",
            raw=raw + b" " * MAX_PROFILE_REQUEST), 413)
        response = await browser.request("PUT", "/api/accounts", raw=b" " * 16385)
        assert response.status == 413
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


def test_metadata_error_does_not_hide_inventory(tmp_path):
    state = prepare_state(tmp_path)
    region = state.profiles_path / "Test Region"
    region.mkdir()
    (region / "endpoint.ovpn").write_bytes(MANAGED)
    manager = Management(state, 8765)
    with patch.object(manager.accounts, "snapshot", side_effect=ValueError("private")):
        row = manager.inventory()[0]
    assert (row["status"], row["credential_requirement"], row["account_state"]) == (
        "static_valid", "managed_account", "unknown")


def test_certificate_static_evidence_unchanged_by_management_optin(tmp_path):
    state = prepare_state(tmp_path)
    region = state.profiles_path / "Test Region"
    region.mkdir()
    (region / "endpoint.ovpn").write_bytes(PROFILE)
    legacy = ProfileInventory(VPNRegistry(regions_dir=state.profiles_path, dry_run=True)).snapshot()[0]
    managed = ProfileInventory(
        VPNRegistry(regions_dir=state.profiles_path, dry_run=True),
        allow_managed_auth=True,
    ).snapshot()[0]
    assert legacy.status == managed.status == "static_valid"
    assert legacy.profile_sha256 == managed.profile_sha256
    assert legacy.dependencies == managed.dependencies
    assert legacy.credential_requirement == managed.credential_requirement == "none"
