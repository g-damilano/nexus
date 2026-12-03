"""Independent round-11 counterexamples; synthetic files and no runtime actions."""
import json
import time
from unittest.mock import AsyncMock

from cryptography.fernet import Fernet
import pytest

from nexus.management import accounts as account_module
from nexus.management.accounts import AccountError, AccountStore
from nexus.management.configuration import ConfigurationError, ConfigurationStore, RevisionConflict
from nexus.management.integration import QualificationRegistry, build_managed_control
from nexus.management.service_control import QualificationProof


@pytest.fixture
def reviewed_accounts(tmp_path):
    configuration = tmp_path / "configuration.json"
    configuration.write_bytes(b'{\n "port_map": {}, "untouched": {"value": 17}\n}\n')
    key = tmp_path / "credential.key"
    key.write_bytes(Fernet.generate_key())
    return AccountStore(ConfigurationStore(configuration), key)


def _save(accounts, **changes):
    request = {
        "expected_revision": accounts.snapshot()["configuration_revision"],
        "endpoint_ids": ["North:one"],
        "username": "review-user",
        "password": "review-password",
    }
    request.update(changes)
    return accounts.save(**request)


@pytest.mark.parametrize("document", [
    b'{"credentials": {}, "credentials": {"entries": []}}',
    b'{"credentials": {"entries": [], "entries": []}}',
    b'{"credentials": {"management_version": 1, "management_version": 2}}',
])
def test_duplicate_account_json_never_becomes_last_wins(reviewed_accounts, document):
    accounts = reviewed_accounts
    accounts.store.path.write_bytes(document)
    for action in (
        accounts.snapshot,
        accounts.load_credentials,
        lambda: accounts.save(expected_revision="untrusted", endpoint_ids=["North:one"],
                              username="review-user", password="review-password"),
    ):
        with pytest.raises(ConfigurationError):
            action()
        assert accounts.store.path.read_bytes() == document


def test_runtime_load_has_no_region_or_wildcard_fallback(reviewed_accounts):
    accounts = reviewed_accounts
    _save(accounts, endpoint_ids=["North:one", "South:two"])
    loaded = accounts.load_credentials()
    assert set(loaded.list_credentials()) == {"North:one", "South:two"}
    for endpoint in ("North", "*", "North:other", "South:other", "Else:one"):
        assert loaded.get_credentials(endpoint) is None


def test_prior_configuration_rollback_cannot_undo_new_account_save(reviewed_accounts):
    accounts = reviewed_accounts
    created = accounts.store.create_service(
        expected_revision=accounts.store.snapshot()["revision"], service_id="review",
        port=18081, endpoint_ids=["North:one"],
    )
    _save(accounts)
    after_accounts = accounts.store.path.read_bytes()
    with pytest.raises(ConfigurationError):
        accounts.store.rollback(
            expected_revision=created["snapshot"]["revision"],
            rollback_token=created["rollback_token"],
        )
    assert accounts.store.path.read_bytes() == after_accounts
    assert accounts.load_credentials().get_credentials("North:one") == (
        "review-user", "review-password",
    )


def test_second_ciphertext_failure_never_replaces_file(reviewed_accounts, monkeypatch):
    accounts = reviewed_accounts
    _save(accounts)
    before = accounts.store.path.read_bytes()
    original = account_module.encrypt_secret
    calls = []

    def failing_encrypt(value, key):
        calls.append(None)
        if len(calls) == 2:
            raise RuntimeError("review-password private encryption failure")
        return original(value, key)

    monkeypatch.setattr(account_module, "encrypt_secret", failing_encrypt)
    with pytest.raises(AccountError) as caught:
        _save(accounts, endpoint_ids=["North:one", "South:two"])
    assert len(calls) == 2
    assert "review-password" not in str(caught.value)
    assert caught.value.__cause__ is None
    assert accounts.store.path.read_bytes() == before
    assert accounts.store._rollbacks == {}
    assert not list(accounts.store.path.parent.glob(".nexus-config-*"))


