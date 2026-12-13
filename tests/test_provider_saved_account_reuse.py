"""Exact saved sample reuse: isolated generated accounts, real protected HTTP.

No sockets/VPN/transport. Canonical saves are fixture preparation only; poison
durable effects afterward. Existing source fixture builds a noncanonical RAW
manifest and imported synthetic profiles, never a real provider collection.
"""
import asyncio
from copy import deepcopy
from dataclasses import FrozenInstanceError
import hashlib
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from aiohttp.test_utils import make_mocked_request
from multidict import CIMultiDict
import pytest

from nexus.management.accounts import AccountStore, AccountError
from nexus.management.configuration import ConfigurationStore, RevisionConflict
from nexus.management.provider_setup import ProviderSetup, ProviderSetupError, SampleResult
from nexus.management.server import SESSION_HEADER
from nexus.providers.library import ProviderLibrary
from nexus.utilities.credentials_store import CredentialsStore
from nexus.utilities.secrets import decrypt_secret
from tests.test_management_service_control_http import Requests
from tests.test_provider_durable_completion import environment, publish
from tests.provider_setup_fixtures import SyntheticLibrary


ROUTE = "/api/provider-setup"
USER, PASSWORD = "reuse-synthetic-user", "reuse-synthetic-password"


def cas(e):
    return hashlib.sha256(e.state.config_path.read_bytes()).hexdigest()


