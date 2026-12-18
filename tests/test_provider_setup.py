"""Setup protocol and HTTP boundaries, synthetic libraries, no network/VPN."""
import asyncio
import json
from pathlib import Path

import pytest

from nexus.management.accounts import AccountStore
from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.provider_setup import ProviderSetup, ProviderSetupError, SampleResult, SetupCompletion
from tests.provider_setup_fixtures import SyntheticLibrary, synthetic_factory
from tests.test_management_service_control_http import Requests


USER = "synthetic-provider-user"
PASSWORD = "synthetic-provider-password"
OWNER = "owner"


def fixture(tmp_path, verifier=None, finish=None, clock=None):
    state = prepare_state(tmp_path)
    accounts = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    setup = synthetic_factory(accounts)
    if verifier is not None:
        setup.verifier = verifier
    if finish is not None:
        setup.finish = finish
    if clock is not None:
        setup.clock = clock
    return state, setup


def row(setup, provider="alpha", owner=OWNER):
    return next(p for p in setup.snapshot(owner)["providers"] if p["id"] == provider)


def stage(setup, provider="alpha", owner=OWNER, password=PASSWORD):
    setup.stage(owner, provider, row(setup, provider, owner)["revision"], USER, password)
    return row(setup, provider, owner)


def safe(value):
    text = json.dumps(value)
    assert USER not in text and PASSWORD not in text
    assert "username_encrypted" not in text and "password_encrypted" not in text
    assert value["runtime_applied"] is False
    assert value["durable_provider_accounts"] is False
    assert value["verification_scope"] in {"synthetic", "unavailable"}


def test_no_full_setup_before_matching_success_and_no_persistent_credentials(tmp_path):
    calls = []
    def finish(context):
        calls.append(context.provider_id)
        assert context.username == USER and context.password == PASSWORD
        assert USER not in repr(context) and PASSWORD not in repr(context)
        return SetupCompletion(context.attempt_id, True)
    state, setup = fixture(tmp_path, finish=finish)
    before = state.config_path.read_bytes()
    async def scenario():
        stage(setup)
        assert USER not in repr(setup._drafts) and PASSWORD not in repr(setup._drafts)
        with pytest.raises(ProviderSetupError):
            setup.complete(OWNER, "alpha", row(setup)["revision"], authorized=lambda: True)
        assert calls == []
        result = await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True, authorized=lambda: True)
        safe(result)
        assert row(setup)["phase"] == "sample_verified" and row(setup)["can_complete"]
        setup.complete(OWNER, "alpha", row(setup)["revision"], authorized=lambda: True)
        assert calls == ["alpha"] and row(setup)["phase"] == "setup_simulated"
        assert not row(setup)["credentials_staged"]
        with pytest.raises(ProviderSetupError):
            setup.complete(OWNER, "alpha", row(setup)["revision"], authorized=lambda: True)
    asyncio.run(scenario())
    assert state.config_path.read_bytes() == before


@pytest.mark.parametrize("outcome", ["credentials_rejected", "network_error", "tunnel_error", "unsupported_profile"])
def test_distinct_sample_failures_never_enable_full_setup(tmp_path, outcome):
    async def verify(context):
        return SampleResult(context.attempt_id, outcome, True)
    _, setup = fixture(tmp_path, verifier=verify)
    async def scenario():
        stage(setup)
        safe(await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True, authorized=lambda: True))
        assert row(setup)["phase"] == outcome and not row(setup)["can_complete"]
        with pytest.raises(ProviderSetupError):
            setup.complete(OWNER, "alpha", row(setup)["revision"], authorized=lambda: True)
    asyncio.run(scenario())


