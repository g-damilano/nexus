"""Provider catalog slice 9: authenticated candidate-catalog update route.

Source/server-controls only: no browser, no render, no keyboard, no human
acceptance is claimed or implied; installed-app replay remains pending. The
candidate catalogs are synthetic fixtures built by loading the bundled
catalog.json and mutating it (the slice-8 _variant precedent); the route
tests drive the real middleware over real request bytes with the no-socket
Requests harness. Evaluation only: applying an update is a custody act
(reviewed commit), never a runtime operation; the only filesystem write in
the route is an ephemeral tempfile.TemporaryDirectory removed at request end.
"""
import asyncio
import base64
import hashlib
import json
from pathlib import Path

import pytest

from nexus.management import server as management_server
from nexus.management.server import SESSION_HEADER
from nexus.providers import catalog as catalog_module
from nexus.providers.catalog import catalog
from tests.test_management_service_control_http import Requests


REPO = Path(__file__).resolve().parents[1]
CATALOG_ROOT = REPO / "src" / "nexus" / "providers"
MIRROR_ROOT = REPO / "nexus" / "providers"
SHIPPED_VERSION = "2026.12.20.1"
NEWER_VERSION = "2026.12.21.1"
SHIPPED_IDS = ["pia", "protonvpn", "nordvpn", "ivpn", "windscribe", "airvpn", "mullvad"]
ROUTE = "/api/provider-catalog-update"
RESPONSE_FIELDS = {
    "accepted", "current_version", "candidate_version", "added", "removed",
    "changed", "distribution_changes", "refusal_reason",
}
NEW_SERVICE = {
    "id": "example-vpn",
    "name": "Example VPN",
    "website": "https://example-vpn.invalid",
    "credential_type": "username_password",
    "ovpn": {
        "availability": "official_download",
        "source_kind": "official_zip",
        "source": "https://example-vpn.invalid/openvpn/",
        "distribution": "not_cleared_for_redistribution",
    },
    "notes": "Synthetic evaluation fixture; the .invalid domain is never contacted.",
}


def _shipped():
    return json.loads((CATALOG_ROOT / "catalog.json").read_text(encoding="utf-8"))


def _candidate_bytes(version=NEWER_VERSION, mutate=None):
    """Shipped ledger with a version override and mutation hook, as bytes."""
    value = _shipped()
    value["catalog_version"] = version
    if mutate is not None:
        mutate(value)
    return json.dumps(value).encode()


def _body(content=None, version=NEWER_VERSION, mutate=None):
    if content is None:
        content = _candidate_bytes(version=version, mutate=mutate)
    return {"candidate": base64.b64encode(content).decode("ascii")}


# ---------------------------------------------------------------- constants

def test_limits_mirror_the_private_catalog_cap():
    # CATALOG_UPDATE_LIMIT mirrors catalog.py's private _MAX_BYTES (64 KiB),
    # defined locally like slice 6 did with PROFILE_LIMIT; the request bound
    # is the standard base64 derivation plus 8 KiB of JSON envelope.
    assert management_server.CATALOG_UPDATE_LIMIT == catalog_module._MAX_BYTES == 64 * 1024
    assert management_server.MAX_CATALOG_UPDATE_REQUEST == \
        4 * ((64 * 1024 + 2) // 3) + 8 * 1024


# ---------------------------------------------------------------- auth and CSRF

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


# ---------------------------------------------------------------- fixed 400s

@pytest.mark.parametrize("mutate,reason", [
    (lambda body: body.update(extra=1), "invalid_catalog_update_fields"),
    (lambda body: body.update(provider_id="pia"), "invalid_catalog_update_fields"),
    (lambda body: body.pop("candidate"), "invalid_catalog_update_fields"),
    (lambda body: body.update(candidate=5), "invalid_catalog_update_fields"),
    (lambda body: body.update(candidate=None), "invalid_catalog_update_fields"),
])
def test_wrong_field_sets_fixed_400(tmp_path, mutate, reason):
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


@pytest.mark.parametrize("encoded", [
    "!!!!",
    "YQ",
    "YQ==\n",
    "é",
    "YQ==junk",
])
def test_bad_base64_fixed_400(tmp_path, encoded):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, {"candidate": encoded})
        assert response.status == 400
        assert json.loads(response.text)["reason"] == "invalid_base64"
    asyncio.run(scenario())


