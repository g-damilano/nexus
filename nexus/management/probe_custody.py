"""Private crash-custody metadata. Never credentials, configuration or proofs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import secrets
import stat

from .bootstrap import _unlinked, private_write


class CustodyError(ValueError):
    pass


def root_file(info, maximum):
    if (info.st_uid != 0 or info.st_mode & 0o077 or not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1 or info.st_size > maximum):
        raise CustodyError("probe_custody_file_rejected")


def root_directory(path, *, missing=False):
    """Reject unsafe storage; never repair or follow an operator's linked paths."""
    path = Path(path).absolute()
    _unlinked(path)
    for parent in path.parents:
        info = parent.stat()
        if info.st_uid != 0 or info.st_mode & 0o022 or not stat.S_ISDIR(info.st_mode):
            raise CustodyError("probe_custody_parent_rejected")
    if missing and not path.exists():
        return
    info = path.stat()
    if info.st_uid != 0 or info.st_mode & 0o077 or not stat.S_ISDIR(info.st_mode):
        raise CustodyError("probe_custody_directory_rejected")


class CustodyJournal:
    """Caller holds the existing instance_lock for this private helper directory."""
    MAX_BYTES = 512 * 1024

    def __init__(self, directory):
        self.directory = Path(directory).absolute()
        self.path = self.directory / "probe-custody.json"

    def load(self):
        root_directory(self.directory)
        _unlinked(self.path)
        try:
            info = self.path.stat()
        except FileNotFoundError:
            # Existing generation directories without metadata are not a fresh
            # installation and cannot be silently adopted.
            if any(p.name != ".management.lock" for p in self.directory.iterdir()):
                raise CustodyError("probe_custody_metadata_missing")
            return None
        root_file(info, self.MAX_BYTES)
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(self.path, flags), "rb") as stream:
            if not os.path.samestat(info, os.fstat(stream.fileno())):
                raise CustodyError("probe_custody_file_changed")
            raw = stream.read(self.MAX_BYTES + 1)
        if len(raw) > self.MAX_BYTES:
            raise CustodyError("probe_custody_file_rejected")
        def pairs(items):
            result = {}
            for key, value in items:
                if key in result:
                    raise CustodyError("probe_custody_record_rejected")
                result[key] = value
            return result
        def constant(value):
            raise CustodyError("probe_custody_record_rejected")
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)

    def save(self, value):
        root_directory(self.directory)
        _unlinked(self.path)
        raw = json.dumps(value, allow_nan=False, separators=(",", ":")).encode()
        if len(raw) > self.MAX_BYTES:
            raise CustodyError("probe_custody_record_too_large")
        temporary = self.directory / (".custody-" + secrets.token_hex(16))
        try:
            private_write(temporary, raw, create_only=True)
            os.replace(temporary, self.path)
            # File bytes AND directory entry must reach durable storage before
            # driver invocation/cleanup acknowledgement. Windows replay is not
            # evidence of POSIX ownership or directory-fsync support.
            if os.name != "nt":
                descriptor = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
        finally:
            temporary.unlink(missing_ok=True)
