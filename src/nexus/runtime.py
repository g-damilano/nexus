"""Runtime orchestrator that wires all Nexus components together."""
from __future__ import annotations

import asyncio
import contextlib
import copy
import random
import os
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Optional

from nexus.config import LISTENER_HOST, PROXY_PORTS, PROXY_PORT_REDISTRIBUTION
from nexus.logger import get_logger
from nexus.proxy.proxy_controller import ProxyController
from nexus.proxy.proxy_listener import ProxyListener
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.tracers.transaction_tracer import TransactionTracer
from nexus.utilities.credentials_store import CredentialsStore
from nexus.utilities.vpn_registry import EndpointInfo, VPNRegistry
from nexus.utilities.logger import Logger
from nexus.executors.connection_executor import ConnectionExecutor, ReleaseResult
from nexus.controllers.connection_controller import ConnectionController
from nexus.database.db_handler import DBHandler, DBMapper
from nexus.wrappers.http_wrapper import HTTPWrapper
from nexus.wrappers.https_wrapper import HTTPSWrapper
from nexus.observability.prometheus import PrometheusCollector
from nexus.observability.metrics_server import MetricsServer
from nexus.runtime_config import RuntimeConfig, RegionRoleSettings, ServiceConfig, default_vpn_pool_roles, validate_services
from nexus.debug.connection_flow_tracer import ConnectionFlowTracer, TRACE_ENV_VAR


