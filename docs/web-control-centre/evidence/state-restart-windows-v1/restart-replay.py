"""One same-version A->B process restart; canonical HTTP writes only."""
import base64
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import time


SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[4]
TARGET = Path("G:/NexusQualification/runtime-log-owner-private-v1/shipping/target")
HOST_SHA = "93503302a0bedf20005b33b0a1c0c03ccb267e79c84d324d992fbca2a9c1117a"
MANIFEST = "509d9a27e0bf78bbdcb924a3af7ab1e399bdd383f55b6cf670a79804bc4e9249"
SERVER_SHA = "2b570d97272cb54d2824d27f679884306a13dc1629fb34f2dc5eba58e2f71915"
MEMBERS = ["North:alpha", "South:beta"]
ALL_MEMBERS = {*MEMBERS, "North:spare"}
# Exact qualified PROFILE + MANAGED suffix; no real certificate/key material.
PROFILE = (
    b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
    b"<ca>\nSYNTHETIC CA\n</ca>\n<cert>\nSYNTHETIC CERT\n</cert>\n"
    b"<key>\nPRIVATE SYNTHETIC KEY\n</key>\nauth-user-pass\n"
)


def environment(directory):
    for key in tuple(os.environ):
        if key.startswith("NEXUS_") or key in ("VPN_LIBRARY_PATH", "PYTHONPATH"):
            del os.environ[key]
    for name in ("cwd", "logs", "regions", "temp", "local/Temp/opencode"):
        (directory / name).mkdir(parents=True, exist_ok=False)
    os.environ.update(
        LOCALAPPDATA=str(directory / "local"), TEMP=str(directory / "temp"),
        TMP=str(directory / "temp"), PYTHONDONTWRITEBYTECODE="1",
        NEXUS_LOG_DIR=str(directory / "logs"),
        NEXUS_REGIONS_DIR=str(directory / "regions"),
        VPN_LIBRARY_PATH=str(directory / "regions"),
        NEXUS_DNS_STATE=str(directory / "dns-state.json"),
    )
    os.chdir(directory / "cwd")
    sys.path.insert(0, str(TARGET))
    assert sys.dont_write_bytecode and os.name == "nt"
    assert sys.version.split()[0] == "3.12.10"


def scope_guard(parent):
    """Small process-local restriction, not a native Windows syscall sandbox."""
    import asyncio
    import socket
    from asyncio import selector_events, proactor_events
    cap = {"listener": None, "port": None, "command": None,
           "spawns": 0, "binds": 0, "connects": 0, "blocked": []}
    pair_code = getattr(socket.socketpair, "__code__", None)
    owners = {selector_events.BaseSelectorEventLoop._make_self_pipe.__code__,
              proactor_events.BaseProactorEventLoop._make_self_pipe.__code__}

    def guard(event, args):
        if event in ("socket.bind", "socket.connect"):
            frame = sys._getframe(1)
            if (frame.f_code is pair_code and frame.f_back is not None
                    and frame.f_back.f_code in owners):
                local = frame.f_locals
                sock, address = args
                allowed = (
                    sock is local.get("lsock") and address == (local.get("host"), 0)
                    if event == "socket.bind" else
                    sock is local.get("csock")
                    and address == (local.get("addr"), local.get("port"))
                )
                if allowed and address[0] in ("127.0.0.1", "::1"):
                    return
        if event == "socket.bind":
            sock, address = args
            if (not parent and sock is cap["listener"] and address == ("127.0.0.1", 0)
                    and cap["binds"] == 0):
                cap["binds"] += 1
                return
        elif event == "socket.connect":
            sock, address = args
            if (parent and cap["port"] is not None
                    and address == ("127.0.0.1", cap["port"])
                    and sock.family == socket.AF_INET and cap["connects"] < 19):
                cap["connects"] += 1
                return
        elif event == "subprocess.Popen":
            if (parent and cap["command"] is not None
                    and list(args[1]) == cap["command"] and cap["spawns"] < 2):
                cap["spawns"] += 1
                return
        if event in {
            "socket.bind", "socket.connect", "socket.getaddrinfo",
            "socket.gethostbyname", "socket.gethostbyaddr", "socket.sendto",
            "subprocess.Popen", "os.system", "os.posix_spawn",
        }:
            cap["blocked"].append(event)
            raise RuntimeError("DEP-P-W scope guard blocked an operation")

    sys.addaudithook(guard)
    return cap


