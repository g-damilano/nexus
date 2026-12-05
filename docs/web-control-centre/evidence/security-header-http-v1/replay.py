"""One fresh installed management wire journey; no production modifications."""
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[4]
BASE = "b801fcfcab667c9bb95381f49cd96d33a4565945"
INPUTS = Path("G:/NexusQualification/security-header-http-inputs-v1")
OUTPUT = Path("G:/NexusQualification/security-header-http-private-v3")
SHIP = Path("G:/NexusQualification/security-header-ambiguity-v1/shipping")
TARGET = SHIP / "target"
SERVER_SHA = "cc671c7041be3d8554b6939d74b9de06b618233dc11efec38a631e31d33d782f"
WHEEL_SHA = "fc61d1c351d0aa973c048e4f4b382d211d2592a31b64b04fbfc54a605b9c1517"
MAX_HTTP = 32
FILES = {
    "restart.py": ("docs/web-control-centre/evidence/state-restart-windows-v1/restart-replay.py",
                   "f39648926296d6db77cd9c7b40bd8406ddf32fd60da0feb97b9b1cb048aa13dd"),
    "host.py": ("docs/web-control-centre/evidence/runtime-log-host-v1/host-replay.py",
                "93503302a0bedf20005b33b0a1c0c03ccb267e79c84d324d992fbca2a9c1117a"),
}


def materialize():
    INPUTS.mkdir(exist_ok=False)
    for name, (path, pin) in FILES.items():
        raw = subprocess.check_output([
            "git", "-c", "safe.directory=" + ROOT.as_posix(),
            "-c", "core.commitGraph=false", "-C", str(ROOT),
            "show", BASE + ":" + path,
        ])
        assert sha256(raw).hexdigest() == pin and b"\r" not in raw
        (INPUTS / name).write_bytes(raw)
        assert sha256((INPUTS / name).read_bytes()).hexdigest() == pin
    print("EXACT_INPUT_CUSTODY_PASS: two explicit Git reads, zero app/HTTP")


def helpers():
    texts = {}
    for name, (_, pin) in FILES.items():
        raw = (INPUTS / name).read_bytes()
        assert sha256(raw).hexdigest() == pin
        texts[name] = raw.decode()
    tree = ast.parse(texts["restart.py"])
    env = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "environment")
    literals = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id in {"PROFILE", "MEMBERS"}}
    namespace = {"os": os, "sys": sys, "TARGET": TARGET}
    exec(compile(ast.Module(body=[env], type_ignores=[]), "<accepted-environment>", "exec"), namespace)
    host = ast.parse(texts["host.py"])
    child = next(n for n in host.body if isinstance(n, ast.FunctionDef) and n.name == "child")
    guard = next(n for n in child.body if isinstance(n, ast.FunctionDef) and n.name == "guard")
    source = textwrap.dedent(ast.get_source_segment(texts["host.py"], guard))
    assert source.count(' < 8):') == 1
    adapted = source.replace(' < 8):', ' < MAX_HTTP):')
    assert adapted.replace(' < MAX_HTTP):', ' < 8):') == source
    return namespace["environment"], literals, adapted


def target_proof():
    custody = json.loads((SHIP / "custody.json").read_bytes())
    public = json.loads((ROOT / "docs/web-control-centre/evidence/security-header-ambiguity-v1/installed-custody.json").read_bytes())
    assert custody == public and custody["candidate"] == "874a65cf4d95d517832e08b14ebee98293654dec"
    actual = {p.relative_to(TARGET).as_posix(): sha256(p.read_bytes()).hexdigest()
              for p in (TARGET / "nexus").rglob("*") if p.is_file()}
    assert actual == custody["package"] and len(actual) == 94
    assert actual["nexus/management/server.py"] == SERVER_SHA
    assert sha256((SHIP / "artifacts/nexus_router-0.1.0-py3-none-any.whl").read_bytes()).hexdigest() == WHEEL_SHA
    return {"source": custody["candidate"], "wheel_sha256": WHEEL_SHA,
            "server_sha256": SERVER_SHA, "exact94": True, "other93_entries5": "carried"}


