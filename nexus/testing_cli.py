"""Diagnostic and testing oriented command-line utilities for Nexus."""
from __future__ import annotations

import argparse
import asyncio
import json
import platform
import shlex
import shutil
import subprocess
import sys
import textwrap
import time
from importlib import metadata, resources
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence

from nexus.config import (
    LISTENER_HOST,
    PROXY_PORTS,
    PROXY_PORT_REDISTRIBUTION,
    ROOT_DIR,
)
from nexus.runtime import NexusRuntime

CORE_DEPENDENCIES: Sequence[str] = ("loguru", "aiohttp", "httptools", "cryptography")
OPTIONAL_DEPENDENCIES: Sequence[str] = ("pytest",)


# ---------------------------------------------------------------------------
# Data collection helpers

def verify_dependencies(modules: Iterable[str]) -> Dict[str, Dict[str, Any]]:
    """Return import status information for ``modules``.

    Each entry contains at minimum an ``available`` boolean and either
    ``version``/``location`` metadata or an ``error`` string describing the
    failure.
    """

    results: Dict[str, Dict[str, Any]] = {}
    for name in modules:
        try:
            module = __import__(name)
        except Exception as exc:
            results[name] = {
                "available": False,
                "error": str(exc),
            }
            continue

        location = getattr(module, "__file__", None)
        version = getattr(module, "__version__", None)
        results[name] = {
            "available": True,
            "version": version,
            "location": str(location) if location else None,
        }
    return results


def _resolve_package_version() -> str:
    try:
        return metadata.version("nexus-router")
    except metadata.PackageNotFoundError:
        return "unknown"


def gather_environment_snapshot(*, include_optional: bool = True) -> Dict[str, Any]:
    """Collect environment, configuration, and dependency metadata."""

    project_root = ROOT_DIR.resolve()
    tests_dir = project_root / "tests"
    regions_dir = project_root / "regions"
    try:
        sample_resource = resources.files(__package__).joinpath("nexus_config.sample.json")
        with resources.as_file(sample_resource) as sample_path:
            config_sample = sample_path.resolve()
    except FileNotFoundError:
        config_sample = project_root / "nexus_config.sample.json"

    snapshot: Dict[str, Any] = {
        "environment": {
            "python_version": platform.python_version(),
            "python_executable": sys.executable,
            "platform": platform.platform(),
            "package_version": _resolve_package_version(),
        },
        "paths": {
            "project_root": str(project_root),
            "tests_dir": str(tests_dir),
            "regions_dir": str(regions_dir),
            "config_sample": str(config_sample),
        },
        "configuration": {
            "listener_host": LISTENER_HOST,
            "proxy_ports": sorted(int(port) for port in PROXY_PORTS.keys()),
            "proxy_port_count": len(PROXY_PORTS),
            "proxy_port_redistribution": {
                str(key): [int(value) for value in values]
                for key, values in PROXY_PORT_REDISTRIBUTION.items()
            },
        },
        "dependencies": verify_dependencies(CORE_DEPENDENCIES),
    }

    if include_optional:
        snapshot["optional_dependencies"] = verify_dependencies(OPTIONAL_DEPENDENCIES)

    return snapshot


# ---------------------------------------------------------------------------
# Formatting helpers

def _json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, set):
        return sorted(value)
    raise TypeError(f"Object of type {type(value)!r} is not JSON serialisable")


