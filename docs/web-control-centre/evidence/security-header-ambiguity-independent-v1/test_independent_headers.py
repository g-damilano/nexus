"""Independent held-out controls: synthetic state and in-process requests only."""
import asyncio
import json
from unittest.mock import AsyncMock, patch

import pytest
from aiohttp import web
from aiohttp.test_utils import make_mocked_request

from nexus.management.bootstrap import BootstrapState, prepare_state
from nexus.management.server import Management, SESSION_HEADER, create_app

NAMES = ("Host", "Origin", "Sec-Fetch-Site", SESSION_HEADER, "X-Nexus-CSRF")
HOST = "127.0.0.1:8765"
ORIGIN = "http://" + HOST
FIXED = "Repeated security headers are not accepted."


async def send(app, path, headers, body=b"{}", method="POST"):
    request = make_mocked_request(method, path, headers=[
        *headers, ("Content-Type", "application/json"),
    ], app=app)
    with patch.object(type(request), "read", AsyncMock(return_value=body)):
        return await app._handle(request)


def protected(response):
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def values(session="unused", csrf=""):
    return dict(zip(NAMES, (HOST, ORIGIN, "same-origin", session, csrf)))


@pytest.mark.parametrize("name", NAMES)
def test_order_triples_and_token_preservation(tmp_path, name):
    state = prepare_state(tmp_path / "state")
    app = create_app(state)
    app.freeze()
    before = state.token_path.read_bytes(), state.auth_path.read_bytes()
    token = state.token_path.read_text().strip()
    raw = json.dumps({"token": token}).encode()

    async def scenario():
        for order in ("invalid-first", "valid-first", "triple"):
            single = values()
            good = single.pop(name)
            sequence = ["invalid-heldout", good] if order == "invalid-first" else [good, "invalid-heldout"]
            if order == "triple":
                sequence.append(good)
            headers = [*single.items(), *[(name.swapcase() if i % 2 else name, value)
                                         for i, value in enumerate(sequence)]]
            response = await send(app, "/api/login", headers, raw)
            assert (response.status, response.text) == (400, FIXED)
            protected(response)
            assert (state.token_path.read_bytes(), state.auth_path.read_bytes()) == before
        response = await send(app, "/api/login", list(values().items()), raw)
        assert response.status == 200
        credentials = json.loads(response.text)
        good_values = values(credentials["session"], credentials["csrf"])
        for order in ("invalid-first", "valid-first", "triple"):
            single = good_values.copy()
            good = single.pop(name)
            sequence = ["invalid-heldout", good] if order == "invalid-first" else [good, "invalid-heldout"]
            if order == "triple":
                sequence.append(good)
            response = await send(app, "/api/logout", [
                *single.items(), *[(name.swapcase() if i % 2 else name, value)
                                  for i, value in enumerate(sequence)],
            ])
            assert (response.status, response.text) == (400, FIXED)
            protected(response)
            response = await send(app, "/api/session", list(good_values.items()), method="GET")
            assert response.status == 200
    asyncio.run(scenario())


def test_comma_single_values_keep_comparison_semantics(tmp_path):
    state = prepare_state(tmp_path / "state")
    app = create_app(state)
    app.freeze()
    token = state.token_path.read_text().strip()
    raw = json.dumps({"token": token}).encode()
    before = state.token_path.read_bytes(), state.auth_path.read_bytes()

    async def scenario():
        for name in NAMES[:3]:
            single = values()
            single[name] += ", invalid-heldout"
            response = await send(app, "/api/login", list(single.items()), raw)
            assert response.status == 403
            assert response.text != FIXED
            protected(response)
            assert (state.token_path.read_bytes(), state.auth_path.read_bytes()) == before
        # Login deliberately does not validate CSRF/session values. A comma in
        # either single field must not silently become a new duplicate policy.
        single = values("unused, other", "unused, other")
        response = await send(app, "/api/login", list(single.items()), raw)
        assert response.status == 200
        credentials = json.loads(response.text)
        good = values(credentials["session"], credentials["csrf"])
        for name, status in zip(NAMES, (403, 403, 403, 401, 403)):
            single = good.copy()
            single[name] += ", invalid-heldout"
            response = await send(app, "/api/logout", list(single.items()))
            assert response.status == status
            assert response.text != FIXED
            protected(response)
        assert (await send(app, "/api/session", list(good.items()), method="GET")).status == 200
    asyncio.run(scenario())


def test_early_nonentry_fixed_error_and_proxy_precedence(tmp_path):
    state = prepare_state(tmp_path / "state")
    app = create_app(state)
    protect = app.middlewares[0]

    async def scenario():
        handler = AsyncMock(return_value=web.Response(text="must-not-enter"))
        with patch.object(Management, "session", side_effect=AssertionError("secret-session-sentinel")) as lookup, \
             patch.object(BootstrapState, "consume_login", side_effect=AssertionError("secret-token-sentinel")) as consume:
            for path in ("/api/login", "/api/services"):
                headers = [*values().items(), ("x-NeXuS-SeSsIoN", "secret-heldout")]
                request = make_mocked_request("POST", path, headers=headers, app=app)
                response = await protect(request, handler)
                assert (response.status, response.text) == (400, FIXED)
                assert "management_event" not in request
                protected(response)
                assert "secret" not in response.text
            request = make_mocked_request("POST", "/api/login", headers=[
                *values().items(), ("HOST", HOST), ("Forwarded", "for=synthetic"),
            ], app=app)
            response = await protect(request, handler)
            assert (response.status, response.text) == (403, "Reverse-proxy management is not supported.")
            lookup.assert_not_called()
            consume.assert_not_called()
            handler.assert_not_awaited()
    asyncio.run(scenario())


def test_normal_protected_and_optional_compatibility(tmp_path):
    state = prepare_state(tmp_path / "state")
    app = create_app(state)
    app.freeze()
    raw = json.dumps({"token": state.token_path.read_text().strip()}).encode()

    async def scenario():
        response = await send(app, "/health", [
            ("Host", HOST), ("X-Unrelated", "a"), ("x-unrelated", "b"),
        ], method="GET")
        assert response.status == 200
        assert (await send(app, "/health", [], method="GET")).status == 403
        # Absent optional session/CSRF/fetch headers are unchanged at login.
        response = await send(app, "/api/login", [("Host", HOST), ("Origin", ORIGIN)], raw)
        assert response.status == 200
        credentials = json.loads(response.text)
        headers = [("Host", HOST), (SESSION_HEADER, credentials["session"])]
        response = await send(app, "/api/session", headers, method="GET")
        assert response.status == 200
        protected(response)
        response = await send(app, "/api/logout", [
            *headers, ("Origin", ORIGIN), ("X-Nexus-CSRF", credentials["csrf"]),
        ])
        assert response.status == 200
        assert (await send(app, "/api/session", headers, method="GET")).status == 401
    asyncio.run(scenario())