def guard_facts(cap):
    return {key: cap[key] for key in ("spawns", "binds", "connects", "blocked")}


def installed():
    import aiohttp
    import nexus
    from nexus.management import server
    from importlib.metadata import version
    assert aiohttp.__version__ == "3.14.5" and version("loguru") == "0.8.0"
    assert Path(nexus.__file__).resolve() == (TARGET / "nexus/__init__.py").resolve()
    assert Path(server.__file__).resolve() == (TARGET / "nexus/management/server.py").resolve()
    assert sha256(Path(server.__file__).read_bytes()).hexdigest() == SERVER_SHA
    assert all(
        Path(module.__file__).resolve().is_relative_to(TARGET.resolve())
        for name, module in tuple(sys.modules.items())
        if (name == "nexus" or name.startswith("nexus."))
        and getattr(module, "__file__", None)
    )
    return server


def server_process(output, label):
    directory = output / label
    environment(directory)
    # Stable destination before Loguru initialization, NOT a borrowed capsys.
    protocol = sys.stdout
    private_log = (directory / "stdout-private.txt").open("w", encoding="utf-8")
    sys.stdout = private_log
    import asyncio
    import socket
    from aiohttp import web
    cap = scope_guard(False)
    facts = {"status": "NOT_COMPLETED", "phase": "imports", "cleanup": {},
             "lock_acquired": False, "lock_context_exited": False}
    backend = None
    try:
        server = installed()
        from nexus.management.bootstrap import instance_lock, prepare_state
        from nexus.utilities.logger import _logger
        backend = _logger
        facts["installed_import_ownership"] = True

        async def serve(state):
            listener = None
            runner = None
            try:
                facts["phase"] = "reserve"
                listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                cap["listener"] = listener
                listener.bind(("127.0.0.1", 0))
                address, port = listener.getsockname()
                assert address == "127.0.0.1" and port != 19080
                app = server.create_app(state, port=port)  # Default, NO log backend.
                facts["phase"] = "startup"
                runner = web.AppRunner(app, access_log=None, handle_signals=False)
                await runner.setup()
                await web.SockSite(runner, listener).start()
                facts["loopback_listener"] = True
                facts["phase"] = "await_owned_stop"
                protocol.write(json.dumps({"ready": True, "port": port}) + "\n")
                protocol.flush()
                line = await asyncio.wait_for(asyncio.to_thread(sys.stdin.readline), 60)
                facts["fixed_owned_stop_received"] = line == "stop\n"
                assert facts["fixed_owned_stop_received"]
            finally:
                facts["phase"] = "cleanup"
                try:
                    if runner is not None:
                        await runner.cleanup()
                finally:
                    if runner is not None:
                        facts["cleanup"]["sites_empty"] = not runner.sites
                        facts["cleanup"]["server_none"] = runner.server is None
                    if listener is not None:
                        facts["cleanup"]["listener_closed_by_runner"] = listener.fileno() == -1
                        listener.close()
                        facts["cleanup"]["listener_closed_finally"] = listener.fileno() == -1
            assert all(facts["cleanup"].values()) and len(facts["cleanup"]) == 4

        facts["phase"] = "native_instance_lock"
        with instance_lock(output / "state"):
            facts["lock_acquired"] = True
            state = prepare_state(output / "state")
            facts["prepare_state_under_lock"] = True
            asyncio.run(serve(state))
            facts["cleanup_completed_under_lock"] = True
        facts["lock_context_exited"] = True
        assert cap["blocked"] == []
        facts["status"] = "PASS_SCOPED"
        facts["phase"] = "complete"
        protocol.write(json.dumps({"stopped": True}) + "\n")
        protocol.flush()
    finally:
        try:
            if backend is not None:
                backend.complete()
        finally:
            facts["guard"] = guard_facts(cap)
            (directory / "server-facts.json").write_text(json.dumps(facts, indent=2) + "\n")
            private_log.flush()
    return 0


def state_bytes(output):
    state = output / "state"
    config = (state / "configuration.json").read_bytes()
    document = json.loads(config)
    return {
        "identity": (state / "instance-id").read_bytes(),
        "key": (state / "credential.key").read_bytes(),
        "configuration": config,
        "profiles": {p.relative_to(state / "profiles").as_posix(): p.read_bytes()
                     for p in (state / "profiles").rglob("*") if p.is_file()},
        "ciphertext": tuple(
            (entry["endpoint"], entry["username_encrypted"], entry["password_encrypted"])
            for entry in document["credentials"]["entries"]),
    }