def make_guard(facts, listener=None, port=None):
    import socket
    from asyncio import selector_events, proactor_events
    _, _, code = helpers()
    namespace = dict(sys=sys, socket=socket, facts=facts, listener=listener, port=port,
                     MAX_HTTP=MAX_HTTP, os=os, pair_code=getattr(socket.socketpair, "__code__", None),
                     pair_codes={selector_events.BaseSelectorEventLoop._make_self_pipe.__code__,
                                 proactor_events.BaseProactorEventLoop._make_self_pipe.__code__})
    exec(compile(code, "<accepted-host-guard-with-count-binding>", "exec"), namespace)
    return namespace["guard"], namespace


def guard_facts():
    return {"blocked": [], "owned_binds": 0, "exact_port_connect_events": 0}


def raw_head(head):
    assert len(head) <= 65536 and head.endswith(b"\r\n\r\n")
    lines = head[:-4].split(b"\r\n")
    parts = lines[0].split(b" ", 2)
    assert len(parts) >= 2 and parts[0] in (b"HTTP/1.0", b"HTTP/1.1") and parts[1] == b"400"
    fields = []
    for line in lines[1:]:
        key, value = line.split(b":", 1)
        assert key and not key.startswith((b" ", b"\t"))
        fields.append((key.decode("ascii"), value.strip().decode("ascii")))
    lengths = [v for k, v in fields if k.lower() == "content-length"]
    assert len(lengths) == 1 and lengths[0].isascii() and lengths[0].isdigit()
    assert not any(k.lower() == "transfer-encoding" for k, v in fields)
    length = int(lengths[0])
    assert 0 <= length <= 16384
    return length, fields


def raw_request(path, headers, body, duplicate="Host"):
    assert path in ("/api/login", "/api/logout")
    allowed = {"host", "origin", "sec-fetch-site", "x-nexus-session", "x-nexus-csrf"}
    assert duplicate.lower() in allowed
    counts = {name: sum(k.lower() == name for k, v in headers) for name in allowed}
    assert counts[duplicate.lower()] == 2
    assert counts["host"] == (2 if duplicate == "Host" else 1)
    assert all(count <= 1 for name, count in counts.items() if name != duplicate.lower())
    assert all(k.lower() in allowed and "\r" not in k + v and "\n" not in k + v
               for k, v in headers)
    payload = json.dumps(body).encode("ascii")
    lines = [f"POST {path} HTTP/1.1", *(f"{k}: {v}" for k, v in headers),
             "Content-Type: application/json", f"Content-Length: {len(payload)}", "Connection: close", "", ""]
    wire = "\r\n".join(lines).encode("ascii") + payload
    assert sum(line.split(b":", 1)[0].lower() == duplicate.lower().encode("ascii")
               for line in wire.split(b"\r\n\r\n", 1)[0].split(b"\r\n")[1:]) == 2
    return wire


def transport_preflight():
    import asyncio
    from aiohttp import ClientRequest
    from multidict import CIMultiDict
    from yarl import URL

    async def preparation():
        for name in ("Host", "Origin", "Sec-Fetch-Site", "X-Nexus-Session", "X-Nexus-CSRF"):
            req = ClientRequest("POST", URL("http://127.0.0.1:12345/api/login"),
                                headers=CIMultiDict([(name, "synthetic"), (name.swapcase(), "other")]))
            assert req.headers.getall(name) == (["other"] if name == "Host" else ["synthetic", "other"])
    asyncio.run(preparation())
    good = b"HTTP/1.1 400 Bad Request\r\nContent-Length: 3\r\n\r\n"
    assert raw_head(good)[0] == 3
    bad = [
        good.replace(b"400", b"200"),
        good.replace(b"3\r\n", b"3\r\nContent-Length: 3\r\n"),
        good.replace(b"3\r\n", b"3\r\nTransfer-Encoding: chunked\r\n"),
        good.replace(b": 3", b": x"), good.replace(b": 3", b": 999999"),
        good.replace(b"Content-Length: 3\r\n", b""),
    ]
    for value in bad:
        try:
            raw_head(value)
        except (AssertionError, ValueError):
            pass
        else:
            raise AssertionError("bad raw response accepted")
    raw_request("/api/login", [("Host", "127.0.0.1:12345"), ("hOST", "127.0.0.1:12345")], {"token": "synthetic"})
    print(json.dumps({"status": "PASS_TRANSPORT_PREFLIGHT", "prepared_controls": 5,
                      "raw_response_controls": 7, "raw_duplicate_serialization": True,
                      "target": target_proof(), "application_http_or_child_calls": 0}))


