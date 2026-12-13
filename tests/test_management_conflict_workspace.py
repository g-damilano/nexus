"""Strict evidence controls; these do not simulate product JavaScript."""
import json
import pytest
from nexus.management.configuration import ConfigurationStore, RevisionConflict
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from scripts.management_conflict_workspace_browser import strict_proof, legacy_body_projection


def test_strict_positive_control():
    assert strict_proof({"reviewed": True, "exact": True}, ("reviewed", "exact"))


@pytest.mark.parametrize("bad", [None, False, 0, 1, "true", {}, []])
def test_missing_false_or_nonboolean_cannot_prove_review(bad):
    assert not strict_proof({"reviewed": bad, "exact": True}, ("reviewed", "exact"))
    assert not strict_proof({"exact": True}, ("reviewed", "exact"))


def test_empty_population_cannot_prove_recovery():
    assert not strict_proof({}, ())


def test_observed_replace_race_then_restore_cannot_resurrect_identity(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"services": {}}), encoding="utf-8")
    store = ConfigurationStore(path)
    initial = store.snapshot()
    store.create_service(
        expected_revision=initial["revision"], service_id="owned",
        port=8001, endpoint_ids=["a"], region="UK",
    )
    before = store.management_snapshot()
    original = path.read_bytes()
    token = before["services"][0]["incarnation"]
    real_read = type(path).read_bytes
    reads = 0

    def read_bytes(candidate):
        nonlocal reads
        if candidate == path:
            reads += 1
            if reads == 2:
                # _transact read succeeds; _replace's final CAS observes other bytes.
                path.write_bytes(original + b" ")
        return real_read(candidate)

    with monkeypatch.context() as scoped:
        scoped.setattr(type(path), "read_bytes", read_bytes)
        with pytest.raises(RevisionConflict):
            store.edit_service(
                expected_revision=before["revision"], service_id="owned",
                port=8002, expected_incarnation=token,
            )
    assert path.read_bytes() == original + b" "
    path.write_bytes(original)
    after = store.management_snapshot()
    assert after["revision"] == before["revision"]
    assert after["services"][0]["incarnation"] != token


@pytest.mark.parametrize("failure", ["final_read", "replace_unchanged"])
def test_replace_failure_observation_policy_and_no_failed_token_rotation(tmp_path, monkeypatch, failure):
    import os
    from nexus.management.configuration import ConfigurationError, IdentityConflict
    store = identity_store(tmp_path)
    original, before = token(store), store.path.read_bytes()
    revision, old_map = store.snapshot()["revision"], dict(store._incarnations)
    real_read = type(store.path).read_bytes
    reads = 0

    def read_bytes(candidate):
        nonlocal reads
        if candidate == store.path:
            reads += 1
            if reads == 2 and failure == "final_read":
                raise PermissionError("Synthetic final configuration read denied")
        return real_read(candidate)

    def replace_denied(*args):
        raise PermissionError("Synthetic unchanged-file replacement denied")

    with monkeypatch.context() as scoped:
        scoped.setattr(type(store.path), "read_bytes", read_bytes)
        if failure == "replace_unchanged":
            scoped.setattr(os, "replace", replace_denied)
        with pytest.raises(ConfigurationError):
            store.edit_service(expected_revision=revision, service_id="service-one", port=8002,
                expected_incarnation=original)
    assert store.path.read_bytes() == before and reads == 2
    assert store._incarnations == old_map  # No UUID mint/rotation during the failed transaction.
    if failure == "final_read":
        with pytest.raises(IdentityConflict):
            store.edit_service(expected_revision=revision, service_id="service-one", port=8002,
                expected_incarnation=original)
        assert token(store) != original  # Unreadable final boundary: conservative unknown.
    else:
        assert token(store) == original
        store.edit_service(expected_revision=revision, service_id="service-one", port=8002,
            expected_incarnation=original)
        assert token(store) == original