class NexusRuntime:
    """Compose and manage the full Nexus stack.

    The runtime is responsible for instantiating shared infrastructure (registry,
    tracers, executors), spinning up proxy listeners per configured port, and
    coordinating graceful shutdown. It also provides a metrics loop that polls
    controller/tracer aggregates at a configurable cadence so higher-level
    orchestrators can plug in observability or adaptive behaviour.
    """

    def __init__(
        self,
        *,
        host: str = LISTENER_HOST,
        port_map: Optional[Dict[int, str]] = None,
        port_redistribution: Optional[Dict[int, Iterable[int]]] = None,
        vpn_pool_roles: Optional[Dict[str, RegionRoleSettings]] = None,
        services: Optional[Dict[int, ServiceConfig]] = None,
        dry_run: bool = True,
        metrics_interval: float = 30.0,
        db_handler: Optional[DBHandler] = None,
        credentials_store: Optional[CredentialsStore] = None,
        logger: Optional[Logger] = None,
        enable_metrics_server: bool = False,
        metrics_server_host: str = "127.0.0.1",
        metrics_server_port: int = 8001,
        prometheus_collector: Optional[PrometheusCollector] = None,
        vpn_dns_fallback: Optional[Iterable[str]] = None,
        vpn_dns_region_fallback: Optional[Dict[str, Iterable[str]]] = None,
        vpn_registry: Optional[VPNRegistry] = None,
        dns_state_path: Optional[Path] = None,
        applied_revision_writer: Optional[Callable[..., Any]] = None,
    ) -> None:
        self.host = host
        self.port_map = dict(port_map or PROXY_PORTS)
        self.port_redistribution = {
            int(ingress): tuple(int(port) for port in targets)
            for ingress, targets in (port_redistribution or PROXY_PORT_REDISTRIBUTION).items()
            if targets
        }
        self.vpn_pool_roles = copy.deepcopy(vpn_pool_roles or default_vpn_pool_roles())
        self.services = validate_services(
            {} if services is None else services, self.port_map, self.port_redistribution
        )
        self.dry_run = dry_run
        self.metrics_interval = metrics_interval
        self.logger = logger or get_logger("NexusRuntime", dry_run=dry_run)

        self.db_handler = db_handler or DBHandler()
        self.db_mapper = DBMapper()
        self.credentials_store = credentials_store or CredentialsStore(dry_run=dry_run)

        self.prometheus_collector = prometheus_collector or (
            PrometheusCollector() if enable_metrics_server else None
        )

        self.vpn_registry = vpn_registry if vpn_registry is not None else VPNRegistry(
            port_region_map=self.port_map,
            dry_run=dry_run,
        )
        self.transaction_tracer = TransactionTracer(
            dry_run=dry_run,
            db_handler=self.db_handler,
            db_mapper=self.db_mapper,
            prometheus_collector=self.prometheus_collector,
        )
        self.connection_executor = ConnectionExecutor(
            credentials_store=self.credentials_store,
            state_path=dns_state_path,
            dry_run=dry_run,
            fallback_dns_servers=vpn_dns_fallback,
            region_fallback_dns=vpn_dns_region_fallback,
            prometheus_collector=self.prometheus_collector,
        )
        self.vpn_dns_fallback = tuple(vpn_dns_fallback or ())
        self.vpn_dns_region_fallback = {
            region: tuple(values)
            for region, values in (vpn_dns_region_fallback or {}).items()
            if values
        }
        self._connection_flow_tracer: Optional[ConnectionFlowTracer] = None
        if os.environ.get(TRACE_ENV_VAR):
            tracer = ConnectionFlowTracer(self.connection_executor)
            tracer.attach()
            self._connection_flow_tracer = tracer
            self.logger.info(
                "Connection flow tracing enabled",
                flag=TRACE_ENV_VAR,
            )
        self.enable_metrics_server = enable_metrics_server
        self.metrics_server_host = metrics_server_host
        self.metrics_server_port = metrics_server_port
        self._metrics_server: Optional[MetricsServer] = None

        self._connection_tracers: Dict[str, ConnectionTracer] = {}
        self._controllers: Dict[int, ProxyController] = {}
        self._service_connection_controllers: Dict[str, ConnectionController] = {}
        self._listeners: Dict[int, ProxyListener] = {}
        self._metrics_task: Optional[asyncio.Task[None]] = None
        self._shutdown_event = asyncio.Event()
        self._started = False
        self._cleanup_incomplete = False
        self._runtime_lifecycle_lock = asyncio.Lock()
        self._managed_mode = False
        self._managed_active_service_ids: set[str] = set()
        self._managed_cleanup_incomplete: set[str] = set()
        self._managed_stop_requests: Dict[str, int] = {}
        self._managed_control_authority: object | None = None
        self._applied_revision_writer = applied_revision_writer

    # ------------------------------------------------------------------
    # Lifecycle helpers
    async def start(self) -> None:
        async with self._runtime_lifecycle_lock:
            if self._managed_control_authority is not None:
                raise RuntimeError("Cannot mix full-runtime start with bound managed service control")
            if self._managed_mode:
                raise RuntimeError("Cannot mix full-runtime and managed service lifecycle; stop first")
            if self._cleanup_incomplete:
                raise RuntimeError("Runtime cleanup is incomplete; retry stop before starting")
            if self._started:
                return
            if self._controllers or self._listeners or self._service_connection_controllers:
                raise RuntimeError("Runtime cleanup is incomplete; retry stop before starting")
            try:
                await self._start_runtime()
            except BaseException:
                await self._finish_stop()
                raise

    async def _start_runtime(self) -> None:
        if self._started:
            return

        for service in self.services.values():
            service.validate_activation()
        self._shutdown_event.clear()
        for port, region in self.port_map.items():
            controller = self._create_proxy_controller(port)
            listener = ProxyListener(
                host=self.host,
                port=port,
                controller=controller,
                dry_run=self.dry_run,
            )
            self._controllers[port] = controller
            self._listeners[port] = listener

        await asyncio.gather(*(listener.start() for listener in self._listeners.values()))
        await self._warm_initial_connections()
        self._metrics_task = asyncio.create_task(self._metrics_loop(), name="nexus-metrics-loop")
        if self.enable_metrics_server and self.prometheus_collector:
            self._metrics_server = MetricsServer(
                self.prometheus_collector,
                host=self.metrics_server_host,
                port=self.metrics_server_port,
            )
            port = await self._metrics_server.start_http_server()
            self.logger.info("Metrics server listening", host=self.metrics_server_host, port=port)

        self._started = True
        self.logger.info(
            "Nexus runtime started",
            host=self.host,
            ports=list(self.port_map.keys()),
            dry_run=self.dry_run,
        )

    async def run_forever(self) -> None:
        await self.start()
        await self._shutdown_event.wait()

    async def stop(self) -> None:
        if self._managed_mode:
            self._managed_active_service_ids.clear()
            self._managed_cleanup_incomplete.update(self._service_connection_controllers)
            for controller in self._controllers.values():
                controller.close_admission()
        async with self._runtime_lifecycle_lock:
            await self._finish_stop()

    def _managed_service(self, service_id: str) -> tuple[int, ServiceConfig]:
        for port, service in self.services.items():
            if service.service_id == service_id:
                service.validate_activation()
                if not service.endpoint_ids:
                    raise ValueError("Managed service requires nonempty explicit endpoint membership")
                return port, service
        raise ValueError("Unknown managed service")

    def bind_service_control(self, authority: object) -> None:
        """Claim one process-lifetime control capability; never exposed in status."""
        if authority is None:
            raise ValueError("Service control authority must not be None")
        if self._managed_control_authority is not None:
            raise RuntimeError("Managed service control authority is already bound")
        if self._runtime_lifecycle_lock.locked():
            raise RuntimeError("Cannot bind service control during a runtime lifecycle operation")
        if self._started or self._cleanup_incomplete or (
            not self._managed_mode and (
                self._controllers or self._listeners or self._service_connection_controllers
            )
        ):
            raise RuntimeError("Cannot bind service control in full-runtime mode or incomplete global cleanup")
        self._managed_control_authority = authority

    def _require_service_control_authority(self, authority: object | None) -> None:
        if self._managed_control_authority is not None and authority is not self._managed_control_authority:
            raise RuntimeError("Bound managed service control authority is required")

    async def start_service(self, service_id: str, *, authority: object | None = None) -> None:
        """Start one explicit service using the runtime's existing owner/cache."""
        self._require_service_control_authority(authority)
        async with self._runtime_lifecycle_lock:
            self._require_service_control_authority(authority)
            port, service = self._managed_service(service_id)
            if self._started or self._cleanup_incomplete:
                raise RuntimeError("Cannot mix managed service and full-runtime lifecycle")
            if self._managed_stop_requests.get(service_id):
                raise RuntimeError("Service stop is pending; retry after stop completes")
            if service_id in self._managed_cleanup_incomplete:
                raise RuntimeError("Service cleanup is incomplete; retry stop before starting")
            if service_id in self._managed_active_service_ids:
                return
            if not self._managed_mode and (
                self._controllers or self._listeners or self._service_connection_controllers
            ):
                raise RuntimeError("Runtime cleanup is incomplete; retry stop before starting")
            self._managed_mode = True
            try:
                proxy = self._create_proxy_controller(port)
                self._controllers[port] = proxy
                owner = proxy._prepare_connection_controller(port, self.port_map[port])
                endpoints = self.vpn_registry.resolve_selected_endpoints(service.endpoint_ids).endpoints
                if not endpoints:
                    raise RuntimeError("No selected endpoints available for managed service")
                # Warm through the same owner as dispatch, before listener exposure.
                # Connectivity diagnostics belong to separately qualified operations.
                last_error = None
                for endpoint in endpoints:
                    try:
                        await owner.warm_endpoint(endpoint)
                        break
                    except Exception as exc:
                        last_error = exc
                else:
                    raise RuntimeError("Managed service warmup failed") from last_error
                listener = ProxyListener(
                    host=self.host, port=port, controller=proxy, dry_run=self.dry_run
                )
                self._listeners[port] = listener
                await listener.start()
                if (
                    self._managed_stop_requests.get(service_id)
                    or service_id in self._managed_cleanup_incomplete
                ):
                    raise RuntimeError("Service stop is pending; retry after stop completes")
                self._managed_active_service_ids.add(service_id)
                # Persist the activation claim only after success; any writer
                # failure tears the service down again (fail closed).
                if self._applied_revision_writer is not None:
                    self._applied_revision_writer(
                        service_id=service_id,
                        desired_revision=service.desired_revision,
                    )
            except BaseException:
                await self._finish_service_stop(service_id, port)
                raise

    async def stop_service(self, service_id: str, *, authority: object | None = None) -> ReleaseResult | None:
        self._require_service_control_authority(authority)
        port, _ = self._managed_service(service_id)
        if self._started or (
            not self._managed_mode and (
                self._controllers or self._listeners or self._service_connection_controllers
                or self._cleanup_incomplete
            )
        ):
            raise RuntimeError("Cannot stop a managed service in full-runtime mode")
        self._managed_stop_requests[service_id] = self._managed_stop_requests.get(service_id, 0) + 1
        self._managed_active_service_ids.discard(service_id)
        # A caller cancelled while waiting for the runtime lock must still leave
        # a retry fence; admission has already closed and references remain.
        self._managed_cleanup_incomplete.add(service_id)
        proxy = self._controllers.get(port)
        if proxy is not None:
            proxy.close_admission()
        try:
            async with self._runtime_lifecycle_lock:
                self._require_service_control_authority(authority)
                if self._started:
                    raise RuntimeError("Cannot stop a managed service in full-runtime mode")
                return await self._finish_service_stop(service_id, port)
        finally:
            self._managed_stop_requests[service_id] -= 1
            if not self._managed_stop_requests[service_id]:
                del self._managed_stop_requests[service_id]

    async def _finish_service_stop(self, service_id: str, port: int) -> ReleaseResult | None:
        cleanup = asyncio.create_task(self._stop_service(service_id, port), name=f"service-{port}-stop")
        cancelled = False
        while not cleanup.done():
            try:
                await asyncio.shield(cleanup)
            except asyncio.CancelledError:
                cancelled = True
            except Exception:
                break
        result = cleanup.result()
        if cancelled:
            raise asyncio.CancelledError
        return result

    async def _stop_service(self, service_id: str, port: int) -> ReleaseResult | None:
        self._managed_active_service_ids.discard(service_id)
        self._managed_cleanup_incomplete.add(service_id)
        proxy = self._controllers.get(port)
        if proxy is not None:
            proxy.close_admission()
        listener = self._listeners.get(port)
        if listener is not None:
            await listener.stop()
        if proxy is not None:
            await proxy.transaction_controller.shutdown()
        # A proxy's local cache may include redistributed peers: never shut those.
        owner = self._service_connection_controllers.get(service_id)
        disposition = None
        if owner is not None:
            prior_token = owner._owner_token
            await owner.shutdown()
            if prior_token is not None:
                release = owner.status().get("details", {}).get("endpoint_release")
                if isinstance(release, dict) and "released" in release and "retained" in release:
                    disposition = ReleaseResult(tuple(release["released"]), tuple(release["retained"]))
        self._listeners.pop(port, None)
        self._controllers.pop(port, None)
        self._service_connection_controllers.pop(service_id, None)
        self._connection_tracers.pop(f"service:{service_id}", None)
        self._managed_cleanup_incomplete.discard(service_id)
        return disposition

    @property
    def active_service_ids(self) -> frozenset[str]:
        """Lifecycle admission only, not endpoint availability or clean-stop proof."""
        return frozenset(self._managed_active_service_ids)

    @property
    def service_cleanup_incomplete(self) -> frozenset[str]:
        return frozenset(self._managed_cleanup_incomplete)

    async def _finish_stop(self) -> None:
        cleanup = asyncio.create_task(self._stop_runtime(), name="nexus-runtime-stop")
        cancelled = False
        while not cleanup.done():
            try:
                await asyncio.shield(cleanup)
            except asyncio.CancelledError:
                cancelled = True
            except Exception:
                break
        cleanup.result()
        if cancelled:
            raise asyncio.CancelledError

    async def _stop_runtime(self) -> None:
        if not (
            self._started or self._controllers or self._listeners
            or self._service_connection_controllers or self._metrics_server or self._managed_mode
        ):
            self._managed_mode = False
            self._managed_active_service_ids.clear()
            self._managed_cleanup_incomplete.clear()
            return
        self._cleanup_incomplete = True
        self._shutdown_event.set()
        if self._metrics_task:
            self._metrics_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._metrics_task

        if self._metrics_server:
            await self._metrics_server.stop()
            self._metrics_server = None

        results = await asyncio.gather(
            *(listener.stop() for listener in self._listeners.values()), return_exceptions=True
        )
        if any(isinstance(result, BaseException) for result in results):
            raise RuntimeError("Listener shutdown incomplete; retry stop before releasing runtime")

        # Shutdown controllers and any spawned connection controllers
        connections = set(self._service_connection_controllers.values())
        for controller in self._controllers.values():
            await controller.transaction_controller.shutdown()
            connections.update(controller.connection_controllers.values())
        for connection_controller in connections:
            await connection_controller.shutdown()

        await self.connection_executor.shutdown()
        if self._connection_flow_tracer:
            self._connection_flow_tracer.report()
            self._connection_flow_tracer.detach()
            self._connection_flow_tracer = None
        self._controllers.clear()
        self._service_connection_controllers.clear()
        self._listeners.clear()
        self._connection_tracers.clear()
        self._started = False
        self._cleanup_incomplete = False
        self._managed_mode = False
        self._managed_active_service_ids.clear()
        self._managed_cleanup_incomplete.clear()
        self.logger.info("Nexus runtime stopped")

    # ------------------------------------------------------------------
    # Internal helpers
    def _create_proxy_controller(self, port: int) -> ProxyController:
        return ProxyController(
            wrapper_registry={
                "http": HTTPWrapper(dry_run=self.dry_run),
                "https": HTTPSWrapper(dry_run=self.dry_run),
            },
            vpn_registry=self.vpn_registry,
            connection_executor=self.connection_executor,
            transaction_tracer=self.transaction_tracer,
            connection_tracer_factory=self._connection_tracer_for_region,
            port_redistribution=self.port_redistribution,
            vpn_pool_roles=self.vpn_pool_roles,
            services=self.services,
            service_controllers=self._service_connection_controllers,
            active_service_ids=self._managed_active_service_ids if self._managed_mode else None,
            ingress_port=port,
            outcome_observer=getattr(self, "_diagnostic_observer", None),
            dry_run=self.dry_run,
        )

    def _connection_tracer_for_region(self, region: str) -> ConnectionTracer:
        tracer = self._connection_tracers.get(region)
        if tracer is None:
            tracer = ConnectionTracer(
                dry_run=self.dry_run,
                db_handler=self.db_handler,
                db_mapper=self.db_mapper,
                prometheus_collector=self.prometheus_collector,
            )
            self._connection_tracers[region] = tracer
        return tracer

    async def _warm_initial_connections(self) -> None:
        if self.dry_run:
            return

        # Keep legacy warmup once per region. Explicit services use their own
        # saved membership, including mixed-location and disjoint same-region sets.
        scopes = [
            (region, None, None)
            for region in sorted({
                region for port, region in self.port_map.items()
                if region and port not in self.services
            })
        ]
        scopes.extend(
            (self.port_map[port], service, port)
            for port, service in sorted(self.services.items())
        )
        if not scopes:
            return

        self.logger.info(
            "Warming VPN connections",
            count=len(scopes),
        )

        for region, service, service_port in scopes:
            endpoints = (
                list(self.vpn_registry.resolve_selected_endpoints(service.endpoint_ids).endpoints)
                if service is not None and service.endpoint_ids is not None
                else self.vpn_registry.get_endpoints(region)
            )
            if not endpoints:
                self.logger.warning(
                    "No VPN endpoints configured for warm-up",
                    region=region,
                )
                continue

            last_error: Exception | None = None
            attempts = 0
            seen_endpoint_ids: set[str] = set()
            total = len(endpoints)
            max_attempts = max(total * 3, total)
            warmed_endpoint: Optional[EndpointInfo] = None

            for attempt in range(1, max_attempts + 1):
                if service is not None and service.endpoint_ids is not None:
                    endpoints = list(
                        self.vpn_registry.resolve_selected_endpoints(service.endpoint_ids).endpoints
                    )
                    if not endpoints:
                        break
                endpoint = random.choice(endpoints)
                attempts = attempt
                seen_endpoint_ids.add(endpoint.endpoint_id)
                try:
                    if service is None:
                        await self.connection_executor.connect(endpoint)
                    else:
                        port = service_port
                        proxy = self._controllers.get(port) or self._create_proxy_controller(port)
                        controller = proxy._connection_controller_for_transaction(
                            {"ingress_port": port, "proxy_port_route": port}
                        )
                        await controller.warm_endpoint(endpoint)
                except Exception as exc:  # pragma: no cover - logged for diagnostics
                    last_error = exc
                    self.logger.error(
                        "Failed to warm VPN connection",
                        endpoint=endpoint.endpoint_id,
                        region=region,
                        hostname=getattr(endpoint, "hostname", None),
                        ovpn_path=str(endpoint.ovpn_path),
                        attempt=attempt,
                        max_attempts=max_attempts,
                        unique_candidates=len(seen_endpoint_ids),
                        total_candidates=total,
                        error_type=type(exc).__name__,
                        error=str(exc),
                    )
                    continue

                self.logger.debug(
                    "Warmed VPN endpoint",
                    endpoint=endpoint.endpoint_id,
                    region=region,
                    attempt=attempt,
                    unique_candidates=len(seen_endpoint_ids),
                    total_candidates=total,
                )
                warmed_endpoint = endpoint
                break

            if not warmed_endpoint:
                self.logger.error(
                    "Exhausted VPN warm-up candidates without success",
                    region=region,
                    attempts=attempts,
                    max_attempts=max_attempts,
                    unique_candidates=len(seen_endpoint_ids),
                    total_candidates=total,
                    attempted_endpoints=sorted(seen_endpoint_ids),
                    last_error=str(last_error) if last_error else None,
                    last_error_type=type(last_error).__name__ if last_error else None,
                )
                continue

            dns_result = await self._run_dns_diagnostics(warmed_endpoint, region)

            try:
                leak_result = await self.connection_executor.run_leak_test(warmed_endpoint)
            except Exception as exc:  # pragma: no cover - defensive guard
                self.logger.error(
                    "Post warm-up leak diagnostics failed",
                    region=region,
                    endpoint=warmed_endpoint.endpoint_id,
                    exception=exc,
                )
                leak_result = {
                    "leak_detected": True,
                    "indicators": ["unexpected_exception"],
                    "dns_servers": (),
                    "interface": None,
                    "skipped": False,
                    "error": str(exc),
                }

            try:
                latency_result = await self.connection_executor.run_latency_test(warmed_endpoint)
            except Exception as exc:  # pragma: no cover - defensive guard
                self.logger.error(
                    "Post warm-up latency diagnostics failed",
                    region=region,
                    endpoint=warmed_endpoint.endpoint_id,
                    exception=exc,
                )
                latency_result = {
                    "latency_ms": None,
                    "success": False,
                    "error": "unexpected_exception",
                    "error_detail": str(exc),
                    "duration_ms": None,
                    "skipped": False,
                }

            dns_summary = "success" if dns_result.get("success") else "failed"
            if dns_result.get("used_fallback"):
                dns_summary += " (fallback)"
            if dns_result.get("success"):
                entries = dns_result.get("validated_servers") or []
                if entries:
                    details = ", ".join(
                        f"{entry.get('server')} via {entry.get('source')}" for entry in entries
                    )
                    dns_summary += f" [{details}]"
            else:
                codes = [
                    reason.get("code")
                    for reason in dns_result.get("failure_reasons", [])
                    if reason.get("code")
                ]
                if codes:
                    dns_summary += f" [{', '.join(codes)}]"

            verification = ConnectionExecutor._egress_verification(
                leak_result.get("expected_ip"), leak_result.get("observed_ip"),
                leak_result.get("probe_results") or [],
            )
            verified = (verification["identity_verified"] is True
                        and leak_result.get("identity_verified") is True
                        and all(key in leak_result and leak_result[key] == value
                                for key, value in verification.items())
                        and leak_result.get("leak_detected") is False
                        and not leak_result.get("skipped"))
            leak_summary = "identity_verified" if verified else "unverified"
            if leak_result.get("leak_detected"):
                indicators = leak_result.get("indicators") or []
                leak_summary += ":" + (
                    "indicators:" + ",".join(indicators)
                    if indicators
                    else "indicators_detected"
                )

            if latency_result.get("success"):
                latency_summary = f"{latency_result.get('latency_ms')} ms"
            else:
                latency_summary = latency_result.get("error") or "failed"
                detail = latency_result.get("error_detail")
                if detail:
                    latency_summary += f" ({detail})"

            diagnostic_summary = (
                f"dns={dns_summary}; leak={leak_summary}; latency={latency_summary}"
            )

            self.logger.info(
                "Post warm-up diagnostics completed",
                region=region,
                endpoint=warmed_endpoint.endpoint_id,
                dns_success=dns_result.get("success"),
                dns_validated=dns_result.get("validated_servers"),
                dns_failures=dns_result.get("failure_reasons"),
                dns_used_fallback=dns_result.get("used_fallback"),
                leak_detected=leak_result.get("leak_detected"),
                leak_indicators=leak_result.get("indicators"),
                egress_identity_verified=verified,
                egress_binding_status=verification["binding_status"],
                egress_verification_scope=verification["verification_scope"] if verified else "unverified_diagnostic",
                latency_ms=latency_result.get("latency_ms"),
                latency_success=latency_result.get("success"),
                latency_error=latency_result.get("error"),
                latency_error_detail=latency_result.get("error_detail"),
                diagnostic_summary=diagnostic_summary,
            )

    async def _run_dns_diagnostics(
        self, endpoint: EndpointInfo, region: str
    ) -> Dict[str, Any]:
        if not hasattr(self.connection_executor, "run_dns_diagnostics"):
            self.logger.debug(
                "DNS diagnostics unavailable on connection executor",
                region=region,
                endpoint=endpoint.endpoint_id,
            )
            return {
                "success": False,
                "dhcp_dns_present": False,
                "validated_servers": [],
                "failure_reasons": [
                    {"code": "dns_diagnostics_unavailable"}
                ],
                "used_fallback": False,
                "steps": [],
                "skipped": True,
            }

        try:
            return await self.connection_executor.run_dns_diagnostics(  # type: ignore[attr-defined]
                endpoint
            )
        except Exception as exc:  # pragma: no cover - defensive guard
            self.logger.error(
                "Post warm-up DNS diagnostics failed",
                region=region,
                endpoint=endpoint.endpoint_id,
                exception=exc,
            )
            return {
                "success": False,
                "dhcp_dns_present": False,
                "validated_servers": [],
                "failure_reasons": [
                    {"code": "unexpected_exception", "error": str(exc)}
                ],
                "used_fallback": False,
                "steps": ["unexpected_exception"],
                "skipped": False,
            }

    async def _metrics_loop(self) -> None:
        try:
            while not self._shutdown_event.is_set():
                await asyncio.sleep(self.metrics_interval)
                await self._emit_metrics_snapshot()
        except asyncio.CancelledError:  # pragma: no cover - shutdown path
            return

    async def _emit_metrics_snapshot(self) -> None:
        controller_metrics = {}
        for port, controller in self._controllers.items():
            metrics = await controller.transaction_controller.transaction_metrics()
            controller_metrics[port] = metrics

        connection_metrics = {}
        for region, tracer in self._connection_tracers.items():
            connection_metrics[region] = await tracer.aggregate_connection_metrics()

        self.logger.debug(
            "Runtime metrics snapshot",
            transaction_metrics=controller_metrics,
            connection_metrics=connection_metrics,
        )

    # ------------------------------------------------------------------
    # Introspection helpers
    @property
    def controllers(self) -> Iterable[ProxyController]:
        return self._controllers.values()

    @property
    def listeners(self) -> Iterable[ProxyListener]:
        return self._listeners.values()

    # ------------------------------------------------------------------
    # Construction helpers
    @classmethod
    def from_config(cls, path: str | Path) -> "NexusRuntime":
        cfg = RuntimeConfig.load(path)
        runtime = cls(
            host=cfg.host,
            port_map=cfg.port_map,
            port_redistribution=cfg.port_redistribution,
            vpn_pool_roles=cfg.vpn_pool_roles,
            services=cfg.services,
            dry_run=cfg.dry_run,
            metrics_interval=cfg.metrics_interval,
            enable_metrics_server=cfg.metrics_server.enabled,
            metrics_server_host=cfg.metrics_server.host,
            metrics_server_port=cfg.metrics_server.port,
            vpn_dns_fallback=cfg.vpn_dns_fallback,
            vpn_dns_region_fallback=cfg.vpn_dns_region_fallback,
        )
        for endpoint, (username, password) in cfg.credentials.items():
            runtime.credentials_store.set_credentials(endpoint, username, password)
        return runtime
