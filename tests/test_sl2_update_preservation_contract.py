"""Frozen oracle: SL-2 update-failure preservation contract (offline fixtures only).

Freezes the contract that any account-update attempt — successful or failed —
never destroys the last-good state: file bytes are preserved byte-for-byte on
every failure path, unselected entries and document sections are untouched,
credentials are never raw or exposed, stale CAS revisions refuse without
writing, legacy unmanaged state refuses without implicit migration, and the
accounts surface never mints a replayable rollback. Synthetic placeholders
only; no live update, VPN, or network activity.
"""
import json
import os

from cryptography.fernet import Fernet
import pytest

from nexus.management.accounts import AccountError, AccountStore
from nexus.management.configuration import ConfigurationError, ConfigurationStore, RevisionConflict
from nexus.management.profile_library import ProfileLibrary

BASE_DOCUMENT = {"advanced": {"keep": [1, 2]}, "port_map": {}}
USER = "synthetic-user"
PASSWORD = "synthetic-secret-not-real"


@pytest.fixture
def accounts(tmp_path):
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps(BASE_DOCUMENT), encoding="utf-8")
    key = tmp_path / "credential.key"
    key.write_bytes(Fernet.generate_key() + b"\n")
    return AccountStore(ConfigurationStore(path), key)


def save(accounts, endpoints, **kwargs):
    return accounts.save(
        expected_revision=accounts.snapshot()["configuration_revision"],
        endpoint_ids=endpoints,
        username=kwargs.get("username", USER),
        password=kwargs.get("password", PASSWORD),
    )


def no_temp_leftovers(accounts):
    assert not list(accounts.store.path.parent.glob(".nexus-config-*"))


def document(accounts):
    return json.loads(accounts.store.path.read_text(encoding="utf-8"))


# --- successful updates preserve everything outside the selected scope --------

def test_partial_selection_update_preserves_unselected_entries(accounts):
    save(accounts, ["Region:one", "Region:two"])
    before = document(accounts)["credentials"]["entries"]
    assert len(before) == 2

    result = save(accounts, ["Region:one", "Region:three"])
    assert result["state"] == "managed"
    entries = {entry["endpoint"]: entry for entry in document(accounts)["credentials"]["entries"]}
    assert set(entries) == {"Region:one", "Region:two", "Region:three"}
    assert entries["Region:two"] == next(e for e in before if e["endpoint"] == "Region:two")

    credentials = accounts.load_credentials()
    assert credentials.get_credentials("Region:two") == (USER, PASSWORD)
    assert credentials.get_credentials("Region:three") == (USER, PASSWORD)


def test_accounts_update_never_touches_unselected_sections(accounts):
    created = accounts.store.create_service(
        expected_revision=accounts.snapshot()["configuration_revision"],
        service_id="svc", port=18080, endpoint_ids=["Region:one"],
    )
    sections_before = {
        key: document(accounts)[key] for key in ("advanced", "port_map", "services", "ports")
        if key in document(accounts)
    }
    assert created["snapshot"]["revision"]

    save(accounts, ["Region:one"])
    sections_after = {
        key: document(accounts)[key] for key in ("advanced", "port_map", "services", "ports")
        if key in document(accounts)
    }
    assert sections_after == sections_before
    assert document(accounts)["services"]["18080"]["endpoint_ids"] == ["Region:one"]


# --- every failure path preserves last-good bytes -----------------------------

def test_stale_revision_refuses_without_writing(accounts):
    save(accounts, ["Region:one"])
    stale = accounts.snapshot()["configuration_revision"]
    created = accounts.store.create_service(
        expected_revision=stale, service_id="svc", port=18080, endpoint_ids=["Region:one"],
    )
    newer = created["snapshot"]["revision"]

    before = accounts.store.path.read_bytes()
    with pytest.raises(RevisionConflict):
        accounts.save(expected_revision=stale, endpoint_ids=["Region:one"],
                      username=USER, password=PASSWORD)
    assert accounts.store.path.read_bytes() == before
    assert accounts.snapshot()["configuration_revision"] == newer


