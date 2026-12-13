"""Real bounded aiohttp body parsing, synthetic files, no sockets or VPN."""
import asyncio
import base64
import json
from unittest.mock import AsyncMock, Mock

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from nexus.management.server import (
    MAX_PROFILE_BASE64, MAX_PROFILE_BYTES, MAX_PROFILE_REQUEST,
    SESSION_HEADER, create_app,
)
from tests.test_management_service_control_http import configure_password

PASSWORD = "synthetic administrator test password"


def _configured_state(path):
    """Password-first fixture: a configured administrator before the app."""
    state = prepare_state(path)
    admin = AdminAuthentication(state.directory)
    if not admin.configured:
        admin.set_password(PASSWORD)
    return state


PROFILE = (
    b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
    b"<ca>\nSYNTHETIC CA\n</ca>\n<cert>\nSYNTHETIC CERT\n</cert>\n"
    b"<key>\nPRIVATE SYNTHETIC KEY\n</key>\n"
)


def upload(content=PROFILE, **fields):
    return {
        "region": "Test Region", "filename": "endpoint.ovpn",
        "content_base64": base64.b64encode(content).decode("ascii"), **fields,
    }


class Requests:
    def __init__(self, state):
        configure_password(state)  # Password-first: admin is cached at app creation.
        self.app = create_app(state)
        self.app.freeze()
        self.session = ""
        self.csrf = ""
        self.payload = None

    async def request(self, method, path, body=None, *, raw=None, headers=None):
        values = {
            "Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
            "Content-Type": "application/json", SESSION_HEADER: self.session,
            "X-Nexus-CSRF": self.csrf,
            ATTESTATION_HEADER: FENCE_CONTRACT,  # ND-05 routing-scope attestation.
        }
        values.update(headers or {})
        if raw is None:
            raw = json.dumps(body).encode()
        chunks = [raw[i:i + 4096] for i in range(0, len(raw), 4096)] + [b""]
        self.payload = Mock()
        self.payload.readany = AsyncMock(side_effect=chunks)
        request = make_mocked_request(
            method, path, headers=values, app=self.app, payload=self.payload,
            client_max_size=self.app._client_max_size,
        )
        # Neither Request.read/json nor the application's JSON parser is mocked.
        return await self.app._handle(request)

    async def login(self, password=PASSWORD):
        response = await self.request(
            "POST", "/api/login", {"password": password},
        )
        assert response.status == 200, response.text
        self.session = json.loads(response.text)["session"]
        self.csrf = json.loads(response.text)["csrf"]


def result(response, status, outcome, reasons=None):
    assert response.status == status, response.text
    body = json.loads(response.text)
    assert set(body) == {"outcome", "reasons", "profile", "live_verification", "runtime_applied"}
    assert body["outcome"] == outcome
    assert body["live_verification"] == "not_run"
    assert body["runtime_applied"] is False
    if reasons is not None:
        assert body["reasons"] == reasons
    if body["profile"] is not None:
        assert set(body["profile"]) == {"endpoint_id", "region", "status", "connectivity"}
        assert body["profile"]["connectivity"] == "unverified"
    for secret in ("PRIVATE", "SYNTHETIC", "dependencies", "sha256", ".tmp"):
        assert secret not in response.text
    return body


@pytest.mark.parametrize("headers,status", [
    ({SESSION_HEADER: ""}, 401),
    ({"Origin": "https://attacker.invalid"}, 403),
    ({"Origin": ""}, 403),
    ({"X-Nexus-CSRF": "wrong"}, 403),
    ({"Host": "localhost:8765"}, 403),
    ({"Sec-Fetch-Site": "cross-site"}, 403),
])
def test_security_precedes_body_read(tmp_path, headers, status):
    state = _configured_state(tmp_path / "state")
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", "/api/profiles", upload(), headers=headers)
        assert response.status == status
        browser.payload.readany.assert_not_called()
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


