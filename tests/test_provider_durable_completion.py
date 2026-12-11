"""Real protected handler/store; generated synthetic collections, no sockets/VPN."""
import asyncio
import hashlib
import json
import os
from pathlib import Path

import pytest

from nexus.management.accounts import AccountStore
from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.provider_setup import ProviderSetup, SampleResult
from nexus.management.server import Management
from nexus.providers.library import ProviderLibrary, ProviderLibraryError
from tests.provider_setup_fixtures import SyntheticLibrary
from tests.test_management_service_control_http import Requests
from tests.test_provider_library import PROFILE


ROUTE = "/api/provider-setup"
USER, PASSWORD = "durable-fixture-user", "durable-fixture-password"


def publish(root, manifest):
    """Intentionally noncanonical RAW bytes; fake provenance is fixture-only."""
    raw = (json.dumps(manifest, indent=4) + "\n").encode()
    path = root / "alpha" / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    (root / "index.json").write_text(json.dumps({
        "schema": 1, "library_version": "2026.12.11.1",
        "providers": [{"id": "alpha", "manifest_sha256": digest}],
    }), encoding="utf-8")
    return digest


def environment(tmp_path, count=2):
    state = prepare_state(tmp_path / "state")
    root = tmp_path / "library"
    profiles = []
    for number in range(count):
        region, filename = "Synthetic", f"endpoint-{number}.ovpn"
        raw = PROFILE + f"# fixture {number}\n".encode()
        relative = f"openvpn/{region}/{filename}"
        path = root / "alpha" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        imported = state.profiles_path / region / filename
        imported.parent.mkdir(parents=True, exist_ok=True)
        imported.write_bytes(raw)
        profiles.append({"path": relative, "region": region, "filename": filename,
                         "sha256": hashlib.sha256(raw).hexdigest()})
    manifest = {
        "schema": 1, "provider_id": "alpha", "name": "Synthetic Alpha",
        "version": "2026.12.11.1", "format": "openvpn", "profile_count": count,
        "source": {"repository": "synthetic/fixture", "commit": "a" * 40,
                   "archive_sha256": "b" * 64},
        "redistribution_terms": "Generated fixture, not provider provenance",
        "compatibility": "qualification_required", "live_verification": "not_run",
        "profiles": profiles,
    }
    digest = publish(root, manifest)
    now = [100.]
    captured = []
    async def verify(context):
        return SampleResult(context.attempt_id, "success", True)
    def factory(accounts):
        setup = ProviderSetup(ProviderLibrary(root), accounts, verifier=verify,
                              scope="synthetic", durable=True, clock=lambda: now[0])
        captured.append(setup)
        return setup
    browser = Requests(state, provider_setup_factory=factory)
    return state, root, manifest, digest, now, captured[0], browser


def row(value):
    return value["providers"][0]


async def operation(browser, name, revision, **fields):
    return await browser.request("POST", ROUTE, {
        "operation": name, "provider_id": "alpha", "expected_revision": revision, **fields,
    })


async def verified(browser, state):
    await browser.login(state)
    response = await operation(browser, "credentials", "none", username=USER, password=PASSWORD)
    assert response.status == 200, response.text
    response = await operation(browser, "sample", row(json.loads(response.text))["revision"], consent=True)
    assert response.status == 200, response.text
    value = json.loads(response.text)
    assert row(value)["can_complete"] and value["verification_scope"] == "synthetic"
    return row(value)["revision"]


def no_secrets(value, state):
    text = json.dumps(value)
    for forbidden in (USER, PASSWORD, "username_encrypted", "password_encrypted",
                      str(state.key_path), "rollback_token", "private-exception-canary"):
        assert forbidden not in text