def values(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def manager(e):
    return inspect.getclosurevars(e.browser.app.middlewares[0]).nonlocals["manager"]


@pytest.fixture
def env(tmp_path):
    state, root, manifest, digest, now, initial, _ = environment(tmp_path)
    def save(endpoint, provider, username, password):
        initial.accounts.save(
            expected_revision=initial.accounts.snapshot()["configuration_revision"],
            endpoint_ids=[endpoint], username=username, password=password,
            provider_binding={"provider_id": provider, "library_version": manifest["version"],
                              "manifest_sha256": digest if provider == "alpha" else "b" * 64})
    save("Synthetic:endpoint-0", "alpha", USER, PASSWORD)
    save("Synthetic:endpoint-1", "alpha", "other-alpha-user", "other-alpha-password")
    save("Beta:private", "beta", "other-beta-user", "other-beta-password")
    calls, setups = [], []
    async def verifier(context):
        assert context.provider_id == "alpha"
        assert context.library_version == manifest["version"]
        assert context.username == USER and context.password == PASSWORD
        assert context.profile == (root / "alpha" / manifest["profiles"][0]["path"]).read_bytes()
        assert USER not in repr(context) and PASSWORD not in repr(context)
        calls.append((context.configuration_revision, context.attempt_id))
        return SampleResult(context.attempt_id, "success", True)
    def factory(accounts):
        setup = ProviderSetup(ProviderLibrary(root), accounts, scope="synthetic",
                              durable=True, verifier=verifier, clock=lambda: now[0])
        setups.append(setup)
        return setup
    # Reconstruct the whole management stack; no fixture credential DTO is passed
    # to reuse, and setup/HTTP share the new canonical AccountStore.
    browser = Requests(state, provider_setup_factory=factory)
    e = SimpleNamespace(state=state, root=root, manifest=manifest, digest=digest,
                        now=now, setup=setups[0], browser=browser, calls=calls)
    e.revision = cas(e)
    return e


def body(e, revision="none", **changes):
    return dict({"operation": "saved_credentials", "provider_id": "alpha",
                 "expected_revision": revision, "expected_configuration_revision": e.revision}, **changes)


def draft(e):
    return e.setup._drafts.get((hashlib.sha256(e.browser.session.encode()).hexdigest(), "alpha"))


def lookup(e, **changes):
    return e.setup.accounts.load_provider_sample(**dict({
        "provider_id": "alpha", "library_version": e.manifest["version"],
        "manifest_sha256": e.digest, "sample_endpoint_id": "Synthetic:endpoint-0",
        "expected_revision": e.revision}, **changes))


def safe_response(response, e):
    assert response.headers["Cache-Control"] == "no-store"
    for secret in (USER, PASSWORD, "username_encrypted", "password_encrypted",
                   str(e.state.key_path), "PRIVATE CANARY", "rollback_token"):
        assert secret not in response.text
    assert "Set-Cookie" not in response.headers


def poison_writes(e, monkeypatch):
    mocks = []
    for obj, names in [(e.setup.accounts, ["save"]), (e.setup.accounts.store, ["_transact", "_replace"]),
                       (e.browser.control, ["act", "plan"]), (e.setup, ["stage", "complete", "acquire"])]:
        for name in names:
            mock = Mock(side_effect=AssertionError("PRIVATE CANARY forbidden " + name))
            monkeypatch.setattr(obj, name, mock)
            mocks.append(mock)
    return mocks


@pytest.mark.asyncio
async def test_reconstructed_saved_pair_actual_protected_stage_then_separate_sample(env, monkeypatch):
    e = env
    await e.browser.login()
    before = values(e.state.directory), values(e.root)
    forbidden = poison_writes(e, monkeypatch)
    monkeypatch.setattr(CredentialsStore, "get_credentials", Mock(side_effect=AssertionError("fallback")))
    loader = e.setup.accounts.load_provider_sample
    seen = []
    def read(**kwargs):
        assert e.browser.control.lock.locked()
        assert e.setup.accounts.store._lock._is_owned()
        seen.append(kwargs)
        return loader(**kwargs)
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", read)
    response = await e.browser.request("POST", ROUTE, body(e))
    assert response.status == 200
    safe_response(response, e)
    payload = json.loads(response.text)
    assert set(payload) == {"providers", "verification_scope", "cleanup_hold", "durable_provider_accounts",
                            "runtime_applied", "persisted_bindings", "persisted_state",
                            "completion_scope", "presentation"}
    row = payload["providers"][0]
    assert row["phase"] == "sample_required" and row["credentials_staged"] is True
    assert row["can_test"] is True and row["can_complete"] is False
    staged = draft(e)
    assert staged.config_revision == e.revision and staged.binding == e.digest
    assert staged.verified_until == 0 and not staged.cancelled.is_set()
    assert decrypt_secret(staged.username, e.setup.accounts._key()) == USER
    assert decrypt_secret(staged.password, e.setup.accounts._key()) == PASSWORD
    assert USER not in repr(staged) and PASSWORD not in repr(staged)
    assert seen == [{"provider_id": "alpha", "library_version": e.manifest["version"],
                     "manifest_sha256": e.digest, "sample_endpoint_id": "Synthetic:endpoint-0",
                     "expected_revision": e.revision}]
    assert e.calls == [] and e.setup._acquisition_proofs == {}
    for consent in (False, 1, None):
        rejected = await e.browser.request("POST", ROUTE, {"operation": "sample", "provider_id": "alpha",
            "expected_revision": staged.revision, "consent": consent})
        assert rejected.status == 400 and e.calls == []
    response = await e.browser.request("POST", ROUTE, {"operation": "sample", "provider_id": "alpha",
        "expected_revision": staged.revision, "consent": True})
    assert response.status == 200
    safe_response(response, e)
    assert json.loads(response.text)["providers"][0]["phase"] == "sample_verified"
    assert len(e.calls) == 1 and e.calls[0][0] == e.revision
    assert (values(e.state.directory), values(e.root)) == before
    for mock in forbidden:
        mock.assert_not_called()
    assert (await e.browser.request("GET", "/")).status == 503
    assert (await e.browser.request("GET", "/app.js")).status == 503


def test_trusted_exact_result_is_detached_secret_safe_and_original(env):
    e = env
    result = lookup(e)
    assert result.configuration_revision == e.revision
    assert result.username == USER and result.password == PASSWORD
    assert USER not in repr(result) and PASSWORD not in repr(result)
    with pytest.raises(FrozenInstanceError):
        result.username = "replacement"
    assert lookup(e) is not result
    assert e.digest != hashlib.sha256(json.dumps(e.manifest, sort_keys=True,
                                              separators=(",", ":")).encode()).hexdigest()


@pytest.mark.parametrize("change", [
    {"provider_id": "beta"}, {"provider_id": "missing"}, {"library_version": "2026.01.01.1"},
    {"manifest_sha256": "a" * 64}, {"sample_endpoint_id": "Synthetic:missing"},
    {"sample_endpoint_id": "synthetic:endpoint-0"}, {"sample_endpoint_id": "Synthetic"},
    {"sample_endpoint_id": "*"}, {"manifest_sha256": None},
])
def test_trusted_lookup_never_falls_back(env, change):
    with pytest.raises(AccountError):
        lookup(env, **change)


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["missing", "unbound", "foreign", "version", "digest", "alias",
                                  "duplicate", "corrupt", "legacy", "malformed"])