def test_legacy_projection_keeps_every_old_field_and_demands_correct_new_proof():
    body = {"service_id": "s", "port": 8001, "region": "UK", "endpoint_ids": ["UK:a"],
            "expected_revision": "revision", "expected_incarnation": "a" * 32}
    row = {"method": "PUT", "path": "/api/services", "status": 200, "body": body}
    sample = {"method": "PUT", "protocol": "incarnation-v1", "body": body, "original": "a" * 32}
    projected = legacy_body_projection(row, sample)
    assert projected == {**row, "body": {k: v for k, v in body.items() if k != "expected_incarnation"}}
    assert row["body"] is body and "expected_incarnation" in body
    for change in [{"original": "b" * 32}, {"original": None}, {"protocol": None}, {"method": "POST"}]:
        with pytest.raises(AssertionError):
            legacy_body_projection(row, {**sample, **change})
    with pytest.raises(AssertionError):
        legacy_body_projection({**row, "body": projected["body"]}, sample)
    with pytest.raises(AssertionError):
        legacy_body_projection({**row, "body": {**body, "unexpected": "field"}}, sample)


def identity_store(tmp_path):
    from nexus.management.configuration import ConfigurationStore
    path = tmp_path / "configuration.json"
    path.write_text('{"host":"127.0.0.1","port_map":{},"unrelated":{"keep":true}}')
    store = ConfigurationStore(path)
    store.create_service(expected_revision=store.snapshot()["revision"],
        service_id="service-one", port=8001, endpoint_ids=["UK:a", "UK:b"], region="UK")
    return store


def token(store):
    return store.management_snapshot()["services"][0]["incarnation"]


def test_opt_in_projection_default_and_anonymous_shape_bytes_unchanged(tmp_path):
    import json
    store = identity_store(tmp_path)
    before, legacy = store.path.read_bytes(), store.snapshot()
    first = store.management_snapshot()
    assert first["identity_protocol"] == "incarnation-v1"
    assert first == store.management_snapshot()
    assert store.valid_incarnation(token(store))
    assert store.snapshot() == legacy and store.path.read_bytes() == before
    stripped = {k: v for k, v in first.items() if k != "identity_protocol"}
    stripped["services"] = [{k: v for k, v in row.items() if k != "incarnation"} for row in first["services"]]
    assert stripped == legacy
    doc = json.loads(before)
    doc["port_map"]["8009"] = "UK"  # Legacy anonymous listener, never invent an incarnation.
    store.path.write_text(json.dumps(doc))
    assert "incarnation" not in store.management_snapshot()["services"][1]


def test_same_store_edit_and_actual_account_transactions_retain_identity(tmp_path):
    import json
    from cryptography.fernet import Fernet
    from nexus.management.accounts import AccountStore
    store = identity_store(tmp_path)
    original = token(store)
    store.edit_service(expected_revision=store.snapshot()["revision"], service_id="service-one",
        port=8002, expected_incarnation=original)
    assert token(store) == original
    key = tmp_path / "key"
    key.write_bytes(Fernet.generate_key() + b"\n")
    AccountStore(store, key).save(expected_revision=store.snapshot()["revision"],
        endpoint_ids=["UK:a"], username="synthetic-user", password="synthetic-password")
    encrypted = json.loads(store.path.read_bytes())["credentials"]
    assert token(store) == original
    store.edit_service(expected_revision=store.snapshot()["revision"], service_id="service-one",
        port=8003, expected_incarnation=original)
    saved = json.loads(store.path.read_bytes())
    assert saved["credentials"] == encrypted
    assert saved["unrelated"] == {"keep": True} and token(store) == original
    assert set(store._incarnations) == {"service-one"}
    assert set(store._incarnations.values()) == {original}


def test_canonical_byte_identical_remove_create_changes_token_and_fences_fresh_CAS(tmp_path):
    from nexus.management.configuration import IdentityConflict
    store = identity_store(tmp_path)
    original, before = token(store), store.path.read_bytes()
    store.remove_service(expected_revision=store.snapshot()["revision"], service_id="service-one")
    store.create_service(expected_revision=store.snapshot()["revision"],
        service_id="service-one", port=8001, endpoint_ids=["UK:a", "UK:b"], region="UK")
    assert store.path.read_bytes() == before  # Canonical ABA even returns the identical digest.
    assert token(store) != original
    with pytest.raises(IdentityConflict):
        store.edit_service(expected_revision=store.snapshot()["revision"], service_id="service-one",
            port=8002, expected_incarnation=original)
    assert store.path.read_bytes() == before


