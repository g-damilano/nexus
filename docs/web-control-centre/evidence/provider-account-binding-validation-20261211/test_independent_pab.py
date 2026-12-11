"""Independent exact-candidate controls; synthetic tmp_path state, no sockets."""
import asyncio
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from cryptography.fernet import Fernet
import pytest

from nexus.management import accounts as account_module
from nexus.management.accounts import AccountError, AccountStore
from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationError, ConfigurationStore, RevisionConflict
from nexus.management.server import Management
from tests.test_management_service_control_http import Requests


def identity(provider="alpha", version="2026.12.11.1", digest="a" * 64):
    return dict(provider_id=provider, library_version=version, manifest_sha256=digest)


@pytest.fixture
def account(tmp_path):
    path = tmp_path / "configuration.json"
    path.write_bytes(b'{"port_map": {}, "untouched": {"fixture": 23}}\n')
    key = tmp_path / "credential.key"
    key.write_bytes(Fernet.generate_key())
    return AccountStore(ConfigurationStore(path), key)


def save(account, provider="alpha", endpoint="R:one", revision=None, **extra):
    return account.save(
        expected_revision=revision or account.snapshot()["configuration_revision"],
        endpoint_ids=[endpoint], username=f"independent-{provider}-user",
        password=f"independent-{provider}-password",
        provider_binding=identity(provider), **extra,
    )


def test_identity_freshness_is_not_just_random_ciphertext(account, monkeypatch):
    first = save(account)
    before = json.loads(account.store.path.read_bytes())["credentials"]["entries"][0]
    tokens = {
        "independent-alpha-user": before["username_encrypted"],
        "independent-alpha-password": before["password_encrypted"],
    }
    # Isolate the metadata variable: identical cleartext gets its existing valid
    # token, so random Fernet IVs cannot accidentally supply the revision delta.
    monkeypatch.setattr(account_module, "encrypt_secret", lambda value, key: tokens[value])
    second = account.save(
        expected_revision=first["configuration_revision"], endpoint_ids=["R:one"],
        username="independent-alpha-user", password="independent-alpha-password",
        provider_binding=identity(version="2026.12.11.2", digest="b" * 64),
    )
    after = json.loads(account.store.path.read_bytes())["credentials"]["entries"][0]
    assert {k: v for k, v in after.items() if k != "provider_binding"} == {
        k: v for k, v in before.items() if k != "provider_binding"}
    assert second["account_revision"] != first["account_revision"]
    assert second["configuration_revision"] != first["configuration_revision"]
    assert account.load_credentials().get_credentials("R:one") == (
        "independent-alpha-user", "independent-alpha-password")


def test_provider_collision_refuses_instead_of_creating_namespace(account):
    save(account)
    before = account.store.path.read_bytes()
    with pytest.raises(AccountError):
        save(account, provider="beta")
    assert account.store.path.read_bytes() == before
    loaded = account.load_credentials()
    assert loaded.get_credentials("R:one") == (
        "independent-alpha-user", "independent-alpha-password")
    assert set(loaded.list_credentials()) == {"R:one"}
    for key in ("alpha", "beta", "unknown", "R:unselected", "*", "R"):
        assert loaded.get_credentials(key) is None


def test_bound_cas_across_store_objects_and_unrelated_change(account):
    first = save(account)
    account.store.create_service(
        expected_revision=first["configuration_revision"], service_id="fixture",
        port=18181, endpoint_ids=["R:one"])
    before = account.store.path.read_bytes()
    assert account.account_revision == first["account_revision"]
    with pytest.raises(RevisionConflict):
        save(account, "beta", "R:two", revision=first["configuration_revision"])
    assert account.store.path.read_bytes() == before
    other = AccountStore(ConfigurationStore(account.store.path), account.key_path)
    revision = account.snapshot()["configuration_revision"]

    def attempt(store, provider, endpoint):
        try:
            save(store, provider, endpoint, revision=revision)
            return "saved"
        except RevisionConflict:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(attempt, account, "beta", "R:two"),
            pool.submit(attempt, other, "gamma", "R:three"),
        ]
        assert sorted(f.result() for f in futures) == ["conflict", "saved"]
    loaded = account.load_credentials()
    assert len(loaded.list_credentials()) == 2
    assert loaded.get_credentials("R:one") == (
        "independent-alpha-user", "independent-alpha-password")


def test_duplicate_binding_json_never_resolves_last_wins(account):
    save(account)
    raw = account.store.path.read_bytes()
    needle = b'"provider_id": "alpha"'
    assert raw.count(needle) == 1
    malformed = raw.replace(needle, needle + b', "provider_id": "beta"')
    account.store.path.write_bytes(malformed)
    for action in (
        account.snapshot, account.load_credentials,
        lambda: save(account, revision=hashlib.sha256(malformed).hexdigest()),
    ):
        with pytest.raises(ConfigurationError):
            action()
        assert account.store.path.read_bytes() == malformed


@pytest.mark.parametrize("section", [
    {"entries": [{"endpoint": "*", "username": "legacy-canary", "password": "legacy-canary"}]},
    {"management_version": 2, "entries": []},
    {"management_version": 1, "entries": [], "future_policy": True},
])
def test_bound_api_never_migrates_foreign_sections(account, section):
    account.store.path.write_text(json.dumps({"credentials": section}), encoding="utf-8")
    before = account.store.path.read_bytes()
    with pytest.raises(AccountError):
        save(account, revision=hashlib.sha256(before).hexdigest())
    assert account.store.path.read_bytes() == before


def test_bound_records_http_projection_and_legacy_write_retention(tmp_path):
    state = prepare_state(tmp_path / "state")
    account = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    save(account)
    save(account, "beta", "R:two")
    entries = json.loads(state.config_path.read_bytes())["credentials"]["entries"]
    old_beta = next(entry for entry in entries if entry["endpoint"] == "R:two")
    forbidden = [
        "provider_binding", "manifest_sha256", "library_version",
        "independent-alpha-user", "independent-alpha-password",
        "independent-beta-user", "independent-beta-password",
        str(state.key_path), state.key_path.read_text().strip(),
        *(entry[field] for entry in entries
          for field in ("username_encrypted", "password_encrypted")),
    ]
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        response = await browser.request("GET", "/api/accounts")
        assert response.status == 200
        assert all(value not in response.text for value in forbidden)
        value = json.loads(response.text)
        assert value["accounts"] == [
            {"endpoint_id": "R:one", "configured": True},
            {"endpoint_id": "R:two", "configured": True},
        ]
        request = dict(
            expected_revision=value["configuration_revision"], endpoint_ids=["R:one"],
            username="independent-http-user", password="independent-http-password",
        )
        before = state.config_path.read_bytes()
        with patch.object(Management, "inventory", return_value=[{"endpoint_id": "R:one"}]):
            refused = await browser.request("PUT", "/api/accounts", {
                **request, "provider_binding": identity("beta")})
            assert refused.status == 400
            assert state.config_path.read_bytes() == before
            saved = await browser.request("PUT", "/api/accounts", request)
        assert saved.status == 200
        assert all(value not in saved.text for value in forbidden)
        assert "independent-http-password" not in saved.text
        current = json.loads(state.config_path.read_bytes())["credentials"]["entries"]
        assert next(e for e in current if e["endpoint"] == "R:two") == old_beta
        assert next(e for e in current if e["endpoint"] == "R:one")["provider_binding"] == identity()
        assert account.load_credentials().get_credentials("R:one") == (
            "independent-http-user", "independent-http-password")
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
        await browser.app.cleanup()

    asyncio.run(scenario())
