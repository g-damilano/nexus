"""One real installed --recreate-from CLI startup; no production overrides."""
import ast
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = Path(__file__).resolve()
BASE = "145778115ac5e207b8ec99d7f634066a5c2cb0b3"
INPUTS = Path("G:/NexusQualification/recovery-cli-http-inputs-v1")
OUTPUT = Path("G:/NexusQualification/recovery-cli-http-private-v2")
SOURCE, DEST = OUTPUT / "source", OUTPUT / "recreated"
SHIP = Path("G:/NexusQualification/state-recreation-installed-v2")
TARGET = SHIP / "target"
PINS = {
    "environment.py": ("docs/web-control-centre/evidence/state-restart-windows-v1/restart-replay.py",
                       "f39648926296d6db77cd9c7b40bd8406ddf32fd60da0feb97b9b1cb048aa13dd"),
    "spawn.py": ("docs/web-control-centre/evidence/state-restart-windows-v1/restart-replay-v2.py",
                 "49ed3922073f0800885079b880e18d66bd18f8fb078c49b2c4ee73d6e84f33d6"),
    "fixture.py": ("tests/test_state_recreation.py",
                   "1972f6ba1c75da42135b22c18a91505a5a0fbbfc46b401340d314481936f41dc"),
}


def materialize():
    INPUTS.mkdir(exist_ok=False)
    for name, (path, pin) in PINS.items():
        raw = subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(),
                                      "-c", "core.commitGraph=false", "-C", str(ROOT),
                                      "show", BASE + ":" + path])
        assert sha256(raw).hexdigest() == pin and b"\r" not in raw
        (INPUTS / name).write_bytes(raw)
    print("INPUT_CUSTODY_PASS:3 explicit raw-Git reads; no app/process-server/HTTP")


def nodes(name):
    raw = (INPUTS / name).read_bytes()
    assert sha256(raw).hexdigest() == PINS[name][1]
    return ast.parse(raw)


def function(name, member, namespace):
    node = next(n for n in nodes(name).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == member)
    exec(compile(ast.Module(body=[node], type_ignores=[]), "<pinned-" + member + ">", "exec"), namespace)
    return namespace[member]


def target_proof():
    private = json.loads((SHIP / "custody.json").read_bytes())
    public = json.loads((ROOT / "docs/web-control-centre/evidence/state-recreation-v1/installed-v2-custody.json").read_bytes())
    assert private == public
    actual = {p.relative_to(TARGET).as_posix(): sha256(p.read_bytes()).hexdigest()
              for p in (TARGET / "nexus").rglob("*") if p.is_file()}
    assert len(actual) == 95 and actual == public["package"]
    assert sha256((SHIP / "artifacts/nexus_router-0.1.0-py3-none-any.whl").read_bytes()).hexdigest() == (
        "302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33")
    return {"source": public["candidate"], "exact95": True, "wheel": public["wheel_sha256"]}


def environment(role):
    env = function("environment.py", "environment", {"os": os, "sys": sys, "TARGET": TARGET})
    env(OUTPUT / role)
    log = (OUTPUT / role / "stdout-private.txt").open("w", encoding="utf-8")
    sys.stdout = sys.stderr = log  # Before Nexus/Loguru imports; kept open to process exit.
    return log


ALLOW_SPAWN = None


def allow(role, cap, event, args, code):
    import socket
    import asyncio
    if event == "subprocess.Popen":
        return role == "parent" and cap["spawns"] == 0 and ALLOW_SPAWN(True, cap, args)
    if event == "socket.bind":
        sock, address = args
        if role == "parent":
            return sock is cap["reserve"] and address == ("127.0.0.1", 0) and cap["binds"] == 0
        return (code is asyncio.BaseEventLoop.create_server.__code__
                and type(cap["port"]) is int and address == ("127.0.0.1", cap["port"])
                and sock.family == socket.AF_INET and cap["binds"] == 0)
    if event == "socket.connect":
        sock, address = args
        return (role == "parent" and type(cap["port"]) is int
                and address == ("127.0.0.1", cap["port"])
                and sock is not cap["reserve"] and sock.family == socket.AF_INET
                and cap["connects"] < 10)
    return False


