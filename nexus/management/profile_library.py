"""Single-profile browser import; no archive extraction or runtime activation.

Only the conservative static-valid subset is saved; trusted managed-auth opt-in
also permits bare account syntax, without requiring or configuring an account.
A validation hold
does not retain the upload. Files containing inline secrets stay private and are
never included in results. Static validity is not live eligibility.

Imports across instances in this process are serialized. Protected directories
are required on POSIX; Windows inherits the installation directory's ACL. This
is not a sandbox against a privileged local writer. In particular, expected-hash
replacement cannot exclude an external write between its final check and rename.
"""
from __future__ import annotations

from dataclasses import asdict
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import tempfile
import threading

from nexus.utilities.profile_inventory import ProfileInventory, ProfileQualification
from nexus.utilities.vpn_registry import EndpointInfo, VPNRegistry


MAX_PROFILE_BYTES = 1024 * 1024
_LOCK = threading.RLock()
_COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _.()-]*\Z")
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {
    f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10)
}


class ProfileLibraryError(ValueError):
    """A fixed reason code safe to return to an authenticated operator."""


def _component(value: str, limit: int) -> bool:
    return (
        isinstance(value, str) and 0 < len(value) <= limit
        and _COMPONENT.fullmatch(value) is not None
        and not value.endswith((" ", "."))
        and value.split(".", 1)[0].upper() not in _RESERVED
    )


def _public(record: ProfileQualification) -> dict:
    result = asdict(record)
    result["checked_at"] = record.checked_at.isoformat()
    result["reasons"] = list(record.reasons)
    result["dependencies"] = [asdict(dep) for dep in record.dependencies]
    return result


def _result(outcome: str, reasons=(), profile=None) -> dict:
    return {
        "outcome": outcome, "reasons": list(reasons),
        "profile": _public(profile) if profile is not None else None,
    }


