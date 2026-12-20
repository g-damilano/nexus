"""Catalog-aware custom injection slice: module qualification, match matrix,
authenticated route contract and mirror parity.

Synthetic fixtures and the bundled metadata ledger only; no network, no VPN,
no live state, no persistence. The route tests drive the real middleware over
real request bytes with the no-socket Requests harness; the qualification
result is asserted to be a pure fixed-metadata projection.
"""
import asyncio
import base64
import hashlib
import json
from pathlib import Path

import pytest

from nexus.management import server as management_server
from nexus.management.server import SESSION_HEADER
from nexus.providers import custom_injection
from nexus.providers.acquisition import PROFILE_LIMIT as ACQUISITION_PROFILE_LIMIT
from nexus.providers.custom_injection import (
    PROFILE_LIMIT, CustomInjectionError, CustomQualification, qualify_custom_profile,
)
from nexus.utilities import profile_inventory
from tests.test_management_service_control_http import Requests


REPO = Path(__file__).resolve().parents[1]
CATALOG_ROOT = REPO / "src" / "nexus" / "providers"
MIRROR_ROOT = REPO / "nexus" / "providers"
SHIPPED_VERSION = "2026.12.20.1"
ROUTE = "/api/provider-custom-injection"
RESPONSE_FIELDS = {
    "provider_id", "catalog_version", "sha256", "static_valid",
    "credential_requirement", "credential_type", "credential_type_match", "reason",
}

INLINE_CA = (
    "<ca>\n"
    "-----BEGIN CERTIFICATE-----\n"
    "c3ludGhldGljLW9wYXF1ZS1jZXJ0LWRhdGE=\n"
    "-----END CERTIFICATE-----\n"
    "</ca>"
)
BASE_LINES = [
    "client",
    "dev tun",
    "proto udp",
    "remote 203.0.113.10 1194 udp",
    "resolv-retry infinite",
    "nobind",
    "cipher AES-256-GCM",
    "auth SHA256",
]


def _profile(*extra, ca=INLINE_CA):
    lines = [*BASE_LINES, *extra]
    if ca is not None:
        lines.append(ca)
    return ("\n".join(lines) + "\n").encode("utf-8")


def _entry(provider_id="pia", credential_type="username_password"):
    """Synthetic catalog row shape; only id/credential_type drive qualification."""
    return {"id": provider_id, "credential_type": credential_type}


def _reason(data, entry=None):
    result = qualify_custom_profile(entry or _entry(), data)
    return None if result.reason is None else result.reason


# ---------------------------------------------------------------- module basics

def test_profile_limit_matches_acquisition_without_importing_it():
    assert PROFILE_LIMIT == ACQUISITION_PROFILE_LIMIT == 128 * 1024
    # Single-source whitelist reuse, not a copy: the module imports the very
    # same constant objects from profile_inventory (no import cycle: the test
    # collection itself proves nexus.providers imports nexus.utilities safely).
    assert custom_injection._INLINE is profile_inventory._INLINE
    assert custom_injection._DANGEROUS is profile_inventory._DANGEROUS
    assert custom_injection._FILES is profile_inventory._FILES
    assert custom_injection._FLAGS is profile_inventory._FLAGS
    assert custom_injection._TOKENS is profile_inventory._TOKENS
    assert custom_injection._NUMBERS is profile_inventory._NUMBERS
    assert custom_injection._TOKEN is profile_inventory._TOKEN


def test_valid_managed_profile_qualifies():
    result = qualify_custom_profile(_entry(), _profile("auth-user-pass"))
    assert result == CustomQualification(
        provider_id="pia", sha256=hashlib.sha256(_profile("auth-user-pass")).hexdigest(),
        static_valid=True, credential_requirement="managed_account",
        credential_type="username_password", credential_type_match=True, reason=None,
    )


def test_valid_credentialless_profile_qualifies():
    result = qualify_custom_profile(_entry("ivpn", "account_id"), _profile())
    assert result.static_valid is True
    assert result.credential_requirement == "none"
    assert result.credential_type == "account_id"
    assert result.credential_type_match is True
    assert result.reason is None


