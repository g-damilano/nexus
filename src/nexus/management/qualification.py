"""Trusted Python acquisition, not an HTTP proof or a platform VPN driver.

Live/isolated are assertions by a trusted injected adapter, not OS isolation
proof. No concrete platform driver is qualified here; the default denies.
Operations which outlive cancellation retain custody until explicit cleanup.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import math
import time

from .service_control import ControlError, ExecutionContext, QualificationProof, ServiceIntent
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


class QualificationError(ControlError):
    """Fixed, secret-free failure code."""

    def __init__(self, reason):
        # Probe implementations may themselves raise this class. Never forward
        # their arbitrary message or details as an acquisition error.
        codes = {
            "control_revision_changed", "configuration_changed", "account_scope_mismatch",
            "live_runtime_unavailable", "isolated_probe_unavailable", "execution_not_authorized",
            "execution_context_unavailable", "explicit_accounts_required",
            "selected_profiles_unqualified", "runtime_profile_scope_mismatch", "runtime_not_idle",
            "qualification_context_changed", "probe_timeout", "probe_cleanup_required",
            "invalid_qualification_request", "invalid_probe_time", "probe_observation_rejected",
            "qualification_stale", "qualification_request_rejected", "qualification_failed",
        }
        super().__init__(409, reason if type(reason) is str and reason in codes else "qualification_failed")


@dataclass(frozen=True)
class ProbeTarget:
    intent: ServiceIntent
    endpoint_id: str
    profile_fingerprint: str
    account_revision: str
    environment_revision: str
    started_at: float


@dataclass(frozen=True)
class ProbeObservation:
    target: ProbeTarget
    check: str
    passed: bool = False
    checked_at: float | None = None
    route_bound: bool = False
    scope: str = "unverified"


@dataclass(frozen=True)
class ProbeCleanup:
    target: ProbeTarget
    complete: bool = False


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


class QualificationAcquirer:
    """One control authority; quarantined operations cannot overlap a retry.

    timeout bounds each adapter operation (not the entire multi-endpoint attempt).
    Cancellation is requested but never assumed to have terminated an operation.
    retry_cleanup never records evidence, even after a late successful operation.
    A failed open without a session remains quarantined. Optional trusted
    probe.abort(target) is used only by retry_cleanup and must return exact
    ProbeCleanup(target, complete=True), after the open operation has terminated.
    """

    def __init__(self, control, accounts, registry, *, probe=None, timeout=10.0,
                 proof_ttl=60.0, clock=time.time):
        if not _finite(timeout) or timeout <= 0:
            raise ValueError("A positive finite operation timeout is required")
        if not _finite(proof_ttl) or not 0 < proof_ttl <= control.MAX_PROOF_SECONDS:
            raise ValueError("Proof lifetime must be positive and at most 300 seconds")
        if getattr(control, "_qualification_acquirer", None) is not None:
            raise ValueError("One acquisition authority is permitted per control")
        if getattr(control.qualification_provider, "__self__", None) is not registry:
            raise ValueError("Acquisition requires the control's proof registry")
        control._qualification_acquirer = self
        self.control, self.accounts, self.registry = control, accounts, registry
        self.probe, self.timeout, self.proof_ttl, self.clock = probe, timeout, proof_ttl, clock
        self._pending = None
        self._kind = None
        self._session = None
        self._target = None
        self._cleanup_task = None
        self._failed_open = False

    @property
    def cleanup_pending(self):
        """Global admission fence for the owning control; never a live result."""
        return (self._target is not None or self._session is not None
                or self._pending is not None or self._cleanup_task is not None
                or self._failed_open)

    @staticmethod
    def _valid_session(session):
        return (callable(getattr(session, "check", None))
                and callable(getattr(session, "close", None)))

    def _validate(self, intent, revision, baseline=None):
        c = self.control
        if c._revision != revision:
            raise QualificationError("control_revision_changed")
        desired = c._desired()
        if desired is None or desired["revision"] != intent.configuration_revision:
            raise QualificationError("configuration_changed")
        if c._intent(desired, intent.service_id) != intent:
            raise QualificationError("configuration_changed")
        if self.accounts.store is not c.store:
            raise QualificationError("account_scope_mismatch")
        adapter = c.adapter
        if adapter is None or adapter.scope != "live" or adapter.validate(intent) is not True:
            raise QualificationError("live_runtime_unavailable")
        if self.probe is None or self.probe.scope != "live" or self.probe.isolated is not True:
            raise QualificationError("isolated_probe_unavailable")
        context = c.context_provider() if c.context_provider else None
        if not isinstance(context, ExecutionContext) or context.authorized is not True:
            raise QualificationError("execution_not_authorized")
        if not all(isinstance(v, str) and v for v in
                   (context.account_revision, context.environment_revision)):
            raise QualificationError("execution_context_unavailable")
        account = self.accounts.snapshot()
        if (account["state"] != "managed"
                or account["configuration_revision"] != intent.configuration_revision
                or account["account_revision"] != context.account_revision):
            raise QualificationError("account_scope_mismatch")
        credentials = self.accounts.load_credentials(expected_revision=intent.configuration_revision)
        explicit = credentials.list_credentials()
        if not set(intent.endpoint_ids).issubset(explicit):
            raise QualificationError("explicit_accounts_required")
        records = {r.endpoint_id: r for r in ProfileInventory(
            VPNRegistry(regions_dir=c.profiles_path, dry_run=True),
            allow_managed_auth=True,
        ).snapshot()}
        if any(e not in records or records[e].status != "static_valid" for e in intent.endpoint_ids):
            raise QualificationError("selected_profiles_unqualified")
        fingerprints = tuple(sorted((e, records[e].evidence_sha256) for e in intent.endpoint_ids))
        if adapter.profile_fingerprints(intent) != fingerprints:
            raise QualificationError("runtime_profile_scope_mismatch")
        runtime = adapter.runtime
        executor = runtime.connection_executor
        if (adapter.active_service_ids or runtime.active_service_ids
                or runtime._started or runtime._cleanup_incomplete
                or runtime._managed_cleanup_incomplete or runtime._managed_stop_requests
                or runtime._listeners or runtime._controllers
                or runtime._runtime_lifecycle_lock.locked()
                or any(r.resource is not None or r.phase in {"starting", "stopping", "cleanup_failed"}
                       for r in c._records.values())
                or executor._connections or executor._legacy_claims
                or executor._active_pins or executor._ownership_tasks
                or executor._ownership_shutdown
                or any(not state.closed or state.claims or state.pins
                       for state in executor._owners.values())):
            raise QualificationError("runtime_not_idle")
        state = (context, fingerprints)
        if baseline is not None and state != baseline:
            raise QualificationError("qualification_context_changed")
        return state, explicit

    async def _bounded(self, kind, awaitable):
        self._kind = kind
        self._pending = asyncio.ensure_future(awaitable)
        try:
            done, _ = await asyncio.wait({self._pending}, timeout=self.timeout)
        except asyncio.CancelledError:
            self._pending.cancel()
            raise
        if not done:
            self._pending.cancel()
            raise QualificationError("probe_timeout")
        task = self._pending
        # Leave failed open/close operations in custody for cleanup to inspect.
        result = task.result()
        self._pending, self._kind = None, None
        return result

    async def _clean(self, allow_abort=False):
        """Never close concurrently with an open/check/earlier close."""
        try:
            if self._pending is not None:
                if not self._pending.done():
                    return False
                task, kind = self._pending, self._kind
                self._pending, self._kind = None, None
                try:
                    result = task.result()
                except BaseException:
                    # A failed/cancelled open cannot attest that it allocated no
                    # resources. Only explicit trusted abort can recover it.
                    if kind == "open":
                        self._failed_open = True
                else:
                    if kind == "open":
                        if self._valid_session(result):
                            self._session = result
                            self._failed_open = False
                        else:
                            self._session = None
                            self._failed_open = True
                    elif kind in {"close", "abort"} and self._cleanup_valid(result):
                        self._session, self._target = None, None
                        self._failed_open = False
                        return True
            if self._session is None:
                if self._failed_open and allow_abort:
                    abort = getattr(self.probe, "abort", None)
                    if callable(abort):
                        result = await self._bounded("abort", abort(self._target))
                        if self._cleanup_valid(result):
                            self._target, self._failed_open = None, False
                            return True
                return self._target is None
            result = await self._bounded("close", self._session.close())
            if not self._cleanup_valid(result):
                return False
            self._session, self._target = None, None
            return True
        except BaseException:
            return False

    def _cleanup_valid(self, result):
        return (type(result) is ProbeCleanup and result.target is self._target
                and result.complete is True)

    async def _cleanup(self, allow_abort=False):
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._clean(allow_abort))
        # asyncio.wait does not cancel the cleanup when the caller is cancelled.
        done, _ = await asyncio.wait({self._cleanup_task}, timeout=self.timeout)
        if not done:
            return False
        task, self._cleanup_task = self._cleanup_task, None
        return task.result()

    async def retry_cleanup(self):
        async with self.control.lock:
            try:
                clean = await self._cleanup(allow_abort=True)
            except asyncio.CancelledError:
                raise
            if not clean:
                raise QualificationError("probe_cleanup_required")
            return {"outcome": "cleaned", "proof_recorded": False}

    async def acquire(self, service_id, expected_configuration_revision, expected_control_revision):
        async with self.control.lock:
            if self.cleanup_pending:
                raise QualificationError("probe_cleanup_required")
            if (not isinstance(service_id, str) or not service_id
                    or not isinstance(expected_configuration_revision, str)
                    or type(expected_control_revision) is not int or expected_control_revision < 0):
                raise QualificationError("invalid_qualification_request")
            c = self.control
            intent = None
            error = None
            cancelled = False
            cleanup_started = False
            times = []
            try:
                desired = c._desired()
                if desired is None or desired["revision"] != expected_configuration_revision:
                    raise QualificationError("configuration_changed")
                intent = c._intent(desired, service_id)
                # Failed admission/attempts must not preserve a same-intent proof.
                self.registry.discard(intent)
                baseline, _ = self._validate(intent, expected_control_revision)
                for endpoint_id, fingerprint in baseline[1]:
                    _, explicit = self._validate(intent, expected_control_revision, baseline)
                    started = self.clock()
                    if not _finite(started):
                        raise QualificationError("invalid_probe_time")
                    target = ProbeTarget(intent, endpoint_id, fingerprint,
                                         baseline[0].account_revision,
                                         baseline[0].environment_revision, started)
                    self._target = target
                    cleanup_started = False
                    secret = explicit[endpoint_id]
                    # Establish custody before even invoking trusted Python:
                    # synchronous failures/nonawaitables may have allocated.
                    self._failed_open = True
                    session = await self._bounded(
                        "open", self.probe.open(target, (secret.username, secret.password)))
                    if not self._valid_session(session):
                        raise QualificationError("probe_cleanup_required")
                    self._session, self._failed_open = session, False
                    for check in ("authentication", "tunnel", "dns", "traffic"):
                        self._validate(intent, expected_control_revision, baseline)
                        observation = await self._bounded("check", self._session.check(check))
                        now = self.clock()
                        if (type(observation) is not ProbeObservation
                                or observation.target is not target or observation.check != check
                                or observation.passed is not True or observation.route_bound is not True
                                or observation.scope != "live" or not _finite(observation.checked_at)
                                or not _finite(now) or not started <= observation.checked_at <= now):
                            raise QualificationError("probe_observation_rejected")
                        times.append(observation.checked_at)
                    cleanup_started = True
                    if not await self._cleanup():
                        raise QualificationError("probe_cleanup_required")
                    self._validate(intent, expected_control_revision, baseline)
                self._validate(intent, expected_control_revision, baseline)
                now, checked = self.clock(), min(times)
                if not _finite(now) or not checked <= now < checked + self.proof_ttl:
                    raise QualificationError("qualification_stale")
                proof = QualificationProof(
                    intent.service_id, intent.configuration_revision, intent.desired_revision,
                    baseline[1], baseline[0].account_revision, baseline[0].environment_revision,
                    checked, checked + self.proof_ttl, scope="live", checks=c.REQUIRED_CHECKS)
                self.registry.record(proof)
                return {"outcome": "qualified", "service_id": service_id,
                        "endpoint_count": len(intent.endpoint_ids), "checked_at": checked,
                        "expires_at": proof.expires_at, "scope": "live"}
            except asyncio.CancelledError:
                cancelled = True
            except QualificationError as exc:
                error = exc.reason
            except ControlError:
                error = "qualification_request_rejected"
            except Exception:
                error = "qualification_failed"
            finally:
                if (error is not None or cancelled) and not cleanup_started:
                    try:
                        clean = await self._cleanup()
                        if not clean:
                            error = "probe_cleanup_required"
                    except asyncio.CancelledError:
                        cancelled = True
            if cancelled:
                raise asyncio.CancelledError
            raise QualificationError(error or "qualification_failed") from None
