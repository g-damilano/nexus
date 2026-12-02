"""Additional-agent review: file-only counterexamples, no runtime application."""
import json
import os

import pytest

from nexus.management.configuration import ConfigurationError, ConfigurationStore


def make_store(tmp_path, document):
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return ConfigurationStore(path), path


def create(store):
    return store.create_service(
        expected_revision=store.snapshot()["revision"],
        service_id="review-service", port=18080, endpoint_ids=["east:a"],
    )


@pytest.mark.parametrize("token", [[], {}, ["opaque-token"]])
def test_json_rollback_token_types_have_safe_errors_and_preserve_state(tmp_path, token):
    store, path = make_store(tmp_path, {})
    result = create(store)
    before = path.read_bytes()
    with pytest.raises(ConfigurationError):
        store.rollback(
            expected_revision=result["snapshot"]["revision"], rollback_token=token,
        )
    assert path.read_bytes() == before
    # Bad requests must not consume the real rollback capability.
    store.rollback(
        expected_revision=result["snapshot"]["revision"],
        rollback_token=result["rollback_token"],
    )


def test_noncanonical_ports_credentials_and_envelopes_survive_edit_and_exact_rollback(tmp_path):
    document = {
        "ports": {"018080": "east"},
        "services": {"018080": {
            "service_id": "review-service", "endpoint_ids": ["east:a"],
        }},
        "credentials": {
            "fernet_key_env": "REVIEW_MISSING_KEY",
            "entries": [
                {"endpoint": "east:a", "username": "synthetic-user",
                 "password": "synthetic-password"},
                {"endpoint": "east:b", "username_encrypted": "opaque-user",
                 "password_encrypted": "opaque-password"},
            ],
        },
        "future": {"opaque": ["synthetic-secret", {"revision": 7}]},
    }
    store, path = make_store(tmp_path, document)
    # Existing JSON encodings/formatting may change on edit, but not on rollback.
    original = ("\ufeff" + json.dumps(document, indent=3)).encode("utf-16-le")
    path.write_bytes(original)
    result = store.edit_service(
        expected_revision=store.snapshot()["revision"],
        service_id="review-service", port=18081, endpoint_ids=["east:b"],
    )
    persisted = json.loads(path.read_bytes())
    assert persisted["credentials"] == document["credentials"]
    assert persisted["future"] == document["future"]
    assert persisted["ports"] == {"18081": "east"}
    assert "port_map" not in persisted
    safe = json.dumps(result)
    for secret in ("synthetic-user", "synthetic-password", "opaque-user",
                   "opaque-password", "synthetic-secret", "REVIEW_MISSING_KEY"):
        assert secret not in safe
    store.rollback(
        expected_revision=result["snapshot"]["revision"],
        rollback_token=result["rollback_token"],
    )
    assert path.read_bytes() == original


def test_failed_rollback_replace_keeps_current_bytes_and_retry_capability(tmp_path, monkeypatch):
    store, path = make_store(tmp_path, {"credentials": {"opaque": "synthetic-secret"}})
    original = path.read_bytes()
    result = create(store)
    current = path.read_bytes()
    replace = os.replace

    def fail(*args):
        raise OSError("synthetic-secret")

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", fail)
        with pytest.raises(ConfigurationError) as error:
            store.rollback(
                expected_revision=result["snapshot"]["revision"],
                rollback_token=result["rollback_token"],
            )
        assert "synthetic-secret" not in str(error.value)
    assert os.replace is replace
    assert path.read_bytes() == current
    assert list(tmp_path.iterdir()) == [path]
    store.rollback(
        expected_revision=result["snapshot"]["revision"],
        rollback_token=result["rollback_token"],
    )
    assert path.read_bytes() == original