@pytest.mark.parametrize("raw", [
    b"[]", b"null", b"true", b"{", b"\xff",
    b'{"region":"first","region":"second","filename":"a.ovpn","content_base64":""}',
    b'{"region":"UK","filename":"a.ovpn","content_base64":"","nested":{"x":1,"x":2}}',
    b'{"region":NaN,"filename":"a.ovpn","content_base64":""}',
])
def test_invalid_and_duplicate_json(tmp_path, raw):
    state = _configured_state(tmp_path / "state")
    browser = Requests(state)

    async def scenario():
        await browser.login()
        result(await browser.request("POST", "/api/profiles", raw=raw), 400, "rejected")
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


@pytest.mark.parametrize("fields", [
    {"expected_sha256": "0" * 64}, {"replace": True}, {"delete": True},
    {"region": None}, {"filename": 123}, {"content_base64": []},
])
def test_exact_create_only_fields(tmp_path, fields):
    state = _configured_state(tmp_path / "state")
    browser = Requests(state)

    async def scenario():
        await browser.login()
        result(await browser.request("POST", "/api/profiles", upload(**fields)),
               400, "rejected", ["invalid_upload_fields"])
    asyncio.run(scenario())


@pytest.mark.parametrize("encoded", ["!!!!", "YQ", "YQ==\n", "é", "YQ==junk"])
def test_base64_strict_validation(tmp_path, encoded):
    state = _configured_state(tmp_path / "state")
    browser = Requests(state)

    async def scenario():
        await browser.login()
        result(await browser.request("POST", "/api/profiles", upload(content_base64=encoded)),
               400, "rejected", ["invalid_base64"])
    asyncio.run(scenario())


@pytest.mark.parametrize("case", ["raw", "encoded", "decoded"])
def test_each_size_boundary(tmp_path, case):
    state = _configured_state(tmp_path / "state")
    browser = Requests(state)
    if case == "raw":
        raw = json.dumps(upload()).encode() + b" " * MAX_PROFILE_REQUEST
    elif case == "encoded":
        raw = json.dumps(upload(content_base64="A" * (MAX_PROFILE_BASE64 + 1))).encode()
    else:
        # +1 decoded byte fits the encoded-text bound because of base64 rounding.
        raw = json.dumps(upload(b"x" * (MAX_PROFILE_BYTES + 1))).encode()
        assert len(base64.b64encode(b"x" * (MAX_PROFILE_BYTES + 1))) == MAX_PROFILE_BASE64

    async def scenario():
        await browser.login()
        result(await browser.request("POST", "/api/profiles", raw=raw),
               413, "rejected", ["profile_too_large"])
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


def test_maximum_profile_and_other_routes_still_bounded(tmp_path):
    state = _configured_state(tmp_path / "state")
    browser = Requests(state)
    content = PROFILE + b"#" + b"x" * (MAX_PROFILE_BYTES - len(PROFILE) - 2) + b"\n"
    assert len(content) == MAX_PROFILE_BYTES

    async def scenario():
        await browser.login()
        result(await browser.request("POST", "/api/profiles", upload(content)),
               201, "imported", [])
        assert (state.profiles_path / "Test Region" / "endpoint.ovpn").read_bytes() == content
        for path in ("/api/login", "/api/services"):
            response = await browser.request("POST", path, raw=b" " * (16 * 1024 + 1))
            assert response.status == 413
    asyncio.run(scenario())


@pytest.mark.parametrize("encoding", ["gzip", "deflate", "br", "identity, gzip", ""])
def test_content_encoding_rejected_before_read(tmp_path, encoding):
    state = _configured_state(tmp_path / "state")
    browser = Requests(state)

    async def scenario():
        await browser.login()
        result(await browser.request("POST", "/api/profiles", upload(),
                                     headers={"Content-Encoding": encoding}),
               400, "rejected", ["content_encoding_not_supported"])
        browser.payload.readany.assert_not_called()
    asyncio.run(scenario())


