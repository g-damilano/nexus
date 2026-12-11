"""Instance-key encrypted account persistence; never applies runtime credentials."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
from dataclasses import dataclass, field
from typing import Any

from cryptography.fernet import Fernet

from nexus.management.configuration import ConfigurationError, ConfigurationStore, RevisionConflict
from nexus.utilities.credentials_store import CredentialsStore
from nexus.utilities.secrets import decrypt_secret, encrypt_secret


class AccountError(ConfigurationError):
    """Safe account failure, containing no credential or filesystem detail."""


@dataclass(frozen=True)
class ProviderSampleAccount:
    """Trusted transient result, never an HTTP DTO or provider-global account."""
    configuration_revision: str
    username: str = field(repr=False)
    password: str = field(repr=False)


def _endpoint(value: Any) -> bool:
    return (
        isinstance(value, str) and 0 < len(value) <= 1024
        and ":" in value and all(part.strip() for part in value.split(":", 1))
        and value == value.strip()
        and not any(char in value for char in "*?[]\r\n\0")
    )


def _secret(value: Any) -> bool:
    return (
        isinstance(value, str) and 0 < len(value) <= 1024
        and not any(char in value for char in "\r\n\0")
    )


def _provider_binding(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == {"provider_id", "library_version", "manifest_sha256"}
        and all(
            isinstance(value[field], str) and len(value[field]) <= limit
            and re.fullmatch(pattern, value[field]) is not None
            for field, pattern, limit in (
                ("provider_id", r"[a-z][a-z0-9-]{0,39}", 40),
                ("library_version", r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}\.[1-9][0-9]*", 64),
                ("manifest_sha256", r"[0-9a-f]{64}", 64),
            )
        )
    )


class AccountStore:
    """Wrap the canonical ConfigurationStore, using only its instance key.

    Unrecognized credential formats are visible only as legacy_unmanaged and
    cannot be overwritten. Decrypted material is available only via the trusted
    Python load_credentials API. Locks share the configuration store's scope;
    external-process races retain that store's documented limitations.
    """

    def __init__(self, store: ConfigurationStore, key_path: Path | str):
        self.store = store
        # Do not resolve away a symlink before validating the key.
        self.key_path = Path(os.path.abspath(key_path))

    def _key(self) -> bytes:
        try:
            for candidate in (self.key_path, *self.key_path.parents):
                if candidate.is_symlink() or getattr(candidate, "is_junction", lambda: False)():
                    raise ValueError
            before = self.key_path.lstat()
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
                raise ValueError
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
            descriptor = os.open(self.key_path, flags)
            with os.fdopen(descriptor, "rb") as handle:
                opened = os.fstat(handle.fileno())
                if (
                    not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1
                    or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
                ):
                    raise ValueError
                key = handle.read(4097).strip()
                if len(key) != 44:
                    raise ValueError
                Fernet(key)
                return key
        except (OSError, ValueError, TypeError):
            raise AccountError("Account key is unavailable or invalid.") from None

    def _section(self, document: dict) -> tuple[str, dict | None]:
        if "credentials" not in document:
            return "unconfigured", None
        section = document["credentials"]
        if not isinstance(section, dict):
            raise AccountError("Account configuration is malformed.")
        entries = section.get("entries", [])
        if not isinstance(entries, list) or any(not isinstance(entry, dict) for entry in entries):
            raise AccountError("Account configuration is malformed.")
        allowed = {"management_version", "fernet_key_file", "entries"}
        foreign = (
            bool(set(section) - allowed)
            or ("fernet_key_file" in section and section["fernet_key_file"] != str(self.key_path))
        )
        if "management_version" not in section:
            if not entries and not foreign:
                return "unconfigured", section
            return "legacy_unmanaged", section
        if type(section["management_version"]) is not int or section["management_version"] != 1:
            return "legacy_unmanaged", section
        if foreign or set(section) != allowed:
            raise AccountError("Managed account configuration is malformed.")
        seen = set()
        for entry in entries:
            if (
                set(entry) not in (
                    {"endpoint", "username_encrypted", "password_encrypted"},
                    {"endpoint", "username_encrypted", "password_encrypted", "provider_binding"},
                )
                or ("provider_binding" in entry and not _provider_binding(entry["provider_binding"]))
                or not _endpoint(entry.get("endpoint"))
                or entry["endpoint"] in seen
                or not all(
                    isinstance(entry.get(field), str) and 0 < len(entry[field]) <= 8192
                    for field in ("username_encrypted", "password_encrypted")
                )
            ):
                raise AccountError("Managed account configuration is malformed.")
            seen.add(entry["endpoint"])
        return "managed", section

    @staticmethod
    def _account_revision(document: dict) -> str:
        if "credentials" not in document:
            return "unset"
        try:
            content = json.dumps(
                document["credentials"], sort_keys=True, separators=(",", ":"), allow_nan=False,
            ).encode("utf-8")
        except (ValueError, TypeError, UnicodeError):
            raise AccountError("Account configuration is malformed.") from None
        return hashlib.sha256(content).hexdigest()

    def _decrypt(self, section: dict | None, key: bytes) -> CredentialsStore:
        credentials = CredentialsStore()
        try:
            for entry in (section or {}).get("entries", []):
                username = decrypt_secret(entry["username_encrypted"], key)
                password = decrypt_secret(entry["password_encrypted"], key)
                if not _secret(username) or not _secret(password):
                    raise ValueError
                credentials.set_credentials(entry["endpoint"], username, password)
        except Exception:
            raise AccountError("Stored accounts could not be decrypted safely.") from None
        return credentials

    def _snapshot(self, content: bytes, document: dict) -> dict:
        state, section = self._section(document)
        if state != "legacy_unmanaged":
            self._decrypt(section if state == "managed" else None, self._key())
        return {
            "configuration_revision": hashlib.sha256(content).hexdigest(),
            "account_revision": (
                self._account_revision(document) if state == "managed"
                else "legacy_unmanaged" if state == "legacy_unmanaged" else "unset"
            ),
            "accounts": (
                [{"endpoint_id": entry["endpoint"], "configured": True,
                  **({"provider_binding": dict(entry["provider_binding"])}
                     if "provider_binding" in entry else {})}
                 for entry in sorted(section["entries"], key=lambda entry: entry["endpoint"])]
                if state == "managed" else []
            ),
            "state": state,
            "live_verification": "not_run",
        }

    def snapshot(self) -> dict:
        with self.store._lock:
            return self._snapshot(*self.store._read())

    @property
    def account_revision(self) -> str:
        return self.snapshot()["account_revision"]

    def save(
        self, *, expected_revision: str, endpoint_ids: Any, username: str, password: str,
        provider_binding: Any = None,
    ) -> dict:
        """Persist exact endpoints; optional nonsecret library identity is not verification.

        Omitted identity preserves existing bindings. Explicit identity cannot
        take an endpoint from another provider. No library or runtime is activated.
        """
        if (
            not isinstance(endpoint_ids, (list, tuple)) or not 1 <= len(endpoint_ids) <= 128
            or not all(_endpoint(endpoint) for endpoint in endpoint_ids)
            or len(set(endpoint_ids)) != len(endpoint_ids)
        ):
            raise AccountError("Choose one to 128 unique explicit endpoint IDs.")
        if not _secret(username) or not _secret(password):
            raise AccountError("Enter non-empty account fields of at most 1024 characters without line breaks.")
        if provider_binding is not None:
            if not isinstance(provider_binding, dict):
                raise AccountError("Provider account binding is invalid.")
            provider_binding = dict(provider_binding)
            if not _provider_binding(provider_binding):
                raise AccountError("Provider account binding is invalid.")

        def mutation(document: dict, _config: Any) -> None:
            state, section = self._section(document)
            if state == "legacy_unmanaged":
                raise AccountError("Existing accounts require an explicit migration before editing.")
            key = self._key()
            if state == "managed":
                self._decrypt(section, key)
            entries = list((section or {}).get("entries", []))
            selected = set(endpoint_ids)
            bindings = {
                entry["endpoint"]: entry["provider_binding"]
                for entry in entries if "provider_binding" in entry and entry["endpoint"] in selected
            }
            if provider_binding is not None and any(
                binding["provider_id"] != provider_binding["provider_id"]
                for binding in bindings.values()
            ):
                raise AccountError("Selected endpoint belongs to another provider account.")
            entries = [entry for entry in entries if entry["endpoint"] not in selected]
            try:
                entries.extend({
                    "endpoint": endpoint,
                    "username_encrypted": encrypt_secret(username, key),
                    "password_encrypted": encrypt_secret(password, key),
                    **({"provider_binding": dict(provider_binding)}
                       if provider_binding is not None else
                       {"provider_binding": dict(bindings[endpoint])} if endpoint in bindings else {}),
                } for endpoint in endpoint_ids)
            except Exception:
                raise AccountError("Account encryption failed.") from None
            document["credentials"] = {
                "management_version": 1,
                "fernet_key_file": str(self.key_path),
                "entries": entries,
            }

        with self.store._lock:
            # The canonical transaction owns CAS and atomic replacement. Discard
            # its internal rollback bytes immediately, never return its token.
            try:
                result = self.store._transact(expected_revision, mutation)
            except RevisionConflict:
                raise
            except ConfigurationError:
                raise AccountError("Accounts could not be saved safely.") from None
            self.store._rollbacks.pop(result["rollback_token"], None)
            return self._snapshot(*self.store._read())

    def load_credentials(self, *, expected_revision: str | None = None) -> CredentialsStore:
        """Return a fresh canonical store for trusted Python, never for HTTP."""
        with self.store._lock:
            content, document = self.store._read()
            if expected_revision is not None:
                self.store._check_revision(content, expected_revision)
            state, section = self._section(document)
            if state == "legacy_unmanaged":
                raise AccountError("Existing accounts require an explicit migration before loading.")
            return self._decrypt(section if state == "managed" else None, self._key())

    def load_provider_sample(
        self, *, provider_id: str, library_version: str, manifest_sha256: str,
        sample_endpoint_id: str, expected_revision: str,
    ) -> ProviderSampleAccount:
        """Exact Reader-derived binding, trusted Python only; no runtime fallback."""
        binding = dict(provider_id=provider_id, library_version=library_version,
                       manifest_sha256=manifest_sha256)
        if not _provider_binding(binding) or not _endpoint(sample_endpoint_id):
            raise AccountError("Saved provider sample account is unavailable.")
        with self.store._lock:
            content, document = self.store._read()
            self.store._check_revision(content, expected_revision)
            state, section = self._section(document)
            if state != "managed":
                raise AccountError("Saved provider sample account is unavailable.")
            matches = [entry for entry in section["entries"]
                       if entry["endpoint"].casefold() == sample_endpoint_id.casefold()]
            if (len(matches) != 1 or matches[0]["endpoint"] != sample_endpoint_id
                    or matches[0].get("provider_binding") != binding):
                raise AccountError("Saved provider sample account is unavailable.")
            # Retain full canonical decrypt validation, but never use its runtime
            # prefix/wildcard resolver to choose a provider's sample credentials.
            pair = self._decrypt(section, self._key()).list_credentials()[sample_endpoint_id]
            return ProviderSampleAccount(hashlib.sha256(content).hexdigest(), pair.username, pair.password)