@pytest.mark.parametrize("kind", ["truthy", "wrong_attempt", "unclean", "exception"])
def test_untyped_stale_or_unclean_results_fail_closed_without_secret_echo(tmp_path, kind):
    async def verify(context):
        if kind == "exception":
            raise RuntimeError(PASSWORD)
        if kind == "truthy":
            return {"success": True}
        return SampleResult("wrong" if kind == "wrong_attempt" else context.attempt_id,
                            "success", kind != "unclean")
    _, setup = fixture(tmp_path, verifier=verify)
    async def scenario():
        stage(setup)
        result = await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True, authorized=lambda: True)
        safe(result)
        assert result["cleanup_hold"] and row(setup)["phase"] == "cleanup_unconfirmed"
        setup.cancel(OWNER, "alpha", row(setup)["revision"])
        with pytest.raises(ProviderSetupError):
            stage(setup, "beta")
    asyncio.run(scenario())


@pytest.mark.parametrize("change", ["credentials", "library", "clock", "account"])
def test_changed_inputs_expire_sample_proof(tmp_path, change):
    now = [100.]
    state, setup = fixture(tmp_path, clock=lambda: now[0])
    async def scenario():
        stage(setup)
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True, authorized=lambda: True)
        if change == "credentials":
            stage(setup, password="different synthetic credentials")
        elif change == "library":
            setup.library.versions["alpha"] = "2026.12.06.2"
        elif change == "clock":
            now[0] += setup.PROOF_SECONDS + 1
        else:
            state.config_path.write_bytes(state.config_path.read_bytes() + b"\n")
        assert not row(setup)["can_complete"]
        with pytest.raises(ProviderSetupError):
            setup.complete(OWNER, "alpha", row(setup)["revision"], authorized=lambda: True)
        if change == "library":
            stage(setup)  # Refreshing a changed library must not churn revisions forever.
    asyncio.run(scenario())


@pytest.mark.parametrize("cancel_kind", ["cancel", "logout", "authorization"])
def test_cancellation_or_revocation_during_sample_cannot_promote_late_success(tmp_path, cancel_kind):
    async def scenario():
        started, release = asyncio.Event(), asyncio.Event()
        async def verify(context):
            started.set()
            await release.wait()
            return SampleResult(context.attempt_id, "success", True)
        _, setup = fixture(tmp_path, verifier=verify)
        valid = [True]
        stage(setup)
        job = asyncio.create_task(setup.verify(OWNER, "alpha", row(setup)["revision"],
                                  consent=True, authorized=lambda: valid[0]))
        await started.wait()
        if cancel_kind == "cancel":
            setup.cancel(OWNER, "alpha", row(setup)["revision"])
        elif cancel_kind == "logout":
            setup.cancel_owner(OWNER)
        else:
            valid[0] = False
        with pytest.raises(ProviderSetupError):
            stage(setup)
        release.set()
        safe(await job)
        assert not row(setup)["can_complete"]
    asyncio.run(scenario())


def test_multiple_providers_and_owners_are_independent(tmp_path):
    _, setup = fixture(tmp_path)
    async def scenario():
        stage(setup, "alpha")
        stage(setup, "beta", password="reject")
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True, authorized=lambda: True)
        await setup.verify(OWNER, "beta", row(setup, "beta")["revision"], consent=True, authorized=lambda: True)
        assert row(setup)["can_complete"] and row(setup, "beta")["phase"] == "credentials_rejected"
        assert not row(setup, owner="other")["credentials_staged"]
        with pytest.raises(ProviderSetupError):
            setup.complete("other", "alpha", row(setup)["revision"], authorized=lambda: True)
        setup.cancel(OWNER, "beta", row(setup, "beta")["revision"])
        assert row(setup)["can_complete"]
    asyncio.run(scenario())


