"""Session-owned provider setup gates. No built-in VPN verifier or installer.

Only explicitly synthetic trusted Python adapters are admitted in this slice.
Draft secrets use the canonical AccountStore's instance key, never another
credential file. Durable completion is explicit trusted opt-in, never live proof.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import hashlib
import hmac
import inspect
import json
import secrets
import time

from nexus.providers.library import ProviderLibrary, ProviderLibraryError
from nexus.utilities.secrets import encrypt_secret, decrypt_secret


class ProviderSetupError(ValueError):
    def __init__(self, reason, status=409):
        super().__init__(reason)
        self.reason, self.status = reason, status


@dataclass(frozen=True)
class SampleContext:
    provider_id: str
    library_version: str
    configuration_revision: str
    attempt_id: str = field(repr=False)
    username: str = field(repr=False)
    password: str = field(repr=False)
    profile: bytes = field(repr=False)
    cancelled: asyncio.Event = field(repr=False)
    authorized: object = field(repr=False)


@dataclass(frozen=True)
class SampleResult:
    attempt_id: str
    outcome: str
    cleanup_confirmed: bool


@dataclass(frozen=True)
class SetupCompletion:
    attempt_id: str
    completed: bool


@dataclass
class _Draft:
    binding: str
    config_revision: str
    created: float
    revision: str = field(default_factory=lambda: secrets.token_urlsafe(18))
    phase: str = "sample_required"
    username: str = field(default="", repr=False)  # Encrypted, not clear text.
    password: str = field(default="", repr=False)
    verified_until: float = 0
    cancelled: asyncio.Event = field(default_factory=asyncio.Event, repr=False)


class ProviderSetup:
    DRAFT_SECONDS = 600
    PROOF_SECONDS = 300
    OUTCOMES = {"success", "credentials_rejected", "network_error", "tunnel_error", "unsupported_profile"}

    def __init__(self, library, accounts, *, verifier=None, finish=None,
                 scope="unavailable", clock=time.monotonic, durable=False):
        if (scope not in {"unavailable", "synthetic"}
                or (verifier is not None and (scope != "synthetic" or not callable(verifier)))
                or (finish is not None and (verifier is None or not callable(finish)
                                           or inspect.iscoroutinefunction(finish)))):
            raise ValueError("Only explicit synthetic provider setup adapters are supported.")
        if (type(durable) is not bool or (durable and (
                type(library) is not ProviderLibrary or verifier is None or finish is not None))):
            raise ValueError("Durable binding requires a validated library and explicit synthetic verifier.")
        self.library, self.accounts = library, accounts
        self.durable = durable
        self.verifier, self.finish, self.scope, self.clock = verifier, finish, scope, clock
        self._drafts, self._inflight = {}, {}
        self._cleanup_hold = False
        self._setup_holds = set()

    def _descriptor(self, provider):
        try:
            if self.durable:
                descriptor = self.library.descriptor(provider)
                return descriptor["manifest"], descriptor["manifest_sha256"]
            manifest = self.library.manifest(provider)
            binding = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            return manifest, binding
        except ProviderLibraryError:
            raise ProviderSetupError("provider_library_unavailable") from None

    @staticmethod
    def _invalidate(row, phase):
        row.username = row.password = ""
        row.verified_until = 0
        row.cancelled.set()
        row.phase, row.revision = phase, secrets.token_urlsafe(18)

    def _prune(self):
        for key, row in list(self._drafts.items()):
            if self.clock() - row.created >= self.DRAFT_SECONDS:
                if row.phase != "expired":
                    self._invalidate(row, "expired")
                if key not in self._inflight:
                    del self._drafts[key]

    def _row(self, owner, provider, binding):
        self._prune()
        row = self._drafts.get((owner, provider))
        if row and row.binding != binding:
            self._invalidate(row, "library_changed")
            row.binding = binding
        if row and row.phase == "sample_verified" and row.config_revision != self._account_revision():
            self._invalidate(row, "account_state_changed")
        if row and row.phase == "sample_verified" and self.clock() >= row.verified_until:
            if self.durable:
                self._invalidate(row, "expired")
            else:
                row.phase, row.verified_until = "sample_required", 0
                row.revision = secrets.token_urlsafe(18)
        return row

    def _check(self, owner, provider, revision):
        manifest, binding = self._descriptor(provider)
        row = self._row(owner, provider, binding)
        if not isinstance(revision, str) or revision != (row.revision if row else "none"):
            raise ProviderSetupError("provider_setup_changed")
        return manifest, binding, row

    def _account_revision(self):
        try:
            value = self.accounts.snapshot()
            if value["state"] == "legacy_unmanaged":
                raise ValueError
            return value["configuration_revision"]
        except Exception:
            raise ProviderSetupError("provider_account_state_unavailable", 503) from None

    def snapshot(self, owner):
        self._prune()
        result = []
        for entry in self.library.catalogue():
            _, binding = self._descriptor(entry["id"])
            row = self._row(owner, entry["id"], binding)
            phase = row.phase if row else ("credentials_required" if self.verifier else "unavailable")
            active = (owner, entry["id"]) in self._inflight
            result.append({
                **entry, "phase": phase, "revision": row.revision if row else "none",
                "credentials_staged": bool(row and row.username and row.password),
                "setup_hold": entry["id"] in self._setup_holds,
                "can_stage": bool(self.verifier and not active and not self._cleanup_hold
                                  and entry["id"] not in self._setup_holds),
                "can_test": bool(row and row.username and not active and not self._cleanup_hold
                                 and phase in {"sample_required", "credentials_rejected", "network_error", "tunnel_error", "unsupported_profile"}),
                "can_complete": bool(row and phase == "sample_verified" and (self.finish or self.durable)
                                      and not active and not self._cleanup_hold),
                "can_cancel": bool(row and phase != "setup_simulated"),
            })
        projection = {"providers": result, "verification_scope": self.scope,
                      "cleanup_hold": self._cleanup_hold, "durable_provider_accounts": self.durable,
                      "runtime_applied": False}
        if self.durable:
            # Canonical observation independent of owner/draft, not remembered success.
            try:
                accounts = self.accounts.snapshot()
                projection["persisted_bindings"] = [
                    {"endpoint_id": entry["endpoint_id"],
                     "provider_binding": dict(entry["provider_binding"])}
                    for entry in accounts["accounts"] if "provider_binding" in entry
                ]
                projection["persisted_state"] = "available"
            except Exception:
                projection["persisted_bindings"] = []
                projection["persisted_state"] = "unavailable"
            projection["completion_scope"] = "encrypted_endpoint_binding"
            projection["presentation"] = "backend_only_ui_held"
        return projection

    def stage(self, owner, provider, revision, username, password):
        _, binding, _ = self._check(owner, provider, revision)
        if self.verifier is None:
            raise ProviderSetupError("sample_verifier_unavailable", 503)
        if (owner, provider) in self._inflight or self._cleanup_hold:
            raise ProviderSetupError("sample_cleanup_or_test_pending")
        if provider in self._setup_holds:
            raise ProviderSetupError("provider_setup_unconfirmed")
        if not all(isinstance(v, str) and 0 < len(v) <= 1024
                   and not any(c in v for c in "\r\n\0") for v in (username, password)):
            raise ProviderSetupError("invalid_provider_credentials", 400)
        if (owner, provider) not in self._drafts and len(self._drafts) >= 64:
            raise ProviderSetupError("provider_setup_capacity", 503)
        config_revision = self._account_revision()
        try:
            key = self.accounts._key()
            row = _Draft(binding, config_revision, self.clock(),
                         username=encrypt_secret(username, key), password=encrypt_secret(password, key))
        except Exception:
            raise ProviderSetupError("provider_account_state_unavailable", 503) from None
        self._drafts[(owner, provider)] = row
        return self.snapshot(owner)

    def _context(self, provider, row, manifest, authorized):
        if row.config_revision != self._account_revision():
            self._invalidate(row, "account_state_changed")
            raise ProviderSetupError("provider_account_state_changed")
        try:
            key = self.accounts._key()
            sample = manifest["profiles"][0]
            profile = self.library.profile(provider, sample["path"], expected_version=manifest["version"])
            if (not isinstance(profile, bytes) or not 0 < len(profile) <= 128 * 1024
                    or hashlib.sha256(profile).hexdigest() != sample["sha256"]):
                raise ValueError
            return SampleContext(
                provider, manifest["version"], row.config_revision, secrets.token_urlsafe(24),
                decrypt_secret(row.username, key), decrypt_secret(row.password, key),
                profile,
                row.cancelled, authorized,
            )
        except Exception:
            self._invalidate(row, "account_or_library_changed")
            raise ProviderSetupError("provider_account_or_library_changed") from None

    async def verify(self, owner, provider, revision, *, consent, authorized):
        manifest, _, row = self._check(owner, provider, revision)
        if consent is not True:
            raise ProviderSetupError("sample_consent_required", 400)
        if (row is None or not row.username or self.verifier is None
                or self._cleanup_hold or (owner, provider) in self._inflight):
            raise ProviderSetupError("sample_test_not_available")
        if len(self._inflight) >= 2:
            raise ProviderSetupError("sample_verifier_busy", 429)
        if not authorized():
            raise ProviderSetupError("provider_authorization_ended", 401)
        context = self._context(provider, row, manifest, authorized)
        caller = asyncio.current_task()
        row.phase, row.verified_until = "sample_testing", 0
        self._inflight[(owner, provider)] = row
        try:
            result = await self.verifier(context)
            valid = (type(result) is SampleResult and isinstance(result.attempt_id, str)
                     and hmac.compare_digest(result.attempt_id, context.attempt_id)
                     and result.outcome in self.OUTCOMES and result.cleanup_confirmed is True)
            if not valid:
                self._cleanup_hold = True
                self._invalidate(row, "cleanup_unconfirmed")
            elif row.cancelled.is_set() or caller.cancelling() or not authorized():
                self._invalidate(row, "cancelled")
            elif self._descriptor(provider)[1] != row.binding:
                self._invalidate(row, "library_changed")
            elif self._account_revision() != row.config_revision:
                self._invalidate(row, "account_state_changed")
            else:
                row.phase = "sample_verified" if result.outcome == "success" else result.outcome
                row.verified_until = self.clock() + self.PROOF_SECONDS if result.outcome == "success" else 0
                row.revision = secrets.token_urlsafe(18)
        except asyncio.CancelledError:
            self._cleanup_hold = True
            self._invalidate(row, "cleanup_unconfirmed")
            raise
        except Exception:
            self._cleanup_hold = True
            self._invalidate(row, "cleanup_unconfirmed")
        finally:
            self._inflight.pop((owner, provider), None)
        return self.snapshot(owner)

    def complete(self, owner, provider, revision, *, authorized, inventory=None):
        try:
            manifest, _, row = self._check(owner, provider, revision)
        except ProviderSetupError as error:
            row = self._drafts.get((owner, provider))
            if (self.durable and row is not None and (row.username or row.password)
                    and error.reason != "provider_setup_changed"):
                self._invalidate(row, "binding_rejected")
            raise
        if (row is None or row.phase != "sample_verified" or not (self.finish or self.durable)
                or self._cleanup_hold or provider in self._setup_holds
                or (owner, provider) in self._inflight):
            raise ProviderSetupError("verified_sample_required")
        if not authorized():
            if self.durable:
                self._invalidate(row, "cancelled")
            raise ProviderSetupError("provider_authorization_ended", 401)
        if self.durable:
            return self._complete_binding(owner, provider, revision, manifest, row, authorized, inventory)
        context = self._context(provider, row, manifest, authorized)
        row.phase, row.verified_until = "setting_up", 0  # Consume before callback; never retry automatically.
        self._setup_holds.add(provider)
        try:
            result = self.finish(context)
            valid = (type(result) is SetupCompletion and result.completed is True
                     and isinstance(result.attempt_id, str)
                     and hmac.compare_digest(result.attempt_id, context.attempt_id)
                     and authorized())
            self._invalidate(row, "setup_simulated" if valid else "setup_unconfirmed")
            if valid:
                self._setup_holds.discard(provider)
        except Exception:
            self._invalidate(row, "setup_unconfirmed")
        return self.snapshot(owner)

    def _complete_binding(self, owner, provider, revision, manifest, row, authorized, inventory):
        """Synchronous precommit under the server's canonical control lock.

        No await, CAS refresh, import, runtime change or automatic retry here.
        Any error after calling save is conservatively uncertain: save may have
        replaced the file before its return/readback failed.
        """
        saving = False
        try:
            if not callable(inventory) or not 1 <= len(manifest["profiles"]) <= 128:
                raise ValueError
            records = inventory()  # Fresh internal records, never the public projection.
            endpoints = []
            aliases = set()
            for profile in manifest["profiles"]:
                endpoint = f"{profile['region']}:{profile['filename'][:-5]}"
                if endpoint.casefold() in aliases:
                    raise ValueError
                aliases.add(endpoint.casefold())
                matches = [record for record in records if record.endpoint_id.casefold() == endpoint.casefold()]
                if (len(matches) != 1 or matches[0].endpoint_id != endpoint
                        or matches[0].region != profile["region"]
                        or matches[0].status != "static_valid"
                        or matches[0].profile_sha256 != profile["sha256"]):
                    raise ValueError
                raw = self.library.profile(provider, profile["path"], expected_version=manifest["version"])
                if hashlib.sha256(raw).hexdigest() != profile["sha256"]:
                    raise ValueError
                endpoints.append(endpoint)
            # Reopen raw identity and all draft authorities after mapping, immediately
            # before the single CAS. The route also enters here only after its await.
            _, binding, current = self._check(owner, provider, revision)
            if (current is not row or row.cancelled.is_set() or not authorized()
                    or row.phase != "sample_verified" or self.clock() >= row.verified_until
                    or self._cleanup_hold or provider in self._setup_holds
                    or (owner, provider) in self._inflight):
                raise ValueError
            context = self._context(provider, row, manifest, authorized)
            # Mapping can take time: reopen the complete library, not only the
            # sample, then reinspect imported bytes before the final authority check.
            for profile in manifest["profiles"]:
                raw = self.library.profile(provider, profile["path"], expected_version=manifest["version"])
                if hashlib.sha256(raw).hexdigest() != profile["sha256"]:
                    raise ValueError
            fresh_records = inventory()
            for profile, endpoint in zip(manifest["profiles"], endpoints):
                matches = [record for record in fresh_records
                           if record.endpoint_id.casefold() == endpoint.casefold()]
                if (len(matches) != 1 or matches[0].endpoint_id != endpoint
                        or matches[0].region != profile["region"]
                        or matches[0].status != "static_valid"
                        or matches[0].profile_sha256 != profile["sha256"]):
                    raise ValueError
            _, fresh_binding, current = self._check(owner, provider, revision)
            if (current is not row or fresh_binding != binding or row.cancelled.is_set()
                    or not authorized() or row.phase != "sample_verified"
                    or self.clock() >= row.verified_until
                    or self._cleanup_hold or provider in self._setup_holds
                    or (owner, provider) in self._inflight):
                raise ValueError
            identity = {"provider_id": provider, "library_version": manifest["version"],
                        "manifest_sha256": binding}
            row.phase, row.verified_until = "setting_up", 0
            self._setup_holds.add(provider)
            saving = True
            self.accounts.save(
                expected_revision=context.configuration_revision, endpoint_ids=endpoints,
                username=context.username, password=context.password, provider_binding=identity,
            )
            self._invalidate(row, "binding_saved")
            self._setup_holds.discard(provider)
        except Exception:
            self._invalidate(row, "binding_unconfirmed" if saving else "binding_rejected")
            if saving:
                self._setup_holds.add(provider)
        try:
            return self.snapshot(owner)
        except Exception:
            self._invalidate(row, "binding_unconfirmed")
            self._setup_holds.add(provider)
            raise ProviderSetupError("provider_completion_unconfirmed", 503) from None

    def completion_delivery_failed(self, owner, provider):
        """Delivery is not a rollback boundary; reconciliation must read persistence."""
        row = self._drafts.get((owner, provider))
        if row is not None:
            self._invalidate(row, "binding_unconfirmed")
        self._setup_holds.add(provider)

    def cancel(self, owner, provider, revision):
        if self.durable:
            row = self._drafts.get((owner, provider))
            if not isinstance(revision, str) or revision != (row.revision if row else "none"):
                raise ProviderSetupError("provider_setup_changed")
        else:
            _, _, row = self._check(owner, provider, revision)
        if row and row.phase != "setup_simulated":
            self._invalidate(row, "cancelling" if (owner, provider) in self._inflight else "cancelled")
        return self.snapshot(owner)

    def cancel_owner(self, owner, *, others=False):
        for (identity, provider), row in self._drafts.items():
            matches = identity != owner if others else identity == owner
            if matches:
                self._invalidate(row, "cancelling" if (identity, provider) in self._inflight else "cancelled")
