"""Testing and diagnostics CLI for the Nexus runtime stack."""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import importlib
import platform
import subprocess
import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence

if __package__ in {None, ""}:
    # Allow running the CLI directly from a source checkout.
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from nexus.runtime import NexusRuntime  # noqa: E402  (import after path fix)


DEFAULT_REQUIREMENTS = (
    "nexus",
    "aiohttp",
    "httptools",
    "cryptography",
    "loguru",
)


@dataclass
class CheckResult:
    """Represents the outcome of an installation diagnostic check."""

    name: str
    ok: bool
    detail: str

    @property
    def status_icon(self) -> str:
        return "✅" if self.ok else "❌"


def perform_installation_checks(
    extra_requirements: Sequence[str] | None = None,
) -> List[CheckResult]:
    """Inspect whether the runtime dependencies are importable.

    Parameters
    ----------
    extra_requirements:
        Additional Python modules to verify in addition to the defaults.

    Returns
    -------
    list[CheckResult]
        A list with one entry per check, including a Python version check and
        import checks for required packages.
    """

    requirements = list(dict.fromkeys(DEFAULT_REQUIREMENTS + tuple(extra_requirements or ())))

    results: List[CheckResult] = []

    python_ok = sys.version_info >= (3, 11)
    python_detail = f"Python {platform.python_version()} detected"
    if not python_ok:
        python_detail += " (requires >=3.11)"
    results.append(CheckResult("python-version", python_ok, python_detail))

    for requirement in requirements:
        try:
            spec = importlib.util.find_spec(requirement)
        except (ImportError, AttributeError):  # pragma: no cover - defensive path
            spec = None
        ok = spec is not None
        detail = "module available" if ok else "module not found"
        results.append(CheckResult(requirement, ok, detail))

    return results


def _render_checks(results: Iterable[CheckResult]) -> str:
    rows = list(results)
    if not rows:
        return "No checks performed."
    width = max(len(result.name) for result in rows)
    lines = []
    for result in rows:
        lines.append(f"{result.status_icon} {result.name.ljust(width)} :: {result.detail}")
    return "\n".join(lines)


def check_command(args: argparse.Namespace) -> int:
    """Entry point for the ``check`` sub-command."""

    results = perform_installation_checks(args.requirements or [])
    print(_render_checks(results))
    failures = [result for result in results if not result.ok]
    if failures:
        print(
            "\nSome checks failed. Reinstall the missing dependencies or ensure your"
            " virtual environment is activated before running Nexus.",
            file=sys.stderr,
        )
        return 1
    return 0


def pytest_command(args: argparse.Namespace) -> int:
    """Run the project's pytest suite with the provided arguments."""

    command = [sys.executable, "-m", "pytest"]
    if args.path:
        command.append(str(args.path))
    command.extend(args.pytest_args or [])

    print("Running:", " ".join(command))
    completed = subprocess.run(command, check=False)
    return completed.returncode


def collect_command(args: argparse.Namespace) -> int:
    """Collect tests and print them without execution."""

    command = [sys.executable, "-m", "pytest", "--collect-only", "-q"]
    if args.path:
        command.append(str(args.path))
    command.extend(args.pytest_args or [])

    print("Collecting tests with command:", " ".join(command))
    completed = subprocess.run(command, check=False)
    return completed.returncode


async def _http_probe(host: str, port: int, request_path: str, timeout: float) -> str:
    reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout)
    try:
        request = f"GET {request_path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n"
        writer.write(request.encode("ascii"))
        await writer.drain()
        data = await asyncio.wait_for(reader.read(65536), timeout=timeout)
        return data.decode("utf-8", errors="ignore")
    finally:
        writer.close()
        with contextlib.suppress(Exception):
            await writer.wait_closed()


async def _run_integration_probe(args: argparse.Namespace) -> int:
    runtime = NexusRuntime(
        host=args.host,
        port_map={args.port: "test-region"},
        dry_run=not args.live,
        enable_metrics_server=False,
        metrics_interval=max(args.duration, 0.1),
    )

    try:
        await runtime.start()
        if args.live and args.http_probe:
            try:
                response = await _http_probe(args.host, args.port, args.http_path, args.timeout)
            except Exception as exc:  # pragma: no cover - network failure
                print(f"HTTP probe failed: {exc}", file=sys.stderr)
                return 1
            else:
                print("Received response snippet:\n")
                print(textwrap.indent(response[:500], prefix="    "))
        if args.duration:
            await asyncio.sleep(args.duration)
        return 0
    finally:
        await runtime.stop()


def integration_command(args: argparse.Namespace) -> int:
    """Spin up a temporary runtime instance to validate orchestration."""

    try:
        return asyncio.run(_run_integration_probe(args))
    except KeyboardInterrupt:  # pragma: no cover - manual interruption
        print("Interrupted by user", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Diagnostic and testing utilities for the Nexus runtime stack.",
    )
    subparsers = parser.add_subparsers(dest="command")

    check_parser = subparsers.add_parser("check", help="Verify installation prerequisites.")
    check_parser.add_argument(
        "-r",
        "--requirement",
        dest="requirements",
        action="append",
        default=[],
        help="Additional module to verify besides the built-in requirements.",
    )
    check_parser.set_defaults(func=check_command)

    pytest_parser = subparsers.add_parser("pytest", help="Run pytest with optional arguments.")
    pytest_parser.add_argument("path", nargs="?", help="Path or module to test (defaults to project root).")
    pytest_parser.add_argument(
        "pytest_args",
        nargs=argparse.REMAINDER,
        help="Additional arguments forwarded to pytest (prefix with --).",
    )
    pytest_parser.set_defaults(func=pytest_command)

    collect_parser = subparsers.add_parser(
        "collect", help="Display tests discovered by pytest without executing them."
    )
    collect_parser.add_argument("path", nargs="?", help="Path or module to inspect (defaults to project root).")
    collect_parser.add_argument(
        "pytest_args",
        nargs=argparse.REMAINDER,
        help="Additional arguments forwarded to pytest (prefix with --).",
    )
    collect_parser.set_defaults(func=collect_command)

    integration_parser = subparsers.add_parser(
        "integration",
        help="Start a temporary Nexus runtime to validate orchestration.",
    )
    integration_parser.add_argument("--host", default="127.0.0.1", help="Host to bind the runtime listener to.")
    integration_parser.add_argument(
        "--port",
        type=int,
        default=8085,
        help="Port for the probe listener. Ensure it is free when using --live.",
    )
    integration_parser.add_argument(
        "--live",
        action="store_true",
        help="Start listeners in live mode (not dry-run) to accept real HTTP traffic.",
    )
    integration_parser.add_argument(
        "--duration",
        type=float,
        default=0.0,
        help="Time in seconds to keep the runtime alive for manual interaction.",
    )
    integration_parser.add_argument(
        "--http-probe",
        action="store_true",
        help="When combined with --live, send a simple HTTP request to the probe port.",
    )
    integration_parser.add_argument(
        "--http-path",
        default="/",
        help="Path used for the HTTP probe request.",
    )
    integration_parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Timeout in seconds for the HTTP probe operation.",
    )
    integration_parser.set_defaults(func=integration_command)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