def test_uncertain_completion_cannot_be_retried_through_cancel_or_another_owner(tmp_path):
    def finish(context):
        raise OSError(PASSWORD)
    _, setup = fixture(tmp_path, finish=finish)
    async def scenario():
        stage(setup)
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True, authorized=lambda: True)
        safe(setup.complete(OWNER, "alpha", row(setup)["revision"], authorized=lambda: True))
        assert row(setup)["setup_hold"]
        setup.cancel(OWNER, "alpha", row(setup)["revision"])
        with pytest.raises(ProviderSetupError):
            stage(setup, owner="other")
        assert row(setup, "beta")["can_stage"]
    asyncio.run(scenario())


def test_missing_or_live_verifier_binding_cannot_accept_credentials(tmp_path):
    state = prepare_state(tmp_path)
    accounts = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    setup = ProviderSetup(SyntheticLibrary(), accounts)
    assert row(setup)["phase"] == "unavailable" and not row(setup)["can_stage"]
    with pytest.raises(ProviderSetupError, match="sample_verifier_unavailable"):
        stage(setup)
    with pytest.raises(ValueError):
        ProviderSetup(SyntheticLibrary(), accounts, verifier=lambda _: None, scope="live")
    assert not setup._drafts


@pytest.mark.parametrize("consent", [False, 1, "true"])
def test_sample_requires_exact_explicit_consent(tmp_path, consent):
    _, setup = fixture(tmp_path)
    async def scenario():
        stage(setup)
        with pytest.raises(ProviderSetupError, match="sample_consent_required"):
            await setup.verify(OWNER, "alpha", row(setup)["revision"],
                               consent=consent, authorized=lambda: True)
        assert row(setup)["phase"] == "sample_required"
    asyncio.run(scenario())


def test_two_job_bound_and_same_provider_single_flight(tmp_path):
    async def scenario():
        started, release = asyncio.Event(), asyncio.Event()
        calls = []
        async def verify(context):
            calls.append(context.provider_id)
            if len(calls) == 2:
                started.set()
            await release.wait()
            return SampleResult(context.attempt_id, "success", True)
        _, setup = fixture(tmp_path, verifier=verify)
        stage(setup); stage(setup, "beta"); stage(setup, owner="other")
        jobs = [asyncio.create_task(setup.verify(OWNER, provider, row(setup, provider)["revision"],
                    consent=True, authorized=lambda: True)) for provider in ("alpha", "beta")]
        await started.wait()
        with pytest.raises(ProviderSetupError, match="sample_verifier_busy"):
            await setup.verify("other", "alpha", row(setup, owner="other")["revision"],
                               consent=True, authorized=lambda: True)
        with pytest.raises(ProviderSetupError, match="sample_test_not_available"):
            await setup.verify(OWNER, "alpha", row(setup)["revision"],
                               consent=True, authorized=lambda: True)
        assert len(calls) == 2
        release.set()
        await asyncio.gather(*jobs)
    asyncio.run(scenario())


def test_swallowed_request_cancellation_never_becomes_success(tmp_path):
    async def scenario():
        started = asyncio.Event()
        async def verify(context):
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                return SampleResult(context.attempt_id, "success", True)
        _, setup = fixture(tmp_path, verifier=verify)
        stage(setup)
        job = asyncio.create_task(setup.verify(OWNER, "alpha", row(setup)["revision"],
                                               consent=True, authorized=lambda: True))
        await started.wait()
        job.cancel()
        safe(await job)
        assert row(setup)["phase"] == "cancelled" and not row(setup)["can_complete"]
    asyncio.run(scenario())


def test_draft_expiry_clears_encrypted_material_even_if_catalogue_disappears(tmp_path):
    now = [100.]
    _, setup = fixture(tmp_path, clock=lambda: now[0])
    stage(setup)
    pending = setup._drafts[(OWNER, "alpha")]
    setup.library.versions.clear()
    now[0] += setup.DRAFT_SECONDS + 1
    assert setup.snapshot(OWNER)["providers"] == []
    assert pending.username == pending.password == "" and not setup._drafts