@pytest.mark.parametrize("failure", ["revision", "validation", "replace"])
def test_failed_transaction_does_not_rotate_or_modify_bytes(tmp_path, monkeypatch, failure):
    from nexus.management.configuration import ConfigurationError
    store = identity_store(tmp_path)
    original, before = token(store), store.path.read_bytes()
    revision = store.snapshot()["revision"]
    if failure == "replace":
        def fail(*args):
            raise ConfigurationError("Synthetic failed replace")
        monkeypatch.setattr(store, "_replace", fail)
    with pytest.raises(ConfigurationError):
        store.edit_service(expected_revision="wrong" if failure == "revision" else revision,
            service_id="service-one", endpoint_ids=[] if failure == "validation" else ["UK:a"],
            expected_incarnation=original)
    assert store.path.read_bytes() == before and token(store) == original


def test_unknown_external_revision_cannot_use_old_proof_even_before_projection(tmp_path):
    from nexus.management.configuration import IdentityConflict
    store = identity_store(tmp_path)
    original = token(store)
    store.path.write_bytes(store.path.read_bytes() + b" ")  # Same fields, unknown writer.
    before = store.path.read_bytes()
    with pytest.raises(IdentityConflict):
        store.edit_service(expected_revision=store.snapshot()["revision"], service_id="service-one",
            port=8002, expected_incarnation=original)
    assert store.path.read_bytes() == before
    assert store._incarnations["service-one"] == original  # Failed transaction doesn't rotate.
    assert token(store) != original  # Explicit new observation invalidates continuity.


@pytest.mark.parametrize("intermediate", [b" ", b"not-json"])
def test_observed_external_state_cannot_resurrect_identity_by_restored_digest(tmp_path, intermediate):
    from nexus.management.configuration import ConfigurationError, IdentityConflict
    store = identity_store(tmp_path)
    original, before = token(store), store.path.read_bytes()
    store.path.write_bytes(before + intermediate)
    if intermediate == b" ":
        store.snapshot()  # Even a default read is a known observation, not a write.
    else:
        with pytest.raises(ConfigurationError):
            store.management_snapshot()
    store.path.write_bytes(before)
    with pytest.raises(IdentityConflict):
        store.edit_service(expected_revision=store.snapshot()["revision"], service_id="service-one",
            port=8002, expected_incarnation=original)
    assert store.path.read_bytes() == before
    assert token(store) != original


def test_rollback_restores_bytes_but_never_identity_history(tmp_path):
    store = identity_store(tmp_path)
    old, before = token(store), store.path.read_bytes()
    result = store.edit_service(expected_revision=store.snapshot()["revision"],
        service_id="service-one", port=8002, expected_incarnation=old)
    assert token(store) == old
    store.rollback(expected_revision=result["snapshot"]["revision"], rollback_token=result["rollback_token"])
    assert store.path.read_bytes() == before and token(store) != old


def test_legacy_direct_edit_retains_compatibility_and_new_instance_has_new_identity(tmp_path):
    from nexus.management.configuration import ConfigurationStore
    store = identity_store(tmp_path)
    old = token(store)
    result = store.edit_service(expected_revision=store.snapshot()["revision"], service_id="service-one", port=8002)
    assert set(result["snapshot"]) == {"revision", "services", "state", "runtime_applied"}
    assert token(store) == old
    assert token(ConfigurationStore(store.path)) != old


@pytest.mark.parametrize("proof", [None, "", True, 12, "a" * 31, "A" * 32, ["a" * 32]])
def test_malformed_identity_precondition_never_mutates(tmp_path, proof):
    from nexus.management.configuration import ConfigurationError
    store = identity_store(tmp_path)
    old, before = token(store), store.path.read_bytes()
    with pytest.raises(ConfigurationError):
        store.edit_service(expected_revision=store.snapshot()["revision"], service_id="service-one",
            port=8002, expected_incarnation=proof)
    assert store.path.read_bytes() == before and token(store) == old


