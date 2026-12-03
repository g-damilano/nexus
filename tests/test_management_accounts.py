"""Synthetic offline qualification of the canonical account persistence boundary."""
import json
import os

from cryptography.fernet import Fernet
import pytest

from nexus.management.accounts import AccountError, AccountStore
from nexus.management.configuration import ConfigurationError, ConfigurationStore, RevisionConflict
from nexus.runtime_config import RuntimeConfig
from nexus.utilities.credentials_store import CredentialsStore


@pytest.fixture
def accounts(tmp_path):
    path = tmp_path / "configuration.json"
    path.write_text('{"advanced": {"keep": [1, 2]}, "port_map": {}}', encoding="utf-8")
    key = tmp_path / "credential.key"
    key.write_bytes(Fernet.generate_key() + b"\n")
    return AccountStore(ConfigurationStore(path), key)


def save(accounts, endpoints=None, **kwargs):
    return accounts.save(
        expected_revision=accounts.snapshot()["configuration_revision"],
        endpoint_ids=["Region:one"] if endpoints is None else endpoints,
        username=kwargs.get("username", "synthetic-user"),
        password=kwargs.get("password", "synthetic-password"),
    )


def test_schema_encrypted_restart_runtime_compatibility(accounts):
    before = accounts.snapshot()
    assert before["state"] == "unconfigured"
    assert before["account_revision"] == "unset"
    result = save(accounts, ["Region:one", "Else:two"])
    assert result["state"] == "managed"
    assert result["live_verification"] == "not_run"
    assert result["accounts"] == [
        {"endpoint_id": "Else:two", "configured": True},
        {"endpoint_id": "Region:one", "configured": True},
    ]
    disk = accounts.store.path.read_text(encoding="utf-8")
    for value in ("synthetic-user", "synthetic-password"):
        assert value not in disk
        assert value not in repr(result)
    assert "encrypted" not in repr(result)
    assert str(accounts.key_path) not in repr(result)
    document = json.loads(disk)
    assert document["advanced"] == {"keep": [1, 2]}
    assert set(document["credentials"]) == {"management_version", "fernet_key_file", "entries"}
    assert document["credentials"]["fernet_key_file"] == str(accounts.key_path)
    restarted = AccountStore(ConfigurationStore(accounts.store.path), accounts.key_path)
    loaded = restarted.load_credentials(expected_revision=result["configuration_revision"])
    assert type(loaded) is CredentialsStore
    assert loaded.get_credentials("Region:one") == ("synthetic-user", "synthetic-password")
    assert loaded.get_credentials("Region:other") is None
    assert loaded.get_credentials("*") is None
    loaded.set_credentials("Other:three", "u", "p")
    assert restarted.load_credentials().get_credentials("Other:three") is None
    assert RuntimeConfig.load(accounts.store.path).credentials["Else:two"] == (
        "synthetic-user", "synthetic-password",
    )
    assert accounts.store._rollbacks == {}


def test_exact_upsert_keeps_other_ciphertext(accounts):
    save(accounts, ["A:one", "B:two"])
    previous = json.loads(accounts.store.path.read_bytes())["credentials"]["entries"][1]
    save(accounts, ["A:one"], password="new-password")
    entries = json.loads(accounts.store.path.read_bytes())["credentials"]["entries"]
    assert entries[0] == previous
    loaded = accounts.load_credentials()
    assert loaded.get_credentials("A:one")[1] == "new-password"
    assert loaded.get_credentials("B:two")[1] == "synthetic-password"


@pytest.mark.parametrize("endpoints", [
    None, [], ["*"], ["Region"], ["Region:"], [":one"], ["R:*"], ["R:?"], ["R:[one]"],
    [" R:one"], ["R:one\n"], ["R:\0"], ["R:one", "R:one"], "R:one", {"R:one"},
    ["R:one"] * 129, [1], [None],
])
def test_reject_endpoint_selection(accounts, endpoints):
    before = accounts.store.path.read_bytes()
    with pytest.raises(AccountError):
        accounts.save(
            expected_revision=accounts.snapshot()["configuration_revision"],
            endpoint_ids=endpoints, username="u", password="p",
        )
    assert accounts.store.path.read_bytes() == before


@pytest.mark.parametrize("field", ["username", "password"])
@pytest.mark.parametrize("value", ["", None, 1, "x" * 1025, "x\n", "x\r", "x\0"])
def test_bounded_secret_validation(accounts, field, value):
    before = accounts.store.path.read_bytes()
    with pytest.raises(AccountError) as caught:
        save(accounts, **{field: value})
    assert "synthetic-password" not in repr(caught.value)
    assert accounts.store.path.read_bytes() == before