def test_changed_sample_bytes_are_refused_before_verifier(tmp_path):
    _, setup = fixture(tmp_path)
    async def scenario():
        stage(setup)
        setup.library.profile = lambda *args, **kwargs: b"different synthetic profile"
        with pytest.raises(ProviderSetupError, match="provider_account_or_library_changed"):
            await setup.verify(OWNER, "alpha", row(setup)["revision"],
                               consent=True, authorized=lambda: True)
        assert not row(setup)["credentials_staged"]
    asyncio.run(scenario())


@pytest.mark.parametrize("headers,status", [
    ({"X-Nexus-Session": ""}, 401), ({"X-Nexus-CSRF": "wrong"}, 403),
    ({"Origin": "https://attacker.invalid"}, 403), ({"Host": "localhost:8765"}, 403),
])
def test_http_security_precedes_provider_body_read(tmp_path, headers, status):
    state = prepare_state(tmp_path)
    browser = Requests(state, provider_setup_factory=synthetic_factory)
    async def scenario():
        await browser.login()
        response = await browser.request("POST", "/api/provider-setup", {}, headers=headers)
        assert response.status == status
        browser.payload.readany.assert_not_called()
    asyncio.run(scenario())


def test_actual_http_flow_rejects_forged_proof_and_preserves_config(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state, provider_setup_factory=synthetic_factory)
    before = state.config_path.read_bytes()
    async def scenario():
        await browser.login()
        def payload(operation, revision, **fields):
            return {"operation": operation, "provider_id": "alpha", "expected_revision": revision, **fields}
        result = await browser.request("POST", "/api/provider-setup",
            payload("credentials", "none", username=USER, password=PASSWORD))
        assert result.status == 200
        value = json.loads(result.text); safe(value)
        revision = value["providers"][0]["revision"]
        assert (await browser.request("POST", "/api/provider-setup",
            payload("complete", revision, verified=True))).status == 400
        assert (await browser.request("POST", "/api/provider-setup", payload("complete", revision))).status == 409
        result = await browser.request("POST", "/api/provider-setup", payload("sample", revision, consent=True))
        assert result.status == 200
        value = json.loads(result.text); safe(value)
        revision = value["providers"][0]["revision"]
        result = await browser.request("POST", "/api/provider-setup", payload("complete", revision))
        assert result.status == 200 and json.loads(result.text)["providers"][0]["phase"] == "setup_simulated"
        browser.control.act.assert_not_called()
    asyncio.run(scenario())
    assert state.config_path.read_bytes() == before


def test_http_logout_while_sample_is_pending_returns_401_without_promoting_success(tmp_path):
    state = prepare_state(tmp_path)
    async def scenario():
        started, release = asyncio.Event(), asyncio.Event()
        def factory(accounts):
            setup = synthetic_factory(accounts)
            async def verify(context):
                started.set()
                await release.wait()
                return SampleResult(context.attempt_id, "success", True)
            setup.verifier = verify
            return setup
        browser = Requests(state, provider_setup_factory=factory)
        await browser.login()
        base = {"provider_id": "alpha", "expected_revision": "none"}
        result = await browser.request("POST", "/api/provider-setup",
            {**base, "operation": "credentials", "username": USER, "password": PASSWORD})
        base["expected_revision"] = json.loads(result.text)["providers"][0]["revision"]
        job = asyncio.create_task(browser.request("POST", "/api/provider-setup",
                                                  {**base, "operation": "sample", "consent": True}))
        await started.wait()
        assert (await browser.request("POST", "/api/logout", {})).status == 200
        release.set()
        result = await job
        assert result.status == 401 and PASSWORD not in result.text
        assert (await browser.request("GET", "/api/provider-setup")).status == 401
    asyncio.run(scenario())