def test_oversized_profile_rejected_before_parse():
    # The size cap fires before any parsing: invalid bytes past the cap are
    # still profile_too_large, and the digest is still reported.
    data = b"\xff\xfe" * (PROFILE_LIMIT)  # len > PROFILE_LIMIT
    result = qualify_custom_profile(_entry(), data)
    assert result.static_valid is False
    assert result.reason == "profile_too_large"
    assert result.sha256 == hashlib.sha256(data).hexdigest()


@pytest.mark.parametrize("data,reason", [
    (b"\xff\xfe\xfa\x00" + _profile(), "unsupported_encoding"),
    (_profile().replace(b"client", b"client\x00", 1), "unsupported_control_character"),
    (_profile("remote 203.0.113.10\\dir 1194"), "unsupported_escape_syntax"),
    (_profile('cipher "AES'), "unsupported_quoting"),
    (_profile("script-security 0"), "unsafe_directive"),
    (_profile("management 127.0.0.1 7505"), "unsafe_directive"),
    (_profile("down /etc/openvpn/down.sh"), "unsafe_directive"),
    (_profile(ca=None), "required_client_directive_missing"),
    (_profile("<cert>\nZmFrZQ==\n</cert>"), "certificate_key_pair_incomplete"),
    (_profile(ca="<ca>\nZmFrZQ==\n"), "unterminated_inline_block"),
    (_profile(ca="<ca>\n</ca>"), "empty_inline_block"),
    (_profile(ca="<foo>\nZmFrZQ==\n</foo>"), "unsupported_inline_syntax"),
    (_profile(ca="<ca>\n<ca>\nZmFrZQ==\n</ca>\n</ca>"), "unsupported_inline_syntax"),
    (_profile("foobar"), "unsupported_directive"),
    (_profile("auth-user-pass /etc/secrets/file"), "unsupported_arguments"),
    (_profile("askpass"), "unsupported_arguments"),
    (_profile("auth-user-pass\nauth-user-pass"), "duplicate_credential_directive"),
    (b"client\xc3\xa9\n", "unsupported_directive_encoding"),
])
def test_fixed_reasons(data, reason):
    result = qualify_custom_profile(_entry(), data)
    assert result.static_valid is False
    assert result.reason == reason
    # A refusal never fabricates a credential requirement.
    assert result.credential_requirement == "none"
    assert result.credential_type_match is False


def test_inline_ca_accepted_and_opaque():
    result = qualify_custom_profile(_entry(), _profile())
    assert result.static_valid is True
    assert result.credential_requirement == "none"
    # The opaque inline content must never surface in the fixed projection.
    projected = json.dumps(result.__dict__ if hasattr(result, "__dict__") else
                           {f: getattr(result, f) for f in
                            ("provider_id", "sha256", "static_valid",
                             "credential_requirement", "credential_type",
                             "credential_type_match", "reason")})
    assert "BEGIN CERTIFICATE" not in projected
    assert "c3ludGhldGlj" not in projected
    assert "synthetic" not in projected


def test_inline_auth_user_pass_rejected():
    # Credentials must come at runtime via the inject_credentials seam, never
    # embedded; the credential block gets its own fixed reason even though
    # profile_inventory's _INLINE does not carry it.
    result = qualify_custom_profile(
        _entry(), _profile(ca="<auth-user-pass>\nuser\nsecret\n</auth-user-pass>"))
    assert result.static_valid is False
    assert result.reason == "inline_credential_unsupported"
    assert "secret" not in json.dumps(
        [result.provider_id, result.sha256, result.credential_requirement,
         result.credential_type, result.credential_type_match, result.reason])


# ---------------------------------------------------------------- match matrix

MATCH_MATRIX = [
    # (credential_type, profile kind, expected match)
    ("username_password", "managed", True),
    ("username_password", "plain", False),
    ("service_credentials", "managed", True),
    ("service_credentials", "plain", False),
    ("account_id", "managed", False),
    ("account_id", "plain", True),
    ("account_number", "managed", False),
    ("account_number", "plain", True),
]


@pytest.mark.parametrize("credential_type,kind,expected_match", MATCH_MATRIX)
def test_credential_type_match_matrix(credential_type, kind, expected_match):
    entry = _entry("synthetic-provider", credential_type)
    data = _profile("auth-user-pass") if kind == "managed" else _profile()
    result = qualify_custom_profile(entry, data)
    assert result.static_valid is True
    assert result.credential_type == credential_type
    assert result.credential_requirement == ("managed_account" if kind == "managed" else "none")
    assert result.credential_type_match is expected_match
    assert result.reason == (None if expected_match else "credential_type_mismatch")


