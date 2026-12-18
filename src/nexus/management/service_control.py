"""Process-local service control; no runtime or qualification is enabled by default.

Only trusted Python integration supplies an adapter, execution context and live
qualification provider. HTTP callers supply intent/revision/impact acknowledgement,
never evidence or permission. Saved applied revisions are not runtime observations.
"""
from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
import hashlib
import hmac
import json
import math
from pathlib import Path
import time

from .configuration import ConfigurationError, ConfigurationStore
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry
from nexus.executors.connection_executor import ReleaseResult


class ControlError(ValueError):
    def __init__(self, status: int, reason: str, **details):
        super().__init__(reason)
        self.status, self.reason, self.details = status, reason, details


@dataclass(frozen=True)
class ServiceIntent:
    service_id: str
    configuration_revision: str
    desired_revision: int
    port: int
    endpoint_ids: tuple[str, ...]
    region: str


@dataclass(frozen=True)
class ExecutionContext:
    account_revision: str
    environment_revision: str
    authorized: bool = False


@dataclass(frozen=True)
class QualificationProof:
    service_id: str
    configuration_revision: str
    desired_revision: int
    endpoint_fingerprints: tuple[tuple[str, str], ...]
    account_revision: str
    environment_revision: str
    checked_at: float
    expires_at: float
    scope: str = "unverified"
    checks: frozenset[str] = frozenset()


@dataclass
class _Record:
    resource: ServiceIntent | None = None
    applied: ServiceIntent | None = None
    phase: str = "unknown"
    reason: str | None = None
    observed_at: float | None = None


# SL-7 safety disclosures: per-action recovery text, honest to the verified
# control behavior cited below (line numbers at slice base HEAD 1d77e8ab):
#   _plan :314-318 — stop/reconnect act on the retained record.resource intent
#     even when the desired configuration is missing or invalid; service_not_managed
#     only when no retained intent exists.
#   _run :427-441 — on failure the record enters cleanup_failed/operation_failed;
#     for non-stop actions one cleanup stop is attempted and, if it fails, the
#     cleanup intent is retained ("Retain cleanup intent; stop remains available
#     for retry").
#   shutdown :445-449 — walks every retained resource at shutdown.
# No retry is ever scheduled automatically, so no text promises one.
_RECOVERY_STOP_RECONNECT = (
    "Stop acts on the retained runtime intent even when the saved desired "
    "configuration is missing or invalid; reconnect uses the retained intent "
    "but requires the saved configuration to still match at plan time. With no "
    "retained intent the server refuses the action (service_not_managed). If "
    "the operation fails, the record surfaces cleanup_failed with its failure "
    "reason, and the retained cleanup intent is never silently dropped: it "
    "stays visible as cleanup_required, is walked at shutdown, and keeps Stop "
    "available for an operator-initiated retry. No retry is ever performed "
    "automatically."
)
_RECOVERY_START = (
    "If start fails, the record enters a cleanup state and one cleanup stop is "
    "attempted; if that cleanup also fails, the cleanup intent is retained so "
    "Stop remains available for an operator-initiated retry. No retained-intent "
    "start recovery is claimed, and no retry is ever performed automatically."
)