def test_maximum_selection_and_secret_bounds(accounts):
    result = save(accounts, [f"R:{i}" for i in range(128)], username="u" * 1024, password="p" * 1024)
    assert len(result["accounts"]) == 128


@pytest.mark.parametrize("section", [
    {"entries": [{"endpoint": "*", "username": "private-u", "password": "private-p"}]},
    {"entries": [], "fernet_key": "foreign-private-key"},
    {"entries": [], "fernet_key_env": "FOREIGN"},
    {"entries": [], "fernet_key_file": "/foreign/key"},
    {"entries": [], "unknown": "private-data"},
    {"management_version": 2, "entries": []},
])
def test_legacy_byte_preservation(accounts, section):
    accounts.store.path.write_text(json.dumps({"credentials": section}, indent=3), encoding="utf-8")
    previous = accounts.store.path.read_bytes()
    snapshot = accounts.snapshot()
    assert snapshot["state"] == "legacy_unmanaged"
    assert snapshot["accounts"] == []
    assert "private" not in repr(snapshot)
    with pytest.raises(AccountError):
        save(accounts)
    with pytest.raises(AccountError):
        accounts.load_credentials()
    assert accounts.store.path.read_bytes() == previous


@pytest.mark.parametrize("section", [None, [], "", {"entries": None}, {"entries": [1]},
    {"management_version": 1, "entries": []}])
def test_malformed_fail_closed(accounts, section):
    accounts.store.path.write_text(json.dumps({"credentials": section}), encoding="utf-8")
    previous = accounts.store.path.read_bytes()
    with pytest.raises(AccountError):
        accounts.snapshot()
    with pytest.raises(AccountError):
        accounts.load_credentials()
    with pytest.raises(AccountError):
        accounts.save(expected_revision=accounts.store.snapshot()["revision"],
                      endpoint_ids=["R:one"], username="u", password="p")
    assert accounts.store.path.read_bytes() == previous


@pytest.mark.parametrize("section", [{}, {"entries": []}])
def test_empty_section_allowed(accounts, section):
    accounts.store.path.write_text(json.dumps({"credentials": section}), encoding="utf-8")
    assert save(accounts)["state"] == "managed"


@pytest.mark.parametrize("fault", ["missing", "invalid", "wrong", "directory", "hardlink"])
def test_key_failure_no_changes_or_leaks(accounts, tmp_path, fault):
    save(accounts)
    previous = accounts.store.path.read_bytes()
    revision = accounts.store.snapshot()["revision"]
    if fault == "missing":
        accounts.key_path.unlink()
    elif fault == "invalid":
        accounts.key_path.write_bytes(b"private-invalid-key")
    elif fault == "wrong":
        accounts.key_path.write_bytes(Fernet.generate_key())
    elif fault == "directory":
        accounts.key_path.unlink()
        accounts.key_path.mkdir()
    else:
        os.link(accounts.key_path, tmp_path / "key-link")
    for action in (
        accounts.snapshot, accounts.load_credentials,
        lambda: accounts.save(expected_revision=revision, endpoint_ids=["R:new"], username="u", password="p"),
    ):
        with pytest.raises(AccountError) as caught:
            action()
        assert str(accounts.key_path) not in repr(caught.value)
        assert "private-invalid-key" not in repr(caught.value)
        assert caught.value.__cause__ is None
    assert accounts.store.path.read_bytes() == previous


@pytest.mark.parametrize("fault", ["ciphertext", "duplicate", "wildcard", "inline", "unknown_entry"])
def test_managed_tampering(accounts, fault):
    save(accounts)
    document = json.loads(accounts.store.path.read_bytes())
    section = document["credentials"]
    if fault == "ciphertext":
        section["entries"][0]["password_encrypted"] = "private-bad-token"
    elif fault == "duplicate":
        section["entries"].append(dict(section["entries"][0]))
    elif fault == "wildcard":
        section["entries"][0]["endpoint"] = "*"
    elif fault == "inline":
        section["fernet_key"] = "private-inline-key"
    else:
        section["entries"][0]["password"] = "private-password"
    accounts.store.path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(AccountError) as caught:
        accounts.snapshot()
    assert "private" not in repr(caught.value)
    with pytest.raises(AccountError):
        accounts.load_credentials()