def format_snapshot(snapshot: Mapping[str, Any], *, json_output: bool = False) -> str:
    """Render a snapshot either as JSON or a human readable report."""

    if json_output:
        return json.dumps(snapshot, indent=2, default=_json_default)

    env = snapshot.get("environment", {})
    paths = snapshot.get("paths", {})
    config = snapshot.get("configuration", {})
    dependencies = snapshot.get("dependencies", {})
    optional = snapshot.get("optional_dependencies", {})

    lines: List[str] = []
    lines.append("Environment")
    lines.append(f"  Python version : {env.get('python_version', 'unknown')}")
    lines.append(f"  Python exe     : {env.get('python_executable', 'unknown')}")
    lines.append(f"  Platform       : {env.get('platform', 'unknown')}")
    lines.append(f"  Package version: {env.get('package_version', 'unknown')}")
    lines.append("")
    lines.append("Paths")
    lines.append(f"  Project root : {paths.get('project_root', 'unknown')}")
    lines.append(f"  Tests dir    : {paths.get('tests_dir', 'unknown')}")
    lines.append(f"  Regions dir  : {paths.get('regions_dir', 'unknown')}")
    lines.append(f"  Sample config: {paths.get('config_sample', 'unknown')}")
    lines.append("")
    lines.append("Configuration")
    port_list = config.get("proxy_ports") or []
    port_text = ", ".join(str(port) for port in port_list) if port_list else "<none>"
    lines.append(f"  Listener host : {config.get('listener_host', 'unknown')}")
    lines.append(f"  Proxy ports   : {port_text}")
    lines.append(f"  Port count    : {config.get('proxy_port_count', 0)}")
    redistribution = config.get("proxy_port_redistribution", {})
    if redistribution:
        formatted = "; ".join(
            f"{ingress} -> {', '.join(str(target) for target in targets)}"
            for ingress, targets in sorted(redistribution.items())
        )
    else:
        formatted = "<none>"
    lines.append(f"  Redistribution: {formatted}")
    lines.append("")

    def _render_dependency_block(title: str, block: Mapping[str, Mapping[str, Any]]) -> None:
        lines.append(title)
        if not block:
            lines.append("  <none>")
            lines.append("")
            return
        for name in sorted(block):
            info = block[name]
            status = "OK" if info.get("available") else "MISSING"
            detail: str
            if info.get("available"):
                version = info.get("version") or "available"
                detail = version
            else:
                detail = info.get("error", "unavailable")
            location = info.get("location")
            location_suffix = f" @ {location}" if location else ""
            lines.append(f"  - {name}: {status} ({detail}){location_suffix}")
        lines.append("")

    _render_dependency_block("Dependencies", dependencies)
    _render_dependency_block("Optional Dependencies", optional)

    return "\n".join(lines).strip()


# ---------------------------------------------------------------------------
# Test execution helpers

def run_pytest_suite(
    pytest_args: Sequence[str],
    *,
    runner: Optional[Callable[[Sequence[str]], int]] = None,
) -> int:
    """Execute the pytest suite and return the exit code."""

    if runner is None:
        try:
            import pytest
        except ImportError as exc:  # pragma: no cover - handled in CLI tests
            print("pytest is not installed:", exc, file=sys.stderr)
            return 1
        runner = pytest.main
    return int(runner(list(pytest_args)))


async def _probe_listener(host: str, port: int, timeout: float) -> Dict[str, Any]:
    result: Dict[str, Any] = {"success": False, "port": port}
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout)
        request = b"HEAD /healthz HTTP/1.1\r\nHost: diagnostics\r\nConnection: close\r\n\r\n"
        writer.write(request)
        await writer.drain()
        data = await asyncio.wait_for(reader.read(512), timeout=timeout)
        result["response_preview"] = data.decode("utf-8", errors="ignore")[:120]
        result["bytes_received"] = len(data)
        result["success"] = True
        writer.close()
        await writer.wait_closed()
    except Exception as exc:  # pragma: no cover - network errors are environment dependent
        result["error"] = str(exc)
    return result


async def perform_runtime_smoke_test(
    *,
    dry_run: bool = True,
    wait: float = 0.2,
    timeout: float = 5.0,
    probe: bool = False,
    probe_timeout: float = 2.0,
) -> Dict[str, Any]:
    """Start the runtime, optionally probe a listener, and shut it down."""

    runtime = NexusRuntime(dry_run=dry_run)
    result: Dict[str, Any] = {
        "dry_run": dry_run,
        "configured_ports": sorted(runtime.port_map.keys()),
        "host": runtime.host if hasattr(runtime, "host") else LISTENER_HOST,
        "started": False,
    }
    start_time = time.perf_counter()
    try:
        await asyncio.wait_for(runtime.start(), timeout=timeout)
        result["started"] = True
        result["metrics_task"] = bool(getattr(runtime, "_metrics_task", None))
        if wait > 0:
            await asyncio.sleep(wait)
        if probe and not dry_run and result["configured_ports"]:
            port = int(result["configured_ports"][0])
            result["probe"] = await _probe_listener(result["host"], port, probe_timeout)
    except Exception as exc:  # pragma: no cover - protective path
        result["error"] = str(exc)
    finally:
        if getattr(runtime, "_started", False):
            await runtime.stop()
    result["duration"] = time.perf_counter() - start_time
    probe_ok = True
    if probe and result.get("probe"):
        probe_ok = bool(result["probe"].get("success"))
    result["ok"] = result.get("started", False) and probe_ok and "error" not in result
    return result