def test_media_type(tmp_path):
    state = _configured_state(tmp_path / "state")
    browser = Requests(state)

    async def scenario():
        await browser.login()
        result(await browser.request("POST", "/api/profiles", upload(),
                                     headers={"Content-Type": "text/plain"}),
               415, "rejected", ["invalid_request_body"])
    asyncio.run(scenario())


@pytest.mark.parametrize("fields,content,status,outcome,reason", [
    ({"region": "../outside"}, PROFILE, 400, "rejected", "invalid_region"),
    ({"filename": "../outside.ovpn"}, PROFILE, 400, "rejected", "invalid_filename"),
    ({"filename": "archive.zip"}, b"PK\x03\x04", 400, "rejected", "invalid_filename"),
    ({}, PROFILE + b"up private-command\n", 422, "validation_hold", "unsafe_directive"),
    ({}, PROFILE + b"auth-user-pass credentials.txt\n", 422, "validation_hold",
     "credential_prerequisite_unverified"),
    ({}, PROFILE + b"tls-crypt private-missing.key\n", 422, "validation_hold", "dependency_missing"),
    ({}, PROFILE + b"tls-crypt ../private.key\n", 422, "validation_hold", "unsafe_dependency_path"),
])
def test_library_validation_and_safe_projection(tmp_path, fields, content, status, outcome, reason):
    state = _configured_state(tmp_path / "state")
    original = state.config_path.read_bytes()
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", "/api/profiles", upload(content, **fields))
        result(response, status, outcome, [reason])
        assert "private-" not in response.text
        assert not list(state.profiles_path.rglob("*.ovpn"))
        assert not list(state.profiles_path.rglob("*.tmp"))
        assert state.config_path.read_bytes() == original
    asyncio.run(scenario())


def test_persistence_conflict_fresh_inventory_and_membership_unchanged(tmp_path):
    state = _configured_state(tmp_path / "state")
    browser = Requests(state)

    async def scenario():
        await browser.login()
        result(await browser.request("POST", "/api/profiles", upload(filename="existing.ovpn")),
               201, "imported", [])
        config = json.loads((await browser.request("GET", "/api/configuration")).text)
        response = await browser.request("POST", "/api/services", {
            "expected_revision": config["revision"], "service_id": "unchanged-service",
            "port": 19091, "endpoint_ids": ["Test Region:existing"], "region": "*",
        })
        assert response.status == 200, response.text
        before = state.config_path.read_bytes()
        result(await browser.request("POST", "/api/profiles", upload(),
                                     headers={"Content-Encoding": "identity"}),
               201, "imported", [])
        destination = state.profiles_path / "Test Region" / "endpoint.ovpn"
        stamp = destination.stat().st_mtime_ns
        for content in (PROFILE, PROFILE + b"# different\n"):
            result(await browser.request("POST", "/api/profiles", upload(content)),
                   409, "conflict", ["profile_exists"])
        assert destination.read_bytes() == PROFILE
        assert destination.stat().st_mtime_ns == stamp
        assert state.config_path.read_bytes() == before
        assert json.loads((await browser.request("GET", "/api/configuration")).text)[
            "services"][0]["endpoint_ids"] == ["Test Region:existing"]
        inventory = json.loads((await browser.request("GET", "/api/inventory")).text)
        restarted = prepare_state(state.directory)
        fresh = Requests(restarted)
        await fresh.login()
        after = json.loads((await fresh.request("GET", "/api/inventory")).text)
        assert {r["endpoint_id"] for r in inventory["endpoints"]} == {
            "Test Region:existing", "Test Region:endpoint",
        }
        assert {r["endpoint_id"] for r in after["endpoints"]} == {
            r["endpoint_id"] for r in inventory["endpoints"]
        }
        assert all(r["status"] == "static_valid" and r["connectivity"] == "unverified"
                   for r in after["endpoints"])
        assert after["live_verification"] == "not_run"
        assert state.config_path.read_bytes() == before
    asyncio.run(scenario())