def test_control_revision_cas_and_account_revision_independence(accounts):
    account = save(accounts)
    updated = accounts.store.create_service(
        expected_revision=account["configuration_revision"], service_id="test",
        port=18080, endpoint_ids=["Region:one"],
    )
    current = accounts.snapshot()
    assert current["configuration_revision"] == updated["snapshot"]["revision"]
    assert current["account_revision"] == account["account_revision"]
    with pytest.raises(RevisionConflict):
        accounts.load_credentials(expected_revision=account["configuration_revision"])
    with pytest.raises(RevisionConflict):
        accounts.save(expected_revision=account["configuration_revision"],
                      endpoint_ids=["R:new"], username="u", password="p")
    changed = save(accounts)
    assert changed["account_revision"] != current["account_revision"]


def test_failed_write_preserves_previous_bytes_and_rollback(accounts, monkeypatch):
    save(accounts)
    before = accounts.store.path.read_bytes()
    revision = accounts.store.snapshot()["revision"]
    def fail(*_args):
        raise ConfigurationError("private-path-or-secret")
    monkeypatch.setattr(accounts.store, "_replace", fail)
    with pytest.raises(AccountError) as caught:
        accounts.save(expected_revision=revision, endpoint_ids=["R:new"], username="u", password="p")
    assert "private" not in repr(caught.value)
    assert accounts.store.path.read_bytes() == before
    assert accounts.store._rollbacks == {}


def test_no_returned_or_retained_account_rollback(accounts):
    result = save(accounts)
    assert "rollback_token" not in result
    with pytest.raises(ConfigurationError):
        accounts.store.rollback(expected_revision=result["configuration_revision"], rollback_token="unavailable")


def test_missing_configuration_not_initialized(accounts):
    accounts.store.path.unlink()
    with pytest.raises(ConfigurationError):
        accounts.load_credentials()
    assert not accounts.store.path.exists()


def test_atomic_replace_failure_removes_temporary_file(accounts, monkeypatch):
    save(accounts)
    previous = accounts.store.path.read_bytes()
    revision = accounts.store.snapshot()["revision"]
    def fail(*_args):
        raise OSError("private-failure")
    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(AccountError):
        accounts.save(expected_revision=revision, endpoint_ids=["R:new"], username="u", password="p")
    assert accounts.store.path.read_bytes() == previous
    assert not list(accounts.store.path.parent.glob(".nexus-config-*"))


def test_same_revision_concurrent_writers_have_one_winner(accounts):
    from concurrent.futures import ThreadPoolExecutor
    revision = accounts.snapshot()["configuration_revision"]
    other = AccountStore(ConfigurationStore(accounts.store.path), accounts.key_path)
    def attempt(account, endpoint):
        try:
            account.save(expected_revision=revision, endpoint_ids=[endpoint], username="u", password="p")
            return "saved"
        except RevisionConflict:
            return "conflict"
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(attempt, account, endpoint)
                   for account, endpoint in [(accounts, "R:one"), (other, "R:two")]]
        assert sorted(future.result() for future in futures) == ["conflict", "saved"]
    assert len(accounts.snapshot()["accounts"]) == 1


def test_linked_key_rejected_before_read(accounts, monkeypatch):
    from pathlib import Path
    original = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink",
                        lambda path: path == accounts.key_path or original(path))
    with pytest.raises(AccountError):
        accounts.load_credentials()


def test_empty_matching_key_source_allowed(accounts):
    accounts.store.path.write_text(json.dumps({
        "credentials": {"entries": [], "fernet_key_file": str(accounts.key_path)},
    }), encoding="utf-8")
    assert save(accounts)["state"] == "managed"


def test_legacy_account_revision_never_hashes_plaintext_secrets(accounts):
    snapshots = []
    for password in ("low-entropy-one", "low-entropy-two"):
        raw = json.dumps({
            "credentials": {"entries": [
                {"endpoint": "*", "username": "legacy-user", "password": password},
            ]},
        }, indent=3).encode("utf-8")
        accounts.store.path.write_bytes(raw)
        snapshot = accounts.snapshot()
        snapshots.append(snapshot)
        assert snapshot["account_revision"] == "legacy_unmanaged"
        with pytest.raises(AccountError):
            accounts.save(
                expected_revision=snapshot["configuration_revision"],
                endpoint_ids=["R:one"], username="new-user", password="new-password",
            )
        assert accounts.store.path.read_bytes() == raw
    assert snapshots[0]["account_revision"] == snapshots[1]["account_revision"]
    assert snapshots[0]["configuration_revision"] != snapshots[1]["configuration_revision"]


@pytest.mark.parametrize("section", [{}, {"entries": []}])
def test_unconfigured_account_revision_is_fixed(accounts, section):
    accounts.store.path.write_text(json.dumps({"credentials": section}), encoding="utf-8")
    assert accounts.snapshot()["account_revision"] == "unset"