def parent_process(output):
    output.mkdir(parents=True, exist_ok=False)
    public = {"status": "FAIL", "phase": "artifact", "transition_attempts": 0, "http": []}
    started = time.monotonic()
    environment(output / "parent")
    import asyncio
    import aiohttp
    import socket
    from uuid import uuid4
    try:
        path = ROOT / "docs/web-control-centre/evidence/runtime-log-host-v1/host-replay.py"
        assert sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == HOST_SHA
        spec = importlib.util.spec_from_file_location("readonly_logh", path)
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        public["artifact"] = old.verify_target()  # NOT old.child/old.parent/journey.
        assert public["artifact"]["target_manifest_sha256"] == MANIFEST
        assert aiohttp.__version__ == "3.14.5"
        cap = scope_guard(True)
        active = []

        async def launch(label):
            public["phase"] = label + "_launch"
            (output / label).mkdir(exist_ok=False)
            command = [sys.executable, "-B", "-P", str(SCRIPT),
                       "--server", str(output), label]
            cap["command"] = command
            err = (output / label / "stderr.txt").open("wb")
            process = await asyncio.create_subprocess_exec(
                *command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                stderr=err, env=dict(os.environ),
            )
            cap["command"] = None
            record = {"process": process, "label": label, "err": err, "stop_sent": False}
            active.append(record)
            ready = await asyncio.wait_for(process.stdout.readline(), 20)
            (output / label / "protocol.txt").write_bytes(ready)
            message = json.loads(ready)
            assert set(message) == {"ready", "port"} and message["ready"] is True
            port = message["port"]
            assert type(port) is int and 1 <= port <= 65535
            cap["port"] = port
            client = aiohttp.ClientSession(
                connector=aiohttp.TCPConnector(limit=1, family=socket.AF_INET, ssl=False),
                timeout=aiohttp.ClientTimeout(total=5), trust_env=False,
                cookie_jar=aiohttp.DummyCookieJar(),
            )
            client._retry_connection = False
            record.update(client=client, origin="http://127.0.0.1:" + str(port))
            return record

        async def stop(record):
            process, label = record["process"], record["label"]
            try:
                if "client" in record:
                    await record["client"].close()
            finally:
                if process.returncode is None:
                    try:
                        if not record["stop_sent"]:
                            process.stdin.write(b"stop\n")
                            await process.stdin.drain()
                            record["stop_sent"] = True
                            process.stdin.close()
                        await asyncio.wait_for(process.wait(), 20)
                    except Exception:
                        if process.returncode is None:
                            record["forced_owned_termination"] = True
                            process.kill()  # This exact owned process ONLY.
                            await process.wait()
                        raise
            record["err"].close()
            remainder = await process.stdout.read()
            with (output / label / "protocol.txt").open("ab") as log:
                log.write(remainder)
            cap["port"] = None
            facts_path = output / label / "server-facts.json"
            facts = json.loads(facts_path.read_bytes()) if facts_path.exists() else {}
            public[label] = {"exit_code": process.returncode, "server": facts,
                             "client_closed": record.get("client") is not None
                             and record["client"].closed}
            diagnostics = "".join(
                p.read_text(errors="replace") for p in
                (output / label / "stderr.txt", output / label / "stdout-private.txt")
                if p.exists())
            public[label]["diagnostics"] = {
                "logging_errors": diagnostics.count("Logging error in Loguru Handler"),
                "closed_stream_errors": diagnostics.count("I/O operation on closed file."),
                "tracebacks": diagnostics.count("Traceback (most recent call last):"),
            }
            assert process.returncode == 0 and facts.get("status") == "PASS_SCOPED"
            assert all(value == 0 for value in public[label]["diagnostics"].values())
            assert not record.get("forced_owned_termination", False)
            record["verified_stopped"] = True

        async def request(record, name, method, path, expected, session=None, csrf=None, body=None):
            public["phase"] = record["label"] + "_" + name
            headers = {"Origin": record["origin"]}
            if session is not None:
                headers["X-Nexus-Session"] = session
            if csrf is not None:
                headers["X-Nexus-CSRF"] = csrf
            async with record["client"].request(
                method, record["origin"] + path, headers=headers,
                json=body, allow_redirects=False,
            ) as response:
                public["http"].append({"stage": record["label"], "name": name, "status": response.status})
                text = await response.text()
                assert response.status == expected
                return json.loads(text) if expected == 200 or expected == 201 else None, text

        async def login(record, token, expected=200, name="login"):
            value, _ = await request(record, name, "POST", "/api/login", expected, body={"token": token})
            if expected == 200:
                assert value["authenticated"] is True
                return value["session"], value["csrf"]

        def inventory(value, configured):
            assert value["live_verification"] == "not_run"
            rows = value["endpoints"]
            assert len(rows) == 3 and {row["endpoint_id"] for row in rows} == ALL_MEMBERS
            for row in rows:
                assert row["status"] == "static_valid" and row["connectivity"] == "unverified"
                assert row["credential_requirement"] == "managed_account"
                assert row["account_state"] == (
                    "configured" if configured and row["endpoint_id"] in MEMBERS else "required")
            return [{k: row[k] for k in ("endpoint_id", "region", "status", "connectivity",
                                        "credential_requirement", "account_state")}
                    for row in sorted(rows, key=lambda row: row["endpoint_id"])]

        def configuration(value):
            assert value["runtime_applied"] is False and value["state"] == "persisted_desired"
            row, = value["services"]
            assert row["service_id"] == "restart-scope" and row["port"] == 19080 and row["region"] == "*"
            assert set(row["endpoint_ids"]) == set(MEMBERS) and len(row["endpoint_ids"]) == 2
            assert row["desired_revision"] == 1 and row["recorded_applied_revision"] is None

        def accounts(value):
            assert value["state"] == "managed" and value["runtime_applied"] is False
            assert value["live_verification"] == "not_run"
            assert value["accounts"] == [
                {"endpoint_id": member, "configured": True} for member in sorted(MEMBERS)]

        async def transition():
            a = b = None
            try:
                public["transition_attempts"] = 1
                a = await launch("A")
                token_a = (output / "state/bootstrap-token").read_text().strip()
                await request(a, "health", "GET", "/health", 200)
                await request(a, "unauthenticated", "GET", "/api/configuration", 401)
                session_a, csrf_a = await login(a, token_a)
                assert not (output / "state/bootstrap-token").exists()
                assert not (output / "state/bootstrap-auth.json").exists()
                for region, filename in (("North", "alpha.ovpn"), ("South", "beta.ovpn"),
                                         ("North", "spare.ovpn")):
                    value, _ = await request(
                        a, "profile_upload", "POST", "/api/profiles", 201, session_a, csrf_a,
                        {"region": region, "filename": filename, "credential_mode": "managed",
                         "content_base64": base64.b64encode(PROFILE).decode("ascii")})
                    assert value["profile"]["status"] == "static_valid"
                    assert value["runtime_applied"] is False and value["live_verification"] == "not_run"
                value, _ = await request(a, "inventory_before_accounts", "GET", "/api/inventory", 200, session_a)
                inventory(value, False)
                value, _ = await request(a, "accounts_revision", "GET", "/api/accounts", 200, session_a)
                username, password = "restart-user-" + uuid4().hex, "restart-password-" + uuid4().hex
                saved, _ = await request(
                    a, "accounts_save", "PUT", "/api/accounts", 200, session_a, csrf_a,
                    {"expected_revision": value["configuration_revision"], "endpoint_ids": MEMBERS,
                     "username": username, "password": password})
                accounts(saved)
                await request(
                    a, "service_create", "POST", "/api/services", 200, session_a, csrf_a,
                    {"expected_revision": saved["configuration_revision"], "service_id": "restart-scope",
                     "port": 19080, "region": "*", "endpoint_ids": MEMBERS})
                config_a, text = await request(a, "configuration", "GET", "/api/configuration", 200, session_a)
                configuration(config_a)
                account_a, account_text = await request(a, "accounts", "GET", "/api/accounts", 200, session_a)
                accounts(account_a)
                value, inventory_text = await request(a, "inventory", "GET", "/api/inventory", 200, session_a)
                inventory_a = inventory(value, True)
                expected = state_bytes(output)  # PRIVATE MEMORY, never serialized.
                assert len(expected["profiles"]) == 3 and all(
                    content == PROFILE for content in expected["profiles"].values())
                assert username.encode() not in expected["configuration"]
                assert password.encode() not in expected["configuration"]
                sensitive = (username, password, token_a, session_a, csrf_a,
                             expected["key"].decode().strip(), str(output / "state"))
                sensitive += tuple(value for entry in expected["ciphertext"] for value in entry[1:])
                assert all(item not in text + account_text + inventory_text for item in sensitive)
                assert all(field not in account_text for field in
                           ("username_encrypted", "password_encrypted", "fernet_key_file"))
                public["seed"] = {"profiles": 3, "selected": 2, "unselected": 1,
                                  "selected_regions": 2, "managed_accounts": 2,
                                  "desired_services": 1, "runtime_applied": False,
                                  "plaintext_credentials_absent_on_disk": True}
                public["phase"] = "A_stop"
                await stop(a)
                assert a["verified_stopped"]
                public["A_exit_before_B_start"] = True
                assert state_bytes(output) == expected
                b = await launch("B")
                public["distinct_processes"] = a["process"].pid != b["process"].pid
                assert public["distinct_processes"]
                actual = state_bytes(output)
                public["persistent_bytes_equal"] = {key: actual[key] == expected[key] for key in expected}
                assert all(public["persistent_bytes_equal"].values())
                token_b = (output / "state/bootstrap-token").read_text().strip()
                public["bootstrap_token_rotated"] = token_b != token_a
                assert public["bootstrap_token_rotated"]
                await request(b, "old_session", "GET", "/api/configuration", 401, session_a)
                await login(b, token_a, 401, "old_token")
                session_b, csrf_b = await login(b, token_b, name="fresh_login")
                assert not (output / "state/bootstrap-token").exists()
                assert not (output / "state/bootstrap-auth.json").exists()
                public["fresh_login_consumed_one_time_files"] = True
                config_b, text = await request(b, "configuration", "GET", "/api/configuration", 200, session_b)
                configuration(config_b)
                account_b, account_text = await request(b, "accounts", "GET", "/api/accounts", 200, session_b)
                accounts(account_b)  # Real AccountStore.snapshot performs decrypt.
                value, inventory_text = await request(b, "inventory", "GET", "/api/inventory", 200, session_b)
                public["desired_configuration_equal"] = config_b == config_a
                public["managed_account_metadata_equal"] = account_b == account_a
                public["stable_inventory_equal"] = inventory(value, True) == inventory_a
                assert public["desired_configuration_equal"]
                assert public["managed_account_metadata_equal"] and public["stable_inventory_equal"]
                sensitive += (token_b, session_b, csrf_b)
                assert all(item not in text + account_text + inventory_text for item in sensitive)
                assert all(field not in account_text for field in
                           ("username_encrypted", "password_encrypted", "fernet_key_file"))
                public["account_snapshot_decryption_after_restart"] = True
                public["response_secret_exclusion"] = True
                public["phase"] = "B_stop"
                await stop(b)
                assert b["verified_stopped"] and state_bytes(output) == expected
                assert len(public["http"]) == 19 and cap["blocked"] == []
                assert cap["spawns"] == 2
                public["status"] = "PASS_SCOPED"
                public["phase"] = "complete"
            finally:
                for record in reversed(active):
                    if not record.get("verified_stopped"):
                        await stop(record)

        async def bounded():
            async with asyncio.timeout(120):
                await transition()

        asyncio.run(bounded())
        public["parent_guard"] = guard_facts(cap)
    except Exception:
        public["NOT_RUN_suffix"] = True
    finally:
        if "cap" in locals():
            public["parent_guard"] = guard_facts(cap)
        public["outer_elapsed_seconds"] = round(time.monotonic() - started, 3)
        (output / "public-results.json").write_text(json.dumps(public, indent=2) + "\n")
        print(json.dumps(public, indent=2))
    return 0 if public["status"] == "PASS_SCOPED" else 1


if __name__ == "__main__":
    assert sys.argv[1] in ("--output", "--server")
    destination = Path(sys.argv[2]).resolve()
    assert destination.is_relative_to(Path("G:/NexusQualification").resolve())
    if sys.argv[1] == "--server":
        assert len(sys.argv) == 4 and sys.argv[3] in ("A", "B")
        raise SystemExit(server_process(destination, sys.argv[3]))
    assert len(sys.argv) == 3
    raise SystemExit(parent_process(destination))
