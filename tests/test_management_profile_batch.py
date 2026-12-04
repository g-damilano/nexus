"""Bounded backend candidate: socket-free real handlers/parser/importer.

Synthetic files, fixed canaries and explicitly injected faults/delivery loss.
No browser/network listener/VPN/product process or journal/retry implementation.
"""
import ast
import asyncio
import base64
import inspect
import json
from unittest.mock import Mock

import pytest

from nexus.management import profile_library as library
from nexus.management import server
from nexus.management.bootstrap import prepare_state
from tests.test_management_profile_upload import PROFILE, Requests, upload

ROUTE = "/api/profiles/batch"
SECRET = "PRIVATE_BATCH_CANARY"


def batch(*entries):
    return {"files": list(entries) or [upload()]}


def sized(length):
    return PROFILE + b"#" + b"x" * (length - len(PROFILE) - 2) + b"\n"


def decoded(response, status=200):
    assert response.status == status, response.text
    body = json.loads(response.text)
    assert set(body) == {"outcome", "reasons", "results", "live_verification", "runtime_applied"}
    assert body["live_verification"] == "not_run" and body["runtime_applied"] is False
    for canary in (SECRET, "SYNTHETIC", "sha256", "dependencies", ".tmp", "content_base64"):
        assert canary not in response.text
    for index, row in enumerate(body["results"]):
        assert set(row) == {"index", "outcome", "reasons", "profile"}
        assert row["index"] == index
        profile = row["profile"]
        if profile is not None:
            assert set(profile) in (
                {"endpoint_id", "region", "status", "connectivity"},
                {"endpoint_id", "region", "status", "connectivity", "credential_requirement"})
            assert profile["connectivity"] == "unverified"
    return body


def rejected(response, status, reason):
    body = decoded(response, status)
    assert body == {"outcome": "rejected", "reasons": [reason], "results": [],
                    "live_verification": "not_run", "runtime_applied": False}


def test_mixed_same_target_retention_optin_and_unrelated_state(tmp_path, monkeypatch):
    state = prepare_state(tmp_path / "state")
    browser = Requests(state)
    original_import = library.ProfileLibrary.import_profile
    calls = []

    def observed(self, region, filename, content, expected_sha256=None):
        calls.append((filename, expected_sha256, self.allow_managed_auth))
        assert expected_sha256 is None
        return original_import(self, region, filename, content, expected_sha256)

    monkeypatch.setattr(library.ProfileLibrary, "import_profile", observed)

    async def scenario():
        await browser.login(state)
        # Existing exact service member remains separate from newly imported IDs.
        assert (await browser.request("POST", "/api/profiles", upload(filename="existing.ovpn"))).status == 201
        config = json.loads((await browser.request("GET", "/api/configuration")).text)
        assert (await browser.request("POST", "/api/services", {
            "expected_revision": config["revision"], "service_id": "unchanged",
            "port": 19091, "endpoint_ids": ["Test Region:existing"], "region": "*",
        })).status == 200
        before = state.config_path.read_bytes(), state.key_path.read_bytes()
        events_before = (await browser.request("GET", "/api/events")).text
        calls.clear()
        rows = [
            upload(filename="a.ovpn"), upload(PROFILE + b"# different\n", filename="a.ovpn"),
            upload(PROFILE + b"up "+SECRET.encode()+b"\n", filename="blocked.ovpn"),
            upload(PROFILE + b"unimplemented-option yes\n", filename="unsupported.ovpn"),
            upload(filename="../"+SECRET+".ovpn"),
            upload(PROFILE + b"auth-user-pass\n", filename="held-auth.ovpn"),
            upload(PROFILE + b"auth-user-pass\n", filename="managed.ovpn", credential_mode="managed"),
            upload(PROFILE + b"auth-user-pass credentials.txt\n", filename="file-auth.ovpn", credential_mode="managed"),
        ]
        result = decoded(await browser.request("POST", ROUTE, {"files": rows}))
        assert result["outcome"] == "completed" and result["reasons"] == []
        assert [r["outcome"] for r in result["results"]] == [
            "accepted", "duplicate_existing", "blocked", "unsupported", "blocked",
            "blocked", "accepted", "blocked"]
        assert result["results"][1]["reasons"] == ["profile_exists"]
        assert result["results"][2]["reasons"] == ["unsafe_directive"]
        assert result["results"][3]["reasons"] == ["unsupported_directive"]
        assert result["results"][4]["reasons"] == ["invalid_filename"]
        assert result["results"][6]["profile"]["credential_requirement"] == "managed_account"
        assert len(calls) == len(rows)
        assert (state.profiles_path / "Test Region" / "a.ovpn").read_bytes() == PROFILE
        assert set(p.name for p in state.profiles_path.rglob("*.ovpn")) == {"existing.ovpn", "a.ovpn", "managed.ovpn"}
        assert (state.config_path.read_bytes(), state.key_path.read_bytes()) == before
        assert (await browser.request("GET", "/api/events")).text == events_before
        inventory = json.loads((await browser.request("GET", "/api/inventory")).text)
        managed = next(r for r in inventory["endpoints"] if r["endpoint_id"] == "Test Region:managed")
        assert managed["account_state"] == "required"
        assert not list(state.profiles_path.rglob("*.tmp"))
    asyncio.run(scenario())