@pytest.mark.parametrize("count", [1, 2, 128])
def test_protected_continue_single_canonical_raw_binding_restart_and_reconcile(tmp_path, monkeypatch, count):
    state, root, manifest, digest, _, setup, browser = environment(tmp_path, count)
    assert digest != hashlib.sha256(json.dumps(
        manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    descriptor = setup.library.descriptor("alpha")
    assert descriptor == {"manifest": manifest, "manifest_sha256": digest}
    descriptor["manifest"]["profiles"].clear()
    assert setup.library.descriptor("alpha")["manifest"] == manifest
    # Existing provider and an extra imported profile must never be enrolled.
    setup.accounts.save(
        expected_revision=setup.accounts.snapshot()["configuration_revision"],
        endpoint_ids=["Other:untouched"], username="other-fixture-user", password="other-fixture-password",
        provider_binding={"provider_id": "beta", "library_version": "2026.12.11.1",
                          "manifest_sha256": "c" * 64})
    extra = state.profiles_path / "Synthetic" / "extra.ovpn"
    extra.write_bytes(PROFILE)
    before = json.loads(state.config_path.read_bytes())
    key_before = state.key_path.read_bytes()
    real_save, calls = setup.accounts.save, []
    def save(**kwargs):
        calls.append({k: v for k, v in kwargs.items() if k not in {"username", "password"}})
        return real_save(**kwargs)
    monkeypatch.setattr(setup.accounts, "save", save)
    async def scenario():
        revision = await verified(browser, state)
        staged = next(iter(setup._drafts.values())).config_revision
        response = await operation(browser, "complete", revision)
        assert response.status == 200, response.text
        value = json.loads(response.text)
        no_secrets(value, state)
        assert row(value)["phase"] == "binding_saved"
        assert value["durable_provider_accounts"] is True
        assert value["runtime_applied"] is False
        assert value["completion_scope"] == "encrypted_endpoint_binding"
        assert value["presentation"] == "backend_only_ui_held"
        assert len(calls) == 1 and calls[0]["expected_revision"] == staged
        assert calls[0]["endpoint_ids"] == [f"Synthetic:endpoint-{i}" for i in range(count)]
        assert calls[0]["provider_binding"]["manifest_sha256"] == digest
        after = state.config_path.read_bytes()
        draft = next(iter(setup._drafts.values()))
        assert not draft.username and not draft.password and draft.verified_until == 0
        for old in (revision, row(value)["revision"]):
            assert (await operation(browser, "complete", old)).status == 409
        response = await operation(browser, "cancel", row(value)["revision"])
        assert response.status == 200
        setup.cancel_owner(next(iter(setup._drafts))[0])
        setup._drafts.clear()
        reconciled = json.loads((await browser.request("GET", ROUTE)).text)
        assert len(reconciled["persisted_bindings"]) == count + 1
        assert state.config_path.read_bytes() == after and len(calls) == 1
        # Explicit safe gate: this injected backend cannot serve misleading UI.
        assert (await browser.request("GET", "/")).status == 503
        assert (await browser.request("GET", "/app.js")).status == 503
        browser.control.act.assert_not_called()
    asyncio.run(scenario())
    restarted = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    assert restarted.load_credentials().get_credentials("Synthetic:endpoint-0") == (USER, PASSWORD)
    assert restarted.load_credentials().get_credentials("Synthetic:extra") is None
    rows = json.loads(state.config_path.read_bytes())["credentials"]["entries"]
    assert rows[0] == before["credentials"]["entries"][0]
    assert len(rows) == count + 1 and state.key_path.read_bytes() == key_before
    fresh_setup = ProviderSetup(ProviderLibrary(root), restarted,
                               verifier=setup.verifier, scope="synthetic", durable=True)
    assert len(fresh_setup.snapshot("different-owner")["persisted_bindings"]) == count + 1
    assert USER not in state.config_path.read_text() and PASSWORD not in state.config_path.read_text()


@pytest.mark.parametrize("fault", ["missing", "wrong_hash", "blocked", "linked", "library_bytes", "129"])
def test_whole_collection_mapping_refuses_before_save(tmp_path, monkeypatch, fault):
    state, root, manifest, _, _, setup, browser = environment(tmp_path, 129 if fault == "129" else 2)
    imported = state.profiles_path / "Synthetic" / "endpoint-1.ovpn"
    if fault == "blocked":
        raw = PROFILE + b"up /forbidden/fixture\n"
        imported.write_bytes(raw)
        (root / "alpha" / manifest["profiles"][1]["path"]).write_bytes(raw)
        manifest["profiles"][1]["sha256"] = hashlib.sha256(raw).hexdigest()
        publish(root, manifest)
    calls = []
    monkeypatch.setattr(setup.accounts, "save", lambda **kw: calls.append(True))
    before = state.config_path.read_bytes()
    async def scenario():
        revision = await verified(browser, state)
        if fault == "missing":
            imported.unlink()
        elif fault == "wrong_hash":
            imported.write_bytes(PROFILE + b"# other bytes\n")
        elif fault == "linked":
            original = Path.is_symlink
            monkeypatch.setattr(Path, "is_symlink", lambda p: p == imported or original(p))
        elif fault == "library_bytes":
            (root / "alpha" / manifest["profiles"][1]["path"]).write_bytes(b"changed")
        response = await operation(browser, "complete", revision)
        assert response.status == 200, response.text
        value = json.loads(response.text)
        assert row(value)["phase"] == "binding_rejected" and not row(value)["can_complete"]
        assert not row(value)["credentials_staged"]
        no_secrets(value, state)
    asyncio.run(scenario())
    assert calls == [] and state.config_path.read_bytes() == before


@pytest.mark.parametrize("fault", ["cancel", "logout", "task", "proof", "draft", "config",
                                 "raw_manifest", "profile", "transport", "revoked"])
def test_authorities_rechecked_after_actual_shared_lock(tmp_path, monkeypatch, fault):
    state, root, manifest, _, now, setup, browser = environment(tmp_path)
    from tests import test_management_service_control_http as harness
    make_request, requests = harness.make_mocked_request, []
    def capture(*args, **kwargs):
        request = make_request(*args, **kwargs)
        requests.append(request)
        return request
    monkeypatch.setattr(harness, "make_mocked_request", capture)
    session, revoked = Management.session, [False]
    monkeypatch.setattr(Management, "session",
                        lambda manager, request: None if revoked[0] else session(manager, request))
    async def scenario():
        revision = await verified(browser, state)
        before = state.config_path.read_bytes()
        await browser.control.lock.acquire()
        job = asyncio.create_task(operation(browser, "complete", revision))
        await asyncio.sleep(0)
        assert not job.done() and len(browser.control.lock._waiters) == 1
        if fault == "cancel":
            assert (await operation(browser, "cancel", revision)).status == 200
        elif fault == "logout":
            assert (await browser.request("POST", "/api/logout", {})).status == 200
        elif fault == "task":
            job.cancel()
        elif fault == "proof":
            now[0] += setup.PROOF_SECONDS + 1
        elif fault == "draft":
            now[0] += setup.DRAFT_SECONDS + 1
        elif fault == "config":
            state.config_path.write_bytes(before + b"\n")
            before = state.config_path.read_bytes()
        elif fault == "raw_manifest":
            # Same parsed JSON, updated index, different RAW identity.
            path = root / "alpha" / "manifest.json"
            path.write_bytes(json.dumps(manifest, separators=(",", ":")).encode())
            index = json.loads((root / "index.json").read_bytes())
            index["providers"][0]["manifest_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            (root / "index.json").write_text(json.dumps(index))
        elif fault == "transport":
            requests[-1].transport.is_closing.return_value = True
        elif fault == "revoked":
            revoked[0] = True
        else:
            (state.profiles_path / "Synthetic" / "endpoint-1.ovpn").unlink()
        browser.control.lock.release()
        if fault == "task":
            with pytest.raises(asyncio.CancelledError):
                await job
        else:
            response = await job
            assert response.status in {200, 401, 409}, response.text
        assert state.config_path.read_bytes() == before
        assert all(not d.username and not d.password for d in setup._drafts.values())
    asyncio.run(scenario())


@pytest.mark.parametrize("fault", ["encryption", "replace", "after_commit", "delivery", "projection"])
def test_consumed_failure_and_postcommit_reconciliation(tmp_path, monkeypatch, fault):
    import nexus.management.accounts as account_module
    state, root, _, _, _, setup, browser = environment(tmp_path)
    async def scenario():
        revision = await verified(browser, state)
        before = state.config_path.read_bytes()
        key_before = state.key_path.read_bytes()
        real_save, calls = setup.accounts.save, []
        snapshot, projection_pending = setup.snapshot, [False]
        def project(owner):
            if projection_pending[0]:
                projection_pending[0] = False
                raise RuntimeError("private-exception-canary")
            return snapshot(owner)
        monkeypatch.setattr(setup, "snapshot", project)
        revoked = [False]
        session = Management.session
        monkeypatch.setattr(Management, "session", lambda manager, request:
                            None if revoked[0] else session(manager, request))
        def fail(*args):
            raise OSError("private-exception-canary")
        def save(**kwargs):
            calls.append(True)
            result = real_save(**kwargs)
            if fault == "after_commit":
                fail()
            if fault == "delivery":
                revoked[0] = True
            if fault == "projection":
                projection_pending[0] = True
            return result
        monkeypatch.setattr(setup.accounts, "save", save)
        if fault == "encryption":
            monkeypatch.setattr(account_module, "encrypt_secret", fail)
        if fault == "replace":
            monkeypatch.setattr(os, "replace", fail)
        response = await operation(browser, "complete", revision)
        assert response.status == (503 if fault in {"delivery", "projection"} else 200), response.text
        revoked[0] = False
        value = json.loads((await browser.request("GET", ROUTE)).text)
        no_secrets(value, state)
        assert len(calls) == 1
        assert not row(value)["can_complete"] and not row(value)["credentials_staged"]
        assert state.key_path.read_bytes() == key_before
        if fault in {"encryption", "replace"}:
            assert state.config_path.read_bytes() == before
            assert row(value)["phase"] == "binding_unconfirmed"
            assert value["persisted_bindings"] == []
        else:
            assert state.config_path.read_bytes() != before
            assert len(value["persisted_bindings"]) == 2
            if fault in {"after_commit", "delivery", "projection"}:
                assert row(value)["phase"] == "binding_unconfirmed" and row(value)["setup_hold"]
            setup._drafts.clear()
            fresh = ProviderSetup(ProviderLibrary(root), setup.accounts, verifier=setup.verifier,
                                  scope="synthetic", durable=True)
            assert len(fresh.snapshot("new-owner")["persisted_bindings"]) == 2
        assert not list(state.directory.glob(".nexus-config-*"))
    asyncio.run(scenario())


@pytest.mark.parametrize("fault", ["cancel", "proof", "draft", "config", "raw_manifest", "profile"])
def test_dependencies_changed_during_mapping_rechecked_before_save(tmp_path, monkeypatch, fault):
    state, root, manifest, _, now, setup, browser = environment(tmp_path)
    inspect = Management.provider_inventory
    calls, saves = [], []
    before = [state.config_path.read_bytes()]
    def inventory(manager):
        records = inspect(manager)
        calls.append(True)
        if len(calls) == 1:
            if fault == "cancel":
                setup.cancel_owner(next(iter(setup._drafts))[0])
            elif fault == "proof":
                now[0] += setup.PROOF_SECONDS + 1
            elif fault == "draft":
                now[0] += setup.DRAFT_SECONDS + 1
            elif fault == "config":
                state.config_path.write_bytes(before[0] + b"\n")
                before[0] = state.config_path.read_bytes()
            elif fault == "raw_manifest":
                path = root / "alpha" / "manifest.json"
                path.write_bytes(path.read_bytes() + b"\n")
                index = json.loads((root / "index.json").read_bytes())
                index["providers"][0]["manifest_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
                (root / "index.json").write_text(json.dumps(index))
            else:
                (state.profiles_path / "Synthetic" / "endpoint-1.ovpn").write_bytes(PROFILE + b"# changed\n")
        return records
    monkeypatch.setattr(Management, "provider_inventory", inventory)
    monkeypatch.setattr(setup.accounts, "save", lambda **kw: saves.append(True))
    async def scenario():
        revision = await verified(browser, state)
        response = await operation(browser, "complete", revision)
        assert response.status in {200, 503}, response.text
        assert state.config_path.read_bytes() == before[0] and saves == []
        assert all(not draft.username and not draft.password for draft in setup._drafts.values())
    asyncio.run(scenario())


@pytest.mark.parametrize("fault", ["cleanup_hold", "provider_hold", "inflight", "phase"])
def test_final_mapping_rechecks_all_mutable_completion_holds(tmp_path, monkeypatch, fault):
    state, _, _, _, _, setup, browser = environment(tmp_path)
    inspect = Management.provider_inventory
    save = setup.accounts.save
    inventory_calls, saves = [], []

    def inventory(manager):
        records = inspect(manager)
        inventory_calls.append(True)
        if len(inventory_calls) == 2:
            (owner, provider), draft = next(iter(setup._drafts.items()))
            if fault == "cleanup_hold":
                setup._cleanup_hold = True
            elif fault == "provider_hold":
                setup._setup_holds.add(provider)
            elif fault == "inflight":
                setup._inflight[(owner, provider)] = draft
            else:
                draft.phase = "sample_required"
        return records

    def observed_save(**kwargs):
        saves.append(True)  # Delegate to the actual canonical write if wrongly reached.
        return save(**kwargs)

    monkeypatch.setattr(Management, "provider_inventory", inventory)
    monkeypatch.setattr(setup.accounts, "save", observed_save)

    async def scenario():
        try:
            revision = await verified(browser, state)
            before = state.config_path.read_bytes()
            key_before = state.key_path.read_bytes()
            response = await operation(browser, "complete", revision)
            assert response.status == 200, response.text
            assert len(inventory_calls) == 2
            assert saves == []
            assert state.config_path.read_bytes() == before
            assert state.key_path.read_bytes() == key_before
            value = json.loads(response.text)
            assert row(value)["phase"] == "binding_rejected"
            assert not row(value)["can_complete"] and not row(value)["credentials_staged"]
            assert value["persisted_bindings"] == []
            assert all(not draft.username and not draft.password and draft.verified_until == 0
                       for draft in setup._drafts.values())
            no_secrets(value, state)
        finally:
            setup._inflight.clear()  # Only the synthetic pending marker belongs to this test.
            await browser.app.cleanup()

    asyncio.run(scenario())


def test_completion_foreign_endpoint_ownership_is_atomic(tmp_path):
    state, _, _, _, _, setup, browser = environment(tmp_path)
    setup.accounts.save(
        expected_revision=setup.accounts.snapshot()["configuration_revision"],
        endpoint_ids=["Synthetic:endpoint-1"], username="beta-fixture", password="beta-fixture-secret",
        provider_binding={"provider_id": "beta", "library_version": "2026.12.11.1",
                          "manifest_sha256": "b" * 64})
    before = state.config_path.read_bytes()
    async def scenario():
        revision = await verified(browser, state)
        response = await operation(browser, "complete", revision)
        assert response.status == 200, response.text
        value = json.loads(response.text)
        assert row(value)["phase"] == "binding_unconfirmed" and not row(value)["can_complete"]
        assert len(value["persisted_bindings"]) == 1
    asyncio.run(scenario())
    assert state.config_path.read_bytes() == before
    assert setup.accounts.load_credentials().get_credentials("Synthetic:endpoint-0") is None
    assert setup.accounts.load_credentials().get_credentials("Synthetic:endpoint-1") == (
        "beta-fixture", "beta-fixture-secret")


@pytest.mark.parametrize("field,value", [
    ("endpoint_ids", ["Synthetic:endpoint-0"]), ("manifest_sha256", "a" * 64),
    ("library_version", "2026.12.11.1"), ("verified", True), ("durable", True),
    ("mapping", {}), ("verifier", "synthetic"),
])
def test_http_never_accepts_client_mapping_or_authority(tmp_path, field, value):
    state, _, _, _, _, _, browser = environment(tmp_path)
    async def scenario():
        revision = await verified(browser, state)
        before = state.config_path.read_bytes()
        response = await operation(browser, "complete", revision, **{field: value})
        assert response.status == 400
        assert state.config_path.read_bytes() == before
    asyncio.run(scenario())


def test_durable_rejects_mock_manifest_and_default_is_unavailable(tmp_path):
    state = prepare_state(tmp_path / "state")
    accounts = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    with pytest.raises(ValueError):
        ProviderSetup(SyntheticLibrary(), accounts, verifier=lambda _: None,
                      scope="synthetic", durable=True)
    default = ProviderSetup(ProviderLibrary(), accounts)
    assert default.snapshot("owner") == {
        "providers": [], "verification_scope": "unavailable",
        "cleanup_hold": False, "durable_provider_accounts": False, "runtime_applied": False}


def test_descriptor_invalid_index_and_empty_or_aliased_manifest_refused(tmp_path):
    _, root, manifest, _, _, setup, _ = environment(tmp_path)
    path = root / "alpha" / "manifest.json"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ProviderLibraryError):
        setup.library.descriptor("alpha")
    for profiles in ([], [manifest["profiles"][0], manifest["profiles"][0]]):
        modified = {**manifest, "profiles": profiles, "profile_count": len(profiles)}
        publish(root, modified)
        with pytest.raises(ProviderLibraryError):
            setup.library.descriptor("alpha")
