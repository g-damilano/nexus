#!/usr/bin/env python3
"""Utility to validate a folder of OpenVPN configuration files.

The script iterates over every ``.ovpn`` file inside the supplied directory
and attempts to establish a connection with ``openvpn``.  Each attempt is
bound by a timeout to avoid hanging indefinitely.  The exit status and
selected log lines are presented in a compact report at the end.

Example usage::

    python ovpn_tester.py /path/to/ovpn/files

Supply ``--auth-user`` and ``--auth-pass`` when testing profiles that rely on
``auth-user-pass`` credentials. The script writes the pair to a temporary file
with restricted permissions and removes it once the OpenVPN process exits. The
summary printed to stdout includes the final 20 lines of OpenVPN's log output
for each profile unless ``--log-dir`` is used to persist the complete logs.

The script assumes that the ``openvpn`` binary is installed locally and that
it is executed with the required privileges (typically ``root``).
"""

from __future__ import annotations

import argparse
import os
import shlex
import queue
import sys
import tempfile
import textwrap
import threading
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Iterable, List, Optional, Tuple, TextIO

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


_KNOWN_HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (
        ("UTCTIME IS TOO SHORT",),
        (
            "The embedded CRL uses a legacy timestamp encoding that OpenSSL 3.x rejects. "
            "The tester will try to re-encode it automatically before retrying."
        ),
    ),
)

_CRL_ERROR_KEYWORDS: tuple[str, ...] = ("UTCTIME IS TOO SHORT",)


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


def launch_openvpn(
    config: Path,
    openvpn_path: str,
    timeout: int,
    log_dir: Optional[Path],
    auth: Optional[Tuple[str, str]],
) -> Tuple[TestResult, List[str]]:
    """Launch openvpn with the provided configuration and collect diagnostics.

    Returns a :class:`TestResult` alongside the complete log lines captured for the
    execution so callers can perform additional pattern analysis (for example,
    CRL remediation heuristics).
    """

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

    credential_file: Optional[Path] = None
    if auth is not None:
        username, password = auth
        credential_handle = tempfile.NamedTemporaryFile(
            prefix=f"{config.stem}-",
            suffix=".auth",
            delete=False,
            mode="w",
        )
        credential_handle.write(f"{username}\n{password}\n")
        credential_handle.flush()
        try:
            os.fsync(credential_handle.fileno())
        except OSError:
            # Some platforms (e.g. certain networked filesystems) do not support fsync.
            pass
        credential_file = Path(credential_handle.name)
        credential_handle.close()
        try:
            credential_file.chmod(0o600)
        except PermissionError:
            # On some platforms chmod is restricted for temporary files; best-effort.
            pass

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

    if credential_file is not None:
        cmd.extend(["--auth-user-pass", str(credential_file)])

    print(f"    Launching command: {_format_command(cmd)}")

    start_time = time.time()
    process: Optional[subprocess.Popen[str]] = None
    reader_thread: Optional[threading.Thread] = None
    line_queue: "queue.Queue[Optional[str]]" = queue.Queue()

    status = "timeout"
    details = "Reached timeout before connection could be established."

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        assert process.stdout is not None  # for type checkers

        def _reader(stream: TextIO) -> None:
            try:
                for line in iter(stream.readline, ""):
                    line_queue.put(line)
            finally:
                line_queue.put(None)

        reader_thread = threading.Thread(target=_reader, args=(process.stdout,), daemon=True)
        reader_thread.start()

        poller = select.poll() if hasattr(select, "poll") else None
        if poller:
            poller.register(process.stdout, select.POLLIN)

        while True:
            remaining = timeout - (time.time() - start_time)
            if remaining <= 0:
                break

            if process.poll() is not None and line_queue.empty():
                break

            line: Optional[str]
            if poller:
                events = poller.poll(int(max(remaining, 0.1) * 1000))
                if not events:
                    continue
                try:
                    line = line_queue.get_nowait()
                except queue.Empty:
                    continue
            else:
                try:
                    line = line_queue.get(timeout=max(0.1, min(1.0, remaining)))
                except queue.Empty:
                    continue

            if line is None:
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
        if process is not None:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()

            if reader_thread is not None:
                reader_thread.join(timeout=1)

            if process.stdout:
                try:
                    process.stdout.close()
                except Exception:
                    pass

        if credential_file is not None:
            credential_file.unlink(missing_ok=True)

    # Grab additional context from the log file.
    log_excerpt, full_log = _read_log(log_file, 20)

    if status == "error":
        details = _augment_error_details(details, log_excerpt)

    if log_dir_path is None and log_file.exists():
        log_file.unlink(missing_ok=True)

    return TestResult(
        config=config,
        status=status,
        details=details,
        log_excerpt=log_excerpt,
    ), full_log


