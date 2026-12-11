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
from nexus.providers.acquisition import AcquisitionError, InactiveAcquisition, READY
from nexus.providers.public_data import public_profile
from nexus.utilities.secrets import encrypt_secret, decrypt_secret
from .configuration import RevisionConflict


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


@dataclass(frozen=True)
class _AcquisitionProof:
    row: _Draft = field(repr=False)
    owner: str = field(repr=False)
    release: object
    revision: str
    attempt_id: str
    configuration_revision: str
    draft_deadline: float
    proof_deadline: float
    sample_digest: str
    authority: tuple = field(repr=False)


class ProviderSetup:
    DRAFT_SECONDS = 600
    PROOF_SECONDS = 300
    OUTCOMES = {"success", "credentials_rejected", "network_error", "tunnel_error", "unsupported_profile"}

    def __init__(self, library, accounts, *, verifier=None, finish=None,
                 scope="unavailable", clock=time.monotonic, durable=False, acquisition=None):
        if (scope not in {"unavailable", "synthetic"}
                or (verifier is not None and (scope != "synthetic" or not callable(verifier)))
                or (finish is not None and (verifier is None or not callable(finish)
                                           or inspect.iscoroutinefunction(finish)))):
            raise ValueError("Only explicit synthetic provider setup adapters are supported.")
        if (type(durable) is not bool or (durable and (
                type(library) is not ProviderLibrary or verifier is None or finish is not None))):
            raise ValueError("Durable binding requires a validated library and explicit synthetic verifier.")
        if acquisition is not None and (
                type(acquisition) is not InactiveAcquisition or type(library) is not ProviderLibrary
                or durable or finish is not None
                or verifier is None or scope != "synthetic"):
            raise ValueError("Inactive acquisition requires separate explicit synthetic authority.")
        self.library, self.accounts = library, accounts
        self.durable = durable
        self.acquisition = acquisition
        self._acquisition_proofs = {}
        self.verifier, self.finish, self.scope, self.clock = verifier, finish, scope, clock
        self._drafts, self._inflight = {}, {}
        self._cleanup_hold = False
        self._setup_holds = set()

    def _descriptor(self, provider):
        try:
            if self.acquisition is not None:
                release = self.acquisition.release
                if provider != release.provider_id:
                    raise ProviderLibraryError("invalid_provider")
                return release, release  # Typed expected release, never a fabricated manifest.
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
            if self.durable or self.acquisition is not None:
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
        if self.acquisition is not None:
            release = self.acquisition.release
            entries = [{"id": release.provider_id, "name": release.provider_id,
                        "version": release.provider_version, "profile_count": release.profile_count,
                        "collection_state": "offered_not_installed"}]
        else:
            entries = self.library.catalogue()
        for entry in entries:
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
                "can_complete": bool(row and phase == "sample_verified"
                                      and (self.finish or self.durable or self.acquisition is not None)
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
        if self.acquisition is not None:
            projection.update({
                "completion_scope": "inactive_candidate", "presentation": "backend_only_ui_held",
                "applied": False, "profiles_imported": False, "accounts_changed": False,
                "candidate": self.acquisition.observe(),
            })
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
        if self.acquisition is not None:
            self._acquisition_eligible(self.acquisition)
        try:
            key = self.accounts._key()
            row = _Draft(binding, config_revision, self.clock(),
                         username=encrypt_secret(username, key), password=encrypt_secret(password, key))
        except Exception:
            raise ProviderSetupError("provider_account_state_unavailable", 503) from None
        self._drafts[(owner, provider)] = row
        self._acquisition_proofs.pop((owner, provider), None)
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
        if self.acquisition is not None:
            return await self._verify_acquisition(owner, provider, revision, consent, authorized)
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

    @staticmethod
    def _endpoint_id(profile):
        return f"{profile['region']}:{profile['filename'][:-5]}"

    def discard_saved(self, owner, provider, row, phase="saved_account_unconfirmed"):
        """Clear only a captured saved-stage row, never select a newer draft."""
        if row is not None:
            self._invalidate(row, phase)
            if self._drafts.get((owner, provider)) is row:
                self._acquisition_proofs.pop((owner, provider), None)

    def _saved_gates(self, owner, provider):
        if self.verifier is None:
            raise ProviderSetupError("sample_verifier_unavailable", 503)
        if (self.scope != "synthetic" or self.durable is not True
                or type(self.library) is not ProviderLibrary or self.acquisition is not None):
            raise ProviderSetupError("provider_saved_account_unsupported")
        if (owner, provider) in self._inflight or self._cleanup_hold:
            raise ProviderSetupError("sample_cleanup_or_test_pending")
        if provider in self._setup_holds:
            raise ProviderSetupError("provider_setup_unconfirmed")
        if (owner, provider) not in self._drafts and len(self._drafts) >= 64:
            raise ProviderSetupError("provider_setup_capacity", 503)

    def stage_saved(self, owner, provider, revision, expected_configuration_revision, *, authorized):
        """Explicit raw-bound sample reuse; caller holds control lock, no awaits.

        Return the public snapshot and captured row separately so delivery failure
        can clear that row without selecting a different owner/provider attempt.
        Ordinary manual stage intentionally retains its existing behavior.
        """
        if (type(expected_configuration_revision) is not str
                or len(expected_configuration_revision) != 64
                or any(c not in "0123456789abcdef" for c in expected_configuration_revision)):
            raise ProviderSetupError("invalid_provider_fields", 400)
        if self.verifier is None:
            raise ProviderSetupError("sample_verifier_unavailable", 503)
        if (self.scope != "synthetic" or self.durable is not True
                or type(self.library) is not ProviderLibrary or self.acquisition is not None):
            raise ProviderSetupError("provider_saved_account_unsupported")
        with self.accounts.store._lock:
            if not authorized():
                raise ProviderSetupError("provider_authorization_ended", 401)
            self._saved_gates(owner, provider)
            previous = self._drafts.get((owner, provider))
            if type(revision) is not str or revision != (previous.revision if previous else "none"):
                raise ProviderSetupError("provider_setup_changed")
            candidate, phase = None, "lookup"
            try:
                manifest, binding, current = self._check(owner, provider, revision)
                if current is not previous:
                    raise ProviderSetupError("provider_setup_changed")
                sample = manifest["profiles"][0]
                endpoint = self._endpoint_id(sample)
                if sum(self._endpoint_id(p).casefold() == endpoint.casefold()
                       for p in manifest["profiles"]) != 1:
                    raise ValueError
                key = self.accounts._key()
                saved = self.accounts.load_provider_sample(
                    provider_id=provider, library_version=manifest["version"], manifest_sha256=binding,
                    sample_endpoint_id=endpoint, expected_revision=expected_configuration_revision)
                if saved.configuration_revision != expected_configuration_revision:
                    raise RevisionConflict("Configuration changed; reload before editing.")
                phase = "prepare"
                candidate = _Draft(binding, saved.configuration_revision, self.clock(),
                    username=encrypt_secret(saved.username, key), password=encrypt_secret(saved.password, key))
                del saved
                self._saved_gates(owner, provider)
                fresh_manifest, fresh_binding = self._descriptor(provider)
                content, _ = self.accounts.store._read()
                self.accounts.store._check_revision(content, candidate.config_revision)
                if (fresh_binding != binding or fresh_manifest != manifest
                        or self.accounts._key() != key):
                    raise ProviderSetupError("provider_account_or_library_changed")
                if not authorized():
                    raise ProviderSetupError("provider_authorization_ended", 401)
                self._saved_gates(owner, provider)
                if (self._drafts.get((owner, provider)) is not previous
                        or revision != (previous.revision if previous else "none")
                        or self.clock() - candidate.created >= self.DRAFT_SECONDS
                        or (previous is not None and self.clock() - previous.created >= self.DRAFT_SECONDS)):
                    raise ProviderSetupError("provider_setup_changed")
                if previous is not None:
                    self.discard_saved(owner, provider, previous, "cancelled")
                self._drafts[(owner, provider)] = candidate
                self._acquisition_proofs.pop((owner, provider), None)
                return self.snapshot(owner), candidate
            except RevisionConflict:
                self.discard_saved(owner, provider, previous, "account_state_changed")
                self.discard_saved(owner, provider, candidate, "account_state_changed")
                raise ProviderSetupError("provider_account_state_changed") from None
            except ProviderSetupError as error:
                failure_phase = ("saved_account_unavailable"
                                 if error.reason == "provider_account_state_unavailable"
                                 else "account_state_changed"
                                 if previous is not None and previous.phase == "account_state_changed"
                                 else "saved_account_unconfirmed")
                self.discard_saved(owner, provider, previous, failure_phase)
                self.discard_saved(owner, provider, candidate, failure_phase)
                if error.reason == "provider_account_state_unavailable":
                    raise ProviderSetupError("provider_saved_account_unavailable", 503) from None
                raise
            except asyncio.CancelledError:
                self.discard_saved(owner, provider, previous)
                self.discard_saved(owner, provider, candidate)
                raise
            except Exception:
                reason = "saved_account_unavailable" if phase == "lookup" else "saved_account_unconfirmed"
                self.discard_saved(owner, provider, previous, reason)
                self.discard_saved(owner, provider, candidate, reason)
                raise ProviderSetupError("provider_" + reason, 503) from None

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
                endpoint = self._endpoint_id(profile)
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
            self._invalidate(row, "candidate_unconfirmed" if self.acquisition is not None else "binding_unconfirmed")
        self._setup_holds.add(provider)

    def cancel(self, owner, provider, revision):
        if self.durable or self.acquisition is not None:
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

    def _acquisition_eligible(self, acquisition):
        if acquisition.intent == "configured_update":
            snapshot = self.accounts.snapshot()
            if (snapshot["state"] != "managed" or not any(
                    entry.get("provider_binding", {}).get("provider_id") == acquisition.release.provider_id
                    for entry in snapshot["accounts"])):
                raise AcquisitionError("authority_changed")

    def _acquisition_guard(self, owner, provider, row, acquisition, release, revision,
                           attempt, phase, deadline, configuration_revision, authorized, authority):
        self._acquisition_eligible(acquisition)
        current_configuration = self._account_revision()
        authority_current, now = authorized(), self.clock()
        if (self.acquisition is not acquisition or acquisition.release != release
                or (acquisition.plan, acquisition.transport, acquisition.intent, acquisition._roots) != authority
                or self._drafts.get((owner, provider)) is not row or row.binding != release
                or row.revision != revision or row.phase != phase or row.cancelled.is_set()
                or not authority_current or now >= deadline
                or row.config_revision != configuration_revision
                or current_configuration != configuration_revision or self._cleanup_hold
                or provider in self._setup_holds
                or self._inflight.get((owner, provider)) is not attempt):
            raise AcquisitionError("authority_changed")

    async def _verify_acquisition(self, owner, provider, revision, consent, authorized):
        release, _, row = self._check(owner, provider, revision)
        if consent is not True:
            raise ProviderSetupError("sample_consent_required", 400)
        if (row is None or not row.username or self._cleanup_hold
                or provider in self._setup_holds or (owner, provider) in self._inflight
                or len(self._inflight) >= 2):
            raise ProviderSetupError("sample_test_not_available")
        acquisition = self.acquisition
        authority = (acquisition.plan, acquisition.transport, acquisition.intent, acquisition._roots)
        deadline = row.created + self.DRAFT_SECONDS
        configuration_revision = row.config_revision
        attempt, attempt_id = object(), secrets.token_urlsafe(24)
        phase = "sample_acquiring"
        row.phase = phase
        self._inflight[(owner, provider)] = attempt
        guard = lambda: self._acquisition_guard(
            owner, provider, row, acquisition, release, revision, attempt,
            phase, deadline, configuration_revision, authorized, authority)
        verifier_started = False
        try:
            guard()
            profile = await acquisition.sample(
                attempt_id=attempt_id, cancelled=row.cancelled, guard=guard,
                remaining=lambda: deadline - self.clock())
            guard()
            key = self.accounts._key()
            context = SampleContext(
                provider, release.provider_version, configuration_revision, attempt_id,
                decrypt_secret(row.username, key), decrypt_secret(row.password, key),
                profile, row.cancelled, authorized)
            phase = row.phase = "sample_testing"
            guard()
            verifier_started = True
            result = await asyncio.wait_for(self.verifier(context), timeout=max(0, deadline - self.clock()))
            guard()
            valid = (type(result) is SampleResult and type(result.attempt_id) is str
                     and hmac.compare_digest(result.attempt_id, attempt_id)
                     and result.outcome in self.OUTCOMES and result.cleanup_confirmed is True)
            if not valid:
                self._cleanup_hold = True
                self._invalidate(row, "cleanup_unconfirmed")
            elif result.outcome != "success":
                self._invalidate(row, result.outcome)
            else:
                row.phase, row.revision = "sample_verified", secrets.token_urlsafe(18)
                row.verified_until = min(self.clock() + self.PROOF_SECONDS, deadline)
                self._acquisition_proofs[(owner, provider)] = _AcquisitionProof(
                    row, owner, release, row.revision, attempt_id, configuration_revision,
                    deadline, row.verified_until, hashlib.sha256(profile).hexdigest(), authority)
        except asyncio.CancelledError:
            self._cleanup_hold = True
            self._invalidate(row, "cleanup_unconfirmed")
            raise
        except Exception:
            # No failed stream/verifier cleanup can become confirmed proof.
            self._cleanup_hold = True
            self._invalidate(row, "cleanup_unconfirmed" if verifier_started else "sample_rejected")
        finally:
            if self._inflight.get((owner, provider)) is attempt:
                self._inflight.pop((owner, provider), None)
        return self.snapshot(owner)

    async def acquire(self, owner, provider, revision, *, authorized, lock):
        """Consume server-owned proof; short locks never span awaited transport."""
        attempt = object()
        row = None
        acquisition = self.acquisition
        consumed = False
        try:
            async with lock:
                release, _, row = self._check(owner, provider, revision)
                proof = self._acquisition_proofs.get((owner, provider))
                if (type(proof) is not _AcquisitionProof or proof.row is not row
                        or proof.owner != owner or proof.release != release or proof.revision != revision
                        or proof.sample_digest != release.sample.profile_sha256
                        or row.verified_until != proof.proof_deadline):
                    raise ProviderSetupError("verified_sample_required")
                deadline = min(proof.proof_deadline, proof.draft_deadline)
                self._acquisition_guard(
                    owner, provider, row, acquisition, release, revision, None,
                    "sample_verified", deadline, proof.configuration_revision, authorized, proof.authority)
                self._acquisition_proofs.pop((owner, provider))
                self._inflight[(owner, provider)] = attempt
                row.phase = "candidate_acquiring"
                row.username = row.password = ""
                row.verified_until = 0
                consumed = True
            guard = lambda: self._acquisition_guard(
                owner, provider, row, acquisition, release, revision, attempt,
                "candidate_acquiring", deadline, proof.configuration_revision, authorized, proof.authority)
            guard()
            downloaded = await acquisition.download(
                attempt_id=proof.attempt_id, cancelled=row.cancelled, guard=guard,
                remaining=lambda: deadline - self.clock())
            guard()
            # The consuming setup reads the real candidate, not callback success.
            reader = ProviderLibrary(acquisition.plan.destination / "library")
            descriptor = reader.descriptor(provider)
            if descriptor != downloaded or descriptor["manifest_sha256"] != release.manifest_sha256:
                raise AcquisitionError("readback_failed")
            for profile in descriptor["manifest"]["profiles"]:
                public_profile(reader.profile(provider, profile["path"], expected_version=release.provider_version))
            guard()
            async with lock:
                guard()
                published = acquisition.publish(guard)
                guard()
                if published != descriptor:
                    raise AcquisitionError("readback_failed")
                self._invalidate(row, "candidate_ready")
        except asyncio.CancelledError:
            if consumed:
                acquisition.failed("cancelled")
                self._setup_holds.add(provider)
            if row is not None:
                self._invalidate(row, "candidate_unconfirmed" if consumed else "cancelled")
            raise
        except ProviderSetupError:
            if not consumed:
                raise
            acquisition.failed("authority_changed")
            self._setup_holds.add(provider)
            self._invalidate(row, "candidate_unconfirmed" if
                             (acquisition.plan.destination / READY).exists() else "candidate_rejected")
        except Exception as error:
            if consumed:
                acquisition.failed(error.reason if type(error) is AcquisitionError else "readback_failed")
                self._setup_holds.add(provider)
                self._invalidate(row, "candidate_unconfirmed" if
                                 (acquisition.plan.destination / READY).exists() else "candidate_rejected")
            else:
                if row is not None:
                    self._invalidate(row, "candidate_rejected")
                raise ProviderSetupError("provider_acquisition_unavailable", 409) from None
        finally:
            if self._inflight.get((owner, provider)) is attempt:
                self._inflight.pop((owner, provider), None)
        return self.snapshot(owner)
