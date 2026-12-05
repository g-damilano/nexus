"""Offline critical-state recreation; never overwrites or starts the engine."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import uuid

from cryptography.fernet import Fernet

from .accounts import AccountStore
from .bootstrap import BootstrapError, BootstrapState, _private_permissions, _unlinked, instance_lock, private_write
from .configuration import ConfigurationError, ConfigurationStore
from .profile_library import MAX_PROFILE_BYTES, ProfileLibrary, _component

MARKER = ".recreation-incomplete"
MAX_PROFILES = 128
MAX_TOTAL = 16 * 1024 * 1024


def _read(path: Path, maximum: int) -> bytes:
    _unlinked(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or not 0 < before.st_size <= maximum:
        raise BootstrapError("Recovery requires bounded ordinary unlinked files.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(maximum + 1)
        after = os.fstat(stream.fileno())
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_nlink)
    if identity(before) != identity(opened) or identity(opened) != identity(after) or len(raw) != before.st_size:
        raise BootstrapError("Recovery source changed. Keep management stopped.")
    return raw


def _snapshot(state: BootstrapState) -> dict[str, bytes]:
    files = {
        "instance-id": _read(state.identity_path, 128),
        "credential.key": _read(state.key_path, 128),
        "configuration.json": _read(state.config_path, 1024 * 1024),
    }
    uuid.UUID(files["instance-id"].decode().strip())
    Fernet(files["credential.key"].strip())
    _unlinked(state.profiles_path)
    if not state.profiles_path.is_dir():
        raise BootstrapError("Recovery requires the canonical profile directory.")
    seen = set()
    regions = set()
    count = total = 0
    for index, region in enumerate(state.profiles_path.iterdir()):
        _unlinked(region)
        if (index >= MAX_PROFILES or not region.is_dir() or not _component(region.name, 80)
                or region.name.casefold() in regions):
            raise BootstrapError("Recovery profile layout is unsupported.")
        regions.add(region.name.casefold())
        for path in region.iterdir():
            count += 1
            if (count > MAX_PROFILES or not _component(path.name, 128)
                    or not path.name.endswith(".ovpn") or not _component(path.name[:-5], 123)):
                raise BootstrapError("Recovery profile layout is unsupported or too large.")
            relative = path.relative_to(state.directory).as_posix()
            if relative.casefold() in seen:
                raise BootstrapError("Recovery profile names are ambiguous.")
            seen.add(relative.casefold())
            raw = _read(path, MAX_PROFILE_BYTES)
            total += len(raw)
            if total > MAX_TOTAL:
                raise BootstrapError("Recovery profile population is too large.")
            files[relative] = raw
    records = ProfileLibrary(state.profiles_path, allow_managed_auth=True).snapshot()
    if len(records) != count or any(r["status"] != "static_valid" for r in records):
        raise BootstrapError("Recovery requires self-contained statically valid profiles.")
    return files


def recreate_state(source: Path | str, destination: Path | str) -> BootstrapState:
    """Copy stopped canonical critical state to a new private directory.

    Login capabilities and history are NOT copied. The caller must subsequently
    use instance_lock/prepare_state for normal startup and fresh authentication.
    Partial destinations are retained and startup-blocked; never auto-resumed.
    Canonical locking cannot exclude a privileged external filesystem writer.
    """
    source, destination = Path(source).absolute(), Path(destination).absolute()
    if ".." in source.parts or ".." in destination.parts:
        raise BootstrapError("Recovery paths must be disjoint and contain no parent traversal.")
    _unlinked(source)
    _unlinked(destination)
    if (source == destination or source.is_relative_to(destination)
            or destination.is_relative_to(source)):
        raise BootstrapError("Recovery paths must be disjoint.")
    if not source.is_dir():
        raise BootstrapError("Recovery source directory is unavailable.")
    if destination.exists():
        raise BootstrapError("Recovery destination must not exist.")
    if not destination.parent.is_dir():
        raise BootstrapError("Recovery destination parent must exist.")
    try:
        physical_source = source.resolve(strict=True)
        physical_destination = destination.resolve(strict=False)
        if (physical_source == physical_destination
                or physical_source.is_relative_to(physical_destination)
                or physical_destination.is_relative_to(physical_source)
                or any(os.path.samefile(source, parent)
                       for parent in (destination.parent, *destination.parent.parents))):
            raise BootstrapError("Recovery paths must be physically disjoint.")
        # Do not let a mistyped non-Nexus directory acquire a lock/ACL change.
        probe = BootstrapState(source)
        for path, maximum in ((probe.identity_path, 128), (probe.key_path, 128),
                              (probe.config_path, 1024 * 1024)):
            _unlinked(path)
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= maximum:
                raise BootstrapError("Recovery source is not canonical private state.")
        _unlinked(probe.profiles_path)
        if not probe.profiles_path.is_dir():
            raise BootstrapError("Recovery source is not canonical private state.")
        with instance_lock(source):
            original = BootstrapState(source)
            if os.path.lexists(source / MARKER):
                raise BootstrapError("Incomplete recovery source is not supported.")
            files = _snapshot(original)
            store = ConfigurationStore(original.config_path)
            store.snapshot()
            _, document = store._read()
            accounts = AccountStore(store, original.key_path).snapshot()
            if accounts["state"] not in ("managed", "unconfigured"):
                raise BootstrapError("Legacy account recovery requires a separate migration.")
            section = document.get("credentials")
            rebound = isinstance(section, dict) and "fernet_key_file" in section
            if rebound:
                # _section has already verified the old canonical binding.
                section["fernet_key_file"] = str(destination / "credential.key")
                copied_config = (json.dumps(document, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
            else:
                copied_config = files["configuration.json"]
            if len(copied_config) > 1024 * 1024:
                raise BootstrapError("Recovery configuration is too large.")
            destination.mkdir(mode=0o700, exist_ok=False)
            marker = destination / MARKER
            private_write(marker, b"incomplete\n", create_only=True)
            _private_permissions(destination, directory=True)
            with instance_lock(destination):
                for name, raw in files.items():
                    path = destination / name
                    if name.startswith("profiles/"):
                        for directory in (destination / "profiles", path.parent):
                            directory.mkdir(mode=0o700, exist_ok=True)
                            _private_permissions(directory, directory=True)
                    private_write(path, copied_config if name == "configuration.json" else raw, create_only=True)
                (destination / "profiles").mkdir(mode=0o700, exist_ok=True)
                _private_permissions(destination / "profiles", directory=True)
                recreated = BootstrapState(destination)
                restored = _snapshot(recreated)
                expected = dict(files, **{"configuration.json": copied_config})
                if restored != expected or _snapshot(original) != files:
                    raise BootstrapError("Recovery source or destination changed.")
                new_store = ConfigurationStore(recreated.config_path)
                new_store.snapshot()
                restored_accounts = AccountStore(new_store, recreated.key_path).snapshot()
                if any(restored_accounts[name] != accounts[name]
                       for name in ("state", "accounts", "live_verification")):
                    raise BootstrapError("Recovery account validation failed.")
                marker.unlink()
            return recreated
    except BootstrapError:
        raise
    except (OSError, ValueError, TypeError, ConfigurationError):
        raise BootstrapError("Cannot recreate private state. Retain source and any partial destination.") from None