def test_content_encoding_not_identity_fixed_400(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, _body(),
                                         headers={"Content-Encoding": "gzip"})
        assert response.status == 400
        assert json.loads(response.text)["reason"] == "content_encoding_not_supported"
    asyncio.run(scenario())


def test_oversized_raw_body_fixed_400(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    body = json.dumps(_body()).encode() + b" " * management_server.MAX_CATALOG_UPDATE_REQUEST

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, raw=body)
        assert response.status == 400
        assert json.loads(response.text)["reason"] == "candidate_too_large"
    asyncio.run(scenario())


def test_oversized_decoded_body_fixed_400(tmp_path):
    # The decoded candidate is over the 64 KiB catalog cap even though the
    # raw base64 body still fits the request bound: candidate_too_large.
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    body = _body(content=b"x" * (management_server.CATALOG_UPDATE_LIMIT + 1))

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, body)
        assert response.status == 400
        assert json.loads(response.text)["reason"] == "candidate_too_large"
    asyncio.run(scenario())


def test_invalid_json_fixed_400(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, raw=b"{not json")
        assert response.status == 400
        assert json.loads(response.text)["reason"] == "invalid_request_body"
    asyncio.run(scenario())


def test_wrong_media_type_fixed_400(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request(
            "POST", ROUTE, raw=json.dumps(_body()).encode(),
            headers={"Content-Type": "text/plain"})
        assert response.status == 400
        assert json.loads(response.text)["reason"] == "invalid_request_body"
    asyncio.run(scenario())


# ---------------------------------------------------------------- 200 reports

def test_newer_candidate_with_change_and_add_exact_200(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    def mutate(value):
        value["services"][0]["name"] = "Renamed Service"
        value["services"].append(dict(NEW_SERVICE))

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, _body(mutate=mutate))
        assert response.status == 200, response.text
        payload = json.loads(response.text)
        assert set(payload) == RESPONSE_FIELDS
        assert payload == {
            "accepted": True,
            "current_version": SHIPPED_VERSION,
            "candidate_version": NEWER_VERSION,
            "added": ["example-vpn"],
            "removed": [],
            "changed": [{"service_id": "pia", "fields": ["name"]}],
            "distribution_changes": [],
            "refusal_reason": None,
        }
        assert response.headers["Cache-Control"] == "no-store"
    asyncio.run(scenario())


def test_distribution_change_report_shape_200(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    def mutate(value):
        value["services"][1]["ovpn"]["distribution"] = "not_cleared_for_redistribution"

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, _body(mutate=mutate))
        assert response.status == 200, response.text
        payload = json.loads(response.text)
        assert set(payload) == RESPONSE_FIELDS
        assert payload["accepted"] is True
        assert payload["distribution_changes"] == [{
            "service_id": "protonvpn",
            "old": "account_scoped_not_redistributable",
            "new": "not_cleared_for_redistribution",
        }]
        assert payload["changed"] == [{"service_id": "protonvpn",
                                       "fields": ["ovpn.distribution"]}]
    asyncio.run(scenario())


def test_same_version_candidate_is_200_version_not_newer(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, _body(version=SHIPPED_VERSION))
        assert response.status == 200, response.text
        payload = json.loads(response.text)
        assert set(payload) == RESPONSE_FIELDS
        assert payload["accepted"] is False
        assert payload["refusal_reason"] == "version_not_newer"
        assert payload["candidate_version"] == SHIPPED_VERSION
        assert (payload["added"], payload["removed"], payload["changed"],
                payload["distribution_changes"]) == ([], [], [], [])
    asyncio.run(scenario())


@pytest.mark.parametrize("version,mutate", [
    (NEWER_VERSION, lambda value: value.update(schema=2)),
    ("2026.12.20", None),  # bad version grammar
])
def test_invalid_candidate_is_200_candidate_invalid(tmp_path, version, mutate):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, _body(version=version, mutate=mutate))
        assert response.status == 200, response.text
        payload = json.loads(response.text)
        assert set(payload) == RESPONSE_FIELDS
        assert payload["accepted"] is False
        assert payload["refusal_reason"] == "candidate_invalid"
        assert payload["candidate_version"] is None
    asyncio.run(scenario())