def test_retired_availability_entry_qualifies_normally():
    # A retired-availability service (mullvad/account_number) carries no extra
    # rule: the match is decided by the credential-type mapping alone.
    entry = _entry("mullvad", "account_number")
    result = qualify_custom_profile(entry, _profile())
    assert result.static_valid is True
    assert result.credential_type_match is True
    assert result.reason is None


def test_error_type_is_fixed_nonsecret_value_error():
    assert issubclass(CustomInjectionError, ValueError)
    # qualify_custom_profile converts parse refusals into fixed-reason
    # results; the error type itself carries a fixed string only.
    result = qualify_custom_profile(_entry(), b"\xff")
    assert result.static_valid is False
    assert result.reason == "unsupported_encoding"
    assert str(CustomInjectionError("fixed_reason")) == "fixed_reason"


# ---------------------------------------------------------------- route

def _body(provider_id="pia", content=None):
    if content is None:
        content = _profile("auth-user-pass")
    return {"provider_id": provider_id, "profile": base64.b64encode(content).decode("ascii")}


def test_route_requires_local_session(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        anonymous = await browser.request("POST", ROUTE, _body())
        assert anonymous.status == 401
        await browser.login()
        forged = await browser.request("POST", ROUTE, _body(),
                                       headers={SESSION_HEADER: "forged"})
        assert forged.status == 401
    asyncio.run(scenario())


@pytest.mark.parametrize("headers", [
    {"Origin": "https://attacker.invalid"},
    {"X-Nexus-CSRF": "wrong"},
])
def test_route_requires_same_origin_and_csrf(tmp_path, headers):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, _body(), headers=headers)
        assert response.status == 403
        browser.payload.readany.assert_not_called()
    asyncio.run(scenario())


def test_unknown_provider_fixed_400(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request(
            "POST", ROUTE, _body(provider_id="not-a-catalog-provider"))
        assert response.status == 400
        assert json.loads(response.text) == {
            "error": "Provider transport consent rejected.",
            "reason": "unknown_provider",
        }
    asyncio.run(scenario())


@pytest.mark.parametrize("profile,reason", [
    ("!!!!", "invalid_base64"),
    ("YQ", "invalid_base64"),
    ("YQ==\n", "invalid_base64"),
    ("é", "invalid_base64"),
    ("YQ==junk", "invalid_base64"),
    (5, "invalid_custom_injection_fields"),
    (None, "invalid_custom_injection_fields"),
])
def test_bad_base64_and_field_shapes_fixed_400(tmp_path, profile, reason):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    body = _body()
    body["profile"] = profile

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, body)
        assert response.status == 400
        assert json.loads(response.text)["reason"] == reason
    asyncio.run(scenario())


@pytest.mark.parametrize("mutate,reason", [
    (lambda body: body.pop("profile"), "invalid_custom_injection_fields"),
    (lambda body: body.update(extra=1), "invalid_custom_injection_fields"),
    (lambda body: body.update(provider_id=""), "invalid_custom_injection_fields"),
    (lambda body: body.update(provider_id=5), "invalid_custom_injection_fields"),
    (lambda body: body.update(profile=None), "invalid_custom_injection_fields"),
    (lambda body: body.update(provider_id="pia", profile=base64.b64encode(
        b"x" * (PROFILE_LIMIT + 1)).decode()), "profile_too_large"),
])
def test_invalid_field_shapes_fixed_400(tmp_path, mutate, reason):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    body = _body()
    mutate(body)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, body)
        assert response.status == 400
        assert json.loads(response.text)["reason"] == reason
    asyncio.run(scenario())


def test_oversized_raw_body_fixed_400(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    body = json.dumps(_body()).encode() + b" " * management_server.MAX_CUSTOM_INJECTION_REQUEST

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, raw=body)
        assert response.status == 400
        assert json.loads(response.text)["reason"] == "profile_too_large"
    asyncio.run(scenario())