async def test_saved_sample_refusal_clears_matching_predecessor_without_saved_write(env, monkeypatch, change):
    e = env
    await e.browser.login()
    # Legitimate manual predecessor: new saved staging owns cleanup, not manual.
    response = await e.browser.request("POST", ROUTE, {"operation": "credentials", "provider_id": "alpha",
        "expected_revision": "none", "username": "manual-user", "password": "manual-password"})
    assert response.status == 200
    previous = draft(e)
    revision = previous.revision
    document = json.loads(e.state.config_path.read_bytes())
    entries = document["credentials"]["entries"]
    sample = next(entry for entry in entries if entry["endpoint"] == "Synthetic:endpoint-0")
    if change == "missing":
        entries.remove(sample)
    elif change == "unbound":
        sample.pop("provider_binding")
    elif change == "foreign":
        sample["provider_binding"]["provider_id"] = "beta"
    elif change == "version":
        sample["provider_binding"]["library_version"] = "2026.01.01.1"
    elif change == "digest":
        sample["provider_binding"]["manifest_sha256"] = "a" * 64
    elif change == "alias":
        entries.append(dict(sample, endpoint="synthetic:endpoint-0"))
    elif change == "duplicate":
        entries.append(deepcopy(sample))
    elif change == "corrupt":
        sample["password_encrypted"] = "invalid-synthetic-ciphertext"
    elif change == "legacy":
        document["credentials"].pop("management_version")
    else:
        sample["provider_binding"]["unknown"] = "PRIVATE CANARY"
    e.state.config_path.write_text(json.dumps(document))
    e.revision = cas(e)
    before = values(e.state.directory)
    forbidden = poison_writes(e, monkeypatch)
    response = await e.browser.request("POST", ROUTE, body(e, revision))
    assert response.status == 503
    assert json.loads(response.text) == {"error": "provider_saved_account_unavailable",
                                       "reason": "provider_saved_account_unavailable"}
    assert not previous.username and not previous.password and previous.cancelled.is_set()
    assert previous.verified_until == 0 and previous.phase == "saved_account_unavailable"
    assert values(e.state.directory) == before and e.calls == []
    safe_response(response, e)
    for mock in forbidden:
        mock.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("point", ["before", "after_read", "after_stage"])
@pytest.mark.parametrize("change", ["config", "ciphertext", "binding"])
async def test_original_cas_never_refreshes_after_mutation(env, monkeypatch, point, change):
    e = env
    await e.browser.login()
    original = e.revision
    def mutate():
        document = json.loads(e.state.config_path.read_bytes())
        if change == "config":
            document["unrelated"] = "changed"
        else:
            entry = document["credentials"]["entries"][0]
            if change == "ciphertext":
                # Re-encrypt same plaintext: whole-file freshness must still fail.
                from nexus.utilities.secrets import encrypt_secret
                entry["username_encrypted"] = encrypt_secret(USER, e.setup.accounts._key())
            else:
                entry["provider_binding"]["manifest_sha256"] = "f" * 64
        e.state.config_path.write_text(json.dumps(document))
    if point == "before":
        mutate()
    elif point == "after_read":
        real = e.setup.accounts.load_provider_sample
        def load(**kwargs):
            value = real(**kwargs)
            mutate()
            return value
        monkeypatch.setattr(e.setup.accounts, "load_provider_sample", load)
    response = await e.browser.request("POST", ROUTE, body(e))
    if point == "after_stage":
        assert response.status == 200
        row = draft(e)
        assert row.config_revision == original
        mutate()
        response = await e.browser.request("POST", ROUTE, {"operation": "sample", "provider_id": "alpha",
            "expected_revision": row.revision, "consent": True})
    assert response.status == 409 and e.calls == []
    assert not draft(e) or not draft(e).username
    assert e.revision == original


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["release", "order", "key", "cancel", "replace", "cleanup", "hold",
                                  "inflight", "expiry", "auth"])
