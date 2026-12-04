"""B01-B09: synthetic socket-free independent contract observations."""
import asyncio
import base64
import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from nexus.management import profile_library as lib, server
from nexus.management.bootstrap import prepare_state
from tests.test_management_profile_upload import Requests

sys.path.insert(0, str(Path(__file__).parent))
from evaluator import evaluate

ROUTE = "/api/profiles/batch"
MIB = 1024 * 1024
PROFILE = (
    b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
    b"<ca>\nREVIEW CA\n</ca>\n<cert>\nREVIEW CERT\n</cert>\n"
    b"<key>\nREVIEW_PRIVATE_CANARY\n</key>\n")


def item(name="a.ovpn", region="North", content=PROFILE, **extra):
    return {"region": region, "filename": name,
            "content_base64": base64.b64encode(content).decode(), **extra}


def row(outcome, reason=None, name=None, region="North", status="static_valid"):
    return {"outcome": outcome, "reasons": [] if reason is None else [reason],
            "profile": None if name is None else {
                "endpoint_id": region + ":" + name[:-5], "region": region,
                "status": status, "connectivity": "unverified"}}


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob("*") if p.is_file()}


def check(response, rows, root, wanted_files, calls, wanted_calls, members=()):
    assert response.status == 200
    uncertain = any(r["outcome"] == "unconfirmed" for r in rows)
    expected = {"outcome": "unconfirmed" if uncertain else "completed",
                "reasons": ["import_unconfirmed"] if uncertain else [], "rows": rows,
                "files": wanted_files, "members": list(members), "calls": wanted_calls}
    evaluate({"ledger": json.loads(response.text), "files": files(root),
              "members": list(members), "calls": calls, "claims": []}, expected)


def observe(monkeypatch, fault=None):
    original = lib.ProfileLibrary.import_profile
    calls = []
    def wrapper(self, region, filename, content, expected_sha256=None):
        assert expected_sha256 is None
        calls.append(filename)
        if fault == "before" and filename == "b.ovpn":
            raise RuntimeError("REVIEW_PRIVATE_CANARY")
        result = original(self, region, filename, content, expected_sha256)
        if filename == "b.ovpn":
            if fault == "after":
                raise RuntimeError("REVIEW_PRIVATE_CANARY")
            if fault == "projection":
                result["profile"]["endpoint_id"] = "REVIEW_PRIVATE_CANARY"
            if fault == "reason":
                return {"outcome": "rejected", "reasons": ["REVIEW_PRIVATE_CANARY"], "profile": None}
        return result
    monkeypatch.setattr(lib.ProfileLibrary, "import_profile", wrapper)
    return calls


def test_B01_B02_B08_order_mixed_existing_and_state(tmp_path, monkeypatch):
    state = prepare_state(tmp_path / "state")
    req = Requests(state)
    calls = observe(monkeypatch)
    async def task():
        await req.login(state)  # Existing routine fixture only; no auth probes.
        assert (await req.request("POST", "/api/profiles", item("existing.ovpn"))).status == 201
        cfg = json.loads((await req.request("GET", "/api/configuration")).text)
        assert (await req.request("POST", "/api/services", {
            "expected_revision": cfg["revision"], "service_id": "retained",
            "port": 19091, "endpoint_ids": ["North:existing"], "region": "*"})).status == 200
        before = {p.name: p.read_bytes() for p in state.directory.iterdir() if p.is_file()}
        calls.clear()
        entries = [
            item(), item("b.ovpn", "South"),
            item("held.ovpn", content=PROFILE + b"tls-crypt missing.key\n"),
            item(content=PROFILE + b"# different\n"),
            item("existing.ovpn", content=PROFILE + b"# different\n"),
            item("last.ovpn", "West")]
        response = await req.request("POST", ROUTE, {"files": entries})
        check(response, [row("accepted", name="a.ovpn"),
                         row("accepted", name="b.ovpn", region="South"),
                         row("blocked", "dependency_missing", "held.ovpn", status="blocked"),
                         row("duplicate_existing", "profile_exists"),
                         row("duplicate_existing", "profile_exists"),
                         row("accepted", name="last.ovpn", region="West")],
              state.profiles_path, {"North/existing.ovpn": PROFILE, "North/a.ovpn": PROFILE,
                                    "South/b.ovpn": PROFILE, "West/last.ovpn": PROFILE},
              calls, [x["filename"] for x in entries])
        assert {p.name: p.read_bytes() for p in state.directory.iterdir() if p.is_file()} == before
        assert (await req.request("POST", "/api/profiles", item())).status == 409
        assert (await req.request("POST", "/api/profiles",
                                  item("unsafe.ovpn", content=PROFILE+b"up unsafe\n"))).status == 422
    asyncio.run(task())