def test_raw_document_change_invalidates_cas_but_not_account_proof_revision(reviewed_accounts):
    accounts = reviewed_accounts
    saved = _save(accounts)
    accounts.store.path.write_bytes(accounts.store.path.read_bytes() + b"\n")
    current = accounts.snapshot()
    assert current["account_revision"] == saved["account_revision"]
    assert current["configuration_revision"] != saved["configuration_revision"]
    with pytest.raises(RevisionConflict):
        accounts.load_credentials(expected_revision=saved["configuration_revision"])
    with pytest.raises(RevisionConflict):
        _save(accounts, expected_revision=saved["configuration_revision"])


def test_managed_unknown_field_is_not_silently_replaced(reviewed_accounts):
    accounts = reviewed_accounts
    _save(accounts)
    document = json.loads(accounts.store.path.read_bytes())
    document["credentials"]["future_policy"] = {"retain": "private-marker"}
    accounts.store.path.write_text(json.dumps(document), encoding="utf-8")
    before = accounts.store.path.read_bytes()
    revision = accounts.store.snapshot()["revision"]
    with pytest.raises(AccountError):
        accounts.save(expected_revision=revision, endpoint_ids=["North:one"],
                      username="new-user", password="new-password")
    assert accounts.store.path.read_bytes() == before


def test_metadata_does_not_serialize_stored_material(reviewed_accounts):
    accounts = reviewed_accounts
    _save(accounts)
    metadata = json.dumps(accounts.snapshot(), sort_keys=True)
    section = json.loads(accounts.store.path.read_bytes())["credentials"]
    forbidden = [
        "review-user", "review-password", str(accounts.key_path),
        accounts.key_path.read_text(),
        section["entries"][0]["username_encrypted"],
        section["entries"][0]["password_encrypted"],
    ]
    assert all(value not in metadata for value in forbidden)


@pytest.fixture
def reviewed_binding(reviewed_accounts):
    accounts = reviewed_accounts
    profiles = accounts.store.path.parent / "profiles"
    region = profiles / "North"
    region.mkdir(parents=True)
    (region / "one.ovpn").write_text(
        "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
        "<ca>\nSYNTHETIC CA\n</ca>\n", encoding="utf-8",
    )
    accounts.store.path.write_text(json.dumps({
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"18081": "North"}, "port_redistribution": {},
        "services": {"18081": {"service_id": "review", "endpoint_ids": ["North:one"]}},
    }), encoding="utf-8")
    _save(accounts)
    return accounts, profiles


def _binding(accounts, profiles, **options):
    return build_managed_control(
        accounts.store, profiles, key_path=accounts.key_path,
        environment_revision="synthetic-review-environment", **options,
    )


def _target(control):
    return control._intent(control.store.snapshot(), "review")


def _synthetic_proof(control):
    """Simulated trusted claims only, never acquired live evidence."""
    target = _target(control)
    now = time.time()
    return QualificationProof(
        target.service_id, target.configuration_revision, target.desired_revision,
        control.adapter.profile_fingerprints(target),
        control.context_provider().account_revision, "synthetic-review-environment",
        now - 1, now + 60, scope="live", checks=control.REQUIRED_CHECKS,
    )


@pytest.mark.asyncio
async def test_retained_stop_survives_secret_mutation_and_account_key_loss(reviewed_binding, monkeypatch):
    accounts, profiles = reviewed_binding
    control = _binding(accounts, profiles)
    target = _target(control)
    runtime = control.adapter.runtime
    runtime.credentials_store.set_credentials("North:one", "changed-user", "changed-password")
    accounts.key_path.unlink()
    with pytest.raises(AccountError):
        accounts.snapshot()
    assert not control.adapter.validate(target)
    cleanup = AsyncMock()
    monkeypatch.setattr(runtime, "stop_service", cleanup)
    await control.adapter.stop(target)
    cleanup.assert_awaited_once_with("review", authority=control.adapter._authority)


