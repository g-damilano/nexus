"""Oracle: provider setup state machine driven through the real management HTTP harness.

Local test scope only: synthetic libraries, mocked in-process requests, no sockets,
no VPN, no live routing. Fixture evidence qualifies no live gate (ledger §3 R3).
Self-contained: only stable sibling seams (Requests harness, synthetic fixtures).
"""
import asyncio
import json

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.provider_setup import SampleResult
from nexus.management.server import SESSION_HEADER
from tests.provider_setup_fixtures import synthetic_factory
from tests.test_management_service_control_http import Requests


USER = "synthetic-provider-user"
PASSWORD = "synthetic-provider-password"
ADMIN_PASSWORD = "synthetic administrator oracle password"
ROUTE = "/api/provider-setup"


def safe(value):
    """Same disclosure assertions as the sibling provider-setup population."""
    text = json.dumps(value)
    assert USER not in text and PASSWORD not in text
    assert "username_encrypted" not in text and "password_encrypted" not in text
    assert value["runtime_applied"] is False
    assert value["durable_provider_accounts"] is False
    assert value["verification_scope"] in {"synthetic", "unavailable"}
    return value


def row(value, provider="alpha"):
    return next(entry for entry in value["providers"] if entry["id"] == provider)


class Session:
    """Password-login session view sharing one frozen harness app.

    Admin mode removes the bootstrap token, so every login here is password-based.
    """

    def __init__(self, browser):
        self.browser, self.session, self.csrf = browser, "", ""

    async def login(self, password=ADMIN_PASSWORD):
        response = await self.browser.request(
            "POST", "/api/login", {"password": password, "remember": False})
        assert response.status == 200, response.text
        value = json.loads(response.text)
        self.session, self.csrf = value["session"], value["csrf"]

    async def request(self, method, path, body=None, *, headers=None):
        overrides = {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                     SESSION_HEADER: self.session, "X-Nexus-CSRF": self.csrf}
        overrides.update(headers or {})
        return await self.browser.request(method, path, body, headers=overrides)

    async def operation(self, name, revision, **fields):
        return await self.request(
            "POST", ROUTE,
            {"operation": name, "provider_id": "alpha", "expected_revision": revision, **fields})


def admin_browser(tmp_path, *, factory=synthetic_factory):
    """Harness client in admin-password mode; password must exist before create_app."""
    state = prepare_state(tmp_path)
    AdminAuthentication(tmp_path).set_password(ADMIN_PASSWORD)
    return Requests(state, provider_setup_factory=factory)


def test_credentials_and_sample_through_harness_reach_pending_request_state(tmp_path):
    """(a) Harness-driven setup reaches the state machine and stops at a pending state."""
    browser = admin_browser(tmp_path)
    owner = Session(browser)

    async def scenario():
        await owner.login()
        response = await owner.request("GET", ROUTE)
        assert response.status == 200, response.text
        value = safe(json.loads(response.text))
        alpha = row(value)
        assert alpha["phase"] == "credentials_required"
        assert alpha["revision"] == "none"
        assert alpha["can_stage"] is True and alpha["can_test"] is False

        response = await owner.operation("credentials", "none", username=USER, password=PASSWORD)
        assert response.status == 200, response.text
        value = safe(json.loads(response.text))
        alpha = row(value)
        assert alpha["phase"] == "sample_required"
        assert alpha["credentials_staged"] is True
        assert alpha["can_test"] is True and alpha["can_complete"] is False
        revision = alpha["revision"]
        assert isinstance(revision, str) and revision != "none"

        response = await owner.operation("sample", revision, consent=True)
        assert response.status == 200, response.text
        value = safe(json.loads(response.text))
        alpha = row(value)
        # Pending-request state: verified sample exists, nothing completed or applied.
        assert alpha["phase"] == "sample_verified"
        assert alpha["can_complete"] is True and alpha["can_cancel"] is True
        assert value["cleanup_hold"] is False
        assert alpha["setup_hold"] is False
        assert value["durable_provider_accounts"] is False
        assert value["runtime_applied"] is False
    asyncio.run(scenario())


def test_cancel_through_harness_fences_late_success_without_promotion(tmp_path):
    """(b) Cancel mid-verification fences the late success; no promotion to verified."""
    started, release = asyncio.Event(), asyncio.Event()

    def factory(accounts):
        setup = synthetic_factory(accounts)

        async def verify(context):
            started.set()
            await release.wait()
            return SampleResult(context.attempt_id, "success", True)
        setup.verifier = verify
        return setup

    browser = admin_browser(tmp_path, factory=factory)
    owner = Session(browser)

    async def scenario():
        await owner.login()
        response = await owner.operation("credentials", "none", username=USER, password=PASSWORD)
        assert response.status == 200, response.text
        revision = row(json.loads(response.text))["revision"]

        job = asyncio.create_task(owner.operation("sample", revision, consent=True))
        await started.wait()
        response = await owner.operation("cancel", revision)
        assert response.status == 200, response.text
        assert row(json.loads(response.text))["phase"] == "cancelling"

        release.set()
        result = await job
        value = safe(json.loads(result.text))
        alpha = row(value)
        assert alpha["phase"] == "cancelled"  # Fenced late success; never promoted.
        assert alpha["phase"] != "sample_verified"
        assert alpha["credentials_staged"] is False
        assert alpha["can_complete"] is False
        assert value["cleanup_hold"] is False

        # Fail-closed: stale revision cannot complete or retest after cancel.
        response = await owner.operation("complete", revision)
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "provider_setup_changed"
        response = await owner.operation("sample", revision, consent=True)
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "provider_setup_changed"
    asyncio.run(scenario())