def _read_log(path: Path, line_count: int) -> Tuple[List[str], List[str]]:
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as handle:
            lines = handle.readlines()
    except FileNotFoundError:
        return [], []

    cleaned = [line.rstrip("\r\n") for line in lines]
    excerpt = cleaned[-line_count:]
    return excerpt, cleaned


def _augment_error_details(default_details: str, log_excerpt: List[str]) -> str:
    """Provide more actionable feedback by surfacing the most relevant log line."""

    if not log_excerpt:
        return default_details

    error_keywords = (
        "AUTH_FAILED",
        "TLS ERROR",
        "AUTH",
        "FATAL",
        "ERROR",
        "FAILED",
    )

    chosen_line: Optional[str] = None
    for line in reversed(log_excerpt):
        stripped = line.strip()
        if not stripped:
            continue
        upper = stripped.upper()
        if any(keyword in upper for keyword in error_keywords):
            chosen_line = stripped
            break

    if chosen_line is None:
        chosen_line = log_excerpt[-1].strip()

    if not chosen_line:
        return default_details

    hint = _detect_known_hint(log_excerpt)
    message_parts = [chosen_line]
    if hint and hint not in message_parts:
        message_parts.append(hint)

    combined = " — ".join(part for part in message_parts if part)

    if default_details and default_details not in combined:
        return f"{combined} ({default_details})"
    return combined


def _detect_known_hint(log_excerpt: List[str]) -> Optional[str]:
    """Detect specific failure signatures that benefit from tailored guidance."""

    if not log_excerpt:
        return None

    upper_lines = [line.upper() for line in log_excerpt]
    for keywords, message in _KNOWN_HINTS:
        if all(any(keyword in line for line in upper_lines) for keyword in keywords):
            return message
    return None


def _crl_error_detected(log_lines: Iterable[str]) -> bool:
    """Return True when the log includes a known CRL parsing failure."""

    lines = list(log_lines)
    if not lines:
        return False

    upper_lines = [line.upper() for line in lines]
    return any(keyword in line for keyword in _CRL_ERROR_KEYWORDS for line in upper_lines)


def _attempt_crl_normalization(config: Path) -> Optional[Path]:
    """Generate a sanitized copy of ``config`` with CRL timestamps padded for OpenSSL 3.x."""

    try:
        sanitized_contents = _rewrite_config_with_fixed_crl(config)
    except ImportError:
        print("    Unable to normalise CRL automatically because the 'cryptography' package is not installed.")
        return None
    except ValueError as exc:
        print(f"    Unable to normalise CRL automatically: {exc}")
        return None

    if sanitized_contents is None:
        return None

    handle = tempfile.NamedTemporaryFile(prefix=f"{config.stem}-", suffix="-crlfix.ovpn", delete=False, mode="w", encoding="utf-8")
    with handle:
        handle.write(sanitized_contents)

    return Path(handle.name)


def _rewrite_config_with_fixed_crl(config: Path) -> Optional[str]:
    original_text = config.read_text(encoding="utf-8")
    lines = original_text.splitlines()

    for index, line in enumerate(lines):
        if line.strip().lower() == "<crl-verify>":
            indent = line[: len(line) - len(line.lstrip())]
            close_index = _find_closing_tag(lines, index + 1)
            if close_index is None:
                raise ValueError("inline <crl-verify> block is missing a closing tag")

            body_lines = [lines[i].strip() for i in range(index + 1, close_index) if lines[i].strip()]
            if not body_lines:
                raise ValueError("inline <crl-verify> block does not contain a CRL")

            normalised_lines = _normalise_crl_body(body_lines)
            if normalised_lines is None:
                return None

            updated_lines = (
                lines[: index + 1]
                + [f"{indent}{entry}" for entry in normalised_lines]
                + lines[close_index:]
            )

            rewritten = "\n".join(updated_lines)
            if original_text.endswith("\n"):
                rewritten += "\n"
            return rewritten

    raise ValueError("configuration does not contain an inline <crl-verify> block to normalise")


def _find_closing_tag(lines: List[str], start_index: int) -> Optional[int]:
    for position in range(start_index, len(lines)):
        if lines[position].strip().lower() == "</crl-verify>":
            return position
    return None


def _normalise_crl_body(body_lines: List[str]) -> Optional[List[str]]:
    pem_lines = [line.strip() for line in body_lines if line.strip()]
    if not pem_lines:
        raise ValueError("inline crl-verify block does not contain a CRL body")

    header = pem_lines[0]
    footer = pem_lines[-1]
    if not header.startswith("-----BEGIN") or not footer.startswith("-----END"):
        raise ValueError("inline crl-verify block does not contain a PEM encoded CRL")

    pem_text = "\n".join(pem_lines) + "\n"

    reencoded_pem = _reencode_crl(pem_text)
    original_normalised = pem_text.strip()
    new_normalised = reencoded_pem.strip()

    if new_normalised == original_normalised:
        return None

    normalised_lines = [line.strip() for line in reencoded_pem.strip().splitlines()]
    print("    Re-encoded CRL contents:")
    for entry in normalised_lines:
        print(f"      {entry}")

    return normalised_lines