async def test_after_secret_read_final_authority_checks_and_captured_only_cleanup(env, monkeypatch, change):
    e = env
    await e.browser.login()
    previous_response = await e.browser.request("POST", ROUTE, body(e))
    assert previous_response.status == 200
    previous = draft(e)
    revision = previous.revision
    real = e.setup.accounts.load_provider_sample
    newer = []
    def load(**kwargs):
        result = real(**kwargs)
        if change in {"release", "order"}:
            manifest = deepcopy(e.manifest)
            if change == "release":
                manifest["name"] = "Changed raw release"
            else:
                manifest["profiles"].reverse()
            publish(e.root, manifest)
        elif change == "key":
            from cryptography.fernet import Fernet
            e.state.key_path.write_bytes(Fernet.generate_key())
        elif change == "cancel":
            e.setup.cancel_owner(hashlib.sha256(e.browser.session.encode()).hexdigest())
        elif change == "replace":
            row = deepcopy_row(previous)
            row.revision = "newer-revision"
            e.setup._drafts[(hashlib.sha256(e.browser.session.encode()).hexdigest(), "alpha")] = row
            newer.append(row)
        elif change == "cleanup":
            e.setup._cleanup_hold = True
        elif change == "hold":
            e.setup._setup_holds.add("alpha")
        elif change == "inflight":
            e.setup._inflight[(hashlib.sha256(e.browser.session.encode()).hexdigest(), "alpha")] = object()
        elif change == "expiry":
            e.now[0] += 600
        else:
            manager(e).admin.revoke(e.browser.session)
        return result
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", load)
    response = await e.browser.request("POST", ROUTE, body(e, revision))
    assert response.status in (401, 409, 503)
    assert e.calls == [] and not previous.username and previous.cancelled.is_set()
    if newer:
        assert draft(e) is newer[0] and newer[0].username and not newer[0].cancelled.is_set()
    else:
        assert draft(e) is None or not draft(e).username
    safe_response(response, e)


def deepcopy_row(row):
    # Never deepcopy the asyncio.Event authority.
    from dataclasses import replace
    return replace(row, cancelled=asyncio.Event())