def test_versioned_HTTP_proof_enforced_legacy_exact_and_restart_session_persistence(tmp_path):
    import asyncio
    import json
    from unittest.mock import patch
    from nexus.management.bootstrap import prepare_state
    from nexus.management.configuration import ConfigurationStore
    from nexus.management.server import create_app
    from tests.test_management_server import Browser
    state = prepare_state(tmp_path)
    folder = state.profiles_path / "UK"
    folder.mkdir()
    (folder / "a.ovpn").write_text("client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC\n</ca>\n")
    store = ConfigurationStore(state.config_path)
    with patch("nexus.management.server.ConfigurationStore", return_value=store):
        app = create_app(state)
    app.freeze()
    client = Browser(app)
    headers = {"X-Nexus-Configuration-Protocol": "incarnation-v1",
               ATTESTATION_HEADER: FENCE_CONTRACT}  # ND-05 routing-scope attestation.
    async def scenario():
        await client.login(state)
        default = json.loads((await client.request("GET", "/api/configuration")).text)
        assert default == store.snapshot()
        assert (await client.request("GET", "/api/configuration",
            headers={"X-Nexus-Configuration-Protocol": "foreign"})).status == 400
        view = json.loads((await client.request("GET", "/api/configuration", headers=headers)).text)
        body = {"service_id": "service-one", "port": 8001, "region": "UK", "endpoint_ids": ["UK:a"],
            "expected_revision": view["revision"], "expected_incarnation": None}
        empty_bytes = store.path.read_bytes()
        for invalid in [{k: v for k, v in body.items() if k != "expected_incarnation"},
                        {**body, "expected_incarnation": "a" * 32}]:
            assert (await client.request("POST", "/api/services", invalid, headers=headers)).status == 400
            assert store.path.read_bytes() == empty_bytes
        response = await client.request("POST", "/api/services", body, headers=headers)
        assert response.status == 200
        created = json.loads(response.text)
        original = created["services"][0]["incarnation"]
        created_bytes = store.path.read_bytes()
        collision = {"service_id": "service-one", "port": 8009, "region": "UK", "endpoint_ids": ["UK:a"],
            "expected_revision": created["revision"], "expected_incarnation": None}
        assert (await client.request("POST", "/api/services", collision, headers=headers)).status == 400
        assert store.path.read_bytes() == created_bytes and token(store) == original
        body.update(expected_revision=created["revision"], expected_incarnation=original, port=8002)
        before = store.path.read_bytes()
        for bad in [None, "", True, 12, "z" * 32]:
            response = await client.request("PUT", "/api/services", {**body, "expected_incarnation": bad}, headers=headers)
            assert response.status == 400 and store.path.read_bytes() == before
        missing = {k: v for k, v in body.items() if k != "expected_incarnation"}
        assert (await client.request("PUT", "/api/services", missing, headers=headers)).status == 400
        response = await client.request("PUT", "/api/services", {**body, "expected_incarnation": "f" * 32}, headers=headers)
        assert response.status == 409 and json.loads(response.text)["reason"] == "service_identity_changed"
        assert store.path.read_bytes() == before
        assert (await client.request("PUT", "/api/services", body, headers=headers)).status == 200
        assert token(store) == original
        # Deliberate legacy expert call remains the old shape and old contract.
        missing.update(expected_revision=store.snapshot()["revision"], port=8003)
        response = await client.request("PUT", "/api/services", missing,
            headers={ATTESTATION_HEADER: FENCE_CONTRACT})
        assert response.status == 200 and json.loads(response.text) == store.snapshot()
        assert "identity_protocol" not in json.loads(response.text)
        restarted = create_app(state)
        restarted.freeze()
        foreign = Browser(restarted)
        foreign.cookie, foreign.csrf = client.cookie, client.csrf
        # Password-era sessions persist in instance state: the same cookie is
        # still accepted after restart. Before, bootstrap-token logins held
        # in-memory sessions and a restart refused the old cookie.
        assert (await foreign.request("GET", "/api/configuration", headers=headers)).status == 200
    asyncio.run(scenario())
