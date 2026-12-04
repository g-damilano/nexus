"""Canonical profile writer and bounded batch adapter; no archives or activation.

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

import base64
import binascii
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


# The batch adapter owns no writer or parser: it bounds the complete envelope
# first, then calls the same create-only importer in explicit input order.
MAX_BATCH_FILES = 32
MAX_BATCH_BYTES = 2 * MAX_PROFILE_BYTES
MAX_BATCH_REQUEST = 3 * 1024 * 1024
_BATCH_ENCODED_ITEM = 4 * ((MAX_PROFILE_BYTES + 2) // 3)
_BATCH_ENCODED_TOTAL = 4 * ((MAX_BATCH_BYTES + 2) // 3) + 4 * (MAX_BATCH_FILES - 1)
_BATCH_REASON_CODES = frozenset({
    "invalid_region", "invalid_filename", "content_must_be_bytes", "profile_too_large",
    "invalid_expected_sha256", "profile_exists", "replacement_target_missing",
    "profile_revision_conflict", "unsafe_destination", "linked_library_path",
    "unsafe_library_directory", "library_directory_must_be_private", "case_alias_collision",
    "inputs_changed_during_import", "profile_write_failed", "profile_missing", "profile_unreadable",
    "path_outside_library", "path_escape", "linked_path", "not_regular_file", "file_too_large",
    "file_changed_during_read", "unsafe_dependency_path", "dependency_missing",
    "dependency_unreadable", "dependency_empty", "unsupported_encoding",
    "unsupported_control_character", "empty_inline_block", "unsupported_inline_syntax",
    "unsupported_directive_encoding", "unsupported_escape_syntax", "unsupported_quoting",
    "unsafe_directive", "credential_prerequisite_unverified", "duplicate_credential_directive",
    "unsupported_dependency_syntax", "unsupported_arguments", "unsupported_device",
    "unsupported_protocol", "unsupported_remote", "unsupported_directive",
    "unterminated_inline_block", "required_client_directive_missing", "certificate_key_pair_incomplete",
})


class ProfileBatchError(ValueError):
    """Fixed pre-mutation envelope error, never input or exception text."""

    def __init__(self, reason: str, status: int = 400):
        super().__init__(reason)
        self.status = status


def _prepare_batch(body: dict) -> list[tuple[str, str, bytes, bool]]:
    if not isinstance(body, dict) or set(body) != {"files"} or not isinstance(body["files"], list):
        raise ProfileBatchError("invalid_batch_fields")
    if not 1 <= len(body["files"]) <= MAX_BATCH_FILES:
        raise ProfileBatchError("invalid_batch_count")
    prepared = []
    encoded_total = decoded_total = 0
    required = {"region", "filename", "content_base64"}
    for item in body["files"]:
        if (
            not isinstance(item, dict) or not required <= set(item)
            or set(item) - (required | {"credential_mode"})
            or not all(isinstance(item[key], str) for key in required)
            or ("credential_mode" in item and item["credential_mode"] != "managed")
        ):
            raise ProfileBatchError("invalid_upload_fields")
        encoded = item["content_base64"]
        if len(encoded) > _BATCH_ENCODED_ITEM:
            raise ProfileBatchError("profile_too_large", 413)
        encoded_total += len(encoded)
        if encoded_total > _BATCH_ENCODED_TOTAL:
            raise ProfileBatchError("batch_too_large", 413)
    for item in body["files"]:
        encoded = item["content_base64"]
        try:
            content = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error):
            raise ProfileBatchError("invalid_base64") from None
        if len(content) > MAX_PROFILE_BYTES:
            raise ProfileBatchError("profile_too_large", 413)
        decoded_total += len(content)
        if decoded_total > MAX_BATCH_BYTES:
            raise ProfileBatchError("batch_too_large", 413)
        prepared.append((item["region"], item["filename"], content, "credential_mode" in item))
    return prepared


def _batch_row(index, result, region, filename, managed):
    # Canonical reasons are fixed codes. Unexpected result/projection data may
    # follow a write, so fail closed to unconfirmed without echoing any of it.
    outcome, reasons, profile = result["outcome"], result["reasons"], result["profile"]
    if not isinstance(reasons, list) or len(reasons) > 1 or any(
        not isinstance(reason, str) or reason not in _BATCH_REASON_CODES for reason in reasons
    ):
        raise ValueError("unexpected_import_result")
    if reasons == ["profile_write_failed"]:
        return {"index": index, "outcome": "unconfirmed", "reasons": reasons[:], "profile": None}
    if outcome == "imported" and not reasons and profile is not None:
        mapped = "accepted"
    elif outcome == "conflict" and reasons == ["profile_exists"] and profile is None:
        mapped = "duplicate_existing"
    elif outcome in {"validation_hold", "rejected"} and reasons:
        mapped = "unsupported" if outcome == "validation_hold" and reasons[0].startswith("unsupported_") else "blocked"
    else:
        raise ValueError("unexpected_import_result")
    safe = None
    if profile is not None:
        if (
            not isinstance(profile, dict) or not _component(region, 80)
            or not _component(filename, 128) or not filename.endswith(".ovpn")
            or not _component(filename[:-5], 123)
            or profile["endpoint_id"] != f"{region}:{filename[:-5]}"
            or profile["region"] != region or profile["connectivity"] != "unverified"
            or profile["status"] not in {"static_valid", "blocked", "missing"}
            or (mapped == "accepted" and profile["status"] != "static_valid")
            or profile.get("credential_requirement", "none") not in (
                {"none", "managed_account"} if managed else {"none"})
        ):
            raise ValueError("unexpected_import_projection")
        safe = {key: profile[key] for key in ("endpoint_id", "region", "status", "connectivity")}
        if profile.get("credential_requirement") == "managed_account":
            safe["credential_requirement"] = "managed_account"
    return {"index": index, "outcome": mapped, "reasons": reasons[:], "profile": safe}


def import_profile_batch(root: Path | str, body: dict) -> dict:
    """Bounded sequential create-only adapter, not a transaction or retry API.

    Complete preflight before any import. Definite holds/conflicts continue;
    ambiguous publication or unexpected exceptions stop the suffix. No journal,
    rollback, rename, implicit account/selection change or automatic retry.
    """
    prepared = _prepare_batch(body)
    rows = []
    uncertain = False
    for index, (region, filename, content, managed) in enumerate(prepared):
        if uncertain:
            row = {"index": index, "outcome": "not_attempted",
                   "reasons": ["prior_import_unconfirmed"], "profile": None}
        else:
            try:
                result = ProfileLibrary(root, allow_managed_auth=managed).import_profile(
                    region, filename, content, expected_sha256=None)
                row = _batch_row(index, result, region, filename, managed)
            except Exception:
                row = {"index": index, "outcome": "unconfirmed",
                       "reasons": ["profile_import_unconfirmed"], "profile": None}
            uncertain = row["outcome"] == "unconfirmed"
        rows.append(row)
    return {"outcome": "unconfirmed" if uncertain else "completed",
            "reasons": ["import_unconfirmed"] if uncertain else [], "results": rows,
            "live_verification": "not_run", "runtime_applied": False}