@pytest.mark.asyncio
@pytest.mark.parametrize("which", [1, 2, "lookup", "snapshot", "response", "delivery"])
async def test_uncertainty_no_usable_draft_and_no_saved_write(env, monkeypatch, which):
    import nexus.management.provider_setup as setup_module
    import nexus.management.server as server_module
    e = env
    await e.browser.login()
    before = values(e.state.directory)
    forbidden = poison_writes(e, monkeypatch)
    if which in (1, 2):
        real, calls = setup_module.encrypt_secret, []
        def encrypt(*args):
            calls.append(None)
            if len(calls) == which:
                raise ValueError("PRIVATE CANARY")
            return real(*args)
        monkeypatch.setattr(setup_module, "encrypt_secret", encrypt)
    elif which == "lookup":
        monkeypatch.setattr(e.setup.accounts, "load_provider_sample",
                            Mock(side_effect=OSError("PRIVATE CANARY")))
    elif which == "snapshot":
        monkeypatch.setattr(e.setup, "snapshot", Mock(side_effect=ValueError("PRIVATE CANARY")))
    elif which == "response":
        real = server_module.web.json_response
        def response(data, **kwargs):
            if "providers" in data:
                raise ValueError("PRIVATE CANARY")
            return real(data, **kwargs)
        monkeypatch.setattr(server_module.web, "json_response", response)
    else:
        real = e.setup.stage_saved
        def stage(*args, **kwargs):
            value = real(*args, **kwargs)
            manager(e).admin.revoke(e.browser.session)
            return value
        monkeypatch.setattr(e.setup, "stage_saved", stage)
    response = await e.browser.request("POST", ROUTE, body(e))
    assert response.status == (401 if which == "delivery" else 503)
    safe_response(response, e)
    assert not draft(e) or (not draft(e).username and not draft(e).password and draft(e).verified_until == 0)
    assert not e.setup._acquisition_proofs and not e.setup._cleanup_hold
    after = values(e.state.directory)
    changed = {name for name in set(after) | set(before) if after.get(name) != before.get(name)}
    # The delivery case's own revoke seam rewrites the persisted auth session
    # store; the no-saved-write oracle covers every other state file exactly.
    assert changed <= {"admin-auth.json"}
    for mock in forbidden:
        mock.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["default", "acquisition", "duck", "nondurable"])
async def test_unsupported_before_lookup_no_activity(env, monkeypatch, mode):
    e = env
    await e.browser.login()
    secret_read = Mock(side_effect=AssertionError("PRIVATE CANARY"))
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", secret_read)
    if mode == "default":
        e.setup.verifier = None
    elif mode == "acquisition":
        e.setup.acquisition = SimpleNamespace(sample=Mock(), download=Mock())
    elif mode == "duck":
        e.setup.library = SyntheticLibrary()
    else:
        e.setup.durable = False
    response = await e.browser.request("POST", ROUTE, body(e))
    assert response.status == (503 if mode == "default" else 409)
    secret_read.assert_not_called()
    assert not e.setup._drafts and not e.calls


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["missing", "wrong", "malformed"])
async def test_initial_key_failure_is_unavailable_and_clears_captured_manual_row(env, failure):
    e = env
    await e.browser.login()
    assert (await e.browser.request("POST", ROUTE, {"operation": "credentials", "provider_id": "alpha",
        "expected_revision": "none", "username": "manual", "password": "manual"})).status == 200
    previous = draft(e)
    revision = previous.revision
    if failure == "missing":
        e.state.key_path.unlink()
    elif failure == "wrong":
        from cryptography.fernet import Fernet
        e.state.key_path.write_bytes(Fernet.generate_key())
    else:
        e.state.key_path.write_bytes(b"malformed synthetic key")
    before = values(e.state.directory)
    response = await e.browser.request("POST", ROUTE, body(e, revision))
    assert response.status == 503
    assert json.loads(response.text)["reason"] == "provider_saved_account_unavailable"
    assert not previous.username and previous.cancelled.is_set()
    assert values(e.state.directory) == before
    safe_response(response, e)


@pytest.mark.asyncio
async def test_verified_predecessor_unreadable_account_uses_lookup_failure_phase(env):
    e = env
    await e.browser.login()
    assert (await e.browser.request("POST", ROUTE, body(e))).status == 200
    previous = draft(e)
    # Establish the proof using the actual protected consented verifier.
    response = await e.browser.request("POST", ROUTE, {"operation": "sample", "provider_id": "alpha",
        "expected_revision": previous.revision, "consent": True})
    assert response.status == 200 and previous.phase == "sample_verified"
    revision = previous.revision
    e.state.key_path.write_bytes(b"malformed synthetic key")
    before = values(e.state.directory)
    response = await e.browser.request("POST", ROUTE, body(e, revision))
    assert response.status == 503
    assert json.loads(response.text)["reason"] == "provider_saved_account_unavailable"
    assert previous.phase == "saved_account_unavailable"
    assert not previous.username and not previous.password and previous.verified_until == 0
    assert previous.cancelled.is_set() and values(e.state.directory) == before