def test_cas_conflict_preserves_newer_winner_bytes(accounts, tmp_path):
    save(accounts, ["Region:one"])
    stale = accounts.snapshot()["configuration_revision"]
    other = AccountStore(ConfigurationStore(accounts.store.path), accounts.key_path)

    save(other, ["Region:winner"])
    winner_bytes = accounts.store.path.read_bytes()

    with pytest.raises(RevisionConflict):
        accounts.save(expected_revision=stale, endpoint_ids=["Region:loser"],
                      username=USER, password=PASSWORD)
    assert accounts.store.path.read_bytes() == winner_bytes
    entries = {entry["endpoint"] for entry in document(accounts)["credentials"]["entries"]}
    assert entries == {"Region:one", "Region:winner"}
    assert "Region:loser" not in entries


def test_atomic_replace_failure_preserves_bytes_and_cleans_temp(accounts, monkeypatch):
    save(accounts, ["Region:one"])
    before = accounts.store.path.read_bytes()
    revision = accounts.snapshot()["configuration_revision"]

    def fail(*_args):
        raise OSError("synthetic-io-failure")

    with monkeypatch.context() as scoped:
        scoped.setattr(os, "replace", fail)
        with pytest.raises(AccountError) as caught:
            accounts.save(expected_revision=revision, endpoint_ids=["Region:one"],
                          username=USER, password=PASSWORD)
        assert PASSWORD not in repr(caught.value)
        assert str(accounts.store.path) not in repr(caught.value)
        assert accounts.store.path.read_bytes() == before
        no_temp_leftovers(accounts)
        assert accounts.store._rollbacks == {}

    recovered = save(accounts, ["Region:one"])
    assert recovered["state"] == "managed"
    assert len(document(accounts)["credentials"]["entries"]) == 1


def test_transaction_failure_before_replace_preserves_bytes(accounts, monkeypatch):
    save(accounts, ["Region:one"])
    before = accounts.store.path.read_bytes()
    revision = accounts.snapshot()["configuration_revision"]

    def fail(*_args):
        raise ConfigurationError("synthetic-transaction-failure")

    monkeypatch.setattr(accounts.store, "_replace", fail)
    with pytest.raises(AccountError) as caught:
        accounts.save(expected_revision=revision, endpoint_ids=["Region:one"],
                      username=USER, password=PASSWORD)
    assert PASSWORD not in repr(caught.value)
    assert accounts.store.path.read_bytes() == before
    no_temp_leftovers(accounts)
    assert accounts.store._rollbacks == {}


def test_encryption_failure_preserves_last_good_bytes(accounts, monkeypatch):
    save(accounts, ["Region:one"])
    before = accounts.store.path.read_bytes()
    revision = accounts.snapshot()["configuration_revision"]

    def fail(*_args, **_kwargs):
        raise RuntimeError("synthetic-encryption-failure")

    monkeypatch.setattr("nexus.management.accounts.encrypt_secret", fail)
    with pytest.raises(AccountError) as caught:
        accounts.save(expected_revision=revision, endpoint_ids=["Region:one"],
                      username=USER, password=PASSWORD)
    assert PASSWORD not in repr(caught.value)
    assert accounts.store.path.read_bytes() == before
    no_temp_leftovers(accounts)
    assert accounts.store._rollbacks == {}


def test_key_rotation_without_migration_refuses_and_preserves_bytes(accounts, tmp_path):
    save(accounts, ["Region:one"])
    before = accounts.store.path.read_bytes()
    revision = accounts.snapshot()["configuration_revision"]
    accounts.key_path.write_bytes(Fernet.generate_key() + b"\n")

    with pytest.raises(AccountError):
        accounts.save(expected_revision=revision, endpoint_ids=["Region:one"],
                      username=USER, password=PASSWORD)
    with pytest.raises(AccountError):
        accounts.load_credentials()
    assert accounts.store.path.read_bytes() == before
    no_temp_leftovers(accounts)