class ManagedServiceControl:
    """One configuration/control mutex and one process-lifetime applied ledger.

    Proofs must cover every selected endpoint and the exact current context.
    A future authorized qualification component must acquire them; this module
    does not run probes or convert static validity/dry-run into live evidence.
    """
    REQUIRED_CHECKS = frozenset({"authentication", "tunnel", "dns", "traffic"})
    MAX_PROOF_SECONDS = 300

    def __init__(self, store: ConfigurationStore, profiles_path: Path, *,
                 adapter=None, qualification_provider=None, context_provider=None,
                 clock=time.time):
        self.store, self.profiles_path = store, Path(profiles_path)
        self.adapter = adapter
        self.qualification_provider = qualification_provider
        self.context_provider = context_provider
        self.clock = clock
        self.lock = asyncio.Lock()
        self._revision = 0
        self._records: dict[str, _Record] = {}

    def _desired(self):
        try:
            return self.store.snapshot()
        except ConfigurationError:
            return None

    @staticmethod
    def _intent(snapshot, service_id):
        row = next((s for s in snapshot["services"] if s["service_id"] == service_id), None)
        if row is None:
            raise ControlError(404, "service_not_found")
        if not row["endpoint_ids"]:
            raise ControlError(409, "explicit_membership_required")
        return ServiceIntent(service_id, snapshot["revision"], row["desired_revision"],
                             row["port"], tuple(row["endpoint_ids"]), row["region"])

    def snapshot(self) -> dict:
        desired = self._desired()
        rows = {s["service_id"]: s for s in desired["services"] if s["service_id"]} if desired else {}
        try:
            admitted = frozenset(self.adapter.active_service_ids) if self.adapter is not None else None
            scope = self.adapter.scope if self.adapter is not None else "unavailable"
            if scope not in {"live", "dry_run", "unverified", "unavailable"}:
                scope = "unverified"
        except Exception:
            admitted, scope = None, "unverified"
        services = []
        for service_id in sorted(set(rows) | set(self._records)):
            record = self._records.get(service_id, _Record())
            admission = "unknown" if admitted is None else "active" if service_id in admitted else "inactive"
            applied = (record.phase == "active" and record.resource is not None
                       and admission == "active" and scope == "live")
            phase, reason = record.phase, record.reason
            if record.phase in {"active", "stopped"} and (
                admission == "unknown" or (record.phase == "active") != (admission == "active")
            ):
                phase, reason = "unknown", "runtime_admission_changed"
            if record.phase == "active" and scope != "live":
                phase, reason = "unknown", "runtime_execution_scope_changed"
            services.append({
                "service_id": service_id,
                "desired": rows.get(service_id),
                "applied": asdict(record.applied) if record.applied else None,
                "retained_intent": asdict(record.resource) if record.resource else None,
                "applied_scope": "process_lifetime",
                "runtime_applied": applied,
                "operation_pending": record.phase in {"starting", "stopping"},
                "cleanup_required": record.resource is not None and (
                    record.phase == "cleanup_failed" or (record.phase == "active" and not applied)),
                "observed": {
                    "lifecycle": phase, "availability": "unknown", "current_admission": admission,
                    "execution_scope": scope,
                    "observed_at": record.observed_at,
                    "coverage": "lifecycle_only" if record.observed_at is not None else "not_collected",
                    "reason": reason,
                },
                "action_impact_preview": self._action_impact_preview(service_id, record, desired),
            })
        return {
            "control_revision": self._revision,
            "configuration_revision": desired["revision"] if desired else None,
            "configuration_state": "available" if desired else "unavailable",
            "runtime_binding": "configured" if self.adapter is not None else "unavailable",
            "qualification_acquisition": (
                "resources_pending" if self._qualification_cleanup_pending()
                else "idle" if getattr(self, "_qualification_acquirer", None) is not None
                else "unavailable"
            ),
            "services": services,
        }

    def _qualification_cleanup_pending(self):
        acquisition = getattr(self, "_qualification_acquirer", None)
        if acquisition is None:
            return False
        try:
            return acquisition.cleanup_pending is not False
        except Exception:
            return True

    def _qualification_failure(self, intent):
        desired = self._desired()
        if desired is None or desired["revision"] != intent.configuration_revision:
            return "configuration_changed"
        if self.adapter is None or getattr(self.adapter, "scope", None) != "live":
            return "live_runtime_unavailable"
        try:
            if self.adapter.validate(intent) is not True:
                return "runtime_configuration_mismatch"
            if self.context_provider is None or self.qualification_provider is None:
                return "qualification_unavailable"
            context = self.context_provider()
            if not isinstance(context, ExecutionContext) or context.authorized is not True:
                return "execution_not_authorized"
            if not all(isinstance(v, str) and v for v in
                       (context.account_revision, context.environment_revision)):
                return "execution_context_unavailable"
            inventory = ProfileInventory(
                VPNRegistry(regions_dir=self.profiles_path, dry_run=True),
                allow_managed_auth=True,
            )
            records = {r.endpoint_id: r for r in inventory.snapshot()}
            if any(e not in records or records[e].status != "static_valid" for e in intent.endpoint_ids):
                return "selected_profiles_unqualified"
            fingerprints = tuple(sorted((e, records[e].evidence_sha256) for e in intent.endpoint_ids))
            executed = self.adapter.profile_fingerprints(intent)
            if executed is None:
                return "runtime_profiles_unverified"
            if executed != fingerprints:
                return "runtime_profile_scope_mismatch"
            proof = self.qualification_provider(intent)
            if not isinstance(proof, QualificationProof):
                return "qualification_unavailable"
            if (
                proof.scope != "live" or proof.checks != self.REQUIRED_CHECKS
                or proof.service_id != intent.service_id
                or proof.configuration_revision != intent.configuration_revision
                or proof.desired_revision != intent.desired_revision
                or tuple(sorted(proof.endpoint_fingerprints)) != fingerprints
                or proof.account_revision != context.account_revision
                or proof.environment_revision != context.environment_revision
            ):
                return "qualification_scope_mismatch"
            now = self.clock()
            times = (proof.checked_at, proof.expires_at, now)
            if (
                not all(type(v) in (int, float) and math.isfinite(v) for v in times)
                or not proof.checked_at <= now < proof.expires_at
                or not 0 < proof.expires_at - proof.checked_at <= self.MAX_PROOF_SECONDS
            ):
                return "qualification_stale"
        except Exception:
            return "qualification_unavailable"
        return None

    def _impact_facts(self, service_id, action, intent):
        """Pure impact facts shared by _plan and the snapshot preview.

        Adapter queries never raise out of here: a failed dependent lookup or
        reconnect probe is reported through the error flags instead, so callers
        keep their existing fail-closed blocker semantics.
        """
        shared = sorted(
            name for name, peer in self._records.items()
            if name != service_id and peer.resource is not None
            and set(peer.resource.endpoint_ids).intersection(intent.endpoint_ids)
        )
        dependents = []
        dependents_error = False
        if self.adapter is not None:
            try:
                # Authoritative runtime peers may predate this process-local
                # ledger. Include impact without pretending to adopt their state.
                dependents = sorted(set(self.adapter.routing_dependents(service_id)) - {service_id})
            except Exception:
                dependents_error = True
        external_shared = False
        reconnect_error = False
        if action == "reconnect" and self.adapter is not None:
            try:
                external_shared = self.adapter.reconnect_blocked(intent)
            except Exception:
                reconnect_error = True
        return {
            "shared": shared, "dependents": dependents, "external_shared": external_shared,
            "dependents_error": dependents_error, "reconnect_error": reconnect_error,
            # SL-7: static per-action safety disclosures, served verbatim with
            # every preview entry. _plan consumes only the named impact keys
            # above, so these never leak into the plan, its token, or its
            # allowed/blocker verdicts.
            "safety_disclosures": {
                "validation": {
                    "required_checks": sorted(self.REQUIRED_CHECKS),
                    "max_proof_seconds": self.MAX_PROOF_SECONDS,
                },
                "recovery": (_RECOVERY_START if action == "start"
                             else _RECOVERY_STOP_RECONNECT),
            },
        }

    def _action_impact_preview(self, service_id, record, desired):
        """Server-derived per-action impact classification for one service row.

        Read-only presentation evidence: never issues a token, never carries
        allowed/blocker verdicts, and never raises — an action whose intent or
        fact computation fails previews as null. Every non-null entry also
        carries the static safety_disclosures (validation requirements plus the
        per-action recovery text) computed in _impact_facts.
        """
        preview = {}
        for action in ("start", "stop", "reconnect"):
            try:
                if action == "start":
                    intent = self._intent(desired, service_id) if desired is not None else None
                else:
                    intent = record.resource
                if intent is None:
                    preview[action] = None
                    continue
                facts = self._impact_facts(service_id, action, intent)
                preview[action] = {
                    "shared_endpoint_services": facts["shared"],
                    "routing_dependents": facts["dependents"],
                    "untracked_shared_use": facts["external_shared"] is True and not facts["shared"],
                    "requires_acknowledgement": action != "start" and bool(facts["dependents"]),
                    "impact_complete": not facts["dependents_error"] and not facts["reconnect_error"],
                    "safety_disclosures": facts["safety_disclosures"],
                }
            except Exception:
                preview[action] = None
        return preview

    def _plan(self, service_id, action, expected_configuration_revision, expected_control_revision):
        if (not isinstance(service_id, str) or not service_id or not isinstance(action, str)
                or action not in {"start", "stop", "reconnect"}):
            raise ControlError(400, "invalid_control_request")
        if (type(expected_control_revision) is not int or expected_control_revision < 0
                or not isinstance(expected_configuration_revision, str)):
            raise ControlError(400, "invalid_control_revision")
        if expected_control_revision != self._revision:
            raise ControlError(409, "control_revision_changed")
        record = self._records.get(service_id, _Record())
        desired = self._desired()
        blocker = (
            "qualification_cleanup_required"
            if action in {"start", "reconnect"} and self._qualification_cleanup_pending()
            else None
        )
        if action == "start":
            if desired is None:
                raise ControlError(409, "configuration_unavailable")
            if desired["revision"] != expected_configuration_revision:
                raise ControlError(409, "configuration_changed")
            intent = self._intent(desired, service_id)
            if record.resource is not None:
                blocker = "stop_required_before_apply"
        else:
            # Stop uses retained applied/cleanup intent, even if desired config
            # is now missing, invalid, edited or qualification has expired.
            intent = record.resource
            if intent is None:
                raise ControlError(409, "service_not_managed")
            if action == "reconnect" and (
                desired is None or desired["revision"] != expected_configuration_revision
            ):
                raise ControlError(409, "configuration_changed")
        facts = self._impact_facts(service_id, action, intent)
        shared, dependents, external_shared = facts["shared"], facts["dependents"], facts["external_shared"]
        if facts["dependents_error"]:
            blocker = blocker or "impact_unavailable"
        if action == "reconnect" and shared:
            blocker = "shared_physical_reconnect_blocked"
        if action == "reconnect" and external_shared is not False:
            blocker = blocker or "shared_physical_reconnect_blocked"
        if facts["reconnect_error"]:
            blocker = blocker or "physical_reconnect_unqualified"
        if action in {"start", "reconnect"}:
            blocker = blocker or self._qualification_failure(intent)
            if action == "start" and blocker is None:
                try:
                    if service_id in self.adapter.active_service_ids:
                        blocker = "runtime_service_untracked"
                except Exception:
                    blocker = "runtime_observation_unavailable"
        elif self.adapter is None:
            blocker = blocker or "live_runtime_unavailable"
        impact = {"shared_endpoint_services": shared, "routing_dependents": dependents,
                  "untracked_shared_use": external_shared is True and not shared,
                  "requires_acknowledgement": action != "start" and bool(dependents)}
        token = hashlib.sha256(json.dumps({
            "revision": self._revision, "intent": asdict(intent), "action": action, "impact": impact,
        }, sort_keys=True).encode()).hexdigest() if impact["requires_acknowledgement"] else None
        return {
            "service_id": service_id, "action": action,
            "control_revision": self._revision,
            "configuration_revision": desired["revision"] if desired else None,
            "target": asdict(intent),
            "allowed": blocker is None, "blocker": blocker,
            "impact": impact, "impact_token": token,
        }, intent

    async def plan(self, service_id, action, expected_configuration_revision, expected_control_revision):
        async with self.lock:
            return self._plan(service_id, action, expected_configuration_revision, expected_control_revision)[0]

    async def act(self, service_id, action, expected_configuration_revision,
                  expected_control_revision, impact_token=None):
        async with self.lock:
            plan, intent = self._plan(
                service_id, action, expected_configuration_revision, expected_control_revision)
            if not plan["allowed"]:
                raise ControlError(409, plan["blocker"], impact=plan["impact"])
            if plan["impact_token"] is not None:
                if (not isinstance(impact_token, str) or not impact_token.isascii()
                        or not hmac.compare_digest(impact_token, plan["impact_token"])):
                    raise ControlError(409, "impact_acknowledgement_required", impact=plan["impact"])
            elif impact_token is not None:
                raise ControlError(409, "impact_changed")
            self._revision += 1
            record = self._records.setdefault(service_id, _Record())
            record.resource, record.reason = intent, None
            record.phase = "stopping" if action == "stop" else "starting"
            record.observed_at = self.clock()
            task = asyncio.create_task(self._run(action, intent), name=f"nexus-control-{action}")
            cancelled = False
            while not task.done():
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    cancelled = True
                except Exception:
                    break
            task.result()
            if cancelled:
                raise asyncio.CancelledError
            return {"outcome": "completed", **self.snapshot()}

    async def _run(self, action, intent):
        record = self._records.setdefault(intent.service_id, _Record())
        record.resource = intent
        record.phase, record.reason = ("stopping" if action == "stop" else "starting"), None
        record.observed_at = self.clock()
        qualification_error = None
        try:
            if action in {"stop", "reconnect"}:
                disposition = await self.adapter.stop(intent)
                record.resource = None
                if action == "reconnect" and (
                    not isinstance(disposition, ReleaseResult) or disposition.retained
                ):
                    qualification_error = "physical_reconnect_not_confirmed"
                    raise RuntimeError("Physical release was retained or unobserved")
            if action != "stop":
                failure = self._qualification_failure(intent)
                if failure:
                    qualification_error = failure
                    raise RuntimeError("Qualification changed before start")
                record.resource = intent
                await self.adapter.start(intent)
                failure = self._qualification_failure(intent)
                if failure:
                    qualification_error = failure
                    raise RuntimeError("Qualification changed during start")
                if intent.service_id not in self.adapter.active_service_ids:
                    qualification_error = "runtime_admission_not_confirmed"
                    raise RuntimeError("Runtime did not confirm service admission")
                record.applied, record.phase = intent, "active"
            else:
                record.phase = "stopped"
            record.observed_at = self.clock()
        except BaseException as exc:
            record.phase, record.reason = "cleanup_failed", "operation_failed"
            record.observed_at = self.clock()
            if action != "stop":
                try:
                    await self.adapter.stop(intent)
                    record.resource, record.phase = None, "failed"
                except BaseException:
                    pass  # Retain cleanup intent; stop remains available for retry.
            if isinstance(exc, asyncio.CancelledError):
                raise
            if qualification_error is not None:
                record.reason = qualification_error
                raise ControlError(409, qualification_error) from None
            raise ControlError(503, "operation_failed") from None
        finally:
            self._revision += 1

    async def shutdown(self):
        async with self.lock:
            failed = False
            for record in self._records.values():
                if record.resource is not None:
                    self._revision += 1
                    try:
                        await self._run("stop", record.resource)
                    except BaseException:
                        failed = True
            if failed:
                raise ControlError(503, "cleanup_failed")