@pytest.mark.asyncio
@pytest.mark.parametrize("stale", [False, True])
async def test_separate_explicit_completion_uses_original_saved_draft_cas(env, monkeypatch, stale):
    e = env
    await e.browser.login()
    assert (await e.browser.request("POST", ROUTE, body(e))).status == 200
    row = draft(e)
    assert (await e.browser.request("POST", ROUTE, {"operation": "sample", "provider_id": "alpha",
        "expected_revision": row.revision, "consent": True})).status == 200
    revision = row.revision
    original, calls = e.setup.accounts.save, []
    def save(**kwargs):
        calls.append(kwargs["expected_revision"])  # Never record secret kwargs.
        return original(**kwargs)
    monkeypatch.setattr(e.setup.accounts, "save", save)
    if stale:
        document = json.loads(e.state.config_path.read_bytes())
        document["unrelated"] = "changed"
        e.state.config_path.write_text(json.dumps(document))
    response = await e.browser.request("POST", ROUTE, {"operation": "complete", "provider_id": "alpha",
        "expected_revision": revision})
    assert calls == ([] if stale else [e.revision])
    assert response.status == (409 if stale else 200)
    if not stale:
        assert json.loads(response.text)["providers"][0]["phase"] == "binding_saved"
    safe_response(response, e)


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["cleanup", "hold", "inflight", "capacity", "stale"])
async def test_initial_guard_refusal_preserves_draft(env, monkeypatch, change):
    e = env
    await e.browser.login()
    assert (await e.browser.request("POST", ROUTE, body(e))).status == 200
    previous = draft(e)
    revision = previous.revision
    if change == "cleanup":
        e.setup._cleanup_hold = True
    elif change == "hold":
        e.setup._setup_holds.add("alpha")
    elif change == "inflight":
        e.setup._inflight[(hashlib.sha256(e.browser.session.encode()).hexdigest(), "alpha")] = object()
    elif change == "capacity":
        e.setup._drafts.clear()
        e.setup._drafts.update({(str(i), "other"): deepcopy_row(previous) for i in range(64)})
        revision = "none"
    else:
        revision = "stale"
    loader = Mock(side_effect=AssertionError("PRIVATE CANARY"))
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", loader)
    response = await e.browser.request("POST", ROUTE, body(e, revision))
    assert response.status == (503 if change == "capacity" else 409)
    loader.assert_not_called()
    assert previous.username and not previous.cancelled.is_set()


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["cancel", "logout", "expiry", "override", "manual_unchanged"])
async def test_lifecycle_and_only_saved_branch_cleans_predecessor(env, action):
    e = env
    await e.browser.login()
    assert (await e.browser.request("POST", ROUTE, body(e))).status == 200
    previous = draft(e)
    revision = previous.revision
    owner = hashlib.sha256(e.browser.session.encode()).hexdigest()
    if action == "cancel":
        response = await e.browser.request("POST", ROUTE, {"operation": "cancel", "provider_id": "alpha",
            "expected_revision": revision})
    elif action == "logout":
        response = await e.browser.request("POST", "/api/logout", {})
    elif action == "expiry":
        e.now[0] += 600
        response = await e.browser.request("GET", ROUTE)
    elif action == "manual_unchanged":
        response = await e.browser.request("POST", ROUTE, {"operation": "credentials", "provider_id": "alpha",
            "expected_revision": revision, "username": "manual-user", "password": "manual-password"})
    else:
        previous.phase, previous.verified_until = "sample_verified", e.now[0] + 300
        e.setup._acquisition_proofs[(owner, "alpha")] = object()
        response = await e.browser.request("POST", ROUTE, body(e, revision))
    assert response.status == 200
    if action == "manual_unchanged":
        assert previous.username and not previous.cancelled.is_set()
    else:
        assert not previous.username and not previous.password and previous.cancelled.is_set()
        assert previous.verified_until == 0
    if action == "override":
        assert draft(e) is not previous and draft(e).verified_until == 0
        assert not e.setup._acquisition_proofs