class ProfileLibrary:
    """Persistent profile library rooted at the canonical configured regions path.

    ``import_profile`` returns JSON-safe dictionaries, including for rejected
    input, conflicts and validation holds. ``snapshot`` is read-only and returns
    JSON-safe ProfileInventory records; filesystem failures raise safe
    ProfileLibraryError codes rather than exposing paths or exception text.
    """

    def __init__(self, root: Path | str, *, allow_managed_auth: bool = False):
        if type(allow_managed_auth) is not bool:
            raise TypeError("allow_managed_auth must be a boolean")
        # Normalize lexically, not via resolve(), so link checks remain possible.
        self.root = Path(os.path.abspath(os.fspath(root)))
        self.allow_managed_auth = allow_managed_auth

    def snapshot(self) -> list[dict]:
        with _LOCK:
            try:
                self._directory(self.root, create=False, private=False)
                return [_public(record) for record in self._inventory().snapshot()]
            except FileNotFoundError:
                return []
            except ProfileLibraryError:
                raise
            except (OSError, RuntimeError, ValueError):
                raise ProfileLibraryError("library_unreadable") from None

    def import_profile(
        self, region: str, filename: str, content: bytes,
        expected_sha256: str | None = None,
    ) -> dict:
        """Stage inside the library and publish only accepted static-valid bytes.

        Filename must have a lowercase .ovpn suffix (the registry's extension).
        Existing destinations require an explicit current content hash, even for
        identical bytes. Matching identical content returns ``unchanged`` without
        rewriting it. Expected replacement of a missing file is a conflict.
        """
        if not _component(region, 80):
            return _result("rejected", ("invalid_region",))
        if (
            not _component(filename, 128) or not filename.endswith(".ovpn")
            or not _component(filename[:-5], 123)
        ):
            return _result("rejected", ("invalid_filename",))
        if not isinstance(content, bytes):
            return _result("rejected", ("content_must_be_bytes",))
        if len(content) > MAX_PROFILE_BYTES:
            return _result("rejected", ("profile_too_large",))
        if expected_sha256 is not None and (
            not isinstance(expected_sha256, str)
            or re.fullmatch(r"[a-fA-F0-9]{64}", expected_sha256) is None
        ):
            return _result("rejected", ("invalid_expected_sha256",))
        expected = expected_sha256.lower() if expected_sha256 is not None else None
        temporary = None
        with _LOCK:
            try:
                self._directory(self.root, create=True)
                self._case_alias(self.root, region)
                folder = self.root / region
                self._directory(folder, create=True)
                self._case_alias(folder, filename)
                destination = folder / filename
                inventory = self._inventory()
                endpoint = EndpointInfo(
                    endpoint_id=f"{region}:{filename[:-5]}", region=region,
                    ovpn_path=destination, hostname="",
                )
                conflict = self._conflict(inventory, endpoint, expected)
                if conflict:
                    return _result("conflict", (conflict,))
                fd, name = tempfile.mkstemp(prefix=".nexus-import-", suffix=".tmp", dir=folder)
                temporary = Path(name)
                with os.fdopen(fd, "wb") as stream:
                    if os.name == "posix":
                        os.fchmod(stream.fileno(), 0o600)
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())
                staged = EndpointInfo(
                    endpoint_id=endpoint.endpoint_id, region=region,
                    ovpn_path=temporary, hostname="",
                )
                checked = inventory.inspect(staged)
                if checked.status != "static_valid":
                    return _result("validation_hold", checked.reasons, checked)
                # Repeat the directory, revision and dependency checks immediately
                # before publication. No old profile is removed on a failed check.
                self._directory(folder, create=False)
                self._case_alias(folder, filename)
                conflict = self._conflict(inventory, endpoint, expected)
                if conflict:
                    return _result("conflict", (conflict,))
                fresh = inventory.inspect(staged)
                if (
                    fresh.status != "static_valid"
                    or fresh.evidence_sha256 != checked.evidence_sha256
                    or fresh.profile_sha256 != sha256(content).hexdigest()
                ):
                    return _result("validation_hold", ("inputs_changed_during_import",), fresh)
                if expected is not None:
                    # Recheck after dependency validation, which can take time.
                    conflict = self._conflict(inventory, endpoint, expected)
                    if conflict:
                        return _result("conflict", (conflict,))
                    if expected == fresh.profile_sha256:
                        return _result("unchanged", profile=fresh)
                    os.replace(temporary, destination)
                    temporary = None
                    outcome = "replaced"
                else:
                    # POSIX rename would overwrite a late collision. Hard-link
                    # publication is atomic and no-clobber; the stage is unlinked.
                    # Windows rename already fails if the destination exists.
                    try:
                        if os.name == "nt":
                            os.rename(temporary, destination)
                            temporary = None
                        else:
                            os.link(temporary, destination)
                    except FileExistsError:
                        return _result("conflict", ("profile_exists",))
                    outcome = "imported"
                self._sync_directory(folder)
                return _result(outcome, profile=fresh)
            except ProfileLibraryError as exc:
                return _result("rejected", (str(exc),))
            except (OSError, RuntimeError, ValueError):
                return _result("rejected", ("profile_write_failed",))
            finally:
                if temporary is not None:
                    try:
                        temporary.unlink(missing_ok=True)
                    except OSError:
                        # A failed cleanup cannot expose bytes outside the
                        # protected directory or make the .tmp a registry profile.
                        pass

    def _inventory(self) -> ProfileInventory:
        return ProfileInventory(
            VPNRegistry(regions_dir=self.root, dry_run=True),
            allow_managed_auth=self.allow_managed_auth,
        )

    def _conflict(self, inventory, endpoint, expected) -> str | None:
        path = endpoint.ovpn_path
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            return "replacement_target_missing" if expected is not None else None
        if self._linked(path) or not stat.S_ISREG(mode):
            raise ProfileLibraryError("unsafe_destination")
        if expected is None:
            return "profile_exists"
        current = inventory.inspect(endpoint)
        if current.profile_sha256 != expected:
            return "profile_revision_conflict"
        return None

    @staticmethod
    def _linked(path: Path) -> bool:
        return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())

    def _directory(self, path: Path, *, create: bool, private: bool = True) -> None:
        for part in (*reversed(path.parents), path):
            if self._linked(part):
                raise ProfileLibraryError("linked_library_path")
            try:
                mode = part.lstat().st_mode
            except FileNotFoundError:
                if not create:
                    raise
                part.mkdir(mode=0o700)
                mode = part.lstat().st_mode
            if not stat.S_ISDIR(mode) or self._linked(part):
                raise ProfileLibraryError("unsafe_library_directory")
        if private and os.name == "posix" and stat.S_IMODE(path.stat().st_mode) & 0o077:
            raise ProfileLibraryError("library_directory_must_be_private")

    @staticmethod
    def _case_alias(folder: Path, name: str) -> None:
        if any(child.name != name and child.name.casefold() == name.casefold()
               for child in folder.iterdir()):
            raise ProfileLibraryError("case_alias_collision")

    @staticmethod
    def _sync_directory(folder: Path) -> None:
        # Directory fsync is unavailable on Windows and some filesystems. File
        # contents are fsynced before publication; crash durability there remains
        # a deployment qualification concern, not a successful live-check claim.
        if os.name != "posix":
            return
        try:
            fd = os.open(folder, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError:
            pass
