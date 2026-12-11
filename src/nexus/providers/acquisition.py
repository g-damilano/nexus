"""Explicit synthetic inactive acquisition. No network, activation or credentials."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import struct
from typing import AsyncIterator, Protocol
import zipfile

from .library import ProviderLibrary, _json, safe_component
from .public_data import public_profile


OWNERSHIP = ".nexus-provider-candidate-v1.json"
READY = ".nexus-provider-ready-v1.json"
FAILURE = ".nexus-provider-failure-v1.json"
PROFILE_LIMIT = 128 * 1024
ARCHIVE_LIMIT = 32 * 1024 * 1024
PROFILE_TOTAL = 64 * 1024 * 1024
EXPANDED_LIMIT = 72 * 1024 * 1024
MEMBER_LIMIT = 10003
REASONS = frozenset({
    "cancelled", "authority_changed", "sample_invalid", "release_invalid",
    "archive_limit", "unsafe_member", "unsafe_profile", "readback_failed",
    "workspace_unavailable", "readiness_unconfirmed", "transport_failed",
})


class AcquisitionError(ValueError):
    def __init__(self, reason):
        self.reason = reason if reason in REASONS else "release_invalid"
        super().__init__(self.reason)


def _match(pattern, value, limit):
    return type(value) is str and len(value) <= limit and re.fullmatch(pattern, value) is not None


def _identity(provider, version, digest):
    return (_match(r"[a-z][a-z0-9-]{0,39}", provider, 40)
            and _match(r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}\.[1-9][0-9]*", version, 64)
            and _match(r"[0-9a-f]{64}", digest, 64))


@dataclass(frozen=True)
class SampleEnvelopeV1:
    provider_id: str
    provider_version: str
    manifest_sha256: str
    profile_path: str
    region: str
    filename: str
    profile_sha256: str
    profile_bytes: int

    def __post_init__(self):
        if not (
            _identity(self.provider_id, self.provider_version, self.manifest_sha256)
            and safe_component(self.region, 80) and safe_component(self.filename)
            and self.filename.endswith(".ovpn")
            and self.profile_path == f"openvpn/{self.region}/{self.filename}"
            and _match(r"[0-9a-f]{64}", self.profile_sha256, 64)
            and type(self.profile_bytes) is int and 1 <= self.profile_bytes <= PROFILE_LIMIT
        ):
            raise AcquisitionError("sample_invalid")


@dataclass(frozen=True)
class SingleProviderReleaseV1:
    provider_id: str
    provider_version: str
    manifest_sha256: str
    catalogue_version: str
    archive_sha256: str
    archive_bytes: int
    profile_count: int
    sample: SampleEnvelopeV1

    def __post_init__(self):
        if not (
            _identity(self.provider_id, self.provider_version, self.manifest_sha256)
            and _identity(self.provider_id, self.catalogue_version, self.archive_sha256)
            and type(self.archive_bytes) is int and 1 <= self.archive_bytes <= ARCHIVE_LIMIT
            and type(self.profile_count) is int and 1 <= self.profile_count <= 10000
            and type(self.sample) is SampleEnvelopeV1
            and (self.provider_id, self.provider_version, self.manifest_sha256)
            == (self.sample.provider_id, self.sample.provider_version, self.sample.manifest_sha256)
        ):
            raise AcquisitionError("release_invalid")


class AcquisitionTransport(Protocol):
    def sample_chunks(self, sample: SampleEnvelopeV1, *, attempt_id: str,
                      cancelled: asyncio.Event) -> AsyncIterator[bytes]: ...
    def release_chunks(self, release: SingleProviderReleaseV1, *, attempt_id: str,
                       cancelled: asyncio.Event) -> AsyncIterator[bytes]: ...


@dataclass(frozen=True)
class CandidatePlanV1:
    parent: Path
    candidate_id: str = field(default_factory=lambda: secrets.token_hex(16), init=False)

    def __post_init__(self):
        parent = Path(self.parent)
        if not parent.is_absolute() or ".." in parent.parts:
            raise AcquisitionError("workspace_unavailable")
        object.__setattr__(self, "parent", parent)

    @property
    def destination(self):
        return self.parent / self.candidate_id


def _directory(path):
    for node in (path, *path.parents):
        if node.is_symlink() or getattr(node, "is_junction", lambda: False)():
            raise AcquisitionError("workspace_unavailable")
    if not stat.S_ISDIR(path.lstat().st_mode):
        raise AcquisitionError("workspace_unavailable")


def _read(path, limit):
    return ProviderLibrary(path.parent)._read(path.name, limit)


def _write(path, raw):
    _directory(path.parent)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags, 0o600), "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _json_write(path, value):
    raw = (json.dumps(value, sort_keys=True, allow_nan=False) + "\n").encode()
    if len(raw) > 16 * 1024:
        raise AcquisitionError("workspace_unavailable")
    _write(path, raw)


def _matches_marker(raw, expected):
    actual = _json(raw)
    return (type(actual) is dict and json.dumps(actual, sort_keys=True, allow_nan=False)
            == json.dumps(expected, sort_keys=True, allow_nan=False))


def _ownership(release, candidate_id):
    return {
        "schema": 1, "purpose": "nexus-inactive-provider-candidate",
        "candidate_id": candidate_id, "provider_id": release.provider_id,
        "provider_version": release.provider_version, "manifest_sha256": release.manifest_sha256,
        "archive_sha256": release.archive_sha256, "sample_sha256": release.sample.profile_sha256,
        "state": "incomplete", "applied": False,
    }


def _reader_check(path, release):
    library = ProviderLibrary(path)
    index_raw = library._read("index.json", 64 * 1024)
    index = _json(index_raw)
    if (index.get("library_version") != release.catalogue_version
            or len(index.get("providers", [])) != 1
            or index["providers"][0].get("id") != release.provider_id):
        raise AcquisitionError("release_invalid")
    descriptor = library.descriptor(release.provider_id)
    manifest = descriptor["manifest"]
    if (descriptor["manifest_sha256"] != release.manifest_sha256
            or manifest["version"] != release.provider_version
            or manifest["profile_count"] != release.profile_count):
        raise AcquisitionError("release_invalid")
    expected = {"index.json", "README.md", f"{release.provider_id}/manifest.json"}
    sample_found = False
    profile_total = 0
    for row in manifest["profiles"]:
        raw = library.profile(release.provider_id, row["path"], expected_version=release.provider_version)
        public_profile(raw)
        profile_total += len(raw)
        expected.add(f"{release.provider_id}/{row['path']}")
        if row["path"] == release.sample.profile_path:
            sample_found = (
                row["region"] == release.sample.region and row["filename"] == release.sample.filename
                and row["sha256"] == release.sample.profile_sha256
                and len(raw) == release.sample.profile_bytes
            )
    if not sample_found or profile_total > PROFILE_TOTAL:
        raise AcquisitionError("sample_invalid")
    library._read("README.md", 64 * 1024).decode("utf-8")
    # Refuse extra ordinary files AND directories; never traverse a linked tree.
    directories = {str(Path(name).parent).replace("\\", "/") for name in expected}
    directories |= {str(parent).replace("\\", "/")
                    for name in expected for parent in Path(name).parents if str(parent) != "."}
    seen = set()
    def walk(directory):
        _directory(directory)
        for child in directory.iterdir():
            relative = child.relative_to(path).as_posix()
            if child.is_symlink() or getattr(child, "is_junction", lambda: False)():
                raise AcquisitionError("unsafe_member")
            if child.is_dir():
                if relative not in directories:
                    raise AcquisitionError("unsafe_member")
                walk(child)
            else:
                if relative not in expected:
                    raise AcquisitionError("unsafe_member")
                library._read(relative, 4 * 1024 * 1024)
                seen.add(relative)
    walk(path)
    if seen != expected:
        raise AcquisitionError("release_invalid")
    return descriptor, hashlib.sha256(index_raw).hexdigest()


def _ready(release, candidate_id, index_digest):
    result = _ownership(release, candidate_id)
    result.update({
        "purpose": "nexus-inactive-provider-readiness", "state": "ready",
        "index_sha256": index_digest, "profile_count": release.profile_count,
        "public_data_safety": "passed", "compatibility": "qualification_required",
        "live_verification": "not_run", "verification_scope": "synthetic",
        "profiles_imported": False, "accounts_changed": False, "runtime_applied": False,
    })
    return result


def read_candidate(path, release):
    """Trusted read-only reconciliation; a marker alone never proves readiness."""
    path = Path(path)
    _directory(path)
    if {item.name for item in path.iterdir()} != {OWNERSHIP, READY, "archive.zip.part", "library"}:
        raise AcquisitionError("readback_failed")
    if not _match(r"[0-9a-f]{32}", path.name, 32) or os.path.lexists(path / FAILURE):
        raise AcquisitionError("readback_failed")
    if not _matches_marker(_read(path / OWNERSHIP, 16 * 1024), _ownership(release, path.name)):
        raise AcquisitionError("readback_failed")
    archive = _read(path / "archive.zip.part", ARCHIVE_LIMIT)
    if len(archive) != release.archive_bytes or hashlib.sha256(archive).hexdigest() != release.archive_sha256:
        raise AcquisitionError("readback_failed")
    descriptor, index_digest = _reader_check(path / "library", release)
    if not _matches_marker(_read(path / READY, 16 * 1024), _ready(release, path.name, index_digest)):
        raise AcquisitionError("readback_failed")
    return descriptor


async def _stream(iterator, size, digest, guard, remaining, sink):
    total = 0
    actual = hashlib.sha256()
    if not callable(getattr(iterator, "aclose", None)):
        raise AcquisitionError("transport_failed")
    try:
        while True:
            guard()
            try:
                chunk = await asyncio.wait_for(anext(iterator), timeout=max(0, remaining()))
            except StopAsyncIteration:
                break
            guard()
            if type(chunk) is not bytes or not 1 <= len(chunk) <= 65536:
                raise AcquisitionError("transport_failed")
            total += len(chunk)
            if total > size:
                raise AcquisitionError("archive_limit")
            actual.update(chunk)
            sink(chunk)
        if total != size or actual.hexdigest() != digest:
            raise AcquisitionError("release_invalid")
    finally:
        close_budget = remaining()
        if close_budget <= 0:
            if asyncio.current_task().cancelling():
                raise asyncio.CancelledError
            raise AcquisitionError("transport_failed")
        try:
            await asyncio.wait_for(iterator.aclose(), timeout=close_budget)
        except asyncio.CancelledError:
            raise
        except Exception:
            raise AcquisitionError("transport_failed") from None
    guard()


class InactiveAcquisition:
    """Trusted configuration, no work until the consuming setup invokes a method."""

    def __init__(self, release, transport, candidate_plan, intent):
        if (type(release) is not SingleProviderReleaseV1 or type(candidate_plan) is not CandidatePlanV1
                or intent not in {"synthetic_initial", "configured_update"}
                or not all(callable(getattr(transport, name, None))
                           for name in ("sample_chunks", "release_chunks"))):
            raise AcquisitionError("release_invalid")
        self.release, self.transport, self.plan, self.intent = release, transport, candidate_plan, intent
        self._roots = ()
        self._used = False
        self._workspace = None

    def protect_roots(self, *roots):
        self._roots += tuple(Path(os.path.abspath(root)) for root in roots)

    def _preflight(self):
        if not self._roots or self._used:
            raise AcquisitionError("workspace_unavailable")
        _directory(self.plan.parent)
        parent = self.plan.parent.resolve()
        for root in self._roots:
            for candidate, protected in ((self.plan.parent, root), (parent, root.resolve())):
                if candidate == protected or candidate.is_relative_to(protected) or protected.is_relative_to(candidate):
                    raise AcquisitionError("workspace_unavailable")
        if os.path.lexists(self.plan.destination):
            raise AcquisitionError("workspace_unavailable")

    async def sample(self, *, attempt_id, cancelled, guard, remaining):
        self._preflight()
        raw = bytearray()
        sample = self.release.sample
        await _stream(
            self.transport.sample_chunks(sample, attempt_id=attempt_id, cancelled=cancelled),
            sample.profile_bytes, sample.profile_sha256, guard, remaining, raw.extend,
        )
        try:
            public_profile(bytes(raw))
        except Exception:
            raise AcquisitionError("unsafe_profile") from None
        guard()
        return bytes(raw)

    def _extract(self):
        release = self.release
        destination = self.plan.destination
        root = destination / "library"
        root.mkdir(mode=0o700)
        with zipfile.ZipFile(destination / "archive.zip.part") as archive:
            members = archive.infolist()
            if not 3 <= len(members) <= MEMBER_LIMIT:
                raise AcquisitionError("archive_limit")
            names = {}
            aliases = set()
            for member in members:
                name = member.orig_filename
                parts = name.split("/")
                kind = stat.S_IFMT(member.external_attr >> 16)
                if (not name or "\\" in name or "\0" in name
                        or any(not safe_component(part) for part in parts)
                        or member.is_dir() or member.external_attr & 0x10
                        or kind not in {0, stat.S_IFREG} or member.flag_bits & 1
                        or member.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                        or name.casefold() in aliases):
                    raise AcquisitionError("unsafe_member")
                aliases.add(name.casefold())
                # Cross-check local and central identity/size before bounded reads.
                archive.fp.seek(member.header_offset)
                header = archive.fp.read(30)
                if len(header) != 30:
                    raise AcquisitionError("unsafe_member")
                local = struct.unpack("<4s5H3I2H", header)
                if (local[0] != b"PK\x03\x04" or local[2] != member.flag_bits
                        or local[3] != member.compress_type
                        or (not local[2] & 8 and local[6:9] !=
                            (member.CRC, member.compress_size, member.file_size))):
                    raise AcquisitionError("unsafe_member")
                if local[2] & 8:
                    expected_sizes = (member.CRC, member.compress_size, member.file_size)
                    if any(value not in {0, expected} for value, expected in zip(local[6:9], expected_sizes)):
                        raise AcquisitionError("unsafe_member")
                    descriptor_offset = member.header_offset + 30 + local[9] + local[10] + member.compress_size
                    if descriptor_offset + 12 > archive.start_dir:
                        raise AcquisitionError("unsafe_member")
                    archive.fp.seek(descriptor_offset)
                    prefix = archive.fp.read(4)
                    descriptor = archive.fp.read(12) if prefix == b"PK\x07\x08" else prefix + archive.fp.read(8)
                    if len(descriptor) != 12 or struct.unpack("<3I", descriptor) != expected_sizes:
                        raise AcquisitionError("unsafe_member")
                names[name] = member
            provider = release.provider_id
            metadata = {"index.json": 64 * 1024, "README.md": 64 * 1024,
                        f"{provider}/manifest.json": 4 * 1024 * 1024}
            total = profiles_total = 0
            def extract(name, limit, profile_hash=None):
                nonlocal total, profiles_total
                if name not in names or names[name].file_size > limit:
                    raise AcquisitionError("release_invalid")
                with archive.open(names[name]) as stream:
                    raw = stream.read(limit + 1)
                if len(raw) > limit or len(raw) != names[name].file_size:
                    raise AcquisitionError("archive_limit")
                total += len(raw)
                if total > EXPANDED_LIMIT:
                    raise AcquisitionError("archive_limit")
                if profile_hash is not None:
                    profiles_total += len(raw)
                    if profiles_total > PROFILE_TOTAL:
                        raise AcquisitionError("archive_limit")
                    if hashlib.sha256(raw).hexdigest() != profile_hash:
                        raise AcquisitionError("release_invalid")
                    try:
                        public_profile(raw)
                    except Exception:
                        raise AcquisitionError("unsafe_profile") from None
                path = root / name
                for parent in reversed(path.parents):
                    if parent == root or parent.is_relative_to(root):
                        if not parent.exists():
                            parent.mkdir(mode=0o700)
                        _directory(parent)
                _write(path, raw)
                return raw
            for name, limit in metadata.items():
                raw = extract(name, limit)
                if name == "README.md":
                    raw.decode("utf-8")
            reader = ProviderLibrary(root)
            index = _json(reader._read("index.json", 64 * 1024))
            descriptor = reader.descriptor(provider)
            manifest = descriptor["manifest"]
            if (index["library_version"] != release.catalogue_version
                    or len(index["providers"]) != 1 or index["providers"][0]["id"] != provider
                    or descriptor["manifest_sha256"] != release.manifest_sha256
                    or manifest["version"] != release.provider_version
                    or manifest["profile_count"] != release.profile_count):
                raise AcquisitionError("release_invalid")
            expected = set(metadata) | {f"{provider}/{row['path']}" for row in manifest["profiles"]}
            if set(names) != expected:
                raise AcquisitionError("unsafe_member")
            for row in manifest["profiles"]:
                extract(f"{provider}/{row['path']}", PROFILE_LIMIT, row["sha256"])

    async def download(self, *, attempt_id, cancelled, guard, remaining):
        guard()
        self._preflight()
        self._used = True
        self._workspace = (self.plan.destination, self.release)
        self.plan.destination.mkdir(mode=0o700)
        _json_write(self.plan.destination / OWNERSHIP, _ownership(self.release, self.plan.candidate_id))
        path = self.plan.destination / "archive.zip.part"
        _directory(path.parent)
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                               | getattr(os, "O_BINARY", 0), 0o600), "wb") as stream:
            await _stream(
                self.transport.release_chunks(self.release, attempt_id=attempt_id, cancelled=cancelled),
                self.release.archive_bytes, self.release.archive_sha256, guard, remaining, stream.write,
            )
            stream.flush()
            os.fsync(stream.fileno())
        guard()
        self._extract()
        guard()
        return _reader_check(self.plan.destination / "library", self.release)[0]

    def publish(self, guard):
        guard()
        _, index_digest = _reader_check(self.plan.destination / "library", self.release)
        guard()
        _json_write(self.plan.destination / READY, _ready(self.release, self.plan.candidate_id, index_digest))
        guard()
        return read_candidate(self.plan.destination, self.release)

    def failed(self, reason):
        path, release = self._workspace or (self.plan.destination, self.release)
        # A possibly published ready file is irreversible here, even if partial.
        if os.path.lexists(path / READY):
            return
        try:
            if not _matches_marker(_read(path / OWNERSHIP, 16 * 1024),
                                   _ownership(release, path.name)):
                return
            _json_write(path / FAILURE, {
                "schema": 1, "purpose": "nexus-inactive-provider-failure",
                "candidate_id": path.name,
                "reason": reason if reason in REASONS else "readback_failed", "applied": False,
            })
        except Exception:
            pass  # No failed marker write can make this candidate ready.

    def observe(self):
        path, release = self._workspace or (self.plan.destination, self.release)
        if not os.path.lexists(path):
            return {"state": "absent"}
        try:
            if not _matches_marker(_read(path / OWNERSHIP, 16 * 1024),
                                   _ownership(release, path.name)):
                raise AcquisitionError("readback_failed")
            read_candidate(path, release)
            state = "ready"
        except Exception:
            try:
                owned = _matches_marker(_read(path / OWNERSHIP, 16 * 1024),
                                        _ownership(release, path.name))
            except Exception:
                owned = False
            state = "unconfirmed" if not owned or os.path.lexists(path / READY) else "incomplete"
        return {"candidate_id": path.name, "state": state, "applied": False,
                "provider_id": release.provider_id, "provider_version": release.provider_version,
                "manifest_sha256": release.manifest_sha256}