BAD = [
    ("empty", {"files": []}, None, {}, 400),
    ("count", {"files": [item()] * 33}, None, {}, 400),
    ("type", {"files": {}}, None, {}, 400),
    ("extra", {"files": [item()], "replace": True}, None, {}, 400),
    ("late-null", {"files": [item(), None]}, None, {}, 400),
    ("late-field", {"files": [item(), item(target="private")]}, None, {}, 400),
    ("late-b64", {"files": [item(), item(content_base64="%%%")]}, None, {}, 400),
    ("late-mode", {"files": [item(), item(credential_mode=True)]}, None, {}, 400),
    ("missing", {"files": [{"region": "North", "filename": "a.ovpn"}]}, None, {}, 400),
    ("json", None, b"{", {}, 400),
    ("duplicate", None, b'{"files":[],"files":[]}', {}, 400),
    ("nested-duplicate", None, b'{"files":[{"region":"North","region":"South","filename":"a.ovpn","content_base64":""}]}', {}, 400),
    ("NaN", None, b'{"files":[NaN]}', {}, 400),
    ("media", {"files": [item()]}, None, {"Content-Type": "text/plain"}, 415),
    ("encoding", {"files": [item()]}, None, {"Content-Encoding": "gzip"}, 400),
    ("item-limit", {"files": [item(), item(content=b"x"*(MIB+1))]}, None, {}, 413),
    ("total-limit", {"files": [item(content=b"x"*MIB), item(content=b"x"*MIB), item(content=b"x")]}, None, {}, 413),
]


@pytest.mark.parametrize("label,body,raw,headers,status", BAD, ids=[x[0] for x in BAD])
def test_B03_preflight(tmp_path, monkeypatch, label, body, raw, headers, status):
    state = prepare_state(tmp_path / "state")
    req = Requests(state)
    writer = Mock(side_effect=AssertionError("preflight called importer"))
    monkeypatch.setattr(lib.ProfileLibrary, "import_profile", writer)
    async def task():
        await req.login(state)
        before = files(state.profiles_path)
        response = await req.request("POST", ROUTE, body, raw=raw, headers=headers)
        assert response.status == status
        result = json.loads(response.text)
        assert result["outcome"] == "rejected" and result["results"] == []
        assert result["live_verification"] == "not_run" and result["runtime_applied"] is False
        assert "REVIEW_PRIVATE_CANARY" not in response.text
        writer.assert_not_called()
        assert files(state.profiles_path) == before
    asyncio.run(task())


@pytest.mark.parametrize("size,count", [(MIB-1,1),(MIB,1),(MIB,2),(65536,32)])
def test_B04_decoded_boundaries(tmp_path, monkeypatch, size, count):
    state = prepare_state(tmp_path / "state")
    req = Requests(state)
    calls = observe(monkeypatch)
    content = PROFILE + b"#" + b"x" * (size-len(PROFILE)-2) + b"\n"
    entries = [item(f"p{i}.ovpn", content=content) for i in range(count)]
    async def task():
        await req.login(state)
        check(await req.request("POST", ROUTE, {"files": entries}),
              [row("accepted", name=e["filename"]) for e in entries],
              state.profiles_path, {"North/"+e["filename"]: content for e in entries},
              calls, [e["filename"] for e in entries])
    asyncio.run(task())