def _reencode_crl(pem_text: str) -> str:
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import serialization
    except ImportError as exc:  # pragma: no cover - exercised in production environments only
        raise ImportError(str(exc))

    try:
        crl = x509.load_pem_x509_crl(pem_text.encode("ascii"))
    except ValueError as exc:
        raise ValueError(f"unable to parse CRL: {exc}")

    reencoded = crl.public_bytes(serialization.Encoding.PEM)
    return reencoded.decode("ascii")


def _format_command(parts: List[str]) -> str:
    return " ".join(shlex.quote(part) for part in parts)
def run_tests(
    folder: Path,
    openvpn_path: str,
    timeout: int,
    log_dir: Optional[Path],
    auth: Optional[Tuple[str, str]],
) -> Tuple[List[TestResult], bool, bool]:
    results: List[TestResult] = []
    found_any = False
    aborted = False
    cleanup_paths: List[Path] = []

    try:
        for config in iter_ovpn_files(folder):
            found_any = True
            print(f"\nTesting {config.name}...")
            try:
                result, full_log = launch_openvpn(config, openvpn_path, timeout, log_dir, auth)
            except FileNotFoundError:
                print("  ERROR: openvpn binary was not found. Please install OpenVPN or provide --openvpn-path.")
                aborted = True
                break
            except PermissionError:
                print("  ERROR: insufficient permissions to run OpenVPN. Try running as root.")
                aborted = True
                break
            except Exception as exc:  # pragma: no cover - defensive programming.
                print(f"  ERROR: unexpected failure: {exc}")
                aborted = True
                break

            remediation_used = False
            crl_error_detected = False
            if not result.ok:
                crl_error_detected = _crl_error_detected(full_log if full_log else result.log_excerpt)

            if not result.ok and crl_error_detected:
                patched_config = _attempt_crl_normalization(config)
                if patched_config is not None:
                    cleanup_paths.append(patched_config)
                    remediation_used = True
                    print("  ⚙️  Detected legacy CRL encoding. Normalizing certificate revocation list and retrying...")
                    try:
                        retry_result, retry_full_log = launch_openvpn(
                            patched_config, openvpn_path, timeout, log_dir, auth
                        )
                    except Exception as exc:  # pragma: no cover - defensive programming.
                        print(f"  ERROR: remediation retry failed to launch: {exc}")
                        aborted = True
                        break
                    else:
                        result = replace(retry_result, config=config)
                        full_log = retry_full_log
                        if result.ok:
                            result = replace(
                                result,
                                details=f"{result.details} (after CRL normalization)",
                            )
                else:
                    print("  ℹ️  Detected legacy CRL encoding but no inline CRL block could be adjusted automatically.")

            status_symbol = "✅" if result.ok else "❌"
            print(f"  {status_symbol} {result.details}")
            if remediation_used and result.ok:
                print("    Remediation successful: sanitized CRL allowed the connection to complete.")
            if not result.ok and result.log_excerpt:
                print("    Last log lines:")
                for line in result.log_excerpt[-8:]:
                    print(f"      {line}")
            elif remediation_used and not result.ok:
                print("    Remediation attempt was unsuccessful. Inspect the log lines above for details.")

            results.append(result)
    finally:
        for path in cleanup_paths:
            path.unlink(missing_ok=True)

    return results, found_any, aborted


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
    parser.add_argument("--auth-user", help="Username for profiles that require auth-user-pass.")
    parser.add_argument("--auth-pass", help="Password for profiles that require auth-user-pass.")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    folder: Path = args.folder

    if not folder.exists() or not folder.is_dir():
        print(f"ERROR: {folder} is not a directory.")
        return 2

    auth: Optional[Tuple[str, str]] = None
    if args.auth_user is not None or args.auth_pass is not None:
        if args.auth_user is None or args.auth_pass is None:
            print("ERROR: --auth-user and --auth-pass must be provided together.")
            return 2
        auth = (args.auth_user, args.auth_pass)

    results, found_any, aborted = run_tests(folder, args.openvpn_path, args.timeout, args.log_dir, auth)
    if results:
        summarize(results)

    if not found_any:
        print("No .ovpn files were discovered. Nothing to test.")
        return 1

    if aborted:
        print("\nTesting stopped early because the previous error prevented continuing.")

    if aborted and not results:
        return 1

    if any(not result.ok for result in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