def test_malformed_state_update_failure_preserves_bytes(accounts):
    accounts.store.path.write_text(json.dumps({
        "advanced": {"keep": [1, 2]}, "port_map": {},
        "credentials": {
            "management_version": 1,
            "fernet_key_file": str(accounts.key_path),
            "entries": [{"endpoint": "Region:one", "password": "plaintext-not-real"}],
        },
    }), encoding="utf-8")
    before = accounts.store.path.read_bytes()

    with pytest.raises(AccountError):
        accounts.save(expected_revision=accounts.store.snapshot()["revision"],
                      endpoint_ids=["Region:one"], username=USER, password=PASSWORD)
    assert accounts.store.path.read_bytes() == before
    no_temp_leftovers(accounts)


def test_legacy_unmanaged_refuses_save_and_load_without_writing(accounts):
    raw = json.dumps({
        "advanced": {"keep": [1, 2]}, "port_map": {},
        "credentials": {"entries": [
            {"endpoint": "Region:legacy", "username": "legacy-user", "password": "legacy-secret"},
        ]},
    }, indent=2).encode("utf-8")
    accounts.store.path.write_bytes(raw)

    snapshot = accounts.snapshot()
    assert snapshot["state"] == "legacy_unmanaged"
    assert snapshot["account_revision"] == "legacy_unmanaged"
    assert "legacy-secret" not in json.dumps(snapshot)

    with pytest.raises(AccountError):
        accounts.save(expected_revision=accounts.store.snapshot()["revision"],
                      endpoint_ids=["Region:one"], username=USER, password=PASSWORD)
    with pytest.raises(AccountError, match="explicit migration"):
        accounts.load_credentials()
    assert accounts.store.path.read_bytes() == raw
    no_temp_leftovers(accounts)
    assert accounts.store._rollbacks == {}


# --- credential hygiene and rollback non-replayability ------------------------

def test_stored_bytes_and_snapshots_never_expose_credentials(accounts):
    save(accounts, ["Region:one", "Region:two"])
    raw = accounts.store.path.read_bytes()
    assert USER.encode("utf-8") not in raw
    assert PASSWORD.encode("utf-8") not in raw
    for entry in document(accounts)["credentials"]["entries"]:
        assert set(entry) == {"endpoint", "username_encrypted", "password_encrypted"}

    snapshot = accounts.snapshot()
    assert set(snapshot) == {
        "configuration_revision", "account_revision", "accounts", "state", "live_verification",
    }
    assert snapshot["live_verification"] == "not_run"
    assert snapshot["accounts"] == [
        {"endpoint_id": "Region:one", "configured": True},
        {"endpoint_id": "Region:two", "configured": True},
    ]
    assert USER not in json.dumps(snapshot)
    assert PASSWORD not in json.dumps(snapshot)


def test_load_credentials_stale_revision_refuses_without_writing(accounts):
    save(accounts, ["Region:one"])
    stale = accounts.store.snapshot()["revision"]
    accounts.store.create_service(
        expected_revision=stale, service_id="svc", port=18080, endpoint_ids=["Region:one"],
    )
    before = accounts.store.path.read_bytes()
    with pytest.raises(RevisionConflict):
        accounts.load_credentials(expected_revision=stale)
    assert accounts.store.path.read_bytes() == before


def test_accounts_save_discards_rollback_non_replayable(accounts):
    result = save(accounts, ["Region:one"])
    assert "rollback_token" not in result
    assert accounts.store._rollbacks == {}
    with pytest.raises(ConfigurationError):
        accounts.store.rollback(expected_revision=result["configuration_revision"],
                                rollback_token="0" * 32)


# --- library surface has no silent update path --------------------------------

def test_profile_library_exposes_no_update_or_delete_surface(tmp_path):
    library = ProfileLibrary(tmp_path / "profiles")
    for name in ("update", "replace", "replace_profile", "delete", "remove", "edit"):
        assert not hasattr(library, name), f"library silently exposes {name}()"


BARE_SYNTHETIC = b"remote synthetic.invalid 1194\n<ca>SYNTHETIC CA</ca>\nauth-user-pass\n"


def test_profile_import_hold_preserves_root_untouched(tmp_path):
    root = tmp_path / "profiles"
    library = ProfileLibrary(root)
    result = library.import_profile("North", "a.ovpn", BARE_SYNTHETIC)
    assert result["outcome"] == "validation_hold"
    assert result["reasons"]
    leftovers = [p.name for p in root.rglob("*") if p.suffix in (".ovpn", ".tmp")]
    assert not leftovers