"""Run reviewed offline tests against packaged source, never the root mirror.

Usage: .venv/Scripts/python scripts/safe_pytest.py [pytest arguments]
This is a defensive Python audit guard, not an OS security sandbox.
Review newly added tests before using it. No network-test execution is authorised.
"""
from __future__ import annotations

import os
from contextlib import ExitStack
import asyncio
import socket
from pathlib import Path
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
NETWORK_TESTS = (
    "tests/test_observability.py::test_metrics_server_serves_collector_output",
    "tests/test_runtime.py::test_runtime_proxies_upstream_response",
    # Async OpenVPN spawning is stubbed, but its synchronous --help probe is not.
    "tests/test_connection_executor.py::test_spawn_openvpn_filters_redirect_gateway_by_default",
    "tests/test_connection_executor.py::test_spawn_openvpn_honours_redirect_gateway_flag",
)


def main() -> int:
    # Keep root available for tests' scripts imports, but always after packaged src.
    sys.path[:0] = [str(SRC), str(ROOT)]
    os.environ["PYTHONPATH"] = str(SRC)
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    for key in tuple(os.environ):
        if key.startswith("NEXUS_") or key == "VPN_LIBRARY_PATH":
            del os.environ[key]
    temp_base = Path(os.environ["LOCALAPPDATA"]) / "Temp" / "opencode" if os.name == "nt" else None
    with tempfile.TemporaryDirectory(prefix="nexus-offline-", dir=temp_base) as directory, ExitStack() as cleanup:
        cleanup.callback(os.chdir, ROOT)
        isolated = Path(directory)
        (isolated / "regions").mkdir()
        os.environ["NEXUS_REGIONS_DIR"] = str(isolated / "regions")
        os.environ["VPN_LIBRARY_PATH"] = str(isolated / "regions")
        # Default executor construction must not read the operator's shared
        # temporary DNS cache while replaying synthetic runtime lifecycles.
        os.environ["NEXUS_DNS_STATE"] = str(isolated / "dns-state.json")
        os.chdir(isolated)
        blocked: list[str] = []
        # Windows implements asyncio's self-wakeup socketpair over loopback TCP.
        # Permit only those stdlib frames and their exact socket/address locals,
        # never a general loopback application connection.
        from asyncio import selector_events
        loop_pair_codes = {selector_events.BaseSelectorEventLoop._make_self_pipe.__code__}
        if os.name == "nt":
            from asyncio import proactor_events
            loop_pair_codes.add(proactor_events.BaseProactorEventLoop._make_self_pipe.__code__)
        pair_code = getattr(socket.socketpair, "__code__", None)

        def guard(event: str, _args: tuple) -> None:
            if os.name == "nt" and event in {"socket.bind", "socket.connect"}:
                frame = sys._getframe(1)
                if (frame.f_code is pair_code and frame.f_back is not None
                        and frame.f_back.f_code in loop_pair_codes):
                    local = frame.f_locals
                    sock, address = _args
                    if event == "socket.bind":
                        allowed = (sock is local.get("lsock")
                                   and address == (local.get("host"), 0))
                    else:
                        allowed = (sock is local.get("csock")
                                   and address == (local.get("addr"), local.get("port")))
                    if allowed and address[0] in {"127.0.0.1", "::1"}:
                        return
            if event in {
                "socket.connect", "socket.bind", "socket.getaddrinfo",
                "socket.gethostbyname", "socket.gethostbyaddr", "socket.sendto",
                "subprocess.Popen", "os.system", "os.posix_spawn",
            }:
                blocked.append(event)
                raise RuntimeError(f"Offline test launcher blocked {event}")

        sys.addaudithook(guard)
        if sys.argv[1:] == ["--check-guard"]:
            import subprocess
            loop = asyncio.new_event_loop()
            loop.close()
            with socket.socket() as probe:
                checks = (
                    lambda: probe.bind(("127.0.0.1", 0)),
                    lambda: probe.connect(("127.0.0.1", 9)),
                    lambda: socket.getaddrinfo("example.invalid", 443),
                    lambda: subprocess.Popen([sys.executable, "-c", "pass"]),
                )
                for check in checks:
                    try:
                        check()
                    except RuntimeError as error:
                        assert str(error).startswith("Offline test launcher blocked ")
                    else:
                        raise AssertionError("Guard failed closed-operation check")
            assert blocked == ["socket.bind", "socket.connect", "socket.getaddrinfo",
                               "subprocess.Popen"]
            print("Guard self-check: asyncio internal socketpair allowed; "
                  "application bind/connect/DNS/process blocked before execution")
            return 0
        import nexus
        import pytest

        class ImportCheck:
            def pytest_collection_modifyitems(self, config, items):
                excluded = {
                    ((ROOT / node.split("::")[0]).resolve(), node.split("::")[1])
                    for node in NETWORK_TESTS
                }
                deselected = [
                    item for item in items
                    if (item.path.resolve(), item.name) in excluded
                ]
                if deselected:
                    items[:] = [item for item in items if item not in deselected]
                    config.hook.pytest_deselected(items=deselected)

            def pytest_collection_finish(self, session):
                for name, module in tuple(sys.modules.items()):
                    if name == "nexus" or name.startswith("nexus."):
                        filename = getattr(module, "__file__", None)
                        if filename and not Path(filename).resolve().is_relative_to(SRC):
                            raise RuntimeError(f"Non-packaged import: {name}")

        assert Path(nexus.__file__).resolve().is_relative_to(SRC)
        print("Packaged imports: <repo>/src/nexus; offline guard active")
        args = list(sys.argv[1:]) or ["tests"]
        args = [str(ROOT / arg) if (ROOT / arg).exists() else arg for arg in args]
        args += ["--import-mode=importlib", "-p", "pytest_asyncio.plugin",
                 "-c", str(ROOT / "pyproject.toml"), "--rootdir", str(ROOT),
                 "--basetemp", str(isolated / "pytest")]
        result = int(pytest.main(args, plugins=[ImportCheck()]))
        print(f"Offline guard blocked events: {blocked}")
        return result if not blocked else 1


if __name__ == "__main__":
    raise SystemExit(main())