@pytest.mark.parametrize("headers,status", [
    ({server.SESSION_HEADER: ""}, 401), ({"Origin": "https://attacker.invalid"}, 403),
    ({"Origin": ""}, 403), ({"X-Nexus-CSRF": "wrong"}, 403),
    ({"Host": "localhost:8765"}, 403), ({"Sec-Fetch-Site": "cross-site"}, 403),
])
def test_security_before_batch_body(tmp_path, headers, status):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        response = await browser.request("POST", ROUTE, batch(), headers=headers)
        assert response.status == status
        browser.payload.readany.assert_not_called()
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


@pytest.mark.parametrize("raw", [
    b"[]", b"null", b"{", b"\xff",
    b'{"files":[],"files":[]}',
    b'{"files":[{"region":"a","region":"b","filename":"a.ovpn","content_base64":""}]}',
    b'{"files":[{"region":NaN,"filename":"a.ovpn","content_base64":""}]}',
    b'{"files":[{"region":Infinity,"filename":"a.ovpn","content_base64":""}]}',
    b'{"files":[{"region":-Infinity,"filename":"a.ovpn","content_base64":""}]}',
])
def test_json_refusals_before_import(tmp_path, monkeypatch, raw):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    writer = Mock(side_effect=AssertionError("no import"))
    monkeypatch.setattr(library.ProfileLibrary, "import_profile", writer)

    async def scenario():
        await browser.login(state)
        rejected(await browser.request("POST", ROUTE, raw=raw), 400, "invalid_request_body")
        writer.assert_not_called()
    asyncio.run(scenario())


@pytest.mark.parametrize("body,reason", [
    ({}, "invalid_batch_fields"), ({"files": None}, "invalid_batch_fields"),
    ({"files": True}, "invalid_batch_fields"), ({"files": {}}, "invalid_batch_fields"),
    ({"files": [], "replace": True}, "invalid_batch_fields"),
    ({"files": []}, "invalid_batch_count"),
    ({"files": [upload()] * 33}, "invalid_batch_count"),
])
def test_envelope_refusals(tmp_path, monkeypatch, body, reason):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    writer = Mock(side_effect=AssertionError("no import"))
    monkeypatch.setattr(library.ProfileLibrary, "import_profile", writer)

    async def scenario():
        await browser.login(state)
        rejected(await browser.request("POST", ROUTE, body), 400, reason)
        writer.assert_not_called()
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


@pytest.mark.parametrize("last,reason", [
    (None, "invalid_upload_fields"), ([], "invalid_upload_fields"),
    ({}, "invalid_upload_fields"), (upload(region=None), "invalid_upload_fields"),
    (upload(filename=17), "invalid_upload_fields"), (upload(content_base64=[]), "invalid_upload_fields"),
    (upload(expected_sha256="0" * 64), "invalid_upload_fields"),
    (upload(target=SECRET), "invalid_upload_fields"), (upload(path=SECRET), "invalid_upload_fields"),
    (upload(credentials=SECRET), "invalid_upload_fields"), (upload(dependencies=[]), "invalid_upload_fields"),
    (upload(replace=True), "invalid_upload_fields"),
    (upload(credential_mode=True), "invalid_upload_fields"),
    (upload(credential_mode="Managed"), "invalid_upload_fields"),
    (upload(credential_mode=None), "invalid_upload_fields"),
    (upload(credential_mode=1), "invalid_upload_fields"),
    (upload(credential_mode=[]), "invalid_upload_fields"),
    (upload(credential_mode={}), "invalid_upload_fields"),
    (upload(content_base64="YQ==\n"), "invalid_base64"),
    (upload(content_base64="é"), "invalid_base64"),
    (upload(content_base64="YQ==junk"), "invalid_base64"),
])
def test_invalid_last_item_is_preflight_not_partial_import(tmp_path, monkeypatch, last, reason):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    writer = Mock(side_effect=AssertionError("no import"))
    monkeypatch.setattr(library.ProfileLibrary, "import_profile", writer)

    async def scenario():
        await browser.login(state)
        rejected(await browser.request("POST", ROUTE, {"files": [upload(), last]}), 400, reason)
        writer.assert_not_called()
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