def test_stale_revision_after_completion_is_rejected_fail_closed(tmp_path):
    """(c) Post-completion and post-cancel stale revisions are rejected with 409."""
    browser = admin_browser(tmp_path)
    owner = Session(browser)

    async def scenario():
        await owner.login()
        response = await owner.operation("credentials", "none", username=USER, password=PASSWORD)
        assert response.status == 200, response.text
        revision = row(json.loads(response.text))["revision"]

        response = await owner.operation("sample", revision, consent=True)
        assert response.status == 200, response.text
        revision = row(json.loads(response.text))["revision"]

        response = await owner.operation("complete", revision)
        assert response.status == 200, response.text
        value = safe(json.loads(response.text))
        alpha = row(value)
        assert alpha["phase"] == "setup_simulated"
        assert alpha["setup_hold"] is False
        completed_revision = alpha["revision"]
        assert completed_revision != revision

        # Every operation replayed with the stale pre-completion revision is refused.
        for name, fields in (("complete", {}), ("sample", {"consent": True}),
                             ("credentials", {"username": USER, "password": PASSWORD}),
                             ("cancel", {})):
            response = await owner.operation(name, revision, **fields)
            assert response.status == 409, (name, response.status, response.text)
            assert json.loads(response.text)["reason"] == "provider_setup_changed"

        # The fresh revision cannot complete again either: completion is not retryable.
        response = await owner.operation("complete", completed_revision)
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "verified_sample_required"
    asyncio.run(scenario())


def test_other_owner_cannot_consume_first_owner_draft_through_harness(tmp_path):
    """(d) Owner isolation: a second admin session cannot consume the first owner's draft."""
    browser = admin_browser(tmp_path)
    first, second = Session(browser), Session(browser)

    async def scenario():
        await first.login()
        await second.login()  # Same app, independent session and owner identity.

        response = await first.operation("credentials", "none", username=USER, password=PASSWORD)
        assert response.status == 200, response.text
        revision = row(json.loads(response.text))["revision"]

        response = await first.operation("sample", revision, consent=True)
        assert response.status == 200, response.text
        value = safe(json.loads(response.text))
        assert row(value)["phase"] == "sample_verified"
        verified_revision = row(value)["revision"]

        # The second owner sees only its own row-less state, never the first owner's.
        response = await second.request("GET", ROUTE)
        assert response.status == 200, response.text
        value = safe(json.loads(response.text))
        assert row(value)["phase"] == "credentials_required"
        assert row(value)["revision"] == "none"

        # Consuming the first owner's draft by revision is refused fail-closed.
        response = await second.operation("sample", verified_revision, consent=True)
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "provider_setup_changed"
        response = await second.operation("complete", verified_revision)
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "provider_setup_changed"
        response = await second.operation("cancel", verified_revision)
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "provider_setup_changed"

        # The first owner still holds its verified draft and can complete it.
        response = await first.operation("complete", verified_revision)
        assert response.status == 200, response.text
        assert row(json.loads(response.text))["phase"] == "setup_simulated"
    asyncio.run(scenario())


def test_unclean_sample_result_never_promotes_to_verified(tmp_path):
    """(e) Invalid/unclean verifier outcomes fence setup and never reach verified."""

    def factory(accounts):
        setup = synthetic_factory(accounts)

        async def verify(context):
            return SampleResult(context.attempt_id, "success", False)  # Cleanup unconfirmed.
        setup.verifier = verify
        return setup

    browser = admin_browser(tmp_path, factory=factory)
    owner = Session(browser)

    async def scenario():
        await owner.login()
        response = await owner.operation("credentials", "none", username=USER, password=PASSWORD)
        assert response.status == 200, response.text
        revision = row(json.loads(response.text))["revision"]

        response = await owner.operation("sample", revision, consent=True)
        assert response.status == 200, response.text
        value = safe(json.loads(response.text))
        alpha = row(value)
        assert alpha["phase"] == "cleanup_unconfirmed"
        assert alpha["phase"] != "sample_verified"
        assert value["cleanup_hold"] is True
        assert alpha["can_stage"] is False and alpha["can_test"] is False
        assert alpha["can_complete"] is False
        assert value["durable_provider_accounts"] is False
        assert value["runtime_applied"] is False

        revision = alpha["revision"]
        response = await owner.operation("credentials", revision, username=USER, password=PASSWORD)
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "sample_cleanup_or_test_pending"
        response = await owner.operation("sample", revision, consent=True)
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "sample_test_not_available"
        response = await owner.operation("complete", revision)
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "verified_sample_required"
    asyncio.run(scenario())


def test_verifier_exception_never_promotes_to_verified(tmp_path):
    """(e) A raising verifier fences cleanup the same fail-closed way."""

    def factory(accounts):
        setup = synthetic_factory(accounts)

        async def verify(context):
            raise RuntimeError("synthetic verifier failure")
        setup.verifier = verify
        return setup

    browser = admin_browser(tmp_path, factory=factory)
    owner = Session(browser)

    async def scenario():
        await owner.login()
        response = await owner.operation("credentials", "none", username=USER, password=PASSWORD)
        assert response.status == 200, response.text
        revision = row(json.loads(response.text))["revision"]

        response = await owner.operation("sample", revision, consent=True)
        assert response.status == 200, response.text
        value = safe(json.loads(response.text))
        alpha = row(value)
        assert alpha["phase"] == "cleanup_unconfirmed"
        assert value["cleanup_hold"] is True
        assert alpha["can_complete"] is False

        response = await owner.operation("complete", alpha["revision"])
        assert response.status == 409, response.text
        assert json.loads(response.text)["reason"] == "verified_sample_required"
    asyncio.run(scenario())
