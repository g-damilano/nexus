#!/usr/bin/env python3
"""Utility to validate a folder of OpenVPN configuration files.

The script iterates over every ``.ovpn`` file inside the supplied directory
and attempts to establish a connection with ``openvpn``.  Each attempt is
bound by a timeout to avoid hanging indefinitely.  The exit status and
selected log lines are presented in a compact report at the end.

Example usage::

    python ovpn_tester.py /path/to/ovpn/files

The script assumes that the ``openvpn`` binary is installed locally and that
it is executed with the required privileges (typically ``root``).
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import textwrap
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

# ``subprocess`` and ``select`` are imported lazily to keep the global import
# section tidy.  They are only required when we actually launch OpenVPN.
import subprocess
import select


SUCCESS_PATTERNS: tuple[str, ...] = (
    "Initialization Sequence Completed",
    "Initialization Sequence Completed With Errors",  # fallback just in case
)

ERROR_PATTERNS: tuple[str, ...] = (
    "AUTH_FAILED",
    "FATAL",
    "Exiting due to fatal error",
)


@dataclass
class TestResult:
    """Collects information about a single OpenVPN test run."""

    config: Path
    status: str
    details: str
    log_excerpt: List[str]

    @property
    def ok(self) -> bool:
        return self.status == "success"


def iter_ovpn_files(root: Path) -> Iterable[Path]:
    """Yield ``.ovpn`` files in ``root`` sorted alphabetically."""

    return sorted(p for p in root.glob("*.ovpn") if p.is_file())


def launch_openvpn(config: Path, openvpn_path: str, timeout: int, log_dir: Optional[Path]) -> TestResult:
    """Launch openvpn with the provided configuration and collect diagnostics."""

    log_dir_path: Optional[Path]
    if log_dir is not None:
        log_dir_path = log_dir
        log_dir_path.mkdir(parents=True, exist_ok=True)
        log_file = log_dir_path / f"{config.stem}.log"
    else:
        log_dir_path = None
        log_file_handle = tempfile.NamedTemporaryFile(prefix=f"{config.stem}-", suffix=".log", delete=False)
        log_file = Path(log_file_handle.name)
        log_file_handle.close()

    cmd = [
        openvpn_path,
        "--config",
        str(config),
        "--connect-retry-max",
        "1",
        "--connect-retry",
        "3",
        "--log",
        str(log_file),
        "--verb",
        "3",
    ]

    start_time = time.time()
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    status = "timeout"
    details = "Reached timeout before connection could be established."

    try:
        poller = select.poll() if hasattr(select, "poll") else None
        if poller:
            poller.register(process.stdout, select.POLLIN)

        while True:
            remaining = timeout - (time.time() - start_time)
            if remaining <= 0:
                break

            if process.poll() is not None:
                break

            if poller:
                events = poller.poll(int(remaining * 1000))
                if not events:
                    continue
            else:
                ready, _, _ = select.select([process.stdout], [], [], remaining)
                if not ready:
                    continue

            line = process.stdout.readline()
            if not line:
                if process.poll() is not None:
                    break
                continue

            if any(pattern in line for pattern in SUCCESS_PATTERNS):
                status = "success"
                details = "Initialization sequence completed."
                break
            if any(pattern in line for pattern in ERROR_PATTERNS):
                status = "error"
                details = line.strip()
                break

        if status == "timeout" and process.poll() is not None:
            exit_code = process.returncode
            status = "success" if exit_code == 0 else "error"
            details = f"OpenVPN exited with code {exit_code}."

    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

        if process.stdout:
            try:
                process.stdout.close()
            except Exception:
                pass

    # Grab additional context from the log file.
    log_excerpt = _tail_file(log_file, 20)

    if log_dir_path is None and log_file.exists():
        log_file.unlink(missing_ok=True)

    return TestResult(config=config, status=status, details=details, log_excerpt=log_excerpt)


def _tail_file(path: Path, line_count: int) -> List[str]:
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as handle:
            lines = handle.readlines()
    except FileNotFoundError:
        return []
    return [line.rstrip() for line in lines[-line_count:]]


def run_tests(folder: Path, openvpn_path: str, timeout: int, log_dir: Optional[Path]) -> List[TestResult]:
    results: List[TestResult] = []
    for config in iter_ovpn_files(folder):
        print(f"\nTesting {config.name}...")
        try:
            result = launch_openvpn(config, openvpn_path, timeout, log_dir)
        except FileNotFoundError:
            print("  ERROR: openvpn binary was not found. Please install OpenVPN or provide --openvpn-path.")
            break
        except PermissionError:
            print("  ERROR: insufficient permissions to run OpenVPN. Try running as root.")
            break
        except Exception as exc:  # pragma: no cover - defensive programming.
            print(f"  ERROR: unexpected failure: {exc}")
            break
        else:
            status_symbol = "✅" if result.ok else "❌"
            print(f"  {status_symbol} {result.details}")
            results.append(result)
    return results


def summarize(results: Iterable[TestResult]) -> None:
    print("\nSummary:")
    for result in results:
        symbol = "✅" if result.ok else "❌"
        print(f"  {symbol} {result.config.name}: {result.details}")
        if result.log_excerpt:
            indented = textwrap.indent("\n".join(result.log_excerpt), prefix="    ")
            print(indented)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test OpenVPN configurations in a folder.")
    parser.add_argument("folder", type=Path, help="Folder containing .ovpn files to test.")
    parser.add_argument("--openvpn-path", default="openvpn", help="Path to the openvpn binary. Default: openvpn")
    parser.add_argument("--timeout", type=int, default=45, help="Maximum seconds to wait for each test. Default: 45")
    parser.add_argument("--log-dir", type=Path, help="Optional directory to keep log files. If omitted, temporary logs are deleted.")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    folder: Path = args.folder

    if not folder.exists() or not folder.is_dir():
        print(f"ERROR: {folder} is not a directory.")
        return 2

    results = run_tests(folder, args.openvpn_path, args.timeout, args.log_dir)
    if results:
        summarize(results)

    if not results:
        print("No .ovpn files were discovered. Nothing to test.")
        return 1

    if any(not result.ok for result in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