@pytest.mark.parametrize("case", ["decoded_item", "encoded_item", "decoded_total", "encoded_total"])
def test_all_byte_overflows_before_any_import(tmp_path, monkeypatch, case):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    writer = Mock(side_effect=AssertionError("no import"))
    monkeypatch.setattr(library.ProfileLibrary, "import_profile", writer)
    if case == "decoded_item":
        entries = [upload(), upload(b"x" * (library.MAX_PROFILE_BYTES + 1))]
        reason = "profile_too_large"
    elif case == "encoded_item":
        entries = [upload(), upload(content_base64="A" * (server.MAX_PROFILE_BASE64 + 4))]
        reason = "profile_too_large"
    elif case == "decoded_total":
        entries = [upload(sized(library.MAX_PROFILE_BYTES)), upload(sized(library.MAX_PROFILE_BYTES)), upload(b"x")]
        reason = "batch_too_large"
    else:
        # Encoded-budget check precedes decoding and thus performs no writes.
        entries = [upload(content_base64="A" * server.MAX_PROFILE_BASE64)] * 2 + [
            upload(content_base64="A" * 128)]
        reason = "batch_too_large"

    async def scenario():
        await browser.login(state)
        rejected(await browser.request("POST", ROUTE, {"files": entries}), 413, reason)
        writer.assert_not_called()
    asyncio.run(scenario())


@pytest.mark.parametrize("size", [library.MAX_PROFILE_BYTES - 1, library.MAX_PROFILE_BYTES])
def test_individual_at_and_below_limit(tmp_path, size):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        body = decoded(await browser.request("POST", ROUTE, batch(upload(sized(size)))))
        assert body["results"][0]["outcome"] == "accepted"
        assert (state.profiles_path / "Test Region" / "endpoint.ovpn").stat().st_size == size
    asyncio.run(scenario())


@pytest.mark.parametrize("delta,reason,decode_calls", [
    (-4, "profile_too_large", 1), (0, "profile_too_large", 1),
    (4, "batch_too_large", 0),
])
def test_encoded_aggregate_exact_edge_precedes_decode(tmp_path, monkeypatch, delta, reason, decode_calls):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    writer = Mock(side_effect=AssertionError("no import"))
    decoder = Mock(wraps=library.base64.b64decode)
    monkeypatch.setattr(library.ProfileLibrary, "import_profile", writer)
    monkeypatch.setattr(library.base64, "b64decode", decoder)
    tail = library._BATCH_ENCODED_TOTAL + delta - 2 * server.MAX_PROFILE_BASE64
    entries = [upload(content_base64="A" * server.MAX_PROFILE_BASE64)] * 2 + [
        upload(content_base64="A" * tail)]

    async def scenario():
        await browser.login(state)
        rejected(await browser.request("POST", ROUTE, {"files": entries}), 413, reason)
        writer.assert_not_called()
        assert decoder.call_count == decode_calls
        # At/below encoded total passes that gate, then the real decoded item
        # limit refuses these bytes. Above total rejects before any decode.
    asyncio.run(scenario())


