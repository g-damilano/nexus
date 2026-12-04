"""One authorized installed Windows loopback journey; no production mutations."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time


SHIP = Path("G:/NexusQualification/runtime-log-owner-private-v1/shipping")
TARGET = SHIP / "target"
SOURCE = "8057b732e923cee7fc2ea3dab1f26024e53ceefb"
SERVER_SHA = "2b570d97272cb54d2824d27f679884306a13dc1629fb34f2dc5eba58e2f71915"
RUNTIME_SHA = "883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230"
CUSTODY_SHA = "1e4322be4ed1c5faccb58d8547adfc4ad190c34c2bda9f370556b3cc94109e7c"
WHEEL_SHA = "b71c34849dfd54c955d6b43bc2257519aa244a1af8384597acf3120821a64ae8"


def verify_target():
    raw = (SHIP / "custody.json").read_bytes()
    assert sha256(raw).hexdigest() == CUSTODY_SHA
    prior = json.loads(raw)
    assert prior["candidate"] == SOURCE
    expected = prior["package"]
    assert len(expected) == prior["package_count"] == 94
    assert prior["unchanged_parent_members"] == 93
    assert prior["entry_points_unchanged"] == 5
    assert expected["nexus/management/server.py"] == SERVER_SHA
    assert expected["nexus/observability/runtime_logs.py"] == RUNTIME_SHA
    actual = {
        path.relative_to(TARGET).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in (TARGET / "nexus").rglob("*") if path.is_file()
    }
    assert actual == expected
    wheel = SHIP / "artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha256(wheel.read_bytes()).hexdigest() == WHEEL_SHA
    manifest = sha256(json.dumps(
        actual, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "source_candidate": SOURCE, "prior_custody_sha256": CUSTODY_SHA,
        "wheel_sha256": WHEEL_SHA, "target_manifest_sha256": manifest,
        "exact_package_members": 94, "other93_and_entries5": "carried_verified_proof",
        "server_sha256": SERVER_SHA, "runtime_sha256": RUNTIME_SHA,
    }


def child(output):
    # Environment/cwd precede ALL Nexus and Loguru imports. Target is readonly;
    # no secrets are passed in environment or argv.
    for key in tuple(os.environ):
        if key.startswith("NEXUS_") or key in ("VPN_LIBRARY_PATH", "PYTHONPATH"):
            del os.environ[key]
    for name in ("cwd", "regions", "logs", "temp", "local/Temp/opencode"):
        (output / name).mkdir(parents=True, exist_ok=False)
    os.environ.update(
        LOCALAPPDATA=str(output / "local"), TEMP=str(output / "temp"),
        TMP=str(output / "temp"), PYTHONDONTWRITEBYTECODE="1",
        NEXUS_LOG_DIR=str(output / "logs"),
        NEXUS_REGIONS_DIR=str(output / "regions"),
        VPN_LIBRARY_PATH=str(output / "regions"),
        NEXUS_DNS_STATE=str(output / "dns-state.json"),
    )
    os.chdir(output / "cwd")
    sys.path.insert(0, str(TARGET))
    assert sys.dont_write_bytecode

    import asyncio
    import socket
    from asyncio import selector_events
    from importlib.metadata import version
    from uuid import uuid4

    facts = {
        "status": "NOT_COMPLETED", "phase": "imports", "http": [],
        "guard": {"blocked": [], "owned_binds": 0, "exact_port_connect_events": 0},
        "cleanup": {},
    }
    listener = None
    port = None
    pair_codes = {selector_events.BaseSelectorEventLoop._make_self_pipe.__code__}
    if os.name == "nt":
        from asyncio import proactor_events
        pair_codes.add(proactor_events.BaseProactorEventLoop._make_self_pipe.__code__)
    pair_code = getattr(socket.socketpair, "__code__", None)

    def guard(event, args):
        if os.name == "nt" and event in ("socket.bind", "socket.connect"):
            frame = sys._getframe(1)
            if (frame.f_code is pair_code and frame.f_back is not None
                    and frame.f_back.f_code in pair_codes):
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
            if (sock is listener and address == ("127.0.0.1", 0)
                    and facts["guard"]["owned_binds"] == 0):
                facts["guard"]["owned_binds"] += 1
                return
        elif event == "socket.connect":
            sock, address = args
            if (port is not None and address == ("127.0.0.1", port)
                    and sock is not listener and sock.family == socket.AF_INET
                    and facts["guard"]["exact_port_connect_events"] < 8):
                facts["guard"]["exact_port_connect_events"] += 1
                return
        if event in {
            "socket.bind", "socket.connect", "socket.getaddrinfo",
            "socket.gethostbyname", "socket.gethostbyaddr", "socket.sendto",
            "subprocess.Popen", "os.system", "os.posix_spawn",
        }:
            facts["guard"]["blocked"].append(event)
            raise RuntimeError("LOG-H scope guard blocked an operation")

    sys.addaudithook(guard)
    backend = None
    try:
        import aiohttp
        from aiohttp import web
        import nexus
        from nexus.executors.connection_executor import ConnectionExecutor
        from nexus.management import server
        from nexus.management.bootstrap import prepare_state
        from nexus.observability import runtime_logs
        from nexus.utilities.logger import _logger
        from nexus.utils.policies import RetryPolicy

        backend = _logger
        assert os.name == "nt" and sys.version.split()[0] == "3.12.10"
        assert aiohttp.__version__ == "3.14.5" and version("loguru") == "0.8.0"
        assert Path(nexus.__file__).resolve() == (TARGET / "nexus/__init__.py").resolve()
        assert Path(server.__file__).resolve() == (TARGET / "nexus/management/server.py").resolve()
        assert Path(runtime_logs.__file__).resolve() == (
            TARGET / "nexus/observability/runtime_logs.py").resolve()
        assert sha256(Path(server.__file__).read_bytes()).hexdigest() == SERVER_SHA
        assert sha256(Path(runtime_logs.__file__).read_bytes()).hexdigest() == RUNTIME_SHA
        assert all(
            Path(module.__file__).resolve().is_relative_to(TARGET.resolve())
            for name, module in tuple(sys.modules.items())
            if (name == "nexus" or name.startswith("nexus."))
            and getattr(module, "__file__", None)
        )
        facts["dependencies"] = {
            "python": "3.12.10", "aiohttp": "3.14.5", "loguru": "0.8.0",
        }
        facts["installed_import_ownership"] = True

        async def journey():
            nonlocal listener, port
            runner = None
            client = None
            baseline = None
            try:
                facts["phase"] = "fresh_state_and_backend"
                state = prepare_state(output / "state")
                token = state.token_path.read_text().strip()
                key = state.key_path.read_text().strip()
                executor = ConnectionExecutor(dry_run=True)
                baseline = set(backend._core.handlers)  # Private qualifier proof only.
                facts["baseline_handler_count"] = len(baseline)
                listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                listener.bind(("127.0.0.1", 0))
                address, port = listener.getsockname()
                assert address == "127.0.0.1" and 1 <= port <= 65535
                origin = "http://127.0.0.1:" + str(port)  # Memory only, no credential.
                app = server.create_app(state, port=port, runtime_log_backend=backend)
                facts["construction_handler_set_unchanged"] = (
                    set(backend._core.handlers) == baseline)
                assert facts["construction_handler_set_unchanged"]
                before = (
                    state.key_path.read_bytes(),
                    state.config_path.read_bytes() if state.config_path.exists() else None,
                    {p.relative_to(state.profiles_path).as_posix(): p.read_bytes()
                     for p in state.profiles_path.rglob("*") if p.is_file()},
                )
                runner = web.AppRunner(app, access_log=None, handle_signals=False)
                facts["phase"] = "startup"
                await runner.setup()
                owned = set(backend._core.handlers) - baseline
                facts["startup_added_handler_count"] = len(owned)
                assert len(owned) == 1 and set(backend._core.handlers) == baseline | owned
                await web.SockSite(runner, listener).start()
                facts["owned_listener_is_loopback"] = listener.getsockname()[0] == "127.0.0.1"
                assert facts["owned_listener_is_loopback"]
                connector = aiohttp.TCPConnector(limit=1, family=socket.AF_INET, ssl=False)
                client = aiohttp.ClientSession(
                    connector=connector, timeout=aiohttp.ClientTimeout(total=5),
                    trust_env=False, cookie_jar=aiohttp.DummyCookieJar(),
                )
                # Version-pinned qualifier client only; disables aiohttp's
                # otherwise automatic idempotent retry, not production policy.
                client._retry_connection = False

                async def request(label, method, path, headers=None, body=None):
                    facts["phase"] = label
                    async with client.request(
                        method, origin + path, headers=headers,
                        json=body, allow_redirects=False,
                    ) as response:
                        facts["http"].append({"name": label, "status": response.status})
                        return response.status, await response.text(), response.headers

                status, _, _ = await request("health", "GET", "/health")
                assert status == 200
                status, _, _ = await request("unauthenticated", "GET", "/api/runtime-logs")
                assert status == 401
                status, text, _ = await request(
                    "login", "POST", "/api/login", {"Origin": origin}, {"token": token})
                assert status == 200
                login = json.loads(text)
                session, csrf = login["session"], login["csrf"]
                assert login["authenticated"] is True
                facts["one_time_files_consumed"] = (
                    not state.token_path.exists() and not state.auth_path.exists())
                assert facts["one_time_files_consumed"]
                auth = {server.SESSION_HEADER: session}
                status, text, _ = await request(
                    "attached_empty", "GET", "/api/runtime-logs", auth)
                assert status == 200
                page = json.loads(text)
                assert page["state"] == "attached" and page["rows"] == []
                assert page["coverage"] == "connection_executor_attempt_failure_only"
                assert page["retention"] == "volatile_attach_window_not_continuous_or_durable_audit"
                facts["empty_is_attached_volatile_not_health"] = True
                status, _, _ = await request(
                    "wrong_host", "GET", "/api/runtime-logs", {**auth, "Host": "invalid.example"})
                assert status == 403

                facts["phase"] = "controlled_retry"
                private = uuid4().hex
                calls = []
                expected = object()

                async def work():
                    calls.append(1)
                    if len(calls) == 1:
                        raise RuntimeError(private)
                    return expected

                result = await executor.attempt_with_retry(
                    work, endpoint=private, transaction_id=private,
                    retry_policy=RetryPolicy(attempts=2, delay_seconds=0))
                facts["controlled_retry_calls"] = len(calls)
                facts["controlled_retry_result_identity"] = result is expected
                assert calls == [1, 1] and result is expected
                status, text, headers = await request(
                    "runtime_row", "GET", "/api/runtime-logs", auth)
                assert status == 200
                page = json.loads(text)
                assert page["state"] == "attached" and len(page["rows"]) == 1
                row, = page["rows"]
                assert set(row) == {
                    "timestamp", "attempt", "dry_run", "execution_context", "severity",
                    "kind", "message", "source", "scope", "sequence", "attach_generation",
                }
                assert row["attempt"] == 1 and row["dry_run"] is True
                assert row["execution_context"] == "dry_run_test"
                assert row["scope"] == "runtime_retry_log_only_not_health"
                assert page["capacity"] == 256 and page["snapshot_limit"] == 64
                assert headers["Cache-Control"] == "no-store"
                assert headers["X-Content-Type-Options"] == "nosniff"
                assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
                facts["closed_row_and_protection_headers"] = True
                facts["secret_exclusion"] = all(
                    value not in text for value in (private, token, session, csrf, key))
                assert facts["secret_exclusion"]
                facts["retained_rows"] = len(page["rows"])
                status, _, _ = await request(
                    "logout", "POST", "/api/logout",
                    {**auth, "Origin": origin, "X-Nexus-CSRF": csrf}, {})
                assert status == 200
                status, _, _ = await request(
                    "old_session", "GET", "/api/runtime-logs", auth)
                assert status == 401
                facts["reads_logout_handler_set_unchanged"] = (
                    set(backend._core.handlers) == baseline | owned)
                assert facts["reads_logout_handler_set_unchanged"]
                facts["state_unchanged_during_started_journey"] = before == (
                    state.key_path.read_bytes(),
                    state.config_path.read_bytes() if state.config_path.exists() else None,
                    {p.relative_to(state.profiles_path).as_posix(): p.read_bytes()
                     for p in state.profiles_path.rglob("*") if p.is_file()},
                )
                assert facts["state_unchanged_during_started_journey"]
            finally:
                facts["phase_before_cleanup"] = facts["phase"]
                facts["phase"] = "cleanup"
                try:
                    if client is not None:
                        await client.close()
                        facts["cleanup"]["client_closed"] = client.closed
                finally:
                    try:
                        if runner is not None:
                            await runner.cleanup()
                    finally:
                        if runner is not None:
                            facts["cleanup"]["runner_sites_empty"] = not runner.sites
                            facts["cleanup"]["runner_server_none"] = runner.server is None
                        if baseline is not None:
                            facts["cleanup"]["handler_set_restored"] = (
                                set(backend._core.handlers) == baseline)
                            facts["cleanup"]["final_handler_count"] = len(backend._core.handlers)
                        if listener is not None:
                            facts["cleanup"]["listener_closed_by_runner"] = listener.fileno() == -1
                            listener.close()
                            facts["cleanup"]["listener_closed_finally"] = listener.fileno() == -1
            facts["phase"] = "verify_cleanup"
            assert all(facts["cleanup"][name] for name in (
                "client_closed", "runner_sites_empty", "runner_server_none",
                "handler_set_restored", "listener_closed_by_runner", "listener_closed_finally",
            ))
            assert len(facts["http"]) == 8 and facts["guard"]["blocked"] == []
            facts["status"] = "PASS_SCOPED"
            facts["phase"] = "complete"

        async def bounded():
            async with asyncio.timeout(30):
                await journey()

        asyncio.run(bounded())
    finally:
        try:
            if backend is not None:
                backend.complete()
        finally:
            (output / "child-facts.json").write_text(json.dumps(facts, indent=2) + "\n")
    return 0


def parent(output):
    output.mkdir(parents=True, exist_ok=False)
    public = {"status": "FAIL", "phase": "artifact_preflight", "host_attempts": 0}
    started = time.monotonic()
    try:
        public["artifact"] = verify_target()
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        env.pop("PYTHONPATH", None)
        public["phase"] = "host_journey"
        public["host_attempts"] = 1
        with (output / "stdout.txt").open("wb") as out, (output / "stderr.txt").open("wb") as err:
            result = subprocess.run(
                [sys.executable, "-B", "-P", str(Path(__file__).resolve()),
                 "--child", str(output)], env=env, stdout=out, stderr=err, timeout=90,
            )
        public["child_exit_code"] = result.returncode
        if (output / "child-facts.json").exists():
            public["journey"] = json.loads((output / "child-facts.json").read_bytes())
        stdout = (output / "stdout.txt").read_text(errors="replace")
        stderr = (output / "stderr.txt").read_text(errors="replace")
        combined = stdout + stderr
        public["outer"] = {
            "stderr_nonempty": bool(stderr),
            "logging_errors": combined.count("Logging error in Loguru Handler"),
            "closed_stream_errors": combined.count("I/O operation on closed file."),
            "tracebacks": combined.count("Traceback (most recent call last):"),
        }
        assert result.returncode == 0
        assert public["journey"]["status"] == "PASS_SCOPED"
        assert all(public["outer"][name] == 0 for name in (
            "logging_errors", "closed_stream_errors", "tracebacks"))
        public["status"] = "PASS_SCOPED"
        public["phase"] = "complete"
    except Exception:
        # No reflected exceptions, request bodies, URLs or raw records in public.
        public["not_run_suffix"] = True
    finally:
        public["outer_elapsed_seconds"] = round(time.monotonic() - started, 3)
        (output / "public-results.json").write_text(json.dumps(public, indent=2) + "\n")
        print(json.dumps(public, indent=2))
    return 0 if public["status"] == "PASS_SCOPED" else 1


if __name__ == "__main__":
    assert len(sys.argv) == 3 and sys.argv[1] in ("--output", "--child")
    directory = Path(sys.argv[2]).resolve()
    assert directory.is_relative_to(Path("G:/NexusQualification").resolve())
    raise SystemExit(child(directory) if sys.argv[1] == "--child" else parent(directory))