def protocol_preflight():
    good = b"HTTP/1.1 400 Bad Request\r\nContent-Length: 3\r\n\r\n"
    assert raw_head(good)[0] == 3
    assert raw_head(good.replace(b"HTTP/1.1", b"HTTP/1.0"))[0] == 3
    cases = [
        good.replace(b"HTTP/1.1", b"HTTP/1.2"), good.replace(b"400", b"200"),
        good.replace(b"3\r\n", b"3\r\nContent-Length: 3\r\n"),
        good.replace(b"3\r\n", b"3\r\nTransfer-Encoding: chunked\r\n"),
        good.replace(b": 3", b": x"), good.replace(b": 3", b": 999999"),
        good.replace(b"Content-Length: 3\r\n", b""),
    ]
    for value in cases:
        try:
            raw_head(value)
        except (AssertionError, ValueError):
            pass
        else:
            raise AssertionError("bad protocol response accepted")
    print(json.dumps({"status": "PASS_PROTOCOL_PREFLIGHT", "raw_response_controls": 9,
                      "target": target_proof(), "application_http_or_child_calls": 0}))


def raw_matrix_preflight():
    import asyncio
    import aiohttp
    from multidict import CIMultiDict
    names = ["Host", "Origin", "Sec-Fetch-Site", "X-Nexus-Session", "X-Nexus-CSRF"]
    values = {n: "synthetic" for n in names}
    values["Host"] = "127.0.0.1:12345"
    for name in names:
        headers = list(values.items()) + [(name.swapcase(), "other")]
        wire = raw_request("/api/login", headers, {"token": "synthetic"}, name)
        head, body = wire.split(b"\r\n\r\n", 1)
        selected = [line for line in head.split(b"\r\n")[1:]
                    if line.split(b":", 1)[0].lower() == name.lower().encode()]
        assert len(selected) == 2 and json.loads(body) == {"token": "synthetic"}

    async def diagnose_sender():
        async with aiohttp.ClientSession() as client:
            for name in names:
                prepared = client._prepare_headers(CIMultiDict(list(values.items()) + [(name.swapcase(), "other")]))
                assert len(prepared.getall(name)) == 1
    asyncio.run(diagnose_sender())
    print(json.dumps({"status": "PASS_RAW_MATRIX_PREFLIGHT", "raw_serialization_controls": 5,
                      "full_client_normalization_observations": 5, "target": target_proof(),
                      "application_http_or_child_calls": 0}))


def pure():
    from types import SimpleNamespace
    import socket
    sentinel = object()
    facts = {"guard": guard_facts()}
    guard, ns = make_guard(facts, sentinel, 12345)
    guard("socket.bind", (sentinel, ("127.0.0.1", 0)))
    guard("socket.connect", (SimpleNamespace(family=socket.AF_INET), ("127.0.0.1", 12345)))
    negatives = [
        ("socket.bind", (sentinel, ("127.0.0.1", 0))),
        ("socket.connect", (SimpleNamespace(family=socket.AF_INET), ("127.0.0.1", 12346))),
        ("socket.connect", (SimpleNamespace(family=socket.AF_INET6), ("127.0.0.1", 12345))),
        ("socket.getaddrinfo", ()), ("subprocess.Popen", ()),
    ]
    for event, args in negatives:
        try:
            guard(event, args)
        except RuntimeError:
            pass
        else:
            raise AssertionError("guard negative accepted")
    assert len(facts["guard"]["blocked"]) == 5
    facts["guard"]["exact_port_connect_events"] = MAX_HTTP
    try:
        guard("socket.connect", (SimpleNamespace(family=socket.AF_INET), ("127.0.0.1", 12345)))
    except RuntimeError:
        pass
    else:
        raise AssertionError("exhausted connect cap accepted")
    print(json.dumps({"status": "PASS_PREFLIGHT", "guard_controls": 8,
                      "target": target_proof(), "application_http_or_child_calls": 0}))