def install_guard(role, port=None):
    import socket
    from asyncio import selector_events, proactor_events
    global ALLOW_SPAWN
    ALLOW_SPAWN = function("spawn.py", "allow_spawn", {"sys": sys, "subprocess": subprocess})
    cap = dict(port=port, reserve=None, listener=None, command=None, launch_env=None,
               spawns=0, binds=0, connects=0, blocked=[])
    pair = getattr(socket.socketpair, "__code__", None)
    owners = {selector_events.BaseSelectorEventLoop._make_self_pipe.__code__,
              proactor_events.BaseProactorEventLoop._make_self_pipe.__code__}
    restricted = {"socket.bind", "socket.connect", "socket.getaddrinfo", "socket.gethostbyname",
                  "socket.gethostbyaddr", "socket.sendto", "subprocess.Popen", "os.system", "os.posix_spawn"}

    def guard(event, args):
        # Frame inspection itself emits an audit event. Never inspect unrelated
        # events, including sys._getframe, or the hook recursively audits itself.
        if event not in restricted:
            return
        frame = sys._getframe(1) if event in ("socket.bind", "socket.connect") else None
        if event in ("socket.bind", "socket.connect") and frame.f_code is pair and frame.f_back.f_code in owners:
            sock, address = args
            local = frame.f_locals
            valid = (sock is local.get("lsock") and address == (local.get("host"), 0) if event == "socket.bind"
                     else sock is local.get("csock") and address == (local.get("addr"), local.get("port")))
            if valid and address[0] in ("127.0.0.1", "::1"):
                return
        if allow(role, cap, event, args, frame.f_code if frame is not None else None):
            if event == "socket.bind":
                cap["binds"] += 1
                if role == "child":
                    cap["listener"] = args[0]
            elif event == "socket.connect":
                cap["connects"] += 1
            elif event == "subprocess.Popen":
                cap["spawns"] += 1
            return
        cap["blocked"].append(event)
        raise RuntimeError("Recovery CLI qualification scope blocked")

    sys.addaudithook(guard)
    return cap


def hook_preflight():
    """Exercise the real hook, not an application/server or a child process."""
    import asyncio
    import socket
    cap = install_guard("parent")
    sys.audit("nexus.qualification.noop")
    assert sys._getframe().f_code is hook_preflight.__code__
    from fractions import Fraction
    assert Fraction(1, 2) + Fraction(1, 2) == 1
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reserve:
        cap["reserve"] = reserve
        reserve.bind(("127.0.0.1", 0))
        assert reserve.getsockname()[0] == "127.0.0.1"
    assert reserve.fileno() == -1
    for operation in (lambda: socket.getaddrinfo("synthetic.invalid", 443),
                      lambda: reserve.bind(("127.0.0.1", 0))):
        try:
            operation()
        except RuntimeError as error:
            assert str(error) == "Recovery CLI qualification scope blocked"
        else:
            raise AssertionError("Scope operation escaped installed hook")
    loop = asyncio.new_event_loop()
    loop.close()
    assert loop.is_closed()
    assert cap["binds"] == 1 and cap["connects"] == cap["spawns"] == 0
    assert cap["blocked"] == ["socket.getaddrinfo", "socket.bind"]
    print(json.dumps({"status": "PASS_HOOK_PREFLIGHT", "unrelated_audit_import_frame": True,
                      "owned_reservation_bind_and_close": True, "dns_and_extra_bind_blocked": True,
                      "real_event_loop_closed": True, "guard": guard_public(cap),
                      "management_app_calls": 0, "child_processes": 0, "http_requests": 0}))