# ---------------------------------------------------------------------------
# SL-3 (2026-12-18): Settings-driven entry into the SAME guided providers
# view. Static source contracts only (in-process, guard-safe, following the
# tests/test_management_option_b_providers.py precedent): one entry control
# inside the Settings dialog closes the dialog as a navigation and invokes
# the existing openProviders() flow. No new wizard, endpoint, route or server
# state; the later-change framing reuses the existing phase labels. The
# behavioural replay lives in section 17 of
# docs/web-control-centre/option-b-providers-harness-20261214.js.
# ---------------------------------------------------------------------------


def _sl3_sources():
    root = Path(__file__).resolve().parents[1]
    src = root / "src" / "nexus" / "management" / "static"
    return ((src / "app.js").read_text(encoding="utf-8"),
            (src / "index.html").read_text(encoding="utf-8"))


def _sl3_dialog(html):
    begin = html.index('<dialog id="settings-dialog"')
    return html[begin:html.index("</dialog>", begin)]


def test_sl3_settings_dialog_carries_one_guided_provider_entry():
    _, html = _sl3_sources()
    dialog = _sl3_dialog(html)
    # One new entry control reusing the existing button contract: a plain
    # secondary button — the row keeps its single primary (Import provider
    # files) — with type="button" and the existing 44px nx-btn target class.
    assert '<button id="settings-providers" class="nx-btn" type="button">Open provider setup</button>' in dialog
    assert dialog.count("<button") == 5
    assert dialog.count("nx-btn-primary") == 1
    assert 'id="settings-import" class="nx-btn nx-btn-primary"' in dialog
    # The entry is settings-namespaced: no provider-pane element id leaks into
    # the dialog (the existing view is reused by reference, never copied).
    assert 'id="provider' not in dialog


def test_sl3_settings_disclaimer_reflects_the_guided_entry():
    _, html = _sl3_sources()
    dialog = _sl3_dialog(html)
    # The disclaimer no longer disclaims the integration; it reflects the
    # guided entry in sentence case, and the global-only availability note
    # is untouched.
    assert "not a setting here" not in dialog
    assert ("Provider library setup is a guided workspace view: the Open provider setup "
            "entry below takes you there for first-run setup and later provider changes.") in dialog
    assert "Automatic provider-specific retrieval is not available yet" in dialog


def test_sl3_settings_entry_reuses_the_existing_guided_flow():
    js, _ = _sl3_sources()
    start = js.index('$("settings-providers").addEventListener("click"')
    handler = js[start:js.index("});", start)]
    # The same existing flow: the dialog closes as a navigation (no focus
    # restore — the view focuses itself) and the existing openProviders()
    # entry runs; the entry itself adds no api( call site.
    assert '$("settings-dialog").close("navigate");' in handler
    assert "openProviders();" in handler
    assert "api(" not in handler
    # The same busy/session/initialisation fence as openSettings and
    # openProviders, so a refused click never closes the dialog first.
    assert "if (busy || !session || initialisationMode) return;" in handler
    # The entry sits on the existing settings busy fence beside its siblings.
    assert '"settings-sessions", "settings-providers"' in js


def test_sl3_later_change_framing_reuses_the_existing_phase_labels():
    js, _ = _sl3_sources()
    labels = js[js.index("const PROVIDER_PHASE_LABELS = {"):js.index("\nfunction providerPhaseText(")]
    # Later-change framing reuses the existing labels unchanged — including
    # account_state_changed — and adds no new server state or label.
    assert 'account_state_changed: "Canonical account state changed. Stage credentials and test again.",' in labels
    assert 'library_changed: "The library changed. Stage credentials and test again.",' in labels
    assert 'account_or_library_changed: "Account or library inputs changed. Stage credentials and test again.",' in labels
    assert labels.count(': "') == 18


def test_sl3_changed_assets_are_mirror_equal():
    root = Path(__file__).resolve().parents[1]
    for name in ("app.js", "index.html"):
        src = root / "src" / "nexus" / "management" / "static" / name
        mirror = root / "nexus" / "management" / "static" / name
        assert src.read_bytes() == mirror.read_bytes(), name