# ---------------------------------------------------------------- no-echo and custody

def test_response_never_echoes_candidate_content(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    marker = "SYNTHETIC-NO-ECHO-CANDIDATE-7d41"

    def mutate(value):
        row = value["services"][0]
        row["name"] = f"{marker} name"
        row["website"] = f"https://{marker}.invalid"
        row["notes"] = f"{marker} notes"

    content = _candidate_bytes(mutate=mutate)
    encoded = base64.b64encode(content).decode("ascii")

    async def scenario():
        await browser.login()
        response = await browser.request("POST", ROUTE, {"candidate": encoded})
        assert response.status == 200, response.text
        payload = json.loads(response.text)
        assert payload["accepted"] is True
        # The report carries the dotted field paths only, never the values.
        assert payload["changed"] == [{"service_id": "pia",
                                       "fields": ["name", "notes", "website"]}]
        for value in payload.values():
            if isinstance(value, str):
                assert marker not in value
        assert marker not in response.text
        assert encoded[:64] not in response.text
        assert content[:64].decode("ascii") not in response.text
    asyncio.run(scenario())


def test_route_ephemeral_write_only_no_persistent_state(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    before_catalog = (CATALOG_ROOT / "catalog.json").read_bytes()

    def mutate(value):
        value["services"][0]["name"] = "Renamed Service"

    async def scenario():
        await browser.login()
        # Snapshot after login so session bookkeeping is not counted.
        before = {path.relative_to(state.directory) for path in state.directory.rglob("*")}
        response = await browser.request("POST", ROUTE, _body(mutate=mutate))
        assert response.status == 200, response.text
        assert json.loads(response.text)["accepted"] is True
        # The only write is the ephemeral TemporaryDirectory catalog.json;
        # the context manager removes it at request end, so the state
        # directory must be byte-for-byte the same file set afterwards.
        after = {path.relative_to(state.directory) for path in state.directory.rglob("*")}
        assert after == before
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
    asyncio.run(scenario())
    assert (CATALOG_ROOT / "catalog.json").read_bytes() == before_catalog


def test_bundled_catalog_intact_after_calls(tmp_path):
    # After any number of route evaluations the bundled ledger is untouched:
    # exactly the seven shipped services at the shipped version.
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login()
        for body in (
            _body(version=NEWER_VERSION, mutate=lambda v: v["services"].append(dict(NEW_SERVICE))),
            _body(version=SHIPPED_VERSION),
            _body(version=NEWER_VERSION, mutate=lambda v: v.update(schema=2)),
        ):
            response = await browser.request("POST", ROUTE, body)
            assert response.status == 200, response.text
    asyncio.run(scenario())
    value = catalog(CATALOG_ROOT)
    assert value["catalog_version"] == SHIPPED_VERSION
    assert [row["id"] for row in value["services"]] == SHIPPED_IDS
    assert len(value["services"]) == 7


# ---------------------------------------------------------------- mirror parity

def test_server_mirror_is_byte_identical():
    src = REPO / "src" / "nexus" / "management" / "server.py"
    mirror = REPO / "nexus" / "management" / "server.py"
    assert hashlib.sha256(src.read_bytes()).hexdigest() == \
        hashlib.sha256(mirror.read_bytes()).hexdigest(), \
        "server mirror drifted from the packaged source"