def guard_public(cap):
    return {k: cap[k] for k in ("spawns", "binds", "connects", "blocked")}


def verify_revisions(configuration, accounts, source_bytes, destination_bytes):
    def account_revision(raw):
        section = json.loads(raw)["credentials"]
        return sha256(json.dumps(section, sort_keys=True, separators=(",", ":"),
                                 allow_nan=False).encode()).hexdigest()
    source_revision = sha256(source_bytes).hexdigest()
    destination_revision = sha256(destination_bytes).hexdigest()
    assert configuration["revision"] == accounts["configuration_revision"] == destination_revision
    assert destination_revision != source_revision
    assert accounts["account_revision"] == account_revision(destination_bytes) != account_revision(source_bytes)


class StartupStream:
    """Read-only stdout observer; forwards text unchanged before observing lines."""
    def __init__(self, private, expected, get_loop, ready):
        self.private, self.expected, self.get_loop, self.ready = private, expected, get_loop, ready
        self.pending, self.seen = "", False

    def write(self, text):
        result = self.private.write(text)
        self.pending += text
        assert len(self.pending) <= 4096
        while "\n" in self.pending:
            line, self.pending = self.pending.split("\n", 1)
            if line == self.expected:
                assert not self.seen
                self.seen = True
                self.ready(self.get_loop())
        return result

    def flush(self):
        self.private.flush()


def preflight():
    import asyncio
    import socket
    from types import SimpleNamespace
    global ALLOW_SPAWN
    ALLOW_SPAWN = function("spawn.py", "allow_spawn", {"sys": sys, "subprocess": subprocess})
    env = {}
    command = [sys.executable, "-B", "-P", str(SCRIPT), "--child", "32123"]
    cap = dict(command=command, launch_env=env, spawns=0, binds=0, connects=0,
               reserve=object(), port=32123)
    audit = (None, subprocess.list2cmdline(command), None, env)
    sock = SimpleNamespace(family=socket.AF_INET)
    checks = [
        allow("parent", cap, "subprocess.Popen", audit, None),
        not allow("parent", {**cap, "spawns": 1}, "subprocess.Popen", audit, None),
        not allow("parent", cap, "subprocess.Popen", (None, audit[1], None, {}), None),
        not allow("parent", cap, "subprocess.Popen", (None, audit[1] + " extra", None, env), None),
        not allow("child", cap, "subprocess.Popen", audit, None),
        allow("child", cap, "socket.bind", (sock, ("127.0.0.1", 32123)), asyncio.BaseEventLoop.create_server.__code__),
        not allow("child", cap, "socket.bind", (sock, ("127.0.0.1", 32123)), preflight.__code__),
        not allow("child", {**cap, "binds": 1}, "socket.bind", (sock, ("127.0.0.1", 32123)), asyncio.BaseEventLoop.create_server.__code__),
        allow("parent", cap, "socket.connect", (sock, ("127.0.0.1", 32123)), None),
        not allow("parent", cap, "socket.connect", (sock, ("127.0.0.1", 32124)), None),
        not allow("parent", {**cap, "connects": 10}, "socket.connect", (sock, ("127.0.0.1", 32123)), None),
        allow("parent", cap, "socket.bind", (cap["reserve"], ("127.0.0.1", 0)), None),
        not allow("parent", cap, "socket.bind", (sock, ("127.0.0.1", 0)), None),
    ]
    assert all(checks)
    for chunks in (["ready\n"], ["rea", "dy", "\n"]):
        sink, seen, loop = io.StringIO(), [], object()
        stream = StartupStream(sink, "ready", lambda: loop, seen.append)
        for chunk in chunks:
            stream.write(chunk)
        assert sink.getvalue() == "ready\n" and seen == [loop]
        try:
            stream.write("ready\n")
        except AssertionError:
            pass
        else:
            raise AssertionError("Duplicate readiness accepted")
    sink, seen = io.StringIO(), []
    stream = StartupStream(sink, "ready", lambda: None, seen.append)
    stream.write("unrelated\n")
    assert not seen
    source_bytes = b'{"credentials":{"fernet_key_file":"source","entries":[]}}'
    destination_bytes = source_bytes.replace(b"source", b"destination")
    configuration = {"revision": sha256(destination_bytes).hexdigest()}
    accounts = {"configuration_revision": configuration["revision"],
                "account_revision": sha256(json.dumps(json.loads(destination_bytes)["credentials"],
                    sort_keys=True, separators=(",", ":")).encode()).hexdigest()}
    verify_revisions(configuration, accounts, source_bytes, destination_bytes)
    for bad_config, bad_accounts, origin in (
        ({"revision": "stale"}, accounts, source_bytes),
        (configuration, {**accounts, "configuration_revision": "stale"}, source_bytes),
        (configuration, {**accounts, "account_revision": "stale"}, source_bytes),
        (configuration, accounts, destination_bytes),
    ):
        try:
            verify_revisions(bad_config, bad_accounts, origin, destination_bytes)
        except AssertionError:
            pass
        else:
            raise AssertionError("Invalid/stale revision accepted")
    print(json.dumps({"status": "PASS_PREFLIGHT", "guard_controls": len(checks),
                      "observer_controls": 5, "revision_controls": 5,
                      "target": target_proof(), "app_or_network_calls": 0}))


def imports():
    import aiohttp
    from importlib.metadata import version
    import nexus
    assert os.name == "nt" and sys.version.split()[0] == "3.12.10" and sys.dont_write_bytecode and sys.flags.safe_path
    assert aiohttp.__version__ == "3.14.5" and version("loguru") == "0.8.0"
    assert Path(nexus.__file__).resolve() == (TARGET / "nexus/__init__.py").resolve()


def child(port):
    proof = target_proof()
    protocol = sys.stdout
    log = environment("child")
    cap = install_guard("child", port)
    import asyncio
    from aiohttp import web
    from nexus.management import bootstrap
    from nexus.utilities.logger import _logger
    imports()
    facts = {"status": "NOT_COMPLETED", "target": proof}
    control = {"loop": None, "thread": None, "fixed_stop": False}

    def graceful():
        raise web.GracefulExit

    def ready(loop):
        control["loop"] = loop
        def wait_stop():
            line = sys.stdin.readline()
            control["fixed_stop"] = line == "stop\n"
            # EOF still closes this owned app, but cannot qualify a fixed stop.
            loop.call_soon_threadsafe(graceful)
        control["thread"] = threading.Thread(target=wait_stop)
        control["thread"].start()
        protocol.write('{"ready":true}\n')
        protocol.flush()

    observer = StartupStream(log, f"Local management: http://127.0.0.1:{port}/",
                             asyncio.get_running_loop, ready)
    sys.stdout = observer
    try:
        code = bootstrap.main(["--recreate-from", str(SOURCE), "--state-dir", str(DEST), "--port", str(port)])
        facts["bootstrap_exit"] = code
        thread, loop = control["thread"], control["loop"]
        if thread is not None:
            thread.join(2)
        facts.update(ready_observed=observer.seen, fixed_stop_received=control["fixed_stop"],
                     control_thread_exited=thread is not None and not thread.is_alive(),
                     loop_closed=loop is not None and loop.is_closed(),
                     listener_closed=cap["listener"] is not None and cap["listener"].fileno() == -1,
                     no_pending_tasks=loop is not None and not asyncio.all_tasks(loop))
        assert code == 0 and all(facts[k] is True for k in (
            "ready_observed", "fixed_stop_received", "control_thread_exited",
            "loop_closed", "listener_closed", "no_pending_tasks"))
        assert cap["binds"] == 1 and cap["blocked"] == []
        facts["status"] = "PASS_SCOPED"
    except Exception as error:
        facts["exception_class"] = type(error).__name__
    finally:
        _logger.complete()
        facts["guard"] = guard_public(cap)
        (OUTPUT / "child/public-facts.json").write_text(json.dumps(facts, indent=2) + "\n")
        log.flush()
        sys.stdout = protocol
        protocol.write(json.dumps({"finished": True, "status": facts["status"]}) + "\n")
        protocol.flush()
    return 0 if facts["status"] == "PASS_SCOPED" else 1


