"""Explicit binding between saved management intent and the canonical runtime.

The trusted caller supplies the opaque configuration revision after constructing
the runtime from that exact desired file. This is not live qualification evidence.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from nexus.executors.connection_executor import ConnectionExecutor, ReleaseResult
from nexus.utilities.profile_inventory import ProfileInventory

if TYPE_CHECKING:
    from nexus.management.service_control import ServiceIntent
    from nexus.runtime import NexusRuntime


class RuntimeServiceAdapter:
    def __init__(
        self, runtime: NexusRuntime, configuration_revision: str, *,
        allow_managed_auth: bool = False,
    ) -> None:
        if type(allow_managed_auth) is not bool:
            raise TypeError("allow_managed_auth must be a boolean")
        if not isinstance(configuration_revision, str) or not configuration_revision:
            raise ValueError("A nonempty configuration revision binding is required")
        self._authority = object()
        runtime.bind_service_control(self._authority)
        self.runtime = runtime
        self.configuration_revision = configuration_revision
        self.allow_managed_auth = allow_managed_auth
        from .diagnostics import ServiceDiagnostics
        self.diagnostics = ServiceDiagnostics(self)
        runtime._diagnostic_observer = self.diagnostics.begin

    @property
    def scope(self) -> str:
        runtime_mode = self.runtime.dry_run
        executor_mode = getattr(getattr(self.runtime, "connection_executor", None), "dry_run", None)
        if runtime_mode is True or executor_mode is True:
            return "dry_run"
        if runtime_mode is False and executor_mode is False:
            return "live"
        return "unverified"

    @property
    def active_service_ids(self) -> frozenset[str]:
        """Delegate runtime lifecycle admission without adopting availability."""
        return self.runtime.active_service_ids

    def validate(self, intent: ServiceIntent) -> bool:
        service = self.runtime.services.get(intent.port)
        return bool(
            intent.configuration_revision == self.configuration_revision
            and service is not None
            and service.service_id == intent.service_id
            and service.desired_revision == intent.desired_revision
            and service.endpoint_ids
            and service.endpoint_ids == intent.endpoint_ids
            and self.runtime.port_map.get(intent.port) == intent.region
        )

    async def start(self, intent: ServiceIntent) -> None:
        if not self.validate(intent):
            raise ValueError("Service intent does not match the bound runtime configuration")
        await self.runtime.start_service(intent.service_id, authority=self._authority)

    def profile_fingerprints(self, intent: ServiceIntent) -> tuple[tuple[str, str], ...] | None:
        """Read selected profile/dependency evidence from this runtime's library.

        Static validity is not connectivity; callers must compare exact evidence
        with their approved library and qualification proof before applying.
        """
        if not self.validate(intent):
            return None
        try:
            registry = self.runtime.vpn_registry
            endpoints = registry.resolve_selected_endpoints(intent.endpoint_ids, ordered=False).endpoints
            if (
                len(endpoints) != len(intent.endpoint_ids)
                or {endpoint.endpoint_id for endpoint in endpoints} != set(intent.endpoint_ids)
            ):
                return None
            inventory = ProfileInventory(registry, allow_managed_auth=self.allow_managed_auth)
            records = [inventory.inspect(endpoint) for endpoint in endpoints]
            if any(record.status != "static_valid" for record in records):
                return None
            return tuple(sorted((record.endpoint_id, record.evidence_sha256) for record in records))
        except Exception:
            return None

    async def stop(self, intent: ServiceIntent) -> ReleaseResult | None:
        if not self.validate(intent):
            raise ValueError("Service intent does not match the bound runtime configuration")
        return await self.runtime.stop_service(intent.service_id, authority=self._authority)

    def reconnect_blocked(self, intent: ServiceIntent) -> bool:
        """Point-in-time engine ownership check, never proof of physical reset.

        Deliberately coupled to the canonical executor's bookkeeping: the managed
        ledger cannot see legacy claims or externally registered capabilities.
        Stop's actual release disposition must still be checked for late claims.
        """
        if not self.validate(intent):
            return True
        selected = set(intent.endpoint_ids)
        active = getattr(self.runtime, "active_service_ids", None)
        if active is None:
            return True
        # An active peer may not have a current claim but can acquire one on its
        # next request. Check runtime lifecycle, not just the management ledger.
        if any(
            service.service_id != intent.service_id and service.service_id in active
            and (service.endpoint_ids is None or selected.intersection(service.endpoint_ids))
            for service in self.runtime.services.values()
        ):
            return True
        executor = getattr(self.runtime, "connection_executor", None)
        controller = getattr(self.runtime, "_service_connection_controllers", {}).get(intent.service_id)
        if (
            not isinstance(executor, ConnectionExecutor) or controller is None
            or getattr(controller, "connection_executor", None) is not executor
            or getattr(controller, "service_id", None) != intent.service_id
            or getattr(controller, "config_revision", None) != intent.desired_revision
            or getattr(controller, "endpoint_ids", None) != intent.endpoint_ids
        ):
            return True
        token = getattr(controller, "_owner_token", None)
        state = executor._owners.get(token)
        if (
            token is None or state is None or state.closing or state.closed
            or executor._ownership_shutdown
            or state.service_id != intent.service_id
            or state.config_revision != intent.desired_revision
        ):
            return True
        if selected.intersection(executor._legacy_claims):
            return True
        if any(
            selected.intersection(other.claims)
            or any(other.pins.get(endpoint_id, 0) > 0 for endpoint_id in selected)
            for other_token, other in executor._owners.items() if other_token is not token
        ):
            return True
        # Aggregate pins also cover ownerless operations admitted before their
        # legacy claim is installed. Exclude this service's own admitted work.
        return any(
            executor._active_pins.get(endpoint_id, 0) > state.pins.get(endpoint_id, 0)
            for endpoint_id in selected
        )

    def routing_dependents(self, service_id: str) -> tuple[str, ...]:
        target = next(
            (port for port, service in self.runtime.services.items() if service.service_id == service_id),
            None,
        )
        if target is None:
            return ()
        return tuple(sorted(
            service.service_id
            for port, service in self.runtime.services.items()
            if service.service_id != service_id
            and service.service_id in self.runtime.active_service_ids
            and target in self.runtime.port_redistribution.get(port, ())
        ))