def test_qualification_200_exact_fixed_field_set(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    content = _profile("auth-user-pass")

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, _body(content=content))
        assert response.status == 200, response.text
        payload = json.loads(response.text)
        assert set(payload) == RESPONSE_FIELDS
        assert payload == {
            "provider_id": "pia",
            "catalog_version": SHIPPED_VERSION,
            "sha256": hashlib.sha256(content).hexdigest(),
            "static_valid": True,
            "credential_requirement": "managed_account",
            "credential_type": "username_password",
            "credential_type_match": True,
            "reason": None,
        }
        assert response.headers["Cache-Control"] == "no-store"
    asyncio.run(scenario())


def test_qualification_mismatch_is_200_with_fixed_reason(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        # pia is username_password (managed_account) but the profile carries no
        # credential directive: still a 200 qualification with the fixed reason.
        response = await browser.request("POST", ROUTE, _body(content=_profile()))
        assert response.status == 200, response.text
        payload = json.loads(response.text)
        assert set(payload) == RESPONSE_FIELDS
        assert payload["static_valid"] is True
        assert payload["credential_requirement"] == "none"
        assert payload["credential_type_match"] is False
        assert payload["reason"] == "credential_type_mismatch"
    asyncio.run(scenario())


def test_static_invalid_profile_is_200_with_fixed_reason(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request(
            "POST", ROUTE, _body(content=_profile("script-security 0")))
        assert response.status == 200, response.text
        payload = json.loads(response.text)
        assert set(payload) == RESPONSE_FIELDS
        assert payload["static_valid"] is False
        assert payload["reason"] == "unsafe_directive"
    asyncio.run(scenario())


def test_response_purity_never_echoes_content_or_base64(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    marker = "SYNTHETIC-PURITY-MARKER-9f3a"
    content = _profile("auth-user-pass").replace(b"c3ludGhldGljLW9wYXF1ZS1jZXJ0LWRhdGE=",
                                                 marker.encode())
    encoded = base64.b64encode(content).decode("ascii")

    async def scenario():
        await browser.login()
        response = await browser.request(
            "POST", ROUTE, {"provider_id": "pia", "profile": encoded})
        assert response.status == 200, response.text
        payload = json.loads(response.text)
        # No response field (or the raw text) carries the submitted file
        # content, its base64 form, or any fragment of either.
        for value in payload.values():
            assert isinstance(value, (str, bool, type(None)))
            if isinstance(value, str):
                assert marker not in value
                assert encoded[:64] not in value
        assert marker not in response.text
        assert encoded[:64] not in response.text
        assert "BEGIN CERTIFICATE" not in response.text
    asyncio.run(scenario())


def test_route_without_catalog_is_fixed_503(tmp_path, monkeypatch):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    monkeypatch.setattr(management_server, "PROVIDER_CATALOG_ROOT", tmp_path / "nowhere")

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, _body())
        assert response.status == 503
        assert json.loads(response.text) == {
            "error": "Provider catalog unavailable.",
            "reason": "provider_catalog_unavailable",
        }
    asyncio.run(scenario())


def test_route_has_no_side_effects(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    before_config = state.config_path.read_bytes()
    before_catalog = (CATALOG_ROOT / "catalog.json").read_bytes()

    async def scenario():
        await browser.login()
        for _ in range(2):
            response = await browser.request("POST", ROUTE, _body())
            assert response.status == 200
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
    asyncio.run(scenario())
    assert state.config_path.read_bytes() == before_config
    assert (CATALOG_ROOT / "catalog.json").read_bytes() == before_catalog
    # Memory-only: nothing was persisted under the state directory.
    assert not list(state.directory.rglob("*.ovpn"))


# ---------------------------------------------------------------- mirror parity

def test_custom_injection_mirror_is_byte_identical():
    assert (CATALOG_ROOT / "custom_injection.py").read_bytes() == \
        (MIRROR_ROOT / "custom_injection.py").read_bytes(), \
        "custom_injection mirror drifted from the packaged source"


def test_server_mirror_is_byte_identical():
    src = REPO / "src" / "nexus" / "management" / "server.py"
    mirror = REPO / "nexus" / "management" / "server.py"
    assert src.read_bytes() == mirror.read_bytes(), \
        "server mirror drifted from the packaged source"