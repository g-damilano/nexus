"""Instance-key encrypted account persistence; never applies runtime credentials."""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import re
import stat
import secrets
import time
from dataclasses import dataclass, field
from typing import Any

from cryptography.fernet import Fernet

from nexus.management.configuration import ConfigurationError, ConfigurationStore, RevisionConflict
from nexus.utilities.credentials_store import CredentialsStore
from nexus.utilities.secrets import decrypt_secret, encrypt_secret
from .service_control import ControlError


class AccountError(ConfigurationError):
    """Safe account failure, containing no credential or filesystem detail."""


@dataclass(frozen=True)
class ProviderSampleAccount:
    """Trusted transient result, never an HTTP DTO or provider-global account."""
    configuration_revision: str
    username: str = field(repr=False)
    password: str = field(repr=False)


@dataclass(frozen=True, repr=False)
class _AccountReview:
    token: str
    owner: str
    session: tuple
    scope: tuple
    revision: str
    endpoints: tuple[str, ...]
    impact: tuple
    inventory: tuple
    tick: float
    purpose: str = "account-change-review/v1"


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
        self._review = None
        self._review_clock = time.monotonic

    @staticmethod
    def review_token_valid(token):
        return type(token) is str and re.fullmatch(r"[A-Za-z0-9_-]{43}", token) is not None

    def discard_review(self, plan):
        with self.store._lock:
            if self._review is plan:
                self._review = None

    def cancel_reviews(self, owner, *, others=False):
        with self.store._lock:
            plan = self._review
            if plan is not None and ((plan.owner != owner) if others else (plan.owner == owner)):
                self._review = None

    def _take_review(self, owner, session, token):
        plan = self._review
        if (plan is None or plan.purpose != "account-change-review/v1"
                or plan.owner != owner or plan.session != session
                or not self.review_token_valid(token) or not hmac.compare_digest(token, plan.token)):
            raise ControlError(409, "account_review_required")
        self._review = None
        return plan

    def cancel_review(self, owner, session, token):
        with self.store._lock:
            self._take_review(owner, session, token)
            return {"cancelled": True, "runtime_applied": False}

    def _review_tick(self):
        try:
            tick = self._review_clock()
            if type(tick) not in (int, float) or not math.isfinite(tick):
                raise ValueError
            return tick
        except Exception:
            raise ControlError(503, "account_review_unavailable") from None

    def _review_fresh(self, plan):
        try:
            tick = self._review_tick()
            if not 0 <= tick - plan.tick < 60:
                raise ValueError
        except Exception:
            raise ControlError(409, "account_review_expired") from None

    @staticmethod
    def _review_path(path, *, directory=False, maximum=None):
        """Private scope identity, never returned in review projections."""
        path = Path(os.path.abspath(path))
        for node in (path, *path.parents):
            if node.is_symlink() or getattr(node, "is_junction", lambda: False)():
                raise ValueError
        before = path.lstat()
        if not (stat.S_ISDIR(before.st_mode) if directory else stat.S_ISREG(before.st_mode)):
            raise ValueError
        identity = (str(path), before.st_dev, before.st_ino)
        if maximum is None:
            return identity
        if before.st_nlink != 1 or before.st_size > maximum:
            raise ValueError
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            raw = stream.read(maximum + 1)
            after = os.fstat(stream.fileno())
        final = path.lstat()
        facts = lambda row: (row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns)
        # Windows path stat and descriptor stat can expose different ctime
        # representations. Detect change within each API, not across those APIs.
        if (len(raw) > maximum or len(raw) != before.st_size
                or any(facts(row) != facts(before) for row in (opened, after, final))
                or before.st_ctime_ns != final.st_ctime_ns
                or opened.st_ctime_ns != after.st_ctime_ns):
            raise ValueError
        return identity + (hashlib.sha256(raw).hexdigest(),)

    def review_scope(self, instance_path, profiles_path):
        try:
            return (
                id(self), id(self.store), self._review_path(self.store.path),
                self._review_path(self.key_path, maximum=4096),
                self._review_path(instance_path, maximum=128),
                self._review_path(profiles_path, directory=True),
            )
        except Exception:
            raise ControlError(503, "account_review_unavailable") from None

    def _review_read(self, revision):
        try:
            content, document = self.store._read()
            self.store._check_revision(content, revision)
            return content, document
        except RevisionConflict:
            raise ControlError(409, "account_review_changed") from None
        except Exception:
            raise ControlError(503, "account_review_unavailable") from None

    def _review_evidence(self, revision, endpoints, inventory):
        content, document = self._review_read(revision)
        try:
            if self._snapshot(content, document)["state"] not in {"managed", "unconfigured"}:
                raise ValueError
            services = self.store._snapshot(content, document)["services"]
            selected = set(endpoints)
            impact = tuple((row["service_id"], row["port"],
                            tuple(sorted(selected.intersection(row["endpoint_ids"]))))
                           for row in services if row["service_id"] is not None
                           and row["endpoint_ids"] is not None
                           and selected.intersection(row["endpoint_ids"]))
            records = tuple(inventory())
            facts = tuple(sorted((
                row.endpoint_id, row.region, row.status, row.profile_sha256,
                row.evidence_sha256, row.credential_requirement,
            ) for row in records))
            if len({row[0] for row in facts}) != len(facts):
                raise ValueError
            for endpoint in endpoints:
                matches = [row for row in facts if row[0].casefold() == endpoint.casefold()]
                if len(matches) != 1 or matches[0][0] != endpoint or matches[0][2] != "static_valid":
                    raise ControlError(409, "account_review_scope_unavailable")
            return impact, facts
        except ControlError:
            raise
        except Exception:
            raise ControlError(503, "account_review_unavailable") from None

    @staticmethod
    def _review_projection(plan):
        return {
            "contract": "nexus.account-change-review/1", "preview_token": plan.token, "expires_in": 60,
            "configuration_revision": plan.revision, "endpoint_ids": list(plan.endpoints),
            "affected_saved_services": [
                {"service_id": service, "port": port, "selected_endpoint_ids": list(endpoints)}
                for service, port, endpoints in plan.impact],
            "impact_scope": "saved_explicit_membership_only", "legacy_region_impact": "unknown",
            "runtime_impact": "unknown", "credential_use": "not_inferred_from_membership",
            "effect": "replace_selected_saved_credentials_only",
            "provider_binding_effect": "preserve_metadata_without_reverification",
            "live_verification": "not_run", "runtime_applied": False,
        }

    def preview_change(self, owner, session, revision, endpoints, *, inventory, scope, authorized):
        if (type(revision) is not str or re.fullmatch(r"[0-9a-f]{64}", revision) is None
                or type(endpoints) is not list or not 1 <= len(endpoints) <= 128
                or any(type(item) is not str or not _endpoint(item) for item in endpoints)
                or len(set(endpoints)) != len(endpoints)):
            raise ControlError(400, "invalid_account_review_fields")
        endpoints = tuple(sorted(endpoints))
        with self.store._lock:
            authorized()
            tick = self._review_tick()
            previous = self._review
            if previous is not None and not 0 <= tick - previous.tick < 60:
                self._review = previous = None
            if previous is not None and previous.owner != owner:
                raise ControlError(409, "account_review_busy")
            original_scope = scope()
            impact, facts = self._review_evidence(revision, endpoints, inventory)
            if self._review_evidence(revision, endpoints, inventory) != (impact, facts) or scope() != original_scope:
                raise ControlError(409, "account_review_changed")
            authorized()
            self._review_read(revision)
            tick = self._review_tick()
            if self._review is not previous:
                raise ControlError(409, "account_review_changed")
            plan = _AccountReview(secrets.token_urlsafe(32), owner, session, original_scope,
                                  revision, endpoints, impact, facts, tick)
            self._review = plan
            return self._review_projection(plan), plan

    def confirm_change(self, owner, session, token, acknowledge, username, password, *,
                       inventory, scope, authorized):
        with self.store._lock:
            authorized()
            plan = self._take_review(owner, session, token)
            if acknowledge is not True or not _secret(username) or not _secret(password):
                raise ControlError(400, "account_review_confirmation_rejected")
            self._review_fresh(plan)
            if scope() != plan.scope:
                raise ControlError(409, "account_review_changed")
            if self._review_evidence(plan.revision, plan.endpoints, inventory) != (plan.impact, plan.inventory):
                raise ControlError(409, "account_review_changed")
            if self._review_evidence(plan.revision, plan.endpoints, inventory) != (plan.impact, plan.inventory):
                raise ControlError(409, "account_review_changed")
            if scope() != plan.scope:
                raise ControlError(409, "account_review_changed")
            self._review_read(plan.revision)
            self._review_fresh(plan)
            # Final wall-clock authorization must follow the final config read.
            authorized()
            # The authorization's synchronous session I/O can age the plan out;
            # recheck freshness immediately before the save boundary.
            self._review_fresh(plan)
            # Invoked-save boundary: any ordinary failure from here is uncertain.
            try:
                return self.save(expected_revision=plan.revision, endpoint_ids=plan.endpoints,
                                 username=username, password=password)
            except Exception:
                raise ControlError(503, "account_change_unconfirmed") from None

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