@pytest.mark.parametrize("revocation", [False, 1, "exception"])
def test_cached_proof_does_not_cache_authorization(reviewed_binding, revocation):
    accounts, profiles = reviewed_binding
    permission = [True]

    def authorization():
        if permission[0] == "exception":
            raise RuntimeError("synthetic authorization unavailable")
        return permission[0]

    proofs = QualificationRegistry()
    control = _binding(accounts, profiles, qualification_registry=proofs,
                       authorization_provider=authorization)
    proofs.record(_synthetic_proof(control))
    assert control._qualification_failure(_target(control)) is None
    permission[0] = revocation
    assert control._qualification_failure(_target(control)) in {
        "execution_not_authorized", "qualification_unavailable",
    }
    assert not control.adapter.runtime.active_service_ids


def test_old_proof_cannot_authorize_rebound_new_credentials(reviewed_binding):
    accounts, profiles = reviewed_binding
    proofs = QualificationRegistry()
    original = _binding(accounts, profiles, qualification_registry=proofs,
                        authorization_provider=lambda: True)
    proofs.record(_synthetic_proof(original))
    assert original._qualification_failure(_target(original)) is None
    _save(accounts, password="review-password-rotated")
    rebound = _binding(accounts, profiles, qualification_registry=proofs,
                       authorization_provider=lambda: True)
    assert original.adapter.runtime.credentials_store.get_credentials("North:one")[1] == "review-password"
    assert rebound.adapter.runtime.credentials_store.get_credentials("North:one")[1] == "review-password-rotated"
    assert rebound._qualification_failure(_target(rebound)) == "qualification_unavailable"
    proofs.record(_synthetic_proof(rebound))
    assert rebound._qualification_failure(_target(rebound)) is None
    assert not original.adapter.runtime.active_service_ids
    assert not rebound.adapter.runtime.active_service_ids


def test_managed_dns_cache_ignores_synthetic_foreign_environment(reviewed_binding, monkeypatch):
    accounts, profiles = reviewed_binding
    foreign = accounts.store.path.parent / "synthetic-foreign-cache.json"
    foreign.write_text(json.dumps({"North:one": ["192.0.2.199"]}), encoding="utf-8")
    original_bytes = foreign.read_bytes()
    monkeypatch.setenv("NEXUS_DNS_STATE", str(foreign))
    control = _binding(accounts, profiles)
    executor = control.adapter.runtime.connection_executor
    assert executor._dns_state_path == accounts.store.path.parent / "dns-state.json"
    assert executor._persisted_dns_servers == {}
    assert foreign.read_bytes() == original_bytes
    target = _target(control)
    assert control.adapter.validate(target)
    executor._dns_state_path = foreign
    assert not control.adapter.validate(target)


def test_actual_constructor_listener_mismatch_is_rejected(reviewed_binding, monkeypatch):
    from nexus.runtime import NexusRuntime

    accounts, profiles = reviewed_binding
    original = NexusRuntime.__init__
    constructed = []

    def changed(runtime, **options):
        original(runtime, **options)
        runtime.host = "0.0.0.0"
        constructed.append(runtime)

    monkeypatch.setattr(NexusRuntime, "__init__", changed)
    with pytest.raises(ConfigurationError, match="construction"):
        _binding(accounts, profiles)
    assert len(constructed) == 1
    assert constructed[0]._managed_control_authority is None
    assert not constructed[0].active_service_ids


@pytest.mark.parametrize("extra", [
    {"authorized": True},
    {"qualification_registry": {"scope": "live"}},
    {"account_revision": "synthetic-proof", "environment_revision": "synthetic-environment"},
])
def test_account_http_cannot_introduce_execution_authority(tmp_path, extra):
    import asyncio

    from nexus.management.bootstrap import prepare_state
    from tests.test_management_service_control_http import Requests

    state = prepare_state(tmp_path / "state")
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        before = state.config_path.read_bytes()
        response = await browser.request("GET", "/api/accounts")
        revision = json.loads(response.text)["configuration_revision"]
        response = await browser.request("PUT", "/api/accounts", {
            "expected_revision": revision, "endpoint_ids": ["North:one"],
            "username": "review-user", "password": "review-password", **extra,
        })
        assert response.status == 400
        assert "review-password" not in response.text
        assert "review-user" not in response.text
        assert state.config_path.read_bytes() == before
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()

    asyncio.run(scenario())
