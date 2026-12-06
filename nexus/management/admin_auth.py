"""Single-administrator password and revocable persistent device sessions."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import secrets
import stat
import sys
import time

from .bootstrap import BootstrapError, _private_permissions, _unlinked, instance_lock

SESSION_SECONDS = 8 * 60 * 60
REMEMBER_SECONDS = 30 * 24 * 60 * 60
MAX_SESSIONS = 64
MAX_BYTES = 1024 * 1024


def _password(value):
    if (not isinstance(value, str) or not 8 <= len(value) <= 256
            or any(character in value for character in "\r\n\0")):
        raise BootstrapError("Use an administrator password of 8–256 characters, without line breaks.")
    return value.encode("utf-8")


def _hash(password, salt):
    return hashlib.scrypt(password, salt=salt, n=32768, r=8, p=1,
                          maxmem=64 * 1024 * 1024, dklen=32).hex()


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError()
        result[key] = value
    return result


class AdminAuthentication:
    def __init__(self, directory):
        self.path = Path(directory) / "admin-auth.json"
        self.marker = Path(directory) / "admin-password-required"

    @property
    def configured(self):
        return os.path.lexists(self.path) or os.path.lexists(self.marker)

    @staticmethod
    def _ordinary(path):
        _unlinked(path)
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or (os.name != "nt" and
                    (info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600))):
            raise ValueError()
        return info

    def load(self):
        """Malformed/missing configured auth never permits bootstrap fallback."""
        try:
            self._ordinary(self.marker)
            if self.marker.read_bytes() != b"password-v1\n":
                raise ValueError()
            info = self._ordinary(self.path)
            if not 0 < info.st_size <= MAX_BYTES:
                raise ValueError()
            value = json.loads(self.path.read_bytes(), object_pairs_hook=_pairs)
            if (set(value) != {"version", "password", "sessions"}
                    or type(value["version"]) is not int or value["version"] != 1
                    or set(value["password"]) != {"algorithm", "salt", "hash"}
                    or value["password"]["algorithm"] != "scrypt-32768-8-1"
                    or len(bytes.fromhex(value["password"]["salt"])) != 16
                    or len(bytes.fromhex(value["password"]["hash"])) != 32
                    or not isinstance(value["sessions"], dict)
                    or len(value["sessions"]) > MAX_SESSIONS):
                raise ValueError()
            for key, session in value["sessions"].items():
                if (len(bytes.fromhex(key)) != 32
                        or set(session) != {"expires", "csrf"}
                        or type(session["expires"]) not in (int, float)
                        or not math.isfinite(session["expires"])
                        or not isinstance(session["csrf"], str)
                        or len(session["csrf"]) != 43):
                    raise ValueError()
            return value
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            raise BootstrapError("Administrator authentication state is unavailable. Use local administrator recovery.") from None

    def _write(self, path, raw):
        _unlinked(path)
        if os.path.lexists(path):
            self._ordinary(path)
        temporary = path.with_name(path.name + "." + secrets.token_hex(12) + ".pending")
        owned = False
        try:
            descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                                 | getattr(os, "O_BINARY", 0), 0o600)
            owned = True
            with os.fdopen(descriptor, "wb") as stream:
                _private_permissions(temporary)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(path)
            if os.name != "nt":
                descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
        finally:
            if owned:
                temporary.unlink(missing_ok=True)

    def save(self, value):
        self._write(self.path, json.dumps(value, allow_nan=False).encode())

    @staticmethod
    def prepare_password(password):
        salt = secrets.token_bytes(16)
        encoded = _hash(_password(password), salt)
        return {"algorithm": "scrypt-32768-8-1", "salt": salt.hex(), "hash": encoded}

    def _commit_password(self, record, *, create_only=False):
        if create_only and self.configured:
            raise BootstrapError("An administrator already exists.")
        # Persist the no-downgrade decision first, even if credential writing fails.
        self._write(self.marker, b"password-v1\n")
        self.save({"version": 1, "password": record, "sessions": {}})
        # Once password access is configured, bootstrap tokens cannot log in.
        for name in ("bootstrap-token", "bootstrap-auth.json"):
            path = self.path.with_name(name)
            _unlinked(path)
            path.unlink(missing_ok=True)

    def set_password(self, password, *, create_only=False):
        self._commit_password(self.prepare_password(password), create_only=create_only)

    def verify(self, password):
        value = self.load()["password"]
        try:
            encoded = _password(password)
        except BootstrapError:
            return False
        return hmac.compare_digest(_hash(encoded, bytes.fromhex(value["salt"])), value["hash"])

    def issue(self, remember=False, *, now=None):
        now = time.time() if now is None else now
        value = self.load()
        sessions = {key: row for key, row in value["sessions"].items() if row["expires"] > now}
        if len(sessions) >= MAX_SESSIONS:
            raise BootstrapError("Too many signed-in devices. Sign out other devices or use local recovery.")
        raw, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        sessions[hashlib.sha256(raw.encode()).hexdigest()] = {
            "expires": now + (REMEMBER_SECONDS if remember else SESSION_SECONDS), "csrf": csrf}
        value["sessions"] = sessions
        self.save(value)
        return raw, csrf

    def session(self, raw, *, now=None):
        row = self.load()["sessions"].get(hashlib.sha256(raw.encode()).hexdigest())
        if row and row["expires"] > (time.time() if now is None else now):
            return row["expires"], row["csrf"]
        return None

    def revoke(self, raw, *, others=False):
        value = self.load()
        key = hashlib.sha256(raw.encode()).hexdigest()
        previous = len(value["sessions"])
        if others:
            value["sessions"] = {key: value["sessions"][key]} if key in value["sessions"] else {}
        else:
            value["sessions"].pop(key, None)
        self.save(value)
        return previous - len(value["sessions"])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Local administrator password setup/recovery; no VPN.")
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--stdin", action="store_true", help="Read password privately from stdin, never argv")
    parser.add_argument("--create-only", action="store_true", help="Refuse an existing administrator under the instance lock")
    args = parser.parse_args(argv)
    try:
        # Refuse active management: recovery must not race its state/session writer.
        with instance_lock(args.state_dir):
            if args.create_only and AdminAuthentication(args.state_dir).configured:
                raise BootstrapError("An administrator already exists; use explicit local recovery instead.")
            from .bootstrap import prepare_state
            state = prepare_state(args.state_dir, admin_recovery=True)
            if args.stdin:
                raw = sys.stdin.buffer.read(2049)
                if len(raw) > 2048:
                    raise BootstrapError("Password input is too large.")
                password = raw.decode("utf-8").removesuffix("\n").removesuffix("\r")
            else:
                from getpass import getpass
                password = getpass("Administrator password: ")
                if password != getpass("Confirm administrator password: "):
                    raise BootstrapError("Passwords do not match.")
            AdminAuthentication(state.directory).set_password(password, create_only=args.create_only)
        print("Administrator password configured. Previous sessions revoked. No VPN started.")
        return 0
    except (BootstrapError, UnicodeError, OSError):
        print("Administrator password was not configured. Check private state ownership, stopped management and password requirements.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
