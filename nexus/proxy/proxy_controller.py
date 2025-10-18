"""ProxyController implementation matching the Nexus specification."""
from __future__ import annotations

import copy
import random
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Iterable, Optional, Sequence, Tuple

from yarl import URL

from nexus.controllers.base_controller import BaseController
from nexus.controllers.connection_controller import ConnectionController
from nexus.controllers.transaction_controller import TransactionController
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.executors.transaction_executor import TransactionExecutor
from nexus.config import PROXY_PORT_REDISTRIBUTION
from nexus.logger import get_logger
from nexus.proxy.proxy_executor import ProxyExecutor
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.tracers.transaction_tracer import TransactionTracer
from nexus.runtime_config import RegionRoleSettings, RoleCounts, default_vpn_pool_roles
from nexus.utilities.vpn_registry import VPNRegistry
from nexus.utils.async_tools import QueuePolicy
from nexus.wrappers.base_wrapper import BaseWrapper
from nexus.wrappers.http_wrapper import HTTPWrapper


class ProxyController(BaseController):
    queue_policy = QueuePolicy(max_size=100, concurrency=5, backpressure="block")

    def __init__(
        self,
        *,
        wrapper_registry: Optional[Dict[str, BaseWrapper]] = None,
        proxy_executor: Optional[ProxyExecutor] = None,
        transaction_tracer: Optional[TransactionTracer] = None,
        vpn_registry: Optional[VPNRegistry] = None,
        connection_executor: Optional[ConnectionExecutor] = None,
        connection_tracer_factory: Optional[Callable[[str], ConnectionTracer]] = None,
        port_redistribution: Optional[Dict[int, Iterable[int]]] = None,
        vpn_pool_roles: Optional[Dict[str, RegionRoleSettings]] = None,
        redistribution_selector: Optional[Callable[[Sequence[int]], int]] = None,
        dry_run: bool = True,
    ) -> None:
        super().__init__(queue_policy=self.queue_policy, dry_run=dry_run)
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.wrapper_registry = wrapper_registry or {"http": HTTPWrapper(dry_run=dry_run)}
        self.vpn_registry = vpn_registry or VPNRegistry(dry_run=dry_run)
        self.connection_executor = connection_executor or ConnectionExecutor(dry_run=dry_run)
        self.transaction_tracer = transaction_tracer or TransactionTracer(dry_run=dry_run)
        self._connection_tracer_factory = connection_tracer_factory
        self._connection_controllers: Dict[str, ConnectionController] = {}
        self._port_redistribution: Dict[int, Sequence[int]] = {
            int(ingress): tuple(int(port) for port in targets)
            for ingress, targets in (port_redistribution or PROXY_PORT_REDISTRIBUTION).items()
            if targets
        }
        self._redistribution_selector = redistribution_selector or (
            lambda options: random.choice(list(options))
        )
        self._vpn_pool_roles = copy.deepcopy(vpn_pool_roles or default_vpn_pool_roles())
        self._controller_metadata: Dict[str, Dict[str, Any]] = {}
        self.transaction_executor = TransactionExecutor(dry_run=dry_run)
        self.transaction_executor.set_connection_controller_factory(self._connection_controller_for_transaction)
        self.transaction_controller = TransactionController(
            transaction_executor=self.transaction_executor,
            transaction_tracer=self.transaction_tracer,
            dry_run=dry_run,
        )
        self.proxy_executor = proxy_executor or ProxyExecutor(
            transaction_controller=self.transaction_controller,
            dry_run=dry_run,
        )

    def status(self) -> Dict[str, Any]:
        base_status = super().status()
        details = base_status.setdefault("details", {})
        port_map_details: Dict[str, Dict[str, Any]] = {}
        regions_without_endpoints = []
        for port, region in sorted(self.vpn_registry.port_region_map.items()):
            endpoints = self.vpn_registry.get_endpoints(region, ordered=False)
            port_info = {
                "region": region,
                "endpoint_count": len(endpoints),
            }
            role_counts, rotation_interval, policy_region = self._resolve_role_settings(region, port)
            port_info["role_policy"] = {
                "source": policy_region,
                "counts": role_counts.to_dict(),
                "rotation_interval": rotation_interval,
            }
            port_map_details[str(port)] = port_info
            if not endpoints:
                regions_without_endpoints.append({"port": int(port), "region": region})

        details["port_map"] = port_map_details
        policy_details: Dict[str, Any] = {}
        for region_key, settings in sorted(self._vpn_pool_roles.items()):
            policy_details[region_key] = {
                "rotation_interval": float(settings.rotation_interval),
                "default": settings.default.to_dict(),
                "special_listeners": (
                    settings.special_listeners.to_dict()
                    if settings.special_listeners
                    else None
                ),
                "port_overrides": {
                    str(port): counts.to_dict() for port, counts in sorted(settings.port_overrides.items())
                },
            }
        details["vpn_pool_roles"] = policy_details
        if regions_without_endpoints:
            details["regions_without_endpoints"] = regions_without_endpoints
            details.setdefault("issues", []).append("regions_without_endpoints")
            base_status["healthy"] = False

        child_status = {}
        for key, controller in self._connection_controllers.items():
            controller_status = controller.status()
            metadata = self._controller_metadata.get(key)
            if metadata:
                controller_status.setdefault("details", {}).setdefault("role_policy", metadata)
            child_status[key] = controller_status
        if child_status:
            details["connection_controllers"] = child_status

        return base_status

    def _select_wrapper(self, raw_request: Dict[str, Any]) -> BaseWrapper:
        protocol = raw_request.get("protocol", "http").lower()
        wrapper = self.wrapper_registry.get(protocol)
        if not wrapper:
            raise ValueError(f"No wrapper registered for protocol '{protocol}'")
        return wrapper

    async def wrap_transaction(
        self,
        raw_request: Dict[str, Any],
        *,
        port: Optional[int] = None,
    ) -> Dict[str, Any]:
        wrapper = self._select_wrapper(raw_request)
        routed_port = self._resolve_route_port(port)
        transaction = wrapper.wrap(raw_request, port=routed_port)
        transaction.setdefault("request_id", transaction["transaction_id"])
        metadata = transaction.setdefault("wrap_metadata", {})
        metadata.setdefault("idempotency", True)
        metadata.setdefault("max_retries", 3)
        metadata.setdefault("transaction_retries", metadata.get("max_retries", 3))
        metadata.setdefault("per_vpn_retry", 2)
        if "connection_retries" not in metadata:
            metadata["connection_retries"] = metadata.get("per_vpn_retry", 2)
        transaction.setdefault("protocol", raw_request.get("protocol", "http"))
        ingress_port = port
        effective_port = transaction.get("proxy_port_route", routed_port)
        if ingress_port is not None:
            transaction.setdefault("ingress_port", ingress_port)
        region_port = effective_port if effective_port is not None else ingress_port
        if region_port is not None:
            region = self.vpn_registry.resolve_region_for_port(region_port)
            if region:
                transaction.setdefault("region", region)
        self._apply_http_target_metadata(transaction)
        request_method = transaction.get("request", {}).get("method", "GET").upper()
        if request_method in {"POST", "PATCH"}:
            metadata.setdefault("idempotency", False)
        transaction.setdefault("history", []).append(
            {
                "stage": "proxy.wrap",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "ingress_port": ingress_port,
                "proxy_port_route": effective_port,
            }
        )
        self.logger.debug(
            "Wrapped transaction",
            transaction_id=transaction["transaction_id"],
            endpoint="-",
            ingress_port=ingress_port,
            proxy_port=effective_port,
        )
        return transaction

    def _apply_http_target_metadata(self, transaction: Dict[str, Any]) -> None:
        protocol = transaction.get("protocol", "http").lower()
        if protocol != "http":
            return

        request = transaction.setdefault("request", {})
        headers: Dict[str, str] = {
            str(key): str(value)
            for key, value in request.get("headers", {}).items()
        }
        request["headers"] = headers
        metadata = transaction.setdefault("wrap_metadata", {})

        raw_path = str(request.get("path") or "/")
        authority: Optional[str] = None
        parsed_url: Optional[URL] = None
        if raw_path.startswith("http://") or raw_path.startswith("https://"):
            try:
                parsed_url = URL(raw_path)
            except ValueError:
                parsed_url = None
        host_header = headers.get("Host") or headers.get("host")

        if parsed_url and parsed_url.host:
            authority = parsed_url.raw_authority or parsed_url.host
            if parsed_url.port is not None and metadata.get("upstream_port") is None:
                metadata["upstream_port"] = parsed_url.port
            if parsed_url.scheme and metadata.get("upstream_scheme") is None:
                metadata["upstream_scheme"] = parsed_url.scheme
        if authority is None:
            authority = host_header

        if authority:
            if not metadata.get("upstream_host"):
                metadata["upstream_host"] = authority
            headers.setdefault("Host", authority)
            if metadata.get("upstream_port") is None and ":" in authority:
                maybe_host, maybe_port = authority.rsplit(":", 1)
                if maybe_port.isdigit():
                    metadata["upstream_port"] = int(maybe_port)
                    if not metadata.get("upstream_host"):
                        metadata["upstream_host"] = authority

        if not metadata.get("upstream_scheme"):
            port = metadata.get("upstream_port")
            if isinstance(port, str) and port.isdigit():
                port = int(port)
            if port == 443:
                metadata["upstream_scheme"] = "https"
            else:
                metadata["upstream_scheme"] = "http"


    def _connection_controller_for_transaction(self, transaction: Dict[str, Any]) -> ConnectionController:
        region = transaction.get("region")
        if region is None:
            port = transaction.get("proxy_port_route")
            region = self.vpn_registry.resolve_region_for_port(port) if port else None
        if region is None:
            region = "default"
        port_hint = transaction.get("proxy_port_route")
        if port_hint is None:
            port_hint = transaction.get("ingress_port")
        role_counts, rotation_interval, policy_region = self._resolve_role_settings(region, port_hint)
        controller_key = self._controller_key(region, port_hint)
        controller = self._connection_controllers.get(controller_key)
        if controller is None:
            tracer = self._connection_tracer_factory(region) if self._connection_tracer_factory else None
            controller = ConnectionController(
                region=region,
                pool_key=controller_key,
                vpn_registry=self.vpn_registry,
                connection_executor=self.connection_executor,
                connection_tracer=tracer,
                role_counts=role_counts,
                rotation_interval=rotation_interval,
                dry_run=self.dry_run,
            )
            self._connection_controllers[controller_key] = controller
            self._controller_metadata[controller_key] = {
                "region": region,
                "port": port_hint,
                "source": policy_region,
                "role_counts": role_counts.to_dict(),
                "rotation_interval": rotation_interval,
            }
        return controller

    def _controller_key(self, region: str, port: Optional[int]) -> str:
        port_fragment = str(port) if port is not None else "*"
        return f"{region}:{port_fragment}"

    def _resolve_role_settings(
        self, region: Optional[str], port: Optional[int]
    ) -> Tuple[RoleCounts, float, str]:
        def choose(
            settings: Optional[RegionRoleSettings], source: str
        ) -> Optional[Tuple[RoleCounts, float, str]]:
            if not settings:
                return None
            counts: Optional[RoleCounts]
            if port is not None and port in settings.port_overrides:
                counts = settings.port_overrides[port]
            elif port is None and settings.special_listeners is not None:
                counts = settings.special_listeners
            elif port is not None and settings.special_listeners is not None:
                counts = settings.special_listeners
            else:
                counts = settings.default
            if counts is None:
                return None
            resolved_counts = RoleCounts(
                main=counts.main,
                backup=counts.backup,
                discovery=counts.discovery,
            )
            return (resolved_counts, float(settings.rotation_interval), source)

        if region:
            candidate = choose(self._vpn_pool_roles.get(region), region)
            if candidate:
                return candidate

        fallback = choose(self._vpn_pool_roles.get("*"), "*")
        if fallback:
            return fallback

        default_counts = RoleCounts(main=1, backup=1, discovery=1)
        return default_counts, 60.0, region or "*"

    def _resolve_route_port(self, ingress_port: Optional[int]) -> Optional[int]:
        if ingress_port is None:
            return None
        targets = self._port_redistribution.get(ingress_port)
        if not targets:
            return ingress_port
        valid_targets = [
            port for port in targets if self.vpn_registry.resolve_region_for_port(port) is not None
        ]
        if not valid_targets:
            self.logger.warning(
                "Redistribution target list has no valid proxy ports",
                ingress_port=ingress_port,
            )
            return ingress_port
        try:
            chosen = self._redistribution_selector(valid_targets)
        except Exception as exc:  # pragma: no cover - defensive guard
            self.logger.exception(
                "Failed to select redistribution target",
                ingress_port=ingress_port,
                error=str(exc),
            )
            return ingress_port
        if chosen not in valid_targets:
            self.logger.warning(
                "Selector returned invalid redistribution target",
                ingress_port=ingress_port,
                chosen=chosen,
            )
            return ingress_port
        return int(chosen)

    async def execute_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        transaction_id = transaction.get("transaction_id", "-")
        result = await self.proxy_executor.execute_transaction(transaction)
        transaction.setdefault("history", []).append(
            {
                "stage": "proxy.execute",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "result_status": result.get("status"),
            }
        )
        return result

    async def unwrap_result(
        self,
        result: Dict[str, Any],
        *,
        transaction: Optional[Dict[str, Any]] = None,
    ) -> bytes:
        transaction = transaction or {}
        protocol = transaction.get("protocol", "http")
        wrapper = self.wrapper_registry.get(protocol, self.wrapper_registry["http"])
        raw_response = wrapper.unwrap(result)
        self.logger.debug(
            "Unwrapped transaction result",
            transaction_id=transaction.get("transaction_id", "-"),
        )
        return raw_response

    def set_dry_run(self, value: bool) -> None:
        super().set_dry_run(value)
        for wrapper in self.wrapper_registry.values():
            if hasattr(wrapper, "set_dry_run"):
                wrapper.set_dry_run(value)
        self.proxy_executor.set_dry_run(value)
        self.transaction_executor.set_dry_run(value)
        self.connection_executor.set_dry_run(value)
        self.transaction_tracer.set_dry_run(value)
        self.transaction_controller.set_dry_run(value)
        for controller in self._connection_controllers.values():
            controller.set_dry_run(value)

    @property
    def connection_controllers(self) -> Dict[str, ConnectionController]:
        """Expose the cached connection controllers keyed by region."""

        return dict(self._connection_controllers)