def run():
    assert os.name == "nt" and sys.version.split()[0] == "3.12.10"
    assert sys.dont_write_bytecode and sys.flags.safe_path
    proof = target_proof()
    environment, fixture, _ = helpers()
    OUTPUT.mkdir(exist_ok=False)
    environment(OUTPUT)
    protocol, errors = sys.stdout, sys.stderr
    log = (OUTPUT / "stdout-private.txt").open("w", encoding="utf-8")
    sys.stdout = sys.stderr = log  # Before ALL Nexus/Loguru imports.
    facts = {"status": "NOT_COMPLETED", "phase": "imports", "http": [],
             "guard": guard_facts(), "cleanup": {}, "target": proof}
    guard, cap = make_guard(facts)
    sys.addaudithook(guard)
    backend = None
    try:
        import asyncio
        import base64
        import socket
        from importlib.metadata import version
        from uuid import uuid4
        import aiohttp
        from aiohttp import web
        from multidict import CIMultiDict
        import nexus
        from nexus.management import server
        from nexus.management.bootstrap import instance_lock, prepare_state
        from nexus.utilities.logger import _logger
        backend = _logger
        assert aiohttp.__version__ == "3.14.5" and version("loguru") == "0.8.0"
        assert Path(nexus.__file__).resolve() == (TARGET / "nexus/__init__.py").resolve()
        assert Path(server.__file__).resolve() == (TARGET / "nexus/management/server.py").resolve()

        def ownership():
            assert all(Path(m.__file__).resolve().is_relative_to(TARGET.resolve())
                       for n, m in tuple(sys.modules.items())
                       if (n == "nexus" or n.startswith("nexus.")) and getattr(m, "__file__", None))

        async def journey(state):
            listener = runner = client = None
            secrets = [state.token_path.read_text().strip(), state.key_path.read_text().strip()]
            token = secrets[0]
            try:
                listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                cap["listener"] = listener
                listener.bind(("127.0.0.1", 0))
                address, port = listener.getsockname()
                assert address == "127.0.0.1"
                cap["port"] = port
                origin = "http://127.0.0.1:" + str(port)
                app = server.create_app(state, port=port)
                runner = web.AppRunner(app, access_log=None, handle_signals=False)
                await runner.setup()
                await web.SockSite(runner, listener).start()
                trace = aiohttp.TraceConfig()

                async def sent(session, context, params):
                    name = context.trace_request_ctx["duplicate"]
                    if name:
                        assert len(params.headers.getall(name)) == 2
                        context.trace_request_ctx["observed"] = True

                trace.on_request_headers_sent.append(sent)
                client = aiohttp.ClientSession(
                    connector=aiohttp.TCPConnector(limit=1, family=socket.AF_INET, ssl=False),
                    timeout=aiohttp.ClientTimeout(total=5), trust_env=False,
                    cookie_jar=aiohttp.DummyCookieJar(), trace_configs=[trace])
                client._retry_connection = False  # Same pinned qualifier setting as LOG-H.

                async def raw_rejected(path, headers, body, duplicate):
                    # Fixed negative-request transport; no client/server override.
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    writer = None
                    try:
                        sock.setblocking(False)
                        async with asyncio.timeout(5):
                            await asyncio.get_running_loop().sock_connect(sock, ("127.0.0.1", port))
                            reader, writer = await asyncio.open_connection(sock=sock, limit=65536)
                            writer.write(raw_request(path, headers, body, duplicate))
                            await writer.drain()
                            head = await reader.readuntil(b"\r\n\r\n")
                            # Fixed atom projection BEFORE any protocol assertion;
                            # never export raw header names/values, reason or payload.
                            parts = head.split(b"\r\n", 1)[0].split(b" ", 2)
                            facts.setdefault("raw_response_atoms", []).append({
                                "phase": facts["phase"],
                                "version": parts[0].decode("ascii") if parts[0] in (b"HTTP/1.0", b"HTTP/1.1") else "other",
                                "status": int(parts[1]) if len(parts) > 1 and len(parts[1]) == 3 and parts[1].isdigit() else None,
                                "header_bytes": len(head),
                            })
                            length, fields = raw_head(head)
                            data = await reader.readexactly(length)
                            return data.decode("utf-8"), CIMultiDict(fields)
                    finally:
                        try:
                            if writer is not None:
                                writer.close()
                                await asyncio.wait_for(writer.wait_closed(), 5)
                        finally:
                            sock.close()

                async def request(label, method, path, expected, headers=(), body=None, duplicate=None):
                    facts["phase"] = label
                    assert len(facts["http"]) < MAX_HTTP
                    ctx = {"duplicate": duplicate, "observed": False}
                    if duplicate:
                        assert method == "POST" and expected == 400
                        text, response_headers = await raw_rejected(path, headers, body, duplicate)
                        status = 400  # raw_head requires the actual wire400 status.
                        ctx["observed"] = True  # raw_request verifies two serialized selected fields.
                    else:
                        async with client.request(method, origin + path, headers=CIMultiDict(headers),
                                                  json=body, allow_redirects=False,
                                                  trace_request_ctx=ctx) as response:
                            text = await response.text()
                            status, response_headers = response.status, response.headers
                    row = {"name": label, "status": status}
                    facts["http"].append(row)
                    assert status == expected
                    if duplicate:
                        assert ctx["observed"]
                        row["two_header_fields_verified"] = True
                        row["sender"] = "raw_http"
                        assert all(value not in text for value in secrets)
                        if text == "Repeated security headers are not accepted.":
                            assert response_headers["Cache-Control"] == "no-store"
                            assert "frame-ancestors 'none'" in response_headers["Content-Security-Policy"]
                            row["rejection_layer"] = "middleware"
                        else:
                            assert duplicate == "Host" and "Duplicate 'Host' header found." in text
                            row["rejection_layer"] = "http_parser"
                    return json.loads(text) if expected in (200, 201) else None

                await request("health", "GET", "/health", 200)
                await request("unauthenticated", "GET", "/api/configuration", 401)
                names = ["Host", "Origin", "Sec-Fetch-Site", server.SESSION_HEADER, "X-Nexus-CSRF"]
                values = {"Host": f"127.0.0.1:{port}", "Origin": origin,
                          "Sec-Fetch-Site": "same-origin", server.SESSION_HEADER: "unused",
                          "X-Nexus-CSRF": "unused"}
                before_auth = state.token_path.read_bytes(), state.auth_path.read_bytes()
                for name in names:
                    headers = [(key, value) for key, value in values.items()]
                    headers.append((name.swapcase(), values[name]))
                    await request("duplicate_login_" + name, "POST", "/api/login", 400,
                                  headers, {"token": token}, name)
                    assert (state.token_path.read_bytes(), state.auth_path.read_bytes()) == before_auth
                facts["prelogin_capability_preserved"] = True
                login = await request("login", "POST", "/api/login", 200, [("Origin", origin)], {"token": token})
                session, csrf = login["session"], login["csrf"]
                secrets.extend([session, csrf])
                assert not state.token_path.exists() and not state.auth_path.exists()
                auth = [(server.SESSION_HEADER, session)]
                mutation = [*auth, ("Origin", origin), ("X-Nexus-CSRF", csrf)]
                for region, filename in (("North", "alpha.ovpn"), ("South", "beta.ovpn"), ("North", "spare.ovpn")):
                    await request("profile_upload", "POST", "/api/profiles", 201, mutation,
                                  {"region": region, "filename": filename, "credential_mode": "managed",
                                   "content_base64": base64.b64encode(fixture["PROFILE"]).decode()})
                accounts = await request("accounts_revision", "GET", "/api/accounts", 200, auth)
                username, password = "wire-user-" + uuid4().hex, "wire-password-" + uuid4().hex
                secrets.extend([username, password])
                saved = await request("accounts_save", "PUT", "/api/accounts", 200, mutation,
                                      {"expected_revision": accounts["configuration_revision"],
                                       "endpoint_ids": fixture["MEMBERS"], "username": username, "password": password})
                await request("service_create", "POST", "/api/services", 200, mutation,
                              {"expected_revision": saved["configuration_revision"], "service_id": "restart-scope",
                               "port": 19080, "region": "*", "endpoint_ids": fixture["MEMBERS"]})

                def critical():
                    return {name: (state.directory / name).read_bytes() for name in
                            ("instance-id", "credential.key", "configuration.json",
                             "profiles/North/alpha.ovpn", "profiles/South/beta.ovpn", "profiles/North/spare.ovpn")}

                async def snapshot(label):
                    configuration = await request(label + "_configuration", "GET", "/api/configuration", 200, auth)
                    assert configuration["runtime_applied"] is False and len(configuration["services"]) == 1
                    row, = configuration["services"]
                    assert set(row["endpoint_ids"]) == set(fixture["MEMBERS"]) and row["desired_revision"] == 1
                    assert row["recorded_applied_revision"] is None
                    accounts = await request(label + "_accounts", "GET", "/api/accounts", 200, auth)
                    assert accounts["state"] == "managed"
                    assert accounts["accounts"] == [{"endpoint_id": m, "configured": True} for m in sorted(fixture["MEMBERS"])]
                    inventory = await request(label + "_inventory", "GET", "/api/inventory", 200, auth)
                    assert len(inventory["endpoints"]) == 3 and inventory["live_verification"] == "not_run"
                    stable = sorted(({k: r[k] for k in ("endpoint_id", "region", "status", "connectivity",
                                                       "credential_requirement", "account_state")}
                                     for r in inventory["endpoints"]), key=lambda r: r["endpoint_id"])
                    safe = configuration, accounts, stable
                    assert all(s not in json.dumps(safe) for s in secrets)
                    return safe

                before = critical()
                assert username.encode() not in before["configuration.json"] and password.encode() not in before["configuration.json"]
                safe_before = await snapshot("before")
                values.update({server.SESSION_HEADER: session, "X-Nexus-CSRF": csrf})
                for name in names:
                    headers = list(values.items()) + [(name.swapcase(), "invalid")]
                    await request("duplicate_logout_" + name, "POST", "/api/logout", 400, headers, {}, name)
                    assert critical() == before
                    await request("session_after_" + name, "GET", "/api/session", 200, auth)
                assert await snapshot("after") == safe_before and critical() == before
                facts.update(critical_six_files_equal=True, managed_decryption_preserved=True,
                             safe_snapshot_equal=True, exact_mixed_membership_preserved=True,
                             session_survived_all_rejections=True)
                await request("logout", "POST", "/api/logout", 200, mutation, {})
                await request("old_session", "GET", "/api/session", 401, auth)
                assert critical() == before and len(facts["http"]) == MAX_HTTP
                facts["normal_logout_revokes_session"] = True
            finally:
                try:
                    if client is not None:
                        try:
                            await client.close()
                        finally:
                            facts["cleanup"]["client_closed"] = client.closed
                finally:
                    try:
                        if runner is not None:
                            try:
                                await runner.cleanup()
                            finally:
                                facts["cleanup"]["sites_empty"] = not runner.sites
                                facts["cleanup"]["server_none"] = runner.server is None
                    finally:
                        if listener is not None:
                            facts["cleanup"]["listener_closed_by_runner"] = listener.fileno() == -1
                            try:
                                listener.close()
                            finally:
                                facts["cleanup"]["listener_closed_finally"] = listener.fileno() == -1

        facts["phase"] = "native_lock"
        with instance_lock(OUTPUT / "state"):
            facts["lock_acquired"] = True
            state = prepare_state(OUTPUT / "state")
            facts["state_prepared_under_lock"] = True
            ownership()
            asyncio.run(journey(state))
            assert len(facts["cleanup"]) == 5 and all(facts["cleanup"].values())
            facts["cleanup_under_lock"] = True
        facts["lock_context_exited"] = True
        ownership()
        assert target_proof() == proof and facts["guard"]["blocked"] == []
        assert facts["guard"]["owned_binds"] == 1
        facts.update(status="PASS_SCOPED", phase="complete", package_closure_after=True)
    except Exception as error:
        facts["exception_class"] = type(error).__name__  # No private values/trace export.
    finally:
        if backend is not None:
            backend.complete()
        log.flush()
        sys.stdout, sys.stderr = protocol, errors
        (OUTPUT / "public-results.json").write_text(json.dumps(facts, indent=2) + "\n")
        print(json.dumps(facts, indent=2))
    return 0 if facts["status"] == "PASS_SCOPED" else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--materialize"]:
        materialize()
    elif sys.argv[1:] == ["--pure"]:
        pure()
    elif sys.argv[1:] == ["--transport-preflight"]:
        transport_preflight()
    elif sys.argv[1:] == ["--protocol-preflight"]:
        protocol_preflight()
    elif sys.argv[1:] == ["--raw-matrix-preflight"]:
        raw_matrix_preflight()
    else:
        assert sys.argv[1:] == ["--run"]
        raise SystemExit(run())
