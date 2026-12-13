"""Independent review holdout: security cases missing from the migrated suite.

Temporary file owned by the independent password-first review (2026-12-13).
Not part of the repository test population. Synthetic values only; no
listening sockets; same in-process dispatch pattern as the repo tests.
"""
import json

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import BootstrapError, prepare_state
from nexus.management.server import SESSION_HEADER, create_app

PASSWORD = "synthetic holdout test password"
FORGED = "fabricated-raw-session-value-that-no-store-ever-issued"


async def _request(app, method, path, body=None, *, origin=True, session=None):
    values = {"Host": "127.0.0.1:8765", "Content-Type": "application/json"}
    if origin:
        values["Origin"] = "http://127.0.0.1:8765"
    if session is not None:
        values[SESSION_HEADER] = session
    request = make_mocked_request(method, path, headers=list(values.items()), app=app)
    return await app._handle(request)


@pytest.mark.asyncio
async def test_forged_session_header_rejected_on_fresh_instance(tmp_path):
    """Fresh (unconfigured) instance: a fabricated X-Nexus-Session never
    authenticates a protected route, and the attempt creates no state."""
    state = prepare_state(tmp_path)
    app = create_app(state)
    app.freeze()
    response = await _request(app, "GET", "/api/state", session=FORGED)
    assert response.status == 401
    auth = AdminAuthentication(tmp_path)
    assert not auth.configured
    assert not state.token_path.exists()
    assert not state.auth_path.exists()


@pytest.mark.asyncio
async def test_fresh_claim_without_origin_header_rejected(tmp_path):
    """A first-run claim missing the Origin header is refused (non-GET
    same-origin gate) and no password is persisted."""
    state = prepare_state(tmp_path)
    app = create_app(state)
    app.freeze()
    response = await _request(app, "POST", "/api/admin/initialise",
                              body={"password": PASSWORD, "confirmation": PASSWORD},
                              origin=False)
    assert response.status == 403
    auth = AdminAuthentication(tmp_path)
    assert not auth.configured
    # Fail-closed: verify on the still-unconfigured store raises rather than
    # returning a verdict, and no credential state exists to verify against.
    with pytest.raises(BootstrapError):
        auth.verify(PASSWORD)


@pytest.mark.asyncio
async def test_forged_session_header_rejected_when_configured(tmp_path):
    """Configured instance: an unknown raw session digest is rejected by the
    admin store, not silently mapped to a session."""
    state = prepare_state(tmp_path)
    AdminAuthentication(tmp_path).set_password(PASSWORD)
    app = create_app(state)
    app.freeze()
    response = await _request(app, "GET", "/api/state", session=FORGED)
    assert response.status == 401