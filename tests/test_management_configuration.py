"""Synthetic, file-only management configuration qualification."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
import threading

import pytest

from nexus.management.configuration import ConfigurationError, ConfigurationStore, RevisionConflict


def store_for(tmp_path, document=None):
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({} if document is None else document), encoding="utf-8")
    return ConfigurationStore(path), path


def create(store, **changes):
    arguments = {
        "expected_revision": store.snapshot()["revision"],
        "service_id": "synthetic-service",
        "port": 18080,
        "endpoint_ids": ["east:a", "west:b"],
    }
    arguments.update(changes)
    return store.create_service(**arguments)


def test_empty_state_never_infers_runtime_defaults(tmp_path):
    store, path = store_for(tmp_path)
    before = path.read_bytes()
    snapshot = store.snapshot()
    assert snapshot["services"] == []
    assert snapshot["state"] == "persisted_desired"
    assert snapshot["runtime_applied"] is False
    assert path.read_bytes() == before
    created = create(store)
    assert [s["port"] for s in created["snapshot"]["services"]] == [18080]
    removed = store.remove_service(
        expected_revision=created["snapshot"]["revision"], service_id="synthetic-service",
    )
    assert removed["snapshot"]["services"] == []
    assert json.loads(path.read_bytes())["port_map"] == {}


@pytest.mark.parametrize("document", [{"port_map": {}}, {"ports": {}}])
def test_explicit_empty_legacy_mapping_remains_empty(tmp_path, document):
    store, path = store_for(tmp_path, document)
    assert store.snapshot()["services"] == []
    result = create(store)
    assert len(result["snapshot"]["services"]) == 1
    assert set(json.loads(path.read_bytes())) == set(document) | {"services"}


def test_preserves_unreadable_encrypted_envelopes_unknown_fields_and_advanced_settings(tmp_path):
    envelope = {
        "fernet_key_file": "nonexistent-synthetic-key",
        "entries": [{
            "endpoint": "east:a", "username_encrypted": "opaque-not-fernet",
            "password_encrypted": "opaque-password", "future_secret": "do-not-return",
        }],
    }
    document = {
        "credentials": envelope,
        "host": "127.0.0.1", "dry_run": True,
        "future": {"token": "private-unknown", "list": [1, 2]},
        "vpn_pool_roles": {"*": {"main": 3, "advanced": "preserved"}},
        "vpn_dns_fallback": {"default": ["192.0.2.1"]},
        "metrics_server": {"enabled": False, "host": "127.0.0.1", "port": 18001},
    }
    store, path = store_for(tmp_path, document)
    initial = store.snapshot()
    result = create(store)
    edited = store.edit_service(
        expected_revision=result["snapshot"]["revision"], service_id="synthetic-service",
        endpoint_ids=["east:a"], region="east",
    )
    persisted = json.loads(path.read_bytes())
    for key, value in document.items():
        assert persisted[key] == value
    safe = json.dumps([initial, result, edited])
    for secret in ["opaque-not-fernet", "opaque-password", "do-not-return", "private-unknown",
                   "nonexistent-synthetic-key", "credentials", "future_secret"]:
        assert secret not in safe
    assert edited["snapshot"]["services"][0]["desired_revision"] == 2
    assert edited["snapshot"]["services"][0]["recorded_applied_revision"] is None


def test_plain_credentials_never_enter_safe_projection(tmp_path):
    store, path = store_for(tmp_path, {
        "credentials": {"entries": [{"endpoint": "east:a", "username": "user-secret",
                                      "password": "password-secret"}]},
    })
    result = create(store)
    assert "user-secret" not in json.dumps(result)
    assert "password-secret" not in json.dumps(result)
    assert json.loads(path.read_bytes())["credentials"]["entries"][0]["password"] == "password-secret"


def test_edit_preserves_stable_identity_and_recorded_applied_revision(tmp_path):
    store, path = store_for(tmp_path, {
        "port_map": {"18080": "east"},
        "services": {"18080": {"service_id": "stable", "endpoint_ids": ["east:a"],
                               "desired_revision": 3, "applied_revision": 2}},
    })
    result = store.edit_service(
        expected_revision=store.snapshot()["revision"], service_id="stable",
        port=18081, endpoint_ids=["west:b"], region="west",
    )
    service = result["snapshot"]["services"][0]
    assert service == {
        "service_id": "stable", "port": 18081, "region": "west", "endpoint_ids": ["west:b"],
        "desired_revision": 4, "recorded_applied_revision": 2,
        "configured_address": "http://127.0.0.1:18081",
    }
    assert result["snapshot"]["runtime_applied"] is False
    assert json.loads(path.read_bytes())["services"]["18081"]["applied_revision"] == 2


@pytest.mark.parametrize("host,expected", [
    ("127.0.0.1", "http://127.0.0.1:9010"),
    ("0.0.0.0", "http://127.0.0.1:9010"),
    ("::", "http://[::1]:9010"),
    ("::1", "http://[::1]:9010"),
    ("192.0.2.5", "http://192.0.2.5:9010"),
    ("localhost", "http://localhost:9010"),
    ("unverified.example", None),
    ("https://private-user:secret@example.invalid", None),
    (None, None),
    (1, None),
    (True, None),
])
def test_configured_address_is_intent_not_an_availability_claim(tmp_path, host, expected):
    store, path = store_for(tmp_path, {"host": host, "port_map": {"9010": "*"}})
    before = path.read_bytes()
    view = store.snapshot()
    assert view["services"][0]["configured_address"] == expected
    assert view["runtime_applied"] is False
    assert path.read_bytes() == before


def test_snapshot_is_a_defensive_projection(tmp_path):
    store, path = store_for(tmp_path)
    create(store)
    before = path.read_bytes()
    snapshot = store.snapshot()
    snapshot["services"][0]["endpoint_ids"].append("unapproved:z")
    assert path.read_bytes() == before
    assert "unapproved:z" not in store.snapshot()["services"][0]["endpoint_ids"]


def test_revision_covers_unknown_fields_and_raw_formatting(tmp_path):
    store, path = store_for(tmp_path)
    revision = store.snapshot()["revision"]
    path.write_text('{ "future": "external-secret" }\n', encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(RevisionConflict):
        create(store, expected_revision=revision)
    assert path.read_bytes() == before


def test_stale_edit_does_not_write(tmp_path):
    store, path = store_for(tmp_path)
    initial = store.snapshot()["revision"]
    create(store)
    before = path.read_bytes()
    with pytest.raises(RevisionConflict):
        store.edit_service(expected_revision=initial, service_id="synthetic-service", endpoint_ids=["east:a"])
    assert path.read_bytes() == before


def test_rollback_restores_exact_bytes_and_is_single_use(tmp_path):
    store, path = store_for(tmp_path)
    original = b'{  "credentials": {"opaque": "synthetic-secret"}, "port_map": {} }\n'
    path.write_bytes(original)
    result = create(store)
    restored = store.rollback(
        expected_revision=result["snapshot"]["revision"], rollback_token=result["rollback_token"],
    )
    assert path.read_bytes() == original
    assert restored["services"] == []
    with pytest.raises(ConfigurationError, match="unavailable"):
        store.rollback(expected_revision=restored["revision"], rollback_token=result["rollback_token"])


def test_rollback_never_clobbers_later_or_external_edit(tmp_path):
    store, path = store_for(tmp_path)
    result = create(store)
    path.write_bytes(path.read_bytes() + b"\n")
    before = path.read_bytes()
    with pytest.raises(RevisionConflict):
        store.rollback(expected_revision=result["snapshot"]["revision"], rollback_token=result["rollback_token"])
    assert path.read_bytes() == before


def test_latest_mutation_invalidates_older_rollback_token(tmp_path):
    store, _ = store_for(tmp_path)
    first = create(store)
    second = store.edit_service(
        expected_revision=first["snapshot"]["revision"], service_id="synthetic-service",
        endpoint_ids=["east:a"],
    )
    with pytest.raises(ConfigurationError, match="unavailable"):
        store.rollback(expected_revision=second["snapshot"]["revision"], rollback_token=first["rollback_token"])


def test_two_instances_share_lock_and_only_one_same_revision_writer_wins(tmp_path):
    store, path = store_for(tmp_path)
    other = ConfigurationStore(path)
    revision = store.snapshot()["revision"]
    barrier = threading.Barrier(2)

    def write(instance, identifier, port):
        barrier.wait()
        try:
            create(instance, expected_revision=revision, service_id=identifier, port=port)
            return "saved"
        except RevisionConflict:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(write, store, "first", 18080)
        second = executor.submit(write, other, "second", 18081)
        assert sorted([first.result(), second.result()]) == ["conflict", "saved"]
    assert len(store.snapshot()["services"]) == 1


def test_atomic_replace_failure_leaves_original_and_no_temp_file(tmp_path, monkeypatch):
    store, path = store_for(tmp_path)
    before = path.read_bytes()

    def fail(*args):
        raise OSError("synthetic-secret-file-path")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(ConfigurationError) as error:
        create(store)
    assert "synthetic-secret" not in str(error.value)
    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]


def test_content_rechecked_after_temp_write_before_replace(tmp_path, monkeypatch):
    store, path = store_for(tmp_path)
    original_fsync = os.fsync
    external = b'{"future":"changed-by-external-writer"}'

    def race(descriptor):
        original_fsync(descriptor)
        path.write_bytes(external)

    monkeypatch.setattr(os, "fsync", race)
    with pytest.raises(RevisionConflict):
        create(store)
    assert path.read_bytes() == external
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("endpoint_ids", [None, [], "", [""]])
def test_guided_apply_rejects_invalid_or_empty_selection_without_writing(tmp_path, endpoint_ids):
    store, path = store_for(tmp_path)
    before = path.read_bytes()
    with pytest.raises(ConfigurationError):
        create(store, endpoint_ids=endpoint_ids)
    assert path.read_bytes() == before


@pytest.mark.parametrize("port", [True, 0, 65536, 18080.5, "invalid"])
def test_invalid_ports_are_safe_errors(tmp_path, port):
    store, path = store_for(tmp_path)
    before = path.read_bytes()
    with pytest.raises(ConfigurationError):
        create(store, port=port)
    assert path.read_bytes() == before


def test_duplicate_identity_or_port_is_rejected(tmp_path):
    store, path = store_for(tmp_path)
    create(store)
    before = path.read_bytes()
    with pytest.raises(ConfigurationError):
        create(store, port=18081)
    with pytest.raises(ConfigurationError):
        create(store, service_id="different")
    assert path.read_bytes() == before


def test_public_editor_cannot_patch_arbitrary_host_or_credentials(tmp_path):
    store, _ = store_for(tmp_path)
    with pytest.raises(TypeError):
        create(store, host="0.0.0.0")
    with pytest.raises(TypeError):
        store.edit_service(
            expected_revision=store.snapshot()["revision"], service_id="s", credentials={},
        )


@pytest.mark.parametrize("host", ["0.0.0.0", "::", "192.0.2.1", "unknown.example"])
def test_new_non_loopback_exposure_is_held_for_authorized_workflow(tmp_path, host):
    store, path = store_for(tmp_path, {"host": host})
    before = path.read_bytes()
    with pytest.raises(ConfigurationError, match="authorized exposure"):
        create(store)
    assert path.read_bytes() == before


def test_incompatible_redistribution_edit_and_referenced_removal_are_rejected(tmp_path):
    document = {
        "port_map": {"18080": "east", "18081": "east"},
        "services": {
            "18080": {"service_id": "ingress", "endpoint_ids": ["east:a", "east:b"]},
            "18081": {"service_id": "target", "endpoint_ids": ["east:a"]},
        },
        "port_redistribution": {"18080": [18081]},
    }
    store, path = store_for(tmp_path, document)
    before = path.read_bytes()
    with pytest.raises(ConfigurationError):
        store.edit_service(expected_revision=store.snapshot()["revision"], service_id="target",
                           endpoint_ids=["west:z"])
    with pytest.raises(ConfigurationError, match="redistributes"):
        store.remove_service(expected_revision=store.snapshot()["revision"], service_id="target")
    assert path.read_bytes() == before


def test_port_move_preserves_safe_redistribution_references(tmp_path):
    store, path = store_for(tmp_path, {
        "port_map": {"18080": "east", "18081": "east"},
        "services": {
            "18080": {"service_id": "ingress", "endpoint_ids": ["east:a"]},
            "18081": {"service_id": "target", "endpoint_ids": ["east:a"]},
        },
        "port_redistribution": {"18080": [18081]},
    })
    store.edit_service(expected_revision=store.snapshot()["revision"], service_id="target", port=18082)
    assert json.loads(path.read_bytes())["port_redistribution"] == {"18080": [18082]}


@pytest.mark.parametrize("content", [
    b'{"port_map": {}, "port_map": {"18080": "east"}}',
    b'{"services": null}',
    b'{"port_map": {}, "ports": {}}',
    b'{"port_map": {"18080":"east", "018080":"west"}}',
    b'{"port_map": {"18080":"east"}, "port_redistribution":{"18080":[18081]}}',
    b'["private-secret"]',
    b'not-json-private-secret',
])
def test_malformed_or_ambiguous_configs_fail_safely_without_rewrite(tmp_path, content):
    store, path = store_for(tmp_path)
    path.write_bytes(content)
    with pytest.raises(ConfigurationError) as error:
        store.snapshot()
    assert "private-secret" not in str(error.value)
    assert path.read_bytes() == content


def test_missing_file_requires_bootstrap_not_silent_creation(tmp_path):
    path = tmp_path / "missing.json"
    with pytest.raises(ConfigurationError, match="read"):
        ConfigurationStore(path).snapshot()
    assert not path.exists()