def format_smoke_result(result: Mapping[str, Any], *, json_output: bool = False) -> str:
    if json_output:
        return json.dumps(result, indent=2, default=_json_default)

    lines = ["Runtime smoke test"]
    lines.append(f"  Dry run     : {result.get('dry_run')}")
    lines.append(f"  Host        : {result.get('host')}")
    ports = result.get("configured_ports") or []
    port_text = ", ".join(str(port) for port in ports) if ports else "<none>"
    lines.append(f"  Ports       : {port_text}")
    lines.append(f"  Duration    : {result.get('duration', 0.0):.3f}s")
    lines.append(f"  Metrics task: {result.get('metrics_task', False)}")
    if "probe" in result:
        probe = result["probe"]
        probe_status = "OK" if probe.get("success") else "FAILED"
        preview = probe.get("response_preview", "")
        if preview:
            preview = preview.replace("\n", " ").strip()
        lines.append(f"  Probe       : {probe_status}")
        if preview:
            lines.append(f"    Preview   : {preview}")
        if probe.get("error"):
            lines.append(f"    Error     : {probe['error']}")
    if result.get("error"):
        lines.append(f"  Error       : {result['error']}")
    lines.append(f"  Overall OK  : {result.get('ok')}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI command handlers


def _require_executable(name: str) -> Path:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Required executable '{name}' is not available on PATH")
    return Path(path)


def _sanitize_forwarded_args(values: Optional[Sequence[str]]) -> List[str]:
    if not values:
        return []
    return [value for value in values if value != "--"]


def _container_pytest_command(pytest_args: Sequence[str]) -> List[str]:
    pytest_command = "pytest"
    if pytest_args:
        pytest_command = f"pytest {shlex.join(list(pytest_args))}"
    command = f"pip install -e .[test] && {pytest_command}"
    return ["bash", "-lc", command]


def _command_container(args: argparse.Namespace) -> int:
    try:
        _require_executable("docker")
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1

    dockerfile = Path(args.dockerfile)
    if not dockerfile.is_file():
        print(f"Dockerfile not found: {dockerfile}", file=sys.stderr)
        return 1

    build_cmd = [
        "docker",
        "build",
        "-t",
        args.tag,
        "-f",
        str(dockerfile),
    ]
    if args.no_cache:
        build_cmd.append("--no-cache")
    if args.pull:
        build_cmd.append("--pull")
    build_cmd.append(str(ROOT_DIR))

    print(f"Building container image: {' '.join(build_cmd)}")
    build_result = subprocess.run(build_cmd, check=False)
    if build_result.returncode != 0:
        return build_result.returncode

    run_cmd: List[str] = [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{ROOT_DIR}:{args.mount_path}",
        "-w",
        args.workdir,
    ]

    if not args.no_tty:
        run_cmd.append("-it")

    for env in args.env or []:
        run_cmd.extend(["-e", env])

    run_cmd.append(args.tag)

    if args.command:
        run_cmd.extend(args.command)
    else:
        pytest_args = _sanitize_forwarded_args(args.pytest_args)
        run_cmd.extend(_container_pytest_command(pytest_args))

    print(f"Running container: {' '.join(run_cmd)}")
    run_result = subprocess.run(run_cmd, check=False)
    return run_result.returncode


def _command_diagnostics(args: argparse.Namespace) -> int:
    snapshot = gather_environment_snapshot(include_optional=args.include_optional)
    report = format_snapshot(snapshot, json_output=args.json)
    print(report)

    def _missing(block: Mapping[str, Mapping[str, Any]]) -> List[str]:
        return [name for name, info in block.items() if not info.get("available")]

    missing: List[str] = _missing(snapshot.get("dependencies", {}))
    if args.include_optional:
        missing.extend(_missing(snapshot.get("optional_dependencies", {})))

    if missing and not args.ignore_missing:
        print(
            "\nMissing required dependencies: " + ", ".join(sorted(set(missing))),
            file=sys.stderr,
        )
        return 1
    return 0


def _command_test(args: argparse.Namespace) -> int:
    pytest_args = [arg for arg in args.pytest_args if arg != "--"]
    if not pytest_args:
        pytest_args = [args.path]
    print(f"Running pytest with arguments: {' '.join(pytest_args)}")
    return run_pytest_suite(pytest_args)


def _command_smoke(args: argparse.Namespace) -> int:
    result = asyncio.run(
        perform_runtime_smoke_test(
            dry_run=args.dry_run,
            wait=args.wait,
            timeout=args.timeout,
            probe=args.probe,
            probe_timeout=args.probe_timeout,
        )
    )
    print(format_smoke_result(result, json_output=args.json))
    return 0 if result.get("ok") else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nexus-diagnostics",
        description="Diagnostics and test runner for the Nexus platform.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(
            """
            Examples:
              nexus-diagnostics diagnostics --include-optional
              nexus-diagnostics test -- -k proxy
              nexus-diagnostics smoke --wait 1.0
            """
        ).strip(),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    diag = subparsers.add_parser("diagnostics", help="Inspect the environment and dependencies.")
    diag.add_argument("--json", action="store_true", help="Emit diagnostics as JSON.")
    diag.add_argument(
        "--ignore-missing",
        action="store_true",
        help="Do not fail if dependencies are missing.",
    )
    diag.add_argument(
        "--include-optional",
        action="store_true",
        help="Include optional developer tooling checks (e.g. pytest).",
    )
    diag.set_defaults(func=_command_diagnostics)

    container = subparsers.add_parser(
        "container",
        help="Build and run a Debian-based testing container.",
    )
    container.add_argument(
        "--dockerfile",
        default=str(ROOT_DIR / "docker" / "Dockerfile.debian"),
        help="Path to the Dockerfile used for the container image.",
    )
    container.add_argument(
        "--tag",
        default="nexus-testing:latest",
        help="Tag assigned to the container image.",
    )
    container.add_argument(
        "--mount-path",
        default="/workspace",
        help="Mount point inside the container for the project directory.",
    )
    container.add_argument(
        "--workdir",
        default="/workspace",
        help="Working directory inside the container.",
    )
    container.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable Docker layer caching while building the image.",
    )
    container.add_argument(
        "--pull",
        action="store_true",
        help="Always attempt to pull the latest base image before building.",
    )
    container.add_argument(
        "--no-tty",
        action="store_true",
        help="Do not allocate an interactive TTY for the container run.",
    )
    container.add_argument(
        "--env",
        action="append",
        help="Environment variables to pass through to the container (VAR=value).",
    )
    container.add_argument(
        "--command",
        nargs=argparse.REMAINDER,
        help="Explicit command to execute inside the container (overrides pytest).",
    )
    container.add_argument(
        "pytest_args",
        nargs=argparse.REMAINDER,
        help="Arguments forwarded to pytest inside the container (prefix with --).",
    )
    container.set_defaults(func=_command_container)

    tests = subparsers.add_parser("test", help="Run the pytest suite.")
    tests.add_argument(
        "pytest_args",
        nargs=argparse.REMAINDER,
        help="Arguments forwarded directly to pytest (prefix with --).",
    )
    tests.add_argument(
        "--path",
        default="tests",
        help="Default path passed to pytest when no explicit arguments are provided.",
    )
    tests.set_defaults(func=_command_test)

    smoke = subparsers.add_parser("smoke", help="Execute a runtime smoke test.")
    smoke.add_argument(
        "--dry-run",
        dest="dry_run",
        action="store_true",
        default=True,
        help="Run the runtime in dry-run mode (default).",
    )
    smoke.add_argument(
        "--live",
        dest="dry_run",
        action="store_false",
        help="Disable dry-run to probe the live execution path.",
    )
    smoke.add_argument("--wait", type=float, default=0.2, help="Seconds to wait before shutting down.")
    smoke.add_argument("--timeout", type=float, default=5.0, help="Timeout when starting the runtime.")
    smoke.add_argument(
        "--probe",
        action="store_true",
        help="Probe the first listener with an HTTP HEAD request (requires --live).",
    )
    smoke.add_argument(
        "--probe-timeout",
        type=float,
        default=2.0,
        help="Timeout for the listener probe.",
    )
    smoke.add_argument("--json", action="store_true", help="Emit smoke test output as JSON.")
    smoke.set_defaults(func=_command_smoke)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
