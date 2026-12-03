"""Opt-in, read-only static prequalification of registry profiles.

This deliberately accepts only a small OpenVPN client subset. ``static_valid``
means that subset passed the checks below, NOT OpenVPN/crypto compatibility,
credential availability, tunnel establishment, DNS or traffic verification.
Inline certificate/key data is opaque and is never returned or logged. Credential
files are never opened; trusted opt-in permits bare managed-account syntax only.
No cached live evidence
is accepted. Reinspect before use; this is not an execution sandbox or protection
against a privileged actor concurrently replacing the library.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shlex
import stat
from typing import Iterable, Literal

from .vpn_registry import EndpointInfo, VPNRegistry


@dataclass(frozen=True, slots=True)
class DependencyFingerprint:
    relative_path: str
    sha256: str


@dataclass(frozen=True, slots=True)
class ProfileQualification:
    endpoint_id: str
    region: str
    status: Literal["static_valid", "blocked", "missing"]
    profile_sha256: str | None
    evidence_sha256: str
    dependencies: tuple[DependencyFingerprint, ...]
    reasons: tuple[str, ...]
    checked_at: datetime
    connectivity: Literal["unverified"] = "unverified"
    credential_requirement: Literal["none", "managed_account"] = "none"


class _Blocked(Exception):
    """Contains a fixed reason code only, never input or exception text."""


_INLINE = {"ca", "cert", "key", "tls-auth", "tls-crypt"}
_FILES = _INLINE | {"crl-verify"}
_FLAGS = {
    "client", "nobind", "persist-key", "persist-tun", "remote-random",
    "auth-nocache", "pull", "route-nopull", "mute-replay-warnings",
}
_TOKENS = {
    "cipher", "auth", "data-ciphers", "data-ciphers-fallback",
}
_NUMBERS = {"port", "verb", "mute", "tun-mtu", "mssfix", "reneg-sec"}
_DANGEROUS = {
    "up", "down", "route-up", "route-pre-down", "ipchange", "plugin",
    "script-security", "auth-user-pass-verify", "tls-verify", "client-connect",
    "client-disconnect", "learn-address", "config", "include", "cd", "chroot",
    "daemon", "log", "log-append", "status", "writepid", "setenv", "setenv-safe",
}
_TOKEN = re.compile(r"[A-Za-z0-9_.:+-]+\Z")
_POLICY = "nexus-static-profile-v1"
_MANAGED_AUTH_POLICY = "nexus-static-profile-managed-auth-v1"


class ProfileInventory:
    """Inspect existing registry endpoints without refreshing/mutating the registry.

    Paths must stay within ``registry.regions_dir``; all symlinks/junctions,
    absolute dependency paths and parent traversal are rejected. Each regular
    profile/dependency read is bounded. Evidence includes policy, limit, profile
    and dependency content hashes, not just mtimes. No profile contents escape.
    """

    def __init__(
        self, registry: VPNRegistry, *, max_file_bytes: int = 1024 * 1024,
        allow_managed_auth: bool = False,
    ):
        if type(allow_managed_auth) is not bool:
            raise TypeError("allow_managed_auth must be a boolean")
        if isinstance(max_file_bytes, bool) or not isinstance(max_file_bytes, int):
            raise TypeError("max_file_bytes must be an integer")
        if max_file_bytes <= 0:
            raise ValueError("max_file_bytes must be positive")
        self.registry = registry
        self.max_file_bytes = max_file_bytes
        self.allow_managed_auth = allow_managed_auth
        self._root = registry.regions_dir.absolute()

    def snapshot(
        self, previous: Iterable[ProfileQualification] = (),
    ) -> tuple[ProfileQualification, ...]:
        """Return deterministic inventory; retain removed IDs supplied by caller.

        The caller owns registry refresh and prior snapshots. Missing registry IDs
        are not silently dropped, nor rediscovered under invented identities.
        """
        records = {
            endpoint.endpoint_id: self.inspect(endpoint)
            for endpoint in self.registry.get_endpoints("*", ordered=False)
        }
        for old in previous:
            if old.endpoint_id not in records:
                records[old.endpoint_id] = self._result(
                    old.endpoint_id, old.region, "missing", None, (), ("endpoint_missing",),
                )
        return tuple(records[key] for key in sorted(records))

    def is_current(self, previous: ProfileQualification) -> bool:
        """Re-read dependencies; only still-valid, matching static evidence passes."""
        selected = self.registry.resolve_selected_endpoints([previous.endpoint_id])
        if not selected.endpoints:
            return False
        current = self.inspect(selected.endpoints[0])
        return (
            current.status == previous.status == "static_valid"
            and current.evidence_sha256 == previous.evidence_sha256
        )

    def inspect(self, endpoint: EndpointInfo) -> ProfileQualification:
        digest = None
        credential_requirement = "none"
        dependencies: list[DependencyFingerprint] = []
        try:
            data = self._read(endpoint.ovpn_path)
            digest = sha256(data).hexdigest()
            credential_requirement = self._parse(data, endpoint.ovpn_path, dependencies)
        except FileNotFoundError:
            status, reasons = "missing", ("profile_missing",)
        except _Blocked as exc:
            status, reasons = "blocked", (str(exc),)
        except (OSError, RuntimeError, ValueError):
            status, reasons = "blocked", ("profile_unreadable",)
        else:
            status, reasons = "static_valid", ()
        return self._result(
            endpoint.endpoint_id, endpoint.region, status, digest,
            tuple(sorted(set(dependencies), key=lambda dep: dep.relative_path)), reasons,
            credential_requirement,
        )

    def _result(
        self, endpoint_id, region, status, digest, dependencies, reasons,
        credential_requirement="none",
    ):
        policy = _MANAGED_AUTH_POLICY if credential_requirement == "managed_account" else _POLICY
        evidence = json.dumps(
            [policy, self.max_file_bytes, endpoint_id, region, status, digest,
             [(dep.relative_path, dep.sha256) for dep in dependencies], reasons],
            separators=(",", ":"), ensure_ascii=True,
        ).encode("ascii")
        return ProfileQualification(
            endpoint_id, region, status, digest, sha256(evidence).hexdigest(),
            dependencies, reasons, datetime.now(timezone.utc),
            credential_requirement=credential_requirement,
        )

    def _read(self, path: Path) -> bytes:
        path = path.absolute()
        try:
            relative = path.relative_to(self._root)
        except ValueError:
            raise _Blocked("path_outside_library") from None
        if ".." in relative.parts:
            raise _Blocked("path_escape")
        current = self._root
        for part in ("", *relative.parts):
            current = current / part
            if current.is_symlink() or (
                hasattr(current, "is_junction") and current.is_junction()
            ):
                raise _Blocked("linked_path")
        if not path.resolve().is_relative_to(self._root.resolve()):
            raise _Blocked("path_outside_library")
        before = path.stat()
        if not stat.S_ISREG(before.st_mode):
            raise _Blocked("not_regular_file")
        if before.st_size > self.max_file_bytes:
            raise _Blocked("file_too_large")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
                raise _Blocked("file_changed_during_read")
            data = stream.read(self.max_file_bytes + 1)
            after = os.fstat(stream.fileno())
        if len(data) > self.max_file_bytes:
            raise _Blocked("file_too_large")
        if (
            (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns)
            != (after.st_size, after.st_mtime_ns, after.st_ctime_ns)
            or not os.path.samestat(after, path.stat())
        ):
            raise _Blocked("file_changed_during_read")
        return data

    def _dependency(self, profile: Path, name: str) -> DependencyFingerprint:
        # Reject Windows drive/UNC/ADS syntax even on a POSIX host.
        if (
            not name or "\\" in name or ":" in name
            or Path(name).is_absolute() or PureWindowsPath(name).anchor
            or ".." in Path(name).parts
            or not re.fullmatch(r"[A-Za-z0-9_. /-]+", name)
        ):
            raise _Blocked("unsafe_dependency_path")
        path = profile.parent / name
        try:
            data = self._read(path)
        except FileNotFoundError:
            raise _Blocked("dependency_missing") from None
        except OSError:
            raise _Blocked("dependency_unreadable") from None
        if not data.strip():
            raise _Blocked("dependency_empty")
        return DependencyFingerprint(
            path.absolute().relative_to(self._root).as_posix(), sha256(data).hexdigest(),
        )

    def _parse(
        self, data: bytes, profile: Path, dependencies: list,
    ) -> Literal["none", "managed_account"]:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise _Blocked("unsupported_encoding") from None
        if any(ord(char) < 32 and char not in "\t\r\n" for char in text):
            raise _Blocked("unsupported_control_character")
        block = None
        block_has_data = False
        seen: set[str] = set()
        for raw in text.split("\n"):
            line = raw.strip()
            if block is not None:
                if line == f"</{block}>":
                    if not block_has_data:
                        raise _Blocked("empty_inline_block")
                    block = None
                elif line.startswith("<"):
                    raise _Blocked("unsupported_inline_syntax")
                else:
                    block_has_data |= bool(line)
                continue
            if not line or line.startswith(("#", ";")):
                continue
            if not raw.isascii():
                raise _Blocked("unsupported_directive_encoding")
            if line.startswith("<"):
                name = line[1:-1] if line.endswith(">") else ""
                if name not in _INLINE or name in seen:
                    raise _Blocked("unsupported_inline_syntax")
                seen.add(name)
                block, block_has_data = name, False
                continue
            # OpenVPN and shlex differ on escapes/continuations. Do not guess.
            if "\\" in line:
                raise _Blocked("unsupported_escape_syntax")
            try:
                tokens = shlex.split(line, comments=False, posix=True)
            except ValueError:
                raise _Blocked("unsupported_quoting") from None
            option, *args = tokens
            if option.startswith("--"):
                option = option[2:]
            if option in _DANGEROUS or option.startswith("management"):
                raise _Blocked("unsafe_directive")
            if option in {"auth-user-pass", "askpass"}:
                if not self.allow_managed_auth or option != "auth-user-pass" or args:
                    raise _Blocked("credential_prerequisite_unverified")
                if option in seen:
                    raise _Blocked("duplicate_credential_directive")
                # Continue parsing: managed syntax cannot bypass later safety checks.
            elif option in _FILES:
                count_ok = len(args) == 1 or (
                    option == "tls-auth" and len(args) == 2 and args[1] in {"0", "1"}
                )
                if not count_ok or option in seen:
                    raise _Blocked("unsupported_dependency_syntax")
                dependencies.append(self._dependency(profile, args[0]))
            elif option in _FLAGS:
                if args:
                    raise _Blocked("unsupported_arguments")
            elif option == "dev":
                if args not in (["tun"], ["tap"]):
                    raise _Blocked("unsupported_device")
            elif option == "proto":
                if len(args) != 1 or args[0] not in {
                    "udp", "udp4", "udp6", "tcp-client", "tcp4-client", "tcp6-client",
                }:
                    raise _Blocked("unsupported_protocol")
            elif option == "remote":
                if (
                    not 1 <= len(args) <= 3 or not _TOKEN.fullmatch(args[0])
                    or (len(args) > 1 and not self._port(args[1]))
                    or (len(args) == 3 and args[2] not in {"udp", "udp4", "udp6", "tcp-client"})
                ):
                    raise _Blocked("unsupported_remote")
            elif option in _TOKENS:
                if len(args) != 1 or not _TOKEN.fullmatch(args[0]):
                    raise _Blocked("unsupported_arguments")
            elif option in _NUMBERS:
                if (
                    len(args) != 1 or not args[0].isascii() or not args[0].isdigit()
                    or len(args[0]) > 10 or int(args[0]) > 2147483647
                ):
                    raise _Blocked("unsupported_arguments")
                if option == "port" and not self._port(args[0]):
                    raise _Blocked("unsupported_arguments")
                if option == "verb" and int(args[0]) > 11:
                    raise _Blocked("unsupported_arguments")
            elif option in {"tls-version-min", "tls-version-max"}:
                if len(args) != 1 or args[0] not in {"1.0", "1.1", "1.2", "1.3"}:
                    raise _Blocked("unsupported_arguments")
            elif option == "resolv-retry":
                if len(args) != 1 or not (
                    args[0] == "infinite" or (args[0].isascii() and args[0].isdigit())
                ):
                    raise _Blocked("unsupported_arguments")
            elif option == "remote-cert-tls":
                if args != ["server"]:
                    raise _Blocked("unsupported_arguments")
            elif option == "key-direction":
                if args not in (["0"], ["1"]):
                    raise _Blocked("unsupported_arguments")
            else:
                raise _Blocked("unsupported_directive")
            seen.add(option)
        if block is not None:
            raise _Blocked("unterminated_inline_block")
        if not {"client", "dev", "remote", "ca"} <= seen:
            raise _Blocked("required_client_directive_missing")
        if ("cert" in seen) != ("key" in seen):
            raise _Blocked("certificate_key_pair_incomplete")
        return "managed_account" if "auth-user-pass" in seen else "none"

    @staticmethod
    def _port(value: str) -> bool:
        return value.isascii() and value.isdigit() and len(value) <= 5 and 1 <= int(value) <= 65535
