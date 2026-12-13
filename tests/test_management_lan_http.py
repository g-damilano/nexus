"""Explicit plaintext LAN exception; no sockets, VPN or live host changes."""
import asyncio
import json
from unittest.mock import AsyncMock, PropertyMock, patch

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import insecure_lan_scope, main, prepare_state
from nexus.management.server import create_app

PASSWORD = "synthetic administrator test password"


@pytest.mark.parametrize("address,network", [
    ("0.0.0.0", "0.0.0.0/0"), ("192.168.1.16", None),
    (None, "192.168.1.0/24"), ("192.168.1.16", "192.168.2.0/24"),
    ("192.168.1.16", "192.168.1.16/24"), ("192.168.1.0", "192.168.1.0/24"),
    ("192.168.1.255", "192.168.1.0/24"), ("127.0.0.1", "127.0.0.0/8"),
    ("8.8.8.8", "8.8.8.0/24"), ("::1", "::/0"), ("localhost", "192.168.1.0/24"),
    (123, "192.168.1.0/24"), ("169.254.1.1", "169.254.0.0/16"),
])
def test_invalid_scope_rejected_before_storage(tmp_path, address, network):
    with pytest.raises(ValueError):
        insecure_lan_scope(address, network)
    assert not list(tmp_path.iterdir())


def test_defaults_and_cli_refusal(tmp_path):
    assert insecure_lan_scope() == (None, None)
    for extra in ([], ["--insecure-lan-network", "192.168.1.0/24", "--container-gateway"]):
        with pytest.raises(SystemExit):
            main(["--state-dir", str(tmp_path / "absent"),
                  "--insecure-lan-address", "192.168.1.16", *extra])
        assert not (tmp_path / "absent").exists()


def test_explicit_lan_same_origin_auth_csrf_and_loopback(tmp_path):
    async def scenario():
        state = prepare_state(tmp_path)
        # Password-first: the operator creates the administrator password on
        # the fresh instance (installer-level operation) before LAN use; a
        # fresh first-run setup is loopback-only even in LAN mode.
        AdminAuthentication(state.directory).set_password(PASSWORD)
        app = create_app(state, port=8766, insecure_lan_address="192.168.1.16",
                         insecure_lan_network="192.168.1.0/24")
        app.freeze()
        session, csrf = "", ""

        async def request(path, *, method="GET", peer="192.168.1.20",
                          host="192.168.1.16:8766", origin=None, headers=None, body=None):
            values = {"Host": host, "Content-Type": "application/json", **(headers or {})}
            if origin is not None:
                values["Origin"] = origin
            if session:
                values["X-Nexus-Session"] = session
            req = make_mocked_request(method, path, headers=values, app=app)
            with patch.object(type(req), "remote", PropertyMock(return_value=peer)), \
                    patch.object(type(req), "json", AsyncMock(return_value=body)):
                return await app._handle(req)

        assert (await request("/health")).status == 200
        assert (await request("/api/configuration")).status == 401
        for peer in ("192.168.2.20", "8.8.8.8", "2001:db8::1", "172.17.0.2"):
            assert (await request("/health", peer=peer)).status == 403
        assert (await request("/health", host="evil.test:8766")).status == 403
        assert (await request("/health", host="127.0.0.1:8766")).status == 403
        assert (await request("/health", origin="http://127.0.0.1:8766")).status == 403
        for header in ("Forwarded", "X-Forwarded-For", "X-Forwarded-Host", "X-Forwarded-Proto"):
            assert (await request("/health", headers={header: "forged"})).status == 403
        assert (await request("/health", peer="127.0.0.1", host="127.0.0.1:8766")).status == 200
        origin = "http://192.168.1.16:8766"
        response = await request("/api/login", method="POST", origin=origin,
                                 body={"password": PASSWORD})
        assert response.status == 200
        result = json.loads(response.text)
        session, csrf = result["session"], result["csrf"]
        assert (await request("/api/configuration", origin=origin)).status == 200
        assert (await request("/api/logout", method="POST", origin=origin, body={})).status == 403
        assert (await request("/api/logout", method="POST", origin=origin,
                              headers={"X-Nexus-CSRF": csrf}, body={})).status == 200
        assert (await request("/api/configuration", origin=origin)).status == 401
    asyncio.run(scenario())


def test_default_still_rejects_lan_peer(tmp_path):
    async def scenario():
        app = create_app(prepare_state(tmp_path))
        app.freeze()
        req = make_mocked_request("GET", "/health", headers={"Host": "127.0.0.1:8765"}, app=app)
        with patch.object(type(req), "remote", PropertyMock(return_value="192.168.1.20")):
            assert (await app._handle(req)).status == 403
    asyncio.run(scenario())


def test_cli_binds_only_loopback_and_selected_address(tmp_path, capsys):
    with patch("aiohttp.web.run_app") as serve:
        assert main(["--state-dir", str(tmp_path), "--port", "8766",
                     "--insecure-lan-address", "192.168.1.16",
                     "--insecure-lan-network", "192.168.1.0/24"]) == 0
    assert serve.call_args.kwargs["host"] == ["127.0.0.1", "192.168.1.16"]
    assert serve.call_args.kwargs["port"] == 8766
    assert serve.call_args.kwargs["access_log"] is None
    serve.call_args.kwargs["print"]("")
    assert "not encrypted in transit" in capsys.readouterr().out