def parent():
    proof = target_proof()
    OUTPUT.mkdir(exist_ok=False)
    protocol = sys.stdout
    log = environment("parent")
    cap = install_guard("parent")
    import asyncio
    import socket
    from unittest.mock import AsyncMock, patch
    import aiohttp
    from aiohttp.test_utils import make_mocked_request
    from nexus.management import server
    from nexus.management.bootstrap import instance_lock, prepare_state
    from nexus.utilities.logger import _logger
    imports()
    fixture = {"json": json, "make_mocked_request": make_mocked_request, "AsyncMock": AsyncMock,
               "patch": patch, "SESSION_HEADER": server.SESSION_HEADER, "create_app": server.create_app}
    for n in nodes("fixture.py").body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in {"PROFILE", "MEMBERS"}:
            fixture[n.targets[0].id] = ast.literal_eval(n.value)
    req = function("fixture.py", "request", fixture)
    app_for = function("fixture.py", "app_for", fixture)
    bytes_of = function("fixture.py", "bytes_of", fixture)
    facts = {"status": "NOT_COMPLETED", "phase": "seed", "fixture_api": [], "http": [], "target": proof}
    facts.update(fixed_stop_written=False, fixed_stop_drained=False, stdin_closed=False,
                 child_exit=None, child_liveness="not_started", child_facts="UNAVAILABLE",
                 client_closed=None, cleanup_errors=[], original_failure=None)

    async def journey():
        process = client = reservation = None
        stderr = None
        try:
            with instance_lock(SOURCE):
                source = prepare_state(SOURCE)
                source_app = app_for(source)
                old_token = source.token_path.read_text().strip()
                async def setup(label, method, path, expected, body=None, session="", csrf=""):
                    response = await req(source_app, method, path, body, session, csrf)
                    facts["fixture_api"].append({"name": label, "status": response.status})
                    assert response.status == expected
                    return json.loads(response.text)
                login = await setup("source_login", "POST", "/api/login", 200, {"token": old_token})
                old_session, old_csrf = login["session"], login["csrf"]
                for region, name in (("North", "alpha.ovpn"), ("South", "beta.ovpn"), ("North", "spare.ovpn")):
                    import base64
                    await setup("profile", "POST", "/api/profiles", 201,
                                {"region": region, "filename": name, "credential_mode": "managed",
                                 "content_base64": base64.b64encode(fixture["PROFILE"]).decode()}, old_session, old_csrf)
                revision = await setup("accounts_revision", "GET", "/api/accounts", 200, session=old_session)
                saved = await setup("accounts_save", "PUT", "/api/accounts", 200,
                                    {"expected_revision": revision["configuration_revision"],
                                     "endpoint_ids": fixture["MEMBERS"], "username": "synthetic-cli-user",
                                     "password": "synthetic-cli-password"}, old_session, old_csrf)
                await setup("service", "POST", "/api/services", 200,
                            {"expected_revision": saved["configuration_revision"], "service_id": "recovery-scope",
                             "port": 19080, "region": "*", "endpoint_ids": fixture["MEMBERS"]}, old_session, old_csrf)
                assert (await req(source_app, "GET", "/api/session", session=old_session)).status == 200
                before = bytes_of(source)
            facts["source_lock_released_before_cli"] = True
            reservation = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            cap["reserve"] = reservation
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
            assert port != 19080
            cap["port"] = port
            reservation.close()
            facts["reservation_closed_before_spawn"] = reservation.fileno() == -1
            command = [sys.executable, "-B", "-P", str(SCRIPT), "--child", str(port)]
            env = dict(os.environ)
            stderr = (OUTPUT / "child-stderr-private.txt").open("wb")
            cap["command"], cap["launch_env"] = command, env
            try:
                process = await asyncio.create_subprocess_exec(*command, stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE, stderr=stderr, env=env)
            finally:
                cap["command"] = cap["launch_env"] = None
            facts["phase"] = "readiness"
            ready = json.loads(await asyncio.wait_for(process.stdout.readline(), 20))
            assert ready == {"ready": True}
            origin = f"http://127.0.0.1:{port}"
            client = aiohttp.ClientSession(
                connector=aiohttp.TCPConnector(limit=1, family=socket.AF_INET, ssl=False),
                timeout=aiohttp.ClientTimeout(total=5), trust_env=False, cookie_jar=aiohttp.DummyCookieJar())
            client._retry_connection = False
            async def request(label, method, path, expected, session=None, csrf=None, body=None):
                facts["phase"] = label
                assert len(facts["http"]) < 10
                headers = {"Host": f"127.0.0.1:{port}", "Origin": origin}
                if session is not None:
                    headers[server.SESSION_HEADER] = session
                if csrf is not None:
                    headers["X-Nexus-CSRF"] = csrf
                async with client.request(method, origin + path, headers=headers, json=body,
                                          allow_redirects=False) as response:
                    content = await response.text()
                    facts["http"].append({"name": label, "status": response.status})
                    assert response.status == expected
                    return json.loads(content) if expected == 200 else None
            await request("health", "GET", "/health", 200)
            await request("unauthenticated", "GET", "/api/configuration", 401)
            fresh = (DEST / "bootstrap-token").read_text().strip()
            facts["fresh_capability_distinct"] = fresh != old_token
            assert facts["fresh_capability_distinct"]
            await request("old_source_session", "GET", "/api/session", 401, old_session)
            await request("consumed_source_token", "POST", "/api/login", 401, body={"token": old_token})
            login = await request("fresh_login", "POST", "/api/login", 200, body={"token": fresh})
            session, csrf = login["session"], login["csrf"]
            assert session != old_session and csrf != old_csrf
            assert not (DEST / "bootstrap-token").exists() and not (DEST / "bootstrap-auth.json").exists()
            configuration = await request("configuration", "GET", "/api/configuration", 200, session)
            service, = configuration["services"]
            assert configuration["runtime_applied"] is False and service["desired_revision"] == 1
            assert service["recorded_applied_revision"] is None and service["endpoint_ids"] == fixture["MEMBERS"]
            accounts = await request("accounts", "GET", "/api/accounts", 200, session)
            assert accounts["state"] == "managed" and accounts["accounts"] == [
                {"endpoint_id": m, "configured": True} for m in sorted(fixture["MEMBERS"])]
            inventory = await request("inventory", "GET", "/api/inventory", 200, session)
            assert inventory["live_verification"] == "not_run" and len(inventory["endpoints"]) == 3
            assert bytes_of(source) == before
            for name in ("instance-id", "credential.key", "profiles/North/alpha.ovpn",
                         "profiles/South/beta.ovpn", "profiles/North/spare.ovpn"):
                assert (DEST / name).read_bytes() == before[name]
            old_doc = json.loads(before["configuration.json"])
            destination_bytes = (DEST / "configuration.json").read_bytes()
            new_doc = json.loads(destination_bytes)
            verify_revisions(configuration, accounts, before["configuration.json"], destination_bytes)
            facts["revision_digests_rebound"] = True
            assert new_doc["credentials"]["fernet_key_file"] == str(DEST / "credential.key")
            assert new_doc["credentials"]["entries"] == old_doc["credentials"]["entries"]
            new_doc["credentials"]["fernet_key_file"] = old_doc["credentials"]["fernet_key_file"]
            assert new_doc == old_doc
            assert not (DEST / ".recreation-incomplete").exists()
            facts.update(source_bytes_preserved=True, critical_data_preserved=True,
                         ciphertext_preserved=True, only_key_path_rebound=True,
                         canonical_account_decryption=True, mixed_membership_preserved=True)
            await request("logout", "POST", "/api/logout", 200, session, csrf, {})
            await request("old_new_session", "GET", "/api/session", 401, session)
            assert len(facts["http"]) == 10
            facts["phase"] = "stop"
        except Exception as error:
            facts["original_failure"] = {"phase": facts["phase"], "exception_class": type(error).__name__}
            raise
        finally:
            if client is not None:
                try:
                    await client.close()
                except Exception as error:
                    facts["cleanup_errors"].append({"operation": "client_close", "exception_class": type(error).__name__})
                finally:
                    facts["client_closed"] = client.closed
            if process is not None:
                try:
                    process.stdin.write(b"stop\n")
                    facts["fixed_stop_written"] = True
                    await process.stdin.drain()
                    facts["fixed_stop_drained"] = True
                except Exception as error:
                    facts["cleanup_errors"].append({"operation": "fixed_stop", "exception_class": type(error).__name__})
                finally:
                    try:
                        process.stdin.close()
                        facts["stdin_closed"] = process.stdin.is_closing()
                    except Exception as error:
                        facts["cleanup_errors"].append({"operation": "stdin_close", "exception_class": type(error).__name__})
                try:
                    await asyncio.wait_for(process.wait(), 20)
                except Exception as error:
                    facts["cleanup_errors"].append({"operation": "graceful_wait", "exception_class": type(error).__name__})
                finally:
                    facts["child_exit"] = process.returncode
                    facts["child_liveness"] = ("live_at_last_observation" if process.returncode is None else "exited")
            if reservation is not None:
                reservation.close()
                facts["reservation_closed"] = reservation.fileno() == -1
            if stderr is not None:
                stderr.close()
            try:
                facts["child"] = json.loads((OUTPUT / "child/public-facts.json").read_bytes())
                facts["child_facts"] = "AVAILABLE"
            except Exception as error:
                facts["child_facts_unavailable_class"] = type(error).__name__
        assert facts["child"]["status"] == "PASS_SCOPED"
        assert facts["child_exit"] == 0 and facts["child_liveness"] == "exited"
        assert facts["fixed_stop_written"] and facts["fixed_stop_drained"] and facts["stdin_closed"]
        assert facts["client_closed"] and facts["reservation_closed"] and facts["cleanup_errors"] == []
        assert bytes_of(source) == before
        assert cap["spawns"] == cap["binds"] == 1 and cap["blocked"] == []
        assert target_proof() == proof
        facts.update(status="PASS_SCOPED", phase="complete", target_closure_after=True)

    try:
        asyncio.run(journey())
    except Exception as error:
        facts["exception_class"] = type(error).__name__
    finally:
        _logger.complete()
        facts["guard"] = guard_public(cap)
        (OUTPUT / "public-results.json").write_text(json.dumps(facts, indent=2) + "\n")
        log.flush()
        sys.stdout = protocol
        print(json.dumps(facts, indent=2))
    return 0 if facts["status"] == "PASS_SCOPED" else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--materialize"]:
        materialize()
    elif sys.argv[1:] == ["--preflight"]:
        preflight()
    elif sys.argv[1:] == ["--guard-preflight"]:
        hook_preflight()
    elif sys.argv[1:] == ["--run"]:
        raise SystemExit(parent())
    else:
        assert len(sys.argv) == 3 and sys.argv[1] == "--child" and 1 <= int(sys.argv[2]) <= 65535
        raise SystemExit(child(int(sys.argv[2])))
