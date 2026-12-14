"""Offline critical-state backup and integrity verification; never restores or starts.

Creation runs a fixed pipeline: NT junction-capability gate and disjoint
paths, then the bounded lstat-only source tree gate (root whitelist, exact
ordinary unlinked types, per-file size bounds, recreation-marker absence,
POSIX private owner/mode via lstat only, bounded profile tree) BEFORE any lock
is borrowed, then the mandatory administrator-authentication load. Under the
instance lock lease (``existing_only=True``) the identical gate re-runs and the
canonical ``state_recreation`` snapshot captures the critical bytes; gate
equality proves the tree did not change between preflight and lease. The source
is semantically validated before any destination exists. The destination is
created private (0o700) with permanent startup-blocked ``.recreation-incomplete``
markers in root and payload and a pending ``.backup-incomplete`` marker before
any secret byte; every declared region and ``payload/profiles`` is materialized
even when empty. Completion is declared only through the SAME shared verifier
the public verify uses: first in private pending mode (pending marker present
with canonical bytes), then a source-stability re-check, then POSIX directory
fsyncs (region dirs, profiles root, payload, destination, destination parent —
errors raised, never swallowed), then the shared verifier again in strict mode.
Only the pending marker is removed on success; both recreation markers are
permanent and keep the backup directory blocked from management startup forever.
On any failure the private, blocked destination is retained: there is no
cleanup and no automatic resume. The instance lock is kernel lease metadata:
its bytes are never read or copied and it is never listed in the manifest.
Excluded diagnostic roots (logs, diagnostic history) are type-checked only;
their contents are never read or traversed.

Verification compares the manifest's pinned SHA-256 (supplied externally and
checked before the manifest is parsed) against every payload file, then runs
the same semantic validation pipeline used at creation: UUID identity, Fernet
instance key, canonical snapshot equality, ConfigurationStore snapshot,
mandatory administrator authentication load, and AccountStore snapshot
(managed/unconfigured only, never legacy) with an in-memory rebind of the
recorded credential binding to the canonical payload key path; the raw original
binding must equal the manifest. A successful verification reports consistency
only. It is not restore approval, instance authority approval, and it does not
close any deployment, GUI or live hold.

Canonical locking cannot exclude a privileged external filesystem writer.
Windows receives no power-loss durability claim; POSIX directory fsync errors
are raised, never silently swallowed.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import uuid

from cryptography.fernet import Fernet

from .accounts import AccountStore
from .admin_auth import AdminAuthentication
from .bootstrap import BootstrapError, BootstrapState, _private_permissions, _unlinked, instance_lock, private_write
from .configuration import ConfigurationError, ConfigurationStore, _unique_object
from .profile_library import _component
from .state_recreation import _read, _snapshot as _critical_snapshot

CONTRACT = "nexus.management-backup/1"
PAYLOAD_DIRECTORY = "payload"
RECREATION_MARKER = ".recreation-incomplete"
BACKUP_MARKER = ".backup-incomplete"
MARKER_BYTES = b"incomplete\n"
LOCK_NAME = ".management.lock"
ADMIN_AUTH_NAME = "admin-auth.json"
ADMIN_MARKER_NAME = "admin-password-required"
ADMIN_MARKER_BYTES = b"password-v1\n"

MAX_IDENTITY_BYTES = 128
MAX_KEY_BYTES = 128
MAX_CONFIG_BYTES = 1024 * 1024
MAX_ADMIN_BYTES = 1024 * 1024
MAX_LOCK_BYTES = 128
MAX_MARKER_BYTES = 64
MAX_PROFILE_BYTES = 1024 * 1024
MAX_PROFILES = 128
# Aggregate profile-population ceiling mirroring the canonical recreation
# population (state_recreation: 16 MiB total across at most MAX_PROFILES
# profiles of MAX_PROFILE_BYTES each).
MAX_PROFILE_TOTAL_BYTES = 16 * 1024 * 1024
MAX_MANIFEST_BYTES = 256 * 1024
# Structural file ceiling: the five required payload files plus at most
# MAX_PROFILES profile leaves; creation can never produce more.
MAX_MANIFEST_FILES = 5 + MAX_PROFILES
# Opaque recorded credential bindings are bounded strings or null.
MAX_BINDING_CHARS = 4096

# Declared per-file size cap by payload kind, for the strict manifest oracle.
_FILE_SIZE_LIMITS = {
    "instance-id": MAX_IDENTITY_BYTES,
    "credential.key": MAX_KEY_BYTES,
    "configuration.json": MAX_CONFIG_BYTES,
    ADMIN_AUTH_NAME: MAX_ADMIN_BYTES,
    ADMIN_MARKER_NAME: MAX_MARKER_BYTES,
}

# Whitelisted source roots. Required roots must all exist (administrator
# authentication is mandatory, never optional); explicitly excluded roots are
# never critical state and are skipped without being copied. Anything else is
# rejected rather than silently omitted.
REQUIRED_ROOTS = frozenset({
    "instance-id", "credential.key", "configuration.json", LOCK_NAME, "profiles",
    ADMIN_AUTH_NAME, ADMIN_MARKER_NAME,
})
EXCLUDED_ROOTS = frozenset({"nexus_info.log", "nexus_debug.log", "diagnostic-history"})

_REQUIRED_PAYLOAD_FILES = frozenset({
    "instance-id", "credential.key", "configuration.json",
    ADMIN_AUTH_NAME, ADMIN_MARKER_NAME,
})

FAILURE = "Backup failed; source and any partial destination are retained private and blocked."


class BackupError(ValueError):
    """Fixed-code backup failure; never carries secret material or filesystem detail."""


def _safe(operation):
    """Convert unexpected failures to the fixed BackupError code; never leak."""
    try:
        return operation()
    except BackupError:
        raise
    except (BootstrapError, ConfigurationError, OSError, ValueError, TypeError, UnicodeError):
        raise BackupError(FAILURE) from None


def _nt_link_capability() -> None:
    """Batch A pattern: fail closed on Windows when Path.is_junction is not
    callable, BEFORE any _unlinked link probe. Python 3.11 Windows cannot
    verify junctions; backup must refuse instead of probing blindly."""
    if os.name == "nt" and not callable(getattr(Path, "is_junction", None)):
        raise BackupError(
            "Linked management state paths cannot be verified on this Python; "
            "backup requires Python 3.12 or newer on Windows."
        )


def _require_ordinary(path: Path, maximum: int, *, directory: bool = False) -> None:
    """Bounded canonical shape gate for one file or directory; context-neutral."""
    _unlinked(path)
    try:
        info = path.lstat()
    except OSError:
        raise BackupError("Backup file shape is unsupported.") from None
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise BackupError("Backup file shape is unsupported.")
    if not directory and (info.st_nlink != 1 or not 0 < info.st_size <= maximum):
        raise BackupError("Backup file shape is unsupported.")


def _bounded_entries(directory: Path, maximum: int) -> list:
    """Lazy bounded ``os.scandir`` enumeration.

    Never materializes an unbounded listing: iteration stops and fails closed
    as soon as the entry count exceeds ``maximum``. Callers still apply their
    own shape/identity gates to each returned entry.
    """
    entries = []
    with os.scandir(directory) as stream:
        for entry in stream:
            entries.append(entry)
            if len(entries) > maximum:
                raise BackupError("Backup directory contains too many entries.")
    return entries


def _semantic_validation(root: Path, files: dict, expected_binding, *, rebind: bool) -> None:
    """Canonical semantic validation of the payload bytes rooted at ``root``.

    Shared by creation (source root) and verification (payload root): UUID
    identity, Fernet instance key, mandatory administrator authentication load,
    ConfigurationStore snapshot, and AccountStore snapshot in managed or
    unconfigured state only (legacy account state requires a separate
    migration). Protocol order is fixed: the UUID identity and Fernet key are
    validated first (fixed-code messages), then the canonical ``state_recreation``
    snapshot is compared byte-for-byte with the supplied files (excluding the
    mandatory admin-auth pair), which enforces statically valid profiles and
    casefold-unique payload keys; the raw recorded binding is then compared
    against the manifest BEFORE any section mutation or account validator runs.
    ``rebind=True`` (verification payload) rebinds the recorded binding in memory
    to the canonical key path at ``root`` so _section can classify the payload
    natively; ``rebind=False`` (creation source) keeps the native classification
    fail-closed against any foreign recorded binding. Neither form reads the
    original source path, rewrites the payload, or rewrites the manifest.
    """
    try:
        uuid.UUID(files["instance-id"].decode().strip())
    except (ValueError, UnicodeError):
        raise BackupError("Backup instance identity is invalid.") from None
    try:
        Fernet(files["credential.key"].strip())
    except (ValueError, TypeError):
        raise BackupError("Backup instance key is invalid.") from None
    # Canonical static-valid snapshot of the root, excluding the mandatory
    # admin-auth pair (backup-only additions). Byte-for-byte equality with the
    # supplied files enforces static-valid profiles and casefold-unique keys.
    # Identity is already validated above, so this gate only raises BootstrapError
    # for profile layout/static-validity failures.
    try:
        canonical = _critical_snapshot(BootstrapState(root))
    except BootstrapError:
        raise BackupError("Backup critical-state snapshot is invalid.") from None
    subset = {name: raw for name, raw in files.items()
              if name not in (ADMIN_AUTH_NAME, ADMIN_MARKER_NAME)}
    if canonical != subset:
        raise BackupError("Backup payload does not match the canonical snapshot.")
    AdminAuthentication(root).load()
    store = ConfigurationStore(root / "configuration.json")
    store.snapshot()
    _, document = store._read()
    section = document.get("credentials")
    original_binding = section.get("fernet_key_file") if isinstance(section, dict) else None
    # The raw recorded binding is compared BEFORE any section mutation and
    # BEFORE the account validator is invoked.
    if original_binding != expected_binding:
        raise BackupError("Backup credential binding does not match the manifest.")
    accounts = AccountStore(store, root / "credential.key")
    if rebind and isinstance(section, dict) and "fernet_key_file" in section:
        # In-memory rebind only: _section treats any binding other than the
        # canonical key path at ``root`` as foreign. The rebind lets the
        # managed/unconfigured classification run natively over the payload.
        section["fernet_key_file"] = str(accounts.key_path)
    if accounts._snapshot(files["configuration.json"], document)["state"] not in (
            "managed", "unconfigured"):
        raise BackupError("Legacy account state requires a separate migration.")


def _require_private_source(info: os.stat_result, *, directory: bool = False) -> None:
    """POSIX-only canonical private owner/mode gate for source state.

    Read-only check: the source is never chmod'ed, chown'ed or DACL'd here.
    Windows borrows use current OS access with no invented ownership proof,
    so the gate is a no-op on Windows (the borrow preflight owns the lock's
    canonical shape).
    """
    if os.name == "nt":
        return
    if info.st_uid != os.getuid():
        raise BackupError("Backup source state must be owned by the current user.")
    expected = 0o700 if directory else 0o600
    if stat.S_IMODE(info.st_mode) != expected:
        raise BackupError("Backup source state must use private canonical permissions.")


_SOURCE_FILE_LIMITS = {
    "instance-id": MAX_IDENTITY_BYTES,
    "credential.key": MAX_KEY_BYTES,
    "configuration.json": MAX_CONFIG_BYTES,
    ADMIN_AUTH_NAME: MAX_ADMIN_BYTES,
    ADMIN_MARKER_NAME: MAX_MARKER_BYTES,
    LOCK_NAME: MAX_LOCK_BYTES,
}


def _source_tree_gate(source: Path) -> dict:
    """Bounded lstat-only source tree gate; runs prelease AND under the lease.

    Enforces the bounded root whitelist (the required set plus exactly the
    excluded diagnostic roots), exact ordinary unlinked types, per-file size
    bounds, recreation-marker absence, and POSIX private owner/mode for source
    data and directories. The profile tree is bounded here — at most 128
    regions, at most 128 profiles total, exact components, casefold-unique
    names, at most 1 MiB per profile and 16 MiB aggregate — BEFORE the
    canonical snapshot runs. File bytes are never read here: excluded log
    contents are not captured, diagnostic-history contents are never
    traversed, and lock bytes are never read (the borrow preflight owns the
    lock's canonical shape). The returned signature/layout make a
    prelease/underlease comparison exact.
    """
    _unlinked(source)
    try:
        source_info = os.lstat(source)
    except OSError:
        raise BackupError("Backup source directory is unavailable.") from None
    if not stat.S_ISDIR(source_info.st_mode):
        raise BackupError("Backup source directory is unavailable.")
    _require_private_source(source_info, directory=True)
    if os.path.lexists(source / RECREATION_MARKER):
        raise BackupError("Incomplete state recreation is not a supported backup source.")
    known_roots = REQUIRED_ROOTS | EXCLUDED_ROOTS
    signature: dict[str, str] = {}
    for entry in _bounded_entries(source, len(known_roots) + 1):
        path = Path(entry.path)
        _unlinked(path)
        if entry.name not in known_roots:
            raise BackupError("Unrecognized management state entries are not backed up silently.")
        info = os.lstat(path)
        if entry.name == "diagnostic-history":
            # Excluded directory: type-checked only; contents never traversed.
            if not stat.S_ISDIR(info.st_mode):
                raise BackupError("Backup source tree shape is unsupported.")
            continue
        if entry.name in EXCLUDED_ROOTS:
            # Excluded ordinary log file: type-checked only; bytes never read.
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise BackupError("Backup source tree shape is unsupported.")
            continue
        if entry.name == "profiles":
            if not stat.S_ISDIR(info.st_mode):
                raise BackupError("Backup source tree shape is unsupported.")
            _require_private_source(info, directory=True)
            signature[entry.name] = "dir"
            continue
        maximum = _SOURCE_FILE_LIMITS[entry.name]
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or not 0 < info.st_size <= maximum):
            raise BackupError("Backup source tree shape is unsupported.")
        _require_private_source(info)
        signature[entry.name] = "file"
    if set(signature) != REQUIRED_ROOTS:
        raise BackupError("Backup source is missing required state.")
    # Bounded profile tree (lstat-only) before the canonical snapshot runs.
    regions: list[str] = []
    region_seen: set[str] = set()
    profile_count = 0
    profile_bytes = 0
    profile_seen: set[str] = set()
    for entry in _bounded_entries(source / "profiles", MAX_PROFILES):
        path = Path(entry.path)
        _unlinked(path)
        info = os.lstat(path)
        if (not stat.S_ISDIR(info.st_mode) or not _component(entry.name, 80)
                or entry.name.casefold() in region_seen):
            raise BackupError("Backup profile layout is unsupported.")
        region_seen.add(entry.name.casefold())
        regions.append(entry.name)
        _require_private_source(info, directory=True)
        for leaf in _bounded_entries(path, MAX_PROFILES):
            leaf_path = Path(leaf.path)
            _unlinked(leaf_path)
            leaf_info = os.lstat(leaf_path)
            profile_count += 1
            if (not stat.S_ISREG(leaf_info.st_mode) or leaf_info.st_nlink != 1
                    or not leaf.name.endswith(".ovpn")
                    or not _component(leaf.name[:-5], 123)
                    or not 0 < leaf_info.st_size <= MAX_PROFILE_BYTES
                    or profile_count > MAX_PROFILES
                    or profile_bytes + leaf_info.st_size > MAX_PROFILE_TOTAL_BYTES):
                raise BackupError("Backup profile layout is unsupported or too large.")
            profile_bytes += leaf_info.st_size
            relative = f"profiles/{entry.name}/{leaf.name}".casefold()
            if relative in profile_seen:
                raise BackupError("Backup profile names are ambiguous.")
            profile_seen.add(relative)
    regions.sort()
    return {"root_signature": tuple(sorted(signature.items())),
            "profile_directories": regions}


def _snapshot_source(source: Path) -> dict:
    """Bounded snapshot of the whitelisted source state; lease-holder only.

    The bounded tree gate runs first (lstat-only whitelist/types/required set/
    marker absence/POSIX private shape and bounded profile tree), then the
    canonical ``state_recreation._snapshot`` (static-validity gated, reused
    verbatim) captures the critical file bytes, then the mandatory
    administrator-authentication pair and the raw recorded credential binding
    are captured. The instance lock is kernel lease metadata: its bytes are
    never read, and it is never part of the snapshot or payload. Excluded log
    contents are intentionally not captured.
    """
    gate = _source_tree_gate(source)
    files = _critical_snapshot(BootstrapState(source))
    auth = AdminAuthentication(source)
    _require_ordinary(auth.path, MAX_ADMIN_BYTES)
    _require_ordinary(auth.marker, MAX_MARKER_BYTES)
    files[ADMIN_AUTH_NAME] = _read(auth.path, MAX_ADMIN_BYTES)
    files[ADMIN_MARKER_NAME] = _read(auth.marker, MAX_MARKER_BYTES)
    if files[ADMIN_MARKER_NAME] != ADMIN_MARKER_BYTES:
        raise BackupError("Administrator authentication marker is invalid.")
    store = ConfigurationStore(source / "configuration.json")
    store.snapshot()
    _, document = store._read()
    section = document.get("credentials")
    binding = section.get("fernet_key_file") if isinstance(section, dict) else None
    # Canonical semantic validation of the SOURCE bytes before any destination
    # exists: UUID identity, Fernet instance key, canonical snapshot equality,
    # administrator load, raw binding equality, and managed/unconfigured-only
    # account state (rebind=False keeps native classification fail-closed).
    _semantic_validation(source, files, binding, rebind=False)
    return {"files": files, "profile_directories": gate["profile_directories"],
            "source_key_binding": binding, "root_signature": gate["root_signature"]}


def _manifest(files: dict, profile_directories: list, source_key_binding, instance_id: str) -> bytes:
    manifest = {
        "contract": CONTRACT,
        "instance_id": instance_id,
        "source_key_binding": source_key_binding,
        "profile_directories": profile_directories,
        "files": {
            name: {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
            for name, raw in sorted(files.items())
        },
    }
    try:
        raw = json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False,
                         sort_keys=True).encode("utf-8")
    except (ValueError, TypeError, UnicodeError):
        raise BackupError("Backup manifest could not be serialized safely.") from None
    if len(raw) > MAX_MANIFEST_BYTES:
        raise BackupError("Backup manifest is too large.")
    return raw


def _sync_directory(path: Path) -> None:
    """POSIX directory fsync; errors are raised, never silently swallowed.
    Windows receives no durability claim."""
    if os.name != "nt":
        descriptor = os.open(path, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def _create_backup(source: Path, destination: Path) -> dict:
    _nt_link_capability()
    if ".." in source.parts or ".." in destination.parts:
        raise BackupError("Backup paths must be disjoint and contain no parent traversal.")
    _unlinked(source)
    _unlinked(destination)
    if (source == destination or source.is_relative_to(destination)
            or destination.is_relative_to(source)):
        raise BackupError("Backup paths must be disjoint.")
    if not source.is_dir():
        raise BackupError("Backup source directory is unavailable.")
    if os.path.lexists(destination):
        raise BackupError("Backup destination must not exist.")
    if not destination.parent.is_dir():
        raise BackupError("Backup destination parent must exist.")
    try:
        physical_source = source.resolve(strict=True)
        physical_destination = destination.resolve(strict=False)
        if (physical_source == physical_destination
                or physical_source.is_relative_to(physical_destination)
                or physical_destination.is_relative_to(physical_source)
                or any(os.path.samefile(source, parent)
                       for parent in (destination.parent, *destination.parent.parents))):
            raise BackupError("Backup paths must be physically disjoint.")
    except OSError:
        raise BackupError("Backup paths must be physically disjoint.") from None

    # Canonical, password-first shape preflight before any lock is borrowed:
    # the bounded lstat-only tree gate (whitelist/types/required set/marker
    # absence/POSIX private shape) runs first, then the administrator
    # authentication pair is loaded with the same semantics as normal startup
    # (corrupt admin state never falls back to any bootstrap credential).
    prelease_gate = _source_tree_gate(source)
    AdminAuthentication(source).load()

    with instance_lock(source, existing_only=True):
        # The lease-holder snapshot re-runs the identical bounded gate and
        # captures the canonical bytes; exact gate equality proves the tree
        # shape did not change between the preflight and the lease.
        snapshot = _snapshot_source(source)
        if (snapshot["root_signature"] != prelease_gate["root_signature"]
                or snapshot["profile_directories"] != prelease_gate["profile_directories"]):
            raise BackupError("Backup source changed during copying.")
        files = snapshot["files"]
        manifest_raw = _manifest(files, snapshot["profile_directories"],
                                 snapshot["source_key_binding"],
                                 files["instance-id"].decode().strip())
        digest = hashlib.sha256(manifest_raw).hexdigest()

        destination.mkdir(mode=0o700, exist_ok=False)
        _private_permissions(destination, directory=True)
        payload = destination / PAYLOAD_DIRECTORY
        payload.mkdir(mode=0o700, exist_ok=False)
        _private_permissions(payload, directory=True)
        # Startup-blocked markers precede every secret byte. The recreation
        # markers are permanent: they keep the backup directory blocked from
        # management startup forever; only the backup marker is removed later.
        private_write(destination / RECREATION_MARKER, MARKER_BYTES, create_only=True)
        private_write(payload / RECREATION_MARKER, MARKER_BYTES, create_only=True)
        private_write(destination / BACKUP_MARKER, MARKER_BYTES, create_only=True)
        # payload/profiles and every declared region are always materialized,
        # including when empty, so the layout is complete and verifiable.
        (payload / "profiles").mkdir(mode=0o700, exist_ok=False)
        _private_permissions(payload / "profiles", directory=True)
        for region in snapshot["profile_directories"]:
            path = payload / "profiles" / region
            path.mkdir(mode=0o700, exist_ok=False)
            _private_permissions(path, directory=True)
        for name, raw in sorted(files.items()):
            private_write(payload / name, raw, create_only=True)
        private_write(destination / "manifest.json", manifest_raw, create_only=True)

        # Full validation before the backup is declared complete: the shared
        # verifier runs the identical strict pipeline as the public verify, in
        # private pending mode (pending marker present, both permanent markers
        # required, full tree/hash/semantic comparison). No weaker path.
        restored_manifest = _read(destination / "manifest.json", MAX_MANIFEST_BYTES)
        if restored_manifest != manifest_raw:
            raise BackupError("Backup manifest could not be re-read; destination is retained private and blocked.")
        _verify_backup(destination, digest, allow_pending=True)
        # Final source snapshot comparison: catches any new unknown root, new
        # empty region, or auth/session/config/key change that occurred during
        # the copy. Failure here retains the pending (incomplete) destination.
        if _snapshot_source(source) != snapshot:
            raise BackupError("Backup source changed during copying.")
        # Directory fsyncs precede the pending-marker removal: region dirs,
        # profiles root, payload, destination, and the destination-parent
        # creation entry. POSIX errors propagate, never silently swallowed;
        # Windows receives no power-loss durability claim.
        for directory in (payload / "profiles",
                          *(payload / "profiles" / region
                            for region in snapshot["profile_directories"]),
                          payload, destination, destination.parent):
            _sync_directory(directory)
        # Only the backup marker is removed; both permanent recreation markers
        # stay so the completed backup directory remains startup-blocked.
        (destination / BACKUP_MARKER).unlink()
        # Final completion check: the identical shared verifier in strict
        # public mode (no pending marker, both permanent markers required,
        # full tree/hash/semantic comparison).
        _verify_backup(destination, digest)
    return {"manifest_sha256": digest, "files": len(files),
            "profiles": sum(1 for name in files if name.startswith("profiles/"))}


def _strict_manifest(raw: bytes) -> dict:
    """Strict bounded manifest parse: unique keys, no NaN/Infinity, exact shape."""
    if not 0 < len(raw) <= MAX_MANIFEST_BYTES:
        raise BackupError("Backup manifest is missing or oversized.")

    def reject_constant(_name):
        raise BackupError("Backup manifest is invalid.")

    try:
        manifest = json.loads(raw, object_pairs_hook=_unique_object,
                              parse_constant=reject_constant)
    except BackupError:
        raise
    except (ValueError, UnicodeError):
        raise BackupError("Backup manifest is invalid.") from None
    if (not isinstance(manifest, dict)
            or set(manifest) != {"contract", "instance_id", "source_key_binding",
                                 "profile_directories", "files"}):
        raise BackupError("Backup manifest is invalid.")
    if manifest["contract"] != CONTRACT:
        raise BackupError("Backup manifest is invalid.")
    if not isinstance(manifest["instance_id"], str) or len(manifest["instance_id"]) > MAX_IDENTITY_BYTES:
        raise BackupError("Backup manifest is invalid.")
    try:
        uuid.UUID(manifest["instance_id"].strip())
    except (ValueError, TypeError, AttributeError):
        raise BackupError("Backup manifest is invalid.")
    binding = manifest["source_key_binding"]
    # The opaque recorded credential binding is null or a nonempty string no
    # longer than MAX_BINDING_CHARS; anything else is invalid.
    if binding is not None and (not isinstance(binding, str) or not binding
            or len(binding) > MAX_BINDING_CHARS):
        raise BackupError("Backup manifest is invalid.")
    directories = manifest["profile_directories"]
    if (not isinstance(directories, list) or len(directories) > MAX_PROFILES
            or any(not isinstance(name, str) or not _component(name, 80) for name in directories)
            or len({name.casefold() for name in directories}) != len(directories)):
        raise BackupError("Backup manifest is invalid.")
    files = manifest["files"]
    if (not isinstance(files, dict) or not 5 <= len(files) <= MAX_MANIFEST_FILES):
        raise BackupError("Backup manifest is invalid.")
    # Casefold-unique file keys across the WHOLE manifest: two keys differing
    # only by case are ambiguous and refused (exact duplicates are already
    # refused by the unique-object parser). This runs before any filesystem
    # read, so a casefold duplicate leaf is rejected at the manifest oracle.
    if len({name.casefold() for name in files}) != len(files):
        raise BackupError("Backup manifest is invalid.")
    declared = {name for name in manifest["profile_directories"]}
    profile_total = 0
    for name, record in files.items():
        if (not isinstance(name, str)
                or not isinstance(record, dict) or set(record) != {"sha256", "bytes"}
                or not isinstance(record["sha256"], str) or len(record["sha256"]) != 64
                or any(character not in "0123456789abcdef" for character in record["sha256"])
                or type(record["bytes"]) is not int or record["bytes"] <= 0):
            raise BackupError("Backup manifest is invalid.")
        if name in _REQUIRED_PAYLOAD_FILES:
            if record["bytes"] > _FILE_SIZE_LIMITS[name]:
                raise BackupError("Backup manifest is invalid.")
            continue
        # Only bounded profiles/<region>/<name>.ovpn paths are permitted, and
        # every path must name a declared region with its EXACT name.
        parts = name.split("/", 2) if name.startswith("profiles/") else []
        if (len(parts) != 3 or not _component(parts[1], 80)
                or not parts[2].endswith(".ovpn") or not _component(parts[2][:-5], 123)
                or parts[1] not in declared):
            raise BackupError("Backup manifest is invalid.")
        if record["bytes"] > MAX_PROFILE_BYTES:
            raise BackupError("Backup manifest is invalid.")
        profile_total += record["bytes"]
    if profile_total > MAX_PROFILE_TOTAL_BYTES:
        raise BackupError("Backup manifest is invalid.")
    if not _REQUIRED_PAYLOAD_FILES <= set(files):
        raise BackupError("Backup manifest is invalid.")
    return manifest


def _verify_backup(backup: Path, expected_manifest_sha256: str, *,
                   allow_pending: bool = False) -> dict:
    """Verify a backup. ``allow_pending`` is a PRIVATE keyword: True requires
    the in-progress ``.backup-incomplete`` marker to be present as an exact
    ordinary file with ``MARKER_BYTES`` and allows it; False (the default, and
    the only public behaviour) refuses any backup marker. Both permanent
    recreation markers are always required, and the full tree/hash/semantic
    pipeline is identical for pending and complete backups. The public
    ``verify_backup`` never exposes this option and is always strict."""
    _nt_link_capability()
    _unlinked(backup)
    if not backup.is_dir():
        raise BackupError("Backup directory is unavailable.")
    allowed_roots = {"manifest.json", PAYLOAD_DIRECTORY, RECREATION_MARKER, BACKUP_MARKER}
    marker_present = False
    for entry in _bounded_entries(backup, len(allowed_roots) + 1):
        _unlinked(Path(entry.path))
        if entry.name not in allowed_roots:
            raise BackupError("Backup directory contains unrecognized entries.")
        if entry.name == BACKUP_MARKER:
            marker_present = True
            if not allow_pending:
                raise BackupError("Backup is incomplete; keep it private and blocked.")
            # Pending mode requires the marker to be an exact ordinary file with
            # the canonical incomplete bytes; wrong or malformed is refused.
            _require_ordinary(Path(entry.path), MAX_MARKER_BYTES)
            if _read(Path(entry.path), MAX_MARKER_BYTES) != MARKER_BYTES:
                raise BackupError("Backup incomplete marker is invalid; keep it private and blocked.")
    # Pending mode REQUIRES the in-progress marker; a missing marker means this
    # is not a valid pending backup and is refused.
    if allow_pending and not marker_present:
        raise BackupError("Backup is incomplete; keep it private and blocked.")
    manifest_path = backup / "manifest.json"
    _require_ordinary(manifest_path, MAX_MANIFEST_BYTES)
    manifest_raw = _read(manifest_path, MAX_MANIFEST_BYTES)

    # The external pin must match before the manifest is trusted or parsed.
    if (not isinstance(expected_manifest_sha256, str)
            or len(expected_manifest_sha256) != 64
            or any(character not in "0123456789abcdef" for character in expected_manifest_sha256)
            or hashlib.sha256(manifest_raw).hexdigest() != expected_manifest_sha256):
        raise BackupError("Backup manifest does not match the expected SHA-256.")

    manifest = _strict_manifest(manifest_raw)
    files = manifest["files"]
    payload = backup / PAYLOAD_DIRECTORY
    _require_ordinary(payload, 0, directory=True)
    # Both permanent recreation markers must be present with canonical content:
    # a completed backup never removes them, so a missing or altered marker is
    # an invalid layout, not a completed backup.
    for path in (backup / RECREATION_MARKER, payload / RECREATION_MARKER):
        _require_ordinary(path, MAX_MARKER_BYTES)
        if _read(path, MAX_MARKER_BYTES) != MARKER_BYTES:
            raise BackupError("Backup markers are invalid; keep it private and blocked.")
    expected_profiles = {name for name in files if name.startswith("profiles/")}
    expected_top = set(files) - expected_profiles
    declared = set(manifest["profile_directories"])
    actual: set[str] = set()
    # Bounded, EXACT-name payload enumeration: payload roots are whitelisted,
    # every declared region must be materialized with its exact name, and
    # casefold collisions are refused separately (never a casefold match).
    # The enumeration cap is a generous structural bound (far above any
    # legitimate payload): strays are classified by the whitelist below, and
    # the cap only prevents unbounded iteration over hostile directories.
    payload_bound = MAX_MANIFEST_FILES + 4
    for entry in _bounded_entries(payload, payload_bound):
        _unlinked(Path(entry.path))
        if entry.name == RECREATION_MARKER:
            continue  # Permanent marker, validated above.
        if entry.name == "profiles":
            if not entry.is_dir():
                raise BackupError("Backup payload layout is invalid.")
            found: set[str] = set()
            casefolded: set[str] = set()
            for region in _bounded_entries(Path(entry.path), MAX_PROFILES):
                _unlinked(Path(region.path))
                if (not region.is_dir() or not _component(region.name, 80)
                        or region.name not in declared
                        or region.name.casefold() in casefolded):
                    raise BackupError("Backup payload layout is invalid.")
                casefolded.add(region.name.casefold())
                found.add(region.name)
                for profile in _bounded_entries(Path(region.path), MAX_PROFILES):
                    _unlinked(Path(profile.path))
                    info = os.lstat(profile.path)
                    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                            or not profile.name.endswith(".ovpn")
                            or not _component(profile.name[:-5], 123)):
                        raise BackupError("Backup payload layout is invalid.")
                    relative = f"profiles/{region.name}/{profile.name}"
                    if relative in actual:
                        raise BackupError("Backup payload layout is invalid.")
                    actual.add(relative)
            # Every declared region must be materialized, even when empty.
            if found != declared:
                raise BackupError("Backup payload layout is invalid.")
        elif entry.name not in expected_top or not entry.is_file():
            raise BackupError("Backup payload layout is invalid.")
    # payload/profiles itself must exist even when no region is declared.
    if not (payload / "profiles").is_dir():
        raise BackupError("Backup payload layout is invalid.")
    if actual != expected_profiles:
        raise BackupError("Backup payload layout is invalid.")

    # Bounded byte-exact comparison of every declared payload file.
    restored: dict[str, bytes] = {}
    for name in sorted(files):
        path = payload / name
        _require_ordinary(path, files[name]["bytes"])
        raw = _read(path, files[name]["bytes"])
        if len(raw) != files[name]["bytes"] or hashlib.sha256(raw).hexdigest() != files[name]["sha256"]:
            raise BackupError("Backup payload does not match the manifest.")
        restored[name] = raw
    # The manifest identity must equal the payload identity as UUID VALUES
    # (value-normalized), never as a raw stripped string comparison.
    try:
        manifest_uuid = uuid.UUID(manifest["instance_id"].strip())
        payload_uuid = uuid.UUID(restored["instance-id"].decode().strip())
    except (ValueError, UnicodeError):
        raise BackupError("Backup manifest identity does not match the payload identity.") from None
    if manifest_uuid != payload_uuid:
        raise BackupError("Backup manifest identity does not match the payload identity.")
    # Same semantic pipeline as creation, over the written payload bytes.
    _semantic_validation(payload, restored, manifest["source_key_binding"], rebind=True)
    return {"files": len(files)}


def create_backup(source: Path | str, destination: Path | str) -> dict:
    """Copy stopped canonical state to an absent private destination.

    Returns fixed-code-safe metadata only: manifest SHA-256 digest and bounded
    file/profile counts. Never returns or prints secret material.
    """
    return _safe(lambda: _create_backup(Path(source).absolute(), Path(destination).absolute()))


def verify_backup(backup: Path | str, expected_manifest_sha256: str) -> dict:
    """Verify a backup against an externally pinned manifest SHA-256.

    The pin is checked before the manifest is parsed. A successful result is
    consistency only: not restore, authority or deployment approval.
    """
    return _safe(lambda: _verify_backup(Path(backup).absolute(), expected_manifest_sha256))