@pytest.mark.asyncio
async def test_control_lock_wait_rechecks_auth_before_decryption(env, monkeypatch):
    e = env
    await e.browser.login()
    loader = Mock(side_effect=AssertionError("PRIVATE CANARY"))
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", loader)
    lock = e.browser.control.lock
    await lock.acquire()
    task = asyncio.create_task(e.browser.request("POST", ROUTE, body(e)))
    await asyncio.sleep(0)
    assert not task.done()
    manager(e).admin.revoke(e.browser.session)
    lock.release()
    response = await task
    assert response.status == 401
    loader.assert_not_called()
    assert not e.setup._drafts


@pytest.mark.asyncio
@pytest.mark.parametrize("extra", ["endpoint_id", "manifest_sha256", "library_version", "username",
                                  "password", "consent", "proof", "scope"])
async def test_http_rejects_lookup_policy_and_secrets(env, monkeypatch, extra):
    e = env
    await e.browser.login()
    loader = Mock(side_effect=AssertionError("PRIVATE CANARY"))
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", loader)
    response = await e.browser.request("POST", ROUTE, dict(body(e), **{extra: "PRIVATE CANARY"}))
    assert response.status == 400
    safe_response(response, e)
    loader.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("revision", [None, True, 0, "", "A" * 64, "a" * 63, "g" * 64])
async def test_http_exact_config_revision_shape(env, monkeypatch, revision):
    e = env
    await e.browser.login()
    loader = Mock(side_effect=AssertionError("PRIVATE CANARY"))
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", loader)
    response = await e.browser.request("POST", ROUTE, body(e, expected_configuration_revision=revision))
    assert response.status == 400
    loader.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("headers,code", [
    ({SESSION_HEADER: ""}, 401), ({SESSION_HEADER: "forged"}, 401),
    ({"Origin": "http://foreign.invalid"}, 403), ({"Host": "foreign.invalid"}, 403),
    ({"X-Nexus-CSRF": "bad"}, 403), ({"Sec-Fetch-Site": "cross-site"}, 403),
])
async def test_security_precedes_secret_lookup(env, monkeypatch, headers, code):
    e = env
    await e.browser.login()
    loader = Mock(side_effect=AssertionError("PRIVATE CANARY"))
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", loader)
    response = await e.browser.request("POST", ROUTE, body(e), headers=headers)
    assert response.status == code
    loader.assert_not_called()


@pytest.mark.asyncio
async def test_strict_json_queries_duplicate_headers_and_get_no_action(env, monkeypatch):
    e = env
    await e.browser.login()
    loader = Mock(side_effect=AssertionError("PRIVATE CANARY"))
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", loader)
    for raw in (
        b'{"operation":"saved_credentials","operation":"sample"}',
        b'{"operation":"saved_credentials","provider_id":{"x":1,"x":2}}',
        b'{"operation":"saved_credentials","expected_configuration_revision":NaN}',
    ):
        assert (await e.browser.request("POST", ROUTE, raw=raw)).status == 400
    assert (await e.browser.request("POST", ROUTE + "?secret=1", body(e))).status == 400
    headers = CIMultiDict({"Host": "127.0.0.1:8765", SESSION_HEADER: e.browser.session})
    headers.add("host", "127.0.0.1:8765")
    req = make_mocked_request("POST", ROUTE, headers=headers, app=e.browser.app)
    assert (await e.browser.app._handle(req)).status == 400
    assert (await e.browser.request("GET", ROUTE)).status == 200
    assert (await e.browser.request("GET", "/api/accounts")).status == 200
    loader.assert_not_called()
    assert not e.setup._drafts and not e.calls


def test_source_mirrors_and_unchanged_manual_algorithm():
    root = Path(__file__).resolve().parents[1]
    for name in ("accounts.py", "provider_setup.py", "server.py"):
        assert (root / "src/nexus/management" / name).read_bytes() == (
            root / "nexus/management" / name).read_bytes()
    assert not inspect.iscoroutinefunction(ProviderSetup.stage_saved)