@pytest.mark.parametrize("count", [1, 31, 32])
def test_count_and_exact_aggregate_limits(tmp_path, count):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    entries = [upload(filename=f"e{i}.ovpn") for i in range(count)]
    if count == 32:
        # Each decoded chunk has base64 padding; aggregate rounding stays valid.
        entries = [upload(sized(library.MAX_BATCH_BYTES // 32), filename=f"e{i}.ovpn") for i in range(32)]

    async def scenario():
        await browser.login(state)
        body = decoded(await browser.request("POST", ROUTE, {"files": entries}))
        assert all(r["outcome"] == "accepted" for r in body["results"])
        assert len(list(state.profiles_path.rglob("*.ovpn"))) == count
    asyncio.run(scenario())


@pytest.mark.parametrize("delta,status", [(-1, 200), (0, 200), (1, 413)])
def test_raw_cap_at_below_above_and_other_caps_unchanged(tmp_path, delta, status):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    raw = json.dumps(batch()).encode()
    raw += b" " * (library.MAX_BATCH_REQUEST + delta - len(raw))

    async def scenario():
        await browser.login(state)
        response = await browser.request("POST", ROUTE, raw=raw)
        if status == 200:
            assert decoded(response)["results"][0]["outcome"] == "accepted"
        else:
            rejected(response, 413, "batch_too_large")
            assert not list(state.profiles_path.rglob("*.ovpn"))
        # Batch cap must not become the app default or enlarge the old route.
        assert browser.app._client_max_size == 16 * 1024
        assert (await browser.request("POST", "/api/services", raw=b" " * (16 * 1024 + 1))).status == 413
        assert (await browser.request("POST", "/api/profiles", raw=b" " * (server.MAX_PROFILE_REQUEST + 1))).status == 413
    asyncio.run(scenario())


@pytest.mark.parametrize("encoding", ["gzip", "deflate", "br", "", "identity, gzip"])
def test_encoding_before_read(tmp_path, encoding):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        rejected(await browser.request("POST", ROUTE, batch(), headers={"Content-Encoding": encoding}),
                 400, "content_encoding_not_supported")
        browser.payload.readany.assert_not_called()
    asyncio.run(scenario())


def test_media_type(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        rejected(await browser.request("POST", ROUTE, batch(), headers={"Content-Type": "text/plain"}),
                 415, "invalid_request_body")
    asyncio.run(scenario())


@pytest.mark.parametrize("name", [
    "../outside.ovpn", "/absolute.ovpn", r"C:\absolute.ovpn", "C:drive.ovpn",
    r"\\server\share\file.ovpn", r"one\two.ovpn", "nul.ovpn", "eight~1.ovpn",
    "bad\nname.ovpn", "bad\rname.ovpn", "bad\tname.ovpn", "bad\x00name.ovpn",
    "archive.zip", "PROFILE.OVPN",
])
def test_canonical_names_are_per_item_without_echo_or_renaming(tmp_path, name):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        body = decoded(await browser.request("POST", ROUTE, batch(
            upload(filename="good.ovpn"), upload(filename=name), upload(filename="last.ovpn"))))
        assert [r["outcome"] for r in body["results"]] == ["accepted", "blocked", "accepted"]
        assert body["results"][1]["reasons"] == ["invalid_filename"]
        assert body["results"][1]["profile"] is None
        assert {p.name for p in state.profiles_path.rglob("*.ovpn")} == {"good.ovpn", "last.ovpn"}
    asyncio.run(scenario())


def test_case_alias_and_existing_dependency_policy_unchanged(tmp_path):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        body = decoded(await browser.request("POST", ROUTE, batch(
            upload(filename="Endpoint.ovpn"), upload(filename="endpoint.ovpn"),
            upload(PROFILE + b"tls-crypt missing.key\n", filename="dependent.ovpn"),
            upload(PROFILE + b"tls-crypt ../outside.key\n", filename="escape.ovpn"))))
        assert [r["outcome"] for r in body["results"]] == ["accepted", "blocked", "blocked", "blocked"]
        assert [r["reasons"] for r in body["results"][1:]] == [
            ["case_alias_collision"], ["dependency_missing"], ["unsafe_dependency_path"]]
        assert not list(state.profiles_path.rglob("*.tmp"))
    asyncio.run(scenario())


@pytest.mark.parametrize("region", ["../outside", r"C:\outside", r"\\host\share", "bad\n"+SECRET, "CON"])
def test_canonical_region_refusal_is_not_a_target_path(tmp_path, region):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        body = decoded(await browser.request("POST", ROUTE, batch(upload(region=region))))
        assert body["results"][0]["outcome"] == "blocked"
        assert body["results"][0]["reasons"] == ["invalid_region"]
        assert body["results"][0]["profile"] is None
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


@pytest.mark.parametrize("where", ["region", "profile"])
def test_link_targets_not_touched(tmp_path, where):
    state = prepare_state(tmp_path / "state")
    outside = tmp_path / "outside"
    outside.mkdir()
    marker = outside / "endpoint.ovpn"
    marker.write_bytes(b"SYNTHETIC EXISTING FILE")
    region = state.profiles_path / "Test Region"
    try:
        if where == "region":
            region.symlink_to(outside, target_is_directory=True)
        else:
            region.mkdir()
            (region / "endpoint.ovpn").symlink_to(marker)
    except OSError:
        pytest.skip("Host does not permit synthetic symlinks")
    browser = Requests(state)

    async def scenario():
        await browser.login(state)
        body = decoded(await browser.request("POST", ROUTE, batch()))
        assert body["results"][0]["outcome"] == "blocked"
        assert marker.read_bytes() == b"SYNTHETIC EXISTING FILE"
        assert not list(outside.glob("*.tmp"))
    asyncio.run(scenario())


@pytest.mark.parametrize("fault", ["reported_write_failure", "escaped_exception", "invalid_projection", "unknown_reason"])
def test_ambiguous_postwrite_failure_stops_suffix_preserves_prefix(tmp_path, monkeypatch, fault):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    original = library.ProfileLibrary.import_profile
    calls = []

    def injected(self, region, filename, content, expected_sha256=None):
        calls.append(filename)
        result = original(self, region, filename, content, expected_sha256)
        if filename == "uncertain.ovpn":
            if fault == "reported_write_failure":
                return {"outcome": "rejected", "reasons": ["profile_write_failed"], "profile": None}
            if fault == "escaped_exception":
                raise KeyError(SECRET)
            if fault == "invalid_projection":
                result["profile"]["endpoint_id"] = SECRET
            if fault == "unknown_reason":
                return {"outcome": "rejected", "reasons": [SECRET], "profile": None}
        return result

    monkeypatch.setattr(library.ProfileLibrary, "import_profile", injected)

    async def scenario():
        await browser.login(state)
        body = decoded(await browser.request("POST", ROUTE, batch(
            upload(filename="first.ovpn"), upload(filename="uncertain.ovpn"), upload(filename="suffix.ovpn"))))
        assert body["outcome"] == "unconfirmed" and body["reasons"] == ["import_unconfirmed"]
        assert [r["outcome"] for r in body["results"]] == ["accepted", "unconfirmed", "not_attempted"]
        assert calls == ["first.ovpn", "uncertain.ovpn"]
        assert {p.name for p in state.profiles_path.rglob("*.ovpn")} == {"first.ovpn", "uncertain.ovpn"}
        assert body["results"][2]["reasons"] == ["prior_import_unconfirmed"]
        assert body["results"][1]["profile"] is None
        assert not list(state.profiles_path.rglob("*.tmp"))
    asyncio.run(scenario())


def test_real_postpublication_exception_path_is_unconfirmed(tmp_path, monkeypatch):
    state = prepare_state(tmp_path)
    browser = Requests(state)

    def failed_sync(_folder):
        raise RuntimeError(SECRET)

    monkeypatch.setattr(library.ProfileLibrary, "_sync_directory", staticmethod(failed_sync))

    async def scenario():
        await browser.login(state)
        body = decoded(await browser.request("POST", ROUTE, batch(
            upload(filename="uncertain.ovpn"), upload(filename="suffix.ovpn"))))
        assert body["results"][0]["outcome"] == "unconfirmed"
        assert body["results"][0]["reasons"] == ["profile_write_failed"]
        assert (state.profiles_path / "Test Region" / "uncertain.ovpn").read_bytes() == PROFILE
        assert not (state.profiles_path / "Test Region" / "suffix.ovpn").exists()
    asyncio.run(scenario())


def test_unexpected_before_write_is_conservatively_unconfirmed(tmp_path, monkeypatch):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    writer = Mock(side_effect=RuntimeError(SECRET))
    monkeypatch.setattr(library.ProfileLibrary, "import_profile", writer)

    async def scenario():
        await browser.login(state)
        body = decoded(await browser.request("POST", ROUTE, batch(upload(), upload(filename="suffix.ovpn"))))
        assert [r["outcome"] for r in body["results"]] == ["unconfirmed", "not_attempted"]
        writer.assert_called_once()
        assert not list(state.profiles_path.rglob("*.ovpn"))
    asyncio.run(scenario())


def test_task_cancellation_cannot_promise_to_stop_synchronous_imports(tmp_path, monkeypatch):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    original = library.ProfileLibrary.import_profile
    calls = []

    def cancel_after_first_publish(self, region, filename, content, expected_sha256=None):
        result = original(self, region, filename, content, expected_sha256)
        calls.append(filename)
        if len(calls) == 1:
            asyncio.current_task().cancel()
        return result

    monkeypatch.setattr(library.ProfileLibrary, "import_profile", cancel_after_first_publish)

    async def scenario():
        await browser.login(state)
        # Synthetic cancellation of this owned request task, not a network test.
        task = asyncio.create_task(browser.request("POST", ROUTE, batch(
            upload(filename="a.ovpn"), upload(filename="b.ovpn"))))
        with pytest.raises(asyncio.CancelledError):
            await task
        assert calls == ["a.ovpn", "b.ovpn"]
        assert {p.name for p in state.profiles_path.rglob("*.ovpn")} == {"a.ovpn", "b.ovpn"}
        # No rollback, retry, delivery or causal success claim.
    asyncio.run(scenario())


def test_lost_delivery_and_refresh_failure_do_not_cause_retry_or_rollback(tmp_path, monkeypatch):
    state = prepare_state(tmp_path)
    browser = Requests(state)
    original = library.ProfileLibrary.import_profile
    calls = []

    def counted(self, *args, **kwargs):
        calls.append(args[1])
        return original(self, *args, **kwargs)

    monkeypatch.setattr(library.ProfileLibrary, "import_profile", counted)

    async def scenario():
        await browser.login(state)

        async def lose_after_handler():
            await browser.request("POST", ROUTE, batch(
                upload(filename="a.ovpn"), upload(filename="b.ovpn")))
            raise ConnectionError("SYNTHETIC delivery loss after bounded handler completion")

        with pytest.raises(ConnectionError):
            await lose_after_handler()
        assert calls == ["a.ovpn", "b.ovpn"]
        assert len(list(state.profiles_path.rglob("*.ovpn"))) == 2
        # Explicit new intent, not retry of the unconfirmed delivery.
        accepted = decoded(await browser.request("POST", ROUTE, batch(upload(filename="new-intent.ovpn"))))
        assert accepted["results"][0]["outcome"] == "accepted"
        with monkeypatch.context() as fault:
            fault.setattr(server.Management, "inventory", Mock(side_effect=RuntimeError(SECRET)))
            assert (await browser.request("GET", "/api/inventory")).status == 500
        assert calls == ["a.ovpn", "b.ovpn", "new-intent.ovpn"]
        assert accepted["outcome"] == "completed"
    asyncio.run(scenario())


def test_canonical_reason_projection_covers_current_parser_without_expanding_it():
    from nexus.utilities import profile_inventory
    tree = ast.parse(inspect.getsource(profile_inventory))
    codes = {n.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Name) and n.func.id == "_Blocked"
             and n.args and isinstance(n.args[0], ast.Constant)}
    assert codes <= library._BATCH_REASON_CODES


@pytest.mark.parametrize("mutation", ["all_accepted", "wrong_index", "secret", "retry_suffix", "live"])
def test_actual_response_evaluator_rejects_corruption(tmp_path, mutation):
    body = library.import_profile_batch(tmp_path / "regions", batch(
        upload(), upload(PROFILE + b"up unsafe\n", filename="blocked.ovpn")))
    assert [r["outcome"] for r in body["results"]] == ["accepted", "blocked"]
    if mutation == "all_accepted":
        body["results"][1]["outcome"] = "accepted"
    elif mutation == "wrong_index":
        body["results"][1]["index"] = 99
    elif mutation == "secret":
        body["results"][0]["profile"]["raw"] = SECRET
    elif mutation == "retry_suffix":
        body["results"].append(body["results"][0])
    else:
        body["runtime_applied"] = True
    correct = (
        len(body["results"]) == 2
        and [r["index"] for r in body["results"]] == [0, 1]
        and [r["outcome"] for r in body["results"]] == ["accepted", "blocked"]
        and set(body["results"][0]["profile"]) == {"endpoint_id", "region", "status", "connectivity"}
        and body["runtime_applied"] is False)
    assert not correct
