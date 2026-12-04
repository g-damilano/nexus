"""NO_CHANGE import evidence: real app handlers/parser/files, no socket/browser.

Faults below are explicitly injected. They demonstrate conservative result
interpretation, not a naturally reproduced production failure or batch API.
"""
import asyncio
import json

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.profile_library import ProfileLibrary
from nexus.management.server import Management
from tests.test_management_profile_upload import PROFILE, Requests, result, upload


def test_existing_discovery_and_mixed_singles_preserve_success_and_accounts(tmp_path):
    state = prepare_state(tmp_path / "state")
    existing = state.profiles_path / "Library"
    existing.mkdir()
    (existing / "existing.ovpn").write_bytes(PROFILE)
    original_config = state.config_path.read_bytes()
    original_key = state.key_path.read_bytes()
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        discovered = json.loads((await browser.request("GET", "/api/inventory")).text)
        assert {r["endpoint_id"] for r in discovered["endpoints"]} == {"Library:existing"}
        cases = [
            (upload(), 201, "imported", []),
            (upload(), 409, "conflict", ["profile_exists"]),
            (upload(PROFILE + b"up synthetic-private-command\n", filename="blocked.ovpn"),
             422, "validation_hold", ["unsafe_directive"]),
            (upload(PROFILE + b"unimplemented-option yes\n", filename="unknown.ovpn"),
             422, "validation_hold", ["unsupported_directive"]),
            (upload(filename="archive.zip"), 400, "rejected", ["invalid_filename"]),
            (upload(PROFILE + b"auth-user-pass credentials.txt\n", filename="file-auth.ovpn"),
             422, "validation_hold", ["credential_prerequisite_unverified"]),
        ]
        for body, status, outcome, reasons in cases:
            result(await browser.request("POST", "/api/profiles", body), status, outcome, reasons)
        managed = await browser.request("POST", "/api/profiles", upload(
            PROFILE + b"auth-user-pass\n", filename="managed.ovpn", credential_mode="managed"))
        assert managed.status == 201
        assert "credential_requirement" in json.loads(managed.text)["profile"]
        inventory = json.loads((await browser.request("GET", "/api/inventory")).text)
        assert {r["endpoint_id"] for r in inventory["endpoints"]} == {
            "Library:existing", "Test Region:endpoint", "Test Region:managed"}
        row = next(r for r in inventory["endpoints"] if r["endpoint_id"] == "Test Region:managed")
        assert row["account_state"] == "required"
        assert all(r["connectivity"] == "unverified" for r in inventory["endpoints"])
        assert (state.profiles_path / "Test Region" / "endpoint.ovpn").read_bytes() == PROFILE
        assert (existing / "existing.ovpn").read_bytes() == PROFILE
        assert not list(state.profiles_path.rglob("*.tmp"))
        assert state.config_path.read_bytes() == original_config
        assert state.key_path.read_bytes() == original_key
    asyncio.run(scenario())


def test_postpublication_fault_rejected_response_does_not_prove_no_write(tmp_path, monkeypatch):
    state = prepare_state(tmp_path / "state")
    original = state.config_path.read_bytes()
    browser = Requests(state)

    def fail_after_publish(_folder):
        raise RuntimeError("SYNTHETIC PRIVATE POSTPUBLICATION FAULT")

    async def scenario():
        await browser.login(state)
        # Real no-clobber publication occurs before this injected observation fault.
        with monkeypatch.context() as fault:
            fault.setattr(ProfileLibrary, "_sync_directory", staticmethod(fail_after_publish))
            response = await browser.request("POST", "/api/profiles", upload())
        result(response, 400, "rejected", ["profile_write_failed"])
        target = state.profiles_path / "Test Region" / "endpoint.ovpn"
        assert target.read_bytes() == PROFILE
        assert not list(state.profiles_path.rglob("*.tmp"))
        assert "POSTPUBLICATION" not in response.text
        observed = json.loads((await browser.request("GET", "/api/inventory")).text)
        assert [r["endpoint_id"] for r in observed["endpoints"]] == ["Test Region:endpoint"]
        assert state.config_path.read_bytes() == original
        # No second mutation: inventory observation is not causal/exactly-once proof.
    asyncio.run(scenario())


def test_confirmed_import_then_inventory_fault_keeps_success_without_reimport(tmp_path, monkeypatch):
    state = prepare_state(tmp_path / "state")
    browser = Requests(state)

    def unavailable(_manager):
        raise RuntimeError("SYNTHETIC PRIVATE INVENTORY FAULT")

    async def scenario():
        await browser.login(state)
        response = await browser.request("POST", "/api/profiles", upload())
        result(response, 201, "imported", [])
        target = state.profiles_path / "Test Region" / "endpoint.ovpn"
        stamp = target.stat().st_mtime_ns
        with monkeypatch.context() as fault:
            fault.setattr(Management, "inventory", unavailable)
            failed_refresh = await browser.request("GET", "/api/inventory")
        assert failed_refresh.status == 500
        assert "PRIVATE" not in failed_refresh.text
        assert response.status == 201
        assert target.read_bytes() == PROFILE and target.stat().st_mtime_ns == stamp
        recovered = json.loads((await browser.request("GET", "/api/inventory")).text)
        assert len(recovered["endpoints"]) == 1
    asyncio.run(scenario())


@pytest.mark.parametrize("body", [[], {"files": [upload()]}])
def test_current_route_has_no_batch_body_contract(tmp_path, body):
    state = prepare_state(tmp_path / "state")
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        response = await browser.request("POST", "/api/profiles", body)
        assert response.status == 400
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


def _proposal_oracle(facts):
    """Small frozen contract canary, not an implementation/result classifier."""
    return (
        facts.get("per_file") == ["accepted", "duplicate", "blocked", "unsupported", "unconfirmed"]
        and facts.get("successful_bytes_retained") is True
        and facts.get("overwritten") is False
        and facts.get("unconfirmed_retried") is False
        and facts.get("auto_selected") is False
        and facts.get("secret_exported") is False
        and facts.get("all_count_and_byte_limits_enforced") is True
        and facts.get("atomic_or_exactly_once_claimed") is False
    )


@pytest.mark.parametrize("mutation", [
    None, "all_accepted", "overwrite", "retry_unconfirmed", "auto_select",
    "secret", "unbounded", "unproved_atomic",
])
def test_proposal_oracle_positive_and_seven_negative_controls(mutation):
    facts = {
        "per_file": ["accepted", "duplicate", "blocked", "unsupported", "unconfirmed"],
        "successful_bytes_retained": True, "overwritten": False, "unconfirmed_retried": False,
        "auto_selected": False, "secret_exported": False,
        "all_count_and_byte_limits_enforced": True, "atomic_or_exactly_once_claimed": False,
    }
    changes = {
        "all_accepted": {"per_file": ["accepted"] * 5},
        "overwrite": {"overwritten": True, "successful_bytes_retained": False},
        "retry_unconfirmed": {"unconfirmed_retried": True},
        "auto_select": {"auto_selected": True}, "secret": {"secret_exported": True},
        "unbounded": {"all_count_and_byte_limits_enforced": False},
        "unproved_atomic": {"atomic_or_exactly_once_claimed": True},
    }
    if mutation is not None:
        facts.update(changes[mutation])
    assert _proposal_oracle(facts) is (mutation is None)