@pytest.mark.parametrize("delta", [-1,0,1])
def test_B04_raw_utf8_and_legacy_caps(tmp_path, monkeypatch, delta):
    state = prepare_state(tmp_path / "state")
    req = Requests(state)
    calls = observe(monkeypatch)
    # Non-ASCII string passes shape but canonical region policy refuses it.
    raw = json.dumps({"files": [item(region="Région")]}, ensure_ascii=False).encode()
    raw += b" " * (3*MIB + delta - len(raw))
    async def task():
        await req.login(state)
        response = await req.request("POST", ROUTE, raw=raw)
        assert response.status == (413 if delta > 0 else 200)
        assert calls == ([] if delta > 0 else ["a.ovpn"])
        assert files(state.profiles_path) == {}
        if delta <= 0:
            assert json.loads(response.text)["results"] == [
                {"index": 0, **row("blocked", "invalid_region")}]
        assert (await req.request("POST", "/api/profiles",
                    raw=b" "*(server.MAX_PROFILE_REQUEST+1))).status == 413
        assert (await req.request("POST", "/api/services", raw=b" "*(16384+1))).status == 413
    asyncio.run(task())


@pytest.mark.parametrize("entry", [
    item("valid.ovpn","North West"),
    item("../no.ovpn"), item(region="../no"),
    item("unsupported.ovpn", content=PROFILE+b"review-unknown yes\n"),
    item("unsafe.ovpn", content=PROFILE+b"up REVIEW_PRIVATE_CANARY\n"),
    item("dependency.ovpn", content=PROFILE+b"tls-crypt missing.key\n"),
])
def test_B05_B07_single_file_parity(tmp_path, entry):
    state = prepare_state(tmp_path / "state")
    req = Requests(state)
    async def task():
        await req.login(state)
        direct = lib.ProfileLibrary(tmp_path / "expert").import_profile(
            entry["region"], entry["filename"], base64.b64decode(entry["content_base64"]))
        response = await req.request("POST", ROUTE, {"files": [entry]})
        assert response.status == 200
        actual = json.loads(response.text)["results"][0]
        expected_outcome = ("accepted" if direct["outcome"] == "imported" else
                            "unsupported" if direct["outcome"] == "validation_hold" and
                            direct["reasons"][0].startswith("unsupported_") else "blocked")
        assert actual["outcome"] == expected_outcome
        assert actual["reasons"] == direct["reasons"]
        single = await req.request("POST", "/api/profiles", entry)
        assert single.status == (409 if expected_outcome == "accepted" else
                                 422 if direct["outcome"] == "validation_hold" else 400)
        assert not list(state.profiles_path.rglob("*.tmp"))
        for field in ("REVIEW_PRIVATE_CANARY","dependencies","sha256",".tmp","content_base64"):
            assert field not in response.text
    asyncio.run(task())


@pytest.mark.parametrize("fault", ["before","after","projection","reason","sync"])
def test_B06_B07_uncertainty(tmp_path, monkeypatch, fault):
    state = prepare_state(tmp_path / "state")
    req = Requests(state)
    calls = observe(monkeypatch, fault)
    if fault == "sync":
        original_sync = lib.ProfileLibrary._sync_directory
        count = []
        def sync(folder):
            count.append(folder)
            if len(count) == 2:
                raise RuntimeError("REVIEW_PRIVATE_CANARY")
            return original_sync(folder)
        monkeypatch.setattr(lib.ProfileLibrary, "_sync_directory", staticmethod(sync))
    async def task():
        await req.login(state)
        response = await req.request("POST", ROUTE, {"files": [
            item(), item("b.ovpn"), item("suffix.ovpn")]})
        wanted = {"North/a.ovpn": PROFILE}
        if fault != "before":
            wanted["North/b.ovpn"] = PROFILE
        check(response, [row("accepted", name="a.ovpn"),
                         row("unconfirmed", "profile_write_failed" if fault=="sync" else
                             "profile_import_unconfirmed"),
                         row("not_attempted","prior_import_unconfirmed")],
              state.profiles_path, wanted, calls, ["a.ovpn","b.ovpn"])
    asyncio.run(task())


def test_B09_controlled_lost_delivery(tmp_path, monkeypatch):
    state = prepare_state(tmp_path / "state")
    req = Requests(state)
    calls = observe(monkeypatch)
    async def task():
        await req.login(state)
        async def synthetic_loss():
            await req.request("POST", ROUTE, {"files": [item(),item("b.ovpn")]})
            raise ConnectionError("controlled delivery fixture")
        with pytest.raises(ConnectionError):
            await synthetic_loss()
        assert calls == ["a.ovpn","b.ovpn"]
        assert files(state.profiles_path) == {"North/a.ovpn":PROFILE,"North/b.ovpn":PROFILE}
        # No retry, reconciliation or network cancellation inference.
    asyncio.run(task())
