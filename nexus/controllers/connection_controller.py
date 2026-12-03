"""ConnectionController managing per-endpoint execution and scoring."""
from __future__ import annotations

import asyncio
import time
from collections import deque
from datetime import datetime, timezone
from random import Random
from typing import Any, Deque, Dict, List, Optional

from nexus.controllers.base_controller import BaseController
from nexus.executors.connection_executor import ConnectionExecutor, OwnerToken
from nexus.logger import get_logger
from nexus.runtime_config import RoleCounts
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.utils.async_tools import QueuePolicy, cancel_queued_call, serve_queued_calls
from nexus.utils.structured_error import StructuredError, build_structured_error
from nexus.utilities.vpn_registry import EndpointInfo, VPNRegistry


class ConnectionController(BaseController):
    queue_policy = QueuePolicy(max_size=200, concurrency=8, backpressure="drop")
    latency_viability_threshold_ms: Optional[float] = None

    def __init__(
        self,
        *,
        region: str,
        pool_key: Optional[str] = None,
        vpn_registry: VPNRegistry,
        connection_executor: ConnectionExecutor,
        connection_tracer: Optional[ConnectionTracer] = None,
        role_counts: Optional[RoleCounts] = None,
        rotation_interval: float = 60.0,
        dry_run: bool = True,
        rng: Optional[Random] = None,
        endpoint_ids: Optional[tuple[str, ...]] = None,
        service_id: Optional[str] = None,
        config_revision: int = 0,
    ) -> None:
        controller_name = pool_key or f"{region}:pool"
        super().__init__(name=f"ConnectionController[{controller_name}]", queue_policy=self.queue_policy,
                         dry_run=dry_run, cancel_payload=cancel_queued_call)
        self.region = region
        self.pool_key = controller_name
        # None retains the legacy regional pool; an explicit empty set is closed.
        self.endpoint_ids = endpoint_ids
        self.service_id = service_id
        self.config_revision = config_revision
        self._owner_token: Optional[OwnerToken] = None
        self._owner_lifecycle_lock = asyncio.Lock()
        self.vpn_registry = vpn_registry
        self.connection_executor = connection_executor
        self.connection_tracer = connection_tracer or ConnectionTracer(dry_run=dry_run)
        self.logger = get_logger(f"{self.__class__.__name__}:{controller_name}", dry_run=dry_run)
        self._workers_started = False
        self._rng = rng or Random()
        self.role_counts = role_counts or RoleCounts(main=1, backup=1, discovery=1)
        self.rotation_interval = float(rotation_interval)
        self._main_pool: Deque[EndpointInfo] = deque()
        self._backup: Optional[EndpointInfo] = None
        self._discovery: Optional[EndpointInfo] = None
        self._seed_pools()

    async def start(self) -> None:
        async with self._owner_lifecycle_lock:
            await self._start_workers()

    def _register_owner(self) -> None:
        if self.service_id is not None and self._owner_token is None:
            self._owner_token = self.connection_executor.register_owner(
                self.service_id, self.config_revision
            )

    def _execution_owner(self) -> dict:
        if self.service_id is None:
            return {}
        if self._owner_token is None:
            raise RuntimeError("Service controller must be started before dispatch")
        return {"owner": self._owner_token}

    async def _start_workers(self) -> None:
        await super().start()
        async with self._lifecycle_lock:
            await super().start()
            if self._workers_started:
                return
            self._register_owner()
            await self.connection_tracer.start()
            await super().start()
            task = asyncio.create_task(
                serve_queued_calls(self._queue, self._process_transaction),
                name=f"ConnectionController-{self.pool_key}-worker",
            )
            self.track_task(task)
            self._workers_started = True

            if self.rotation_interval > 0:
                rotation_task = asyncio.create_task(
                    self._rotation_loop(),
                    name=f"ConnectionController-{self.pool_key}-rotation",
                )
                self.track_task(rotation_task)

    async def warm_endpoint(self, endpoint: EndpointInfo) -> None:
        """Warm selected intent with the same capability used by request dispatch."""
        async with self._owner_lifecycle_lock:
            await super().start()
            if not any(endpoint is item for item in self._candidate_endpoints()):
                raise ValueError("Warm-up endpoint is outside current service membership")
            self._register_owner()
            owner = self._execution_owner()
        await self.connection_executor.connect(endpoint, **owner)

    async def _shutdown_impl(self, *, graceful: bool, timeout: float) -> None:
        # Do not release claims on cancellation/timeout: an incomplete queue stop
        # is not proof that admitted work has unwound. A later stop can retry.
        await super()._shutdown_impl(graceful=graceful, timeout=timeout)
        await asyncio.wait_for(self._owner_lifecycle_lock.acquire(), timeout)
        try:
            if self._owner_token is not None:
                result = await asyncio.wait_for(
                    self.connection_executor.close_owner(self._owner_token, drain_timeout=0),
                    timeout,
                )
                self._state.details["endpoint_release"] = {
                    "released": list(result.released), "retained": list(result.retained)
                }
                self._owner_token = None
        finally:
            self._owner_lifecycle_lock.release()

    async def queue_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        await self.start()
        loop = asyncio.get_running_loop()
        future: asyncio.Future[Dict[str, Any]] = loop.create_future()
        self.track_future(future)
        try:
            accepted = await self.submit((transaction, future))
            if not accepted:
                raise RuntimeError("Connection queue drop")
            return await future
        finally:
            if not future.done():
                future.cancel()

    # ------------------------------------------------------------------
    async def _process_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        metadata = transaction.get("wrap_metadata", {})
        per_vpn_retry = int(metadata.get("per_vpn_retry", 2))
        transaction_retries = int(metadata.get("transaction_retries", 3))
        transaction_id = transaction.get("transaction_id", "-")
        attempt = 0
        endpoint_attempts: Dict[str, int] = {}
        last_error: Optional[StructuredError] = None

        while attempt < transaction_retries:
            endpoint = self.select_endpoint(endpoint_attempts, per_vpn_retry)
            if not endpoint:
                available = self._candidate_endpoints()
                if available:
                    message = "Endpoint retry budget exhausted"
                elif self.endpoint_ids is not None:
                    message = "No selected endpoints available"
                else:
                    message = f"No endpoints configured for region '{self.region}'"
                last_error = build_structured_error(
                    endpoint=None,
                    status_code=503,
                    message=message,
                    retry_count=attempt,
                    transaction_id=transaction_id,
                    origin_module=self.__class__.__name__,
                    extra={"region": self.region},
                )
                self.logger.error(
                    "No endpoint available",
                    transaction_id=transaction_id,
                    region=self.region,
                    reason=message,
                )
                break
            # Revalidate object identity at the dispatch boundary. A disk refresh
            # can replace an object even when its stable profile ID is unchanged.
            if not any(endpoint is candidate for candidate in self._candidate_endpoints()):
                self._prune_cached_endpoints(self._candidate_endpoints())
                self._update_status()
                raise build_structured_error(
                    endpoint=endpoint.endpoint_id,
                    status_code=503,
                    message="Selected endpoint is no longer available",
                    retry_count=attempt,
                    transaction_id=transaction_id,
                    origin_module=self.__class__.__name__,
                    extra={"region": self.region},
                )
            endpoint_attempts.setdefault(endpoint.endpoint_id, 0)
            if endpoint_attempts[endpoint.endpoint_id] >= per_vpn_retry:
                self.logger.info(
                    "Per-endpoint retry exhausted, rotating",
                    transaction_id=transaction_id,
                    endpoint=endpoint.endpoint_id,
                )
                # Mark as attempted and continue to next endpoint
                endpoint_attempts[endpoint.endpoint_id] += 1
                continue

            endpoint_attempts[endpoint.endpoint_id] += 1
            attempt += 1
            start_perf = time.perf_counter()
            start_wall = datetime.now(timezone.utc)
            transaction["vpn_endpoint"] = endpoint.endpoint_id
            try:
                result = await self.connection_executor.perform_connection(
                    transaction, endpoint, **self._execution_owner()
                )
            except Exception as exc:
                latency_ms = round((time.perf_counter() - start_perf) * 1000, 3)
                last_error = await self._record_failure(
                    transaction_id,
                    endpoint,
                    str(exc),
                    latency_ms,
                    attempt,
                    details={"exception_args": exc.args},
                    exc=exc,
                )
                await asyncio.sleep(metadata.get("retry_delay", 0.2))
                continue

            latency_ms = round((time.perf_counter() - start_perf) * 1000, 3)
            threshold_raw = metadata.get("max_latency_ms")
            if threshold_raw is not None:
                threshold: Optional[float] = float(threshold_raw)
            elif self.latency_viability_threshold_ms is not None:
                threshold = float(self.latency_viability_threshold_ms)
            else:
                threshold = None

            if (
                result.get("status") == "success"
                and threshold is not None
                and threshold > 0
                and latency_ms > threshold
            ):
                message = (
                    "latency {latency:.3f}ms exceeds viability threshold {threshold:.1f}ms"
                    .format(latency=latency_ms, threshold=threshold)
                )
                last_error = await self._record_failure(
                    transaction_id,
                    endpoint,
                    message,
                    latency_ms,
                    attempt,
                    status_code=result.get("status_code"),
                    details={
                        "latency_threshold_ms": threshold,
                        "response": {k: v for k, v in result.items() if k != "body"},
                    },
                )
                await asyncio.sleep(metadata.get("retry_delay", 0.2))
                continue

            if self.verify_connection_status(result, endpoint):
                await self._record_success(transaction_id, endpoint, latency_ms, result)
                result.setdefault("transaction_id", transaction_id)
                result.setdefault("endpoint", endpoint.endpoint_id)
                return await self.report_result(result)

            error_message = result.get("error", "connection failure")
            last_error = await self._record_failure(
                transaction_id,
                endpoint,
                error_message,
                latency_ms,
                attempt,
                status_code=result.get("status_code"),
                details={"response": {k: v for k, v in result.items() if k != "body"}},
            )

        if last_error:
            self.logger.error(
                f"Transaction exhausted all connection attempts: {last_error.message}",
                transaction_id=transaction_id,
                endpoint=last_error.endpoint or "-",
                structured_error=last_error.to_dict(),
            )
            raise last_error
        raise build_structured_error(
            endpoint=None,
            status_code=503,
            message="No endpoints available for transaction",
            retry_count=attempt,
            transaction_id=transaction_id,
            origin_module=self.__class__.__name__,
            extra={"region": self.region},
        )

    def select_endpoint(self, endpoint_attempts: Dict[str, int], per_vpn_retry: int) -> Optional[EndpointInfo]:
        self._backfill_missing_roles()
        if not self._main_pool and self._backup:
            self._main_pool.append(self._backup)
            self._backup = None
            self._backfill_missing_roles()

        for _ in range(len(self._main_pool)):
            candidate = self._main_pool[0]
            self._main_pool.rotate(-1)
            if endpoint_attempts.get(candidate.endpoint_id, 0) < per_vpn_retry:
                candidate.last_used = time.time()
                return candidate

        for candidate in [self._backup, self._discovery]:
            if candidate and endpoint_attempts.get(candidate.endpoint_id, 0) < per_vpn_retry:
                candidate.last_used = time.time()
                return candidate
        return None

    @staticmethod
    def _scores_within_tolerance(score: float, reference: float, tolerance: float = 1e-6) -> bool:
        return abs((score or 0.0) - (reference or 0.0)) <= tolerance

    def verify_connection_status(self, result: Dict[str, Any], endpoint: EndpointInfo) -> bool:
        return result.get("status") == "success" and result.get("endpoint", endpoint.endpoint_id) == endpoint.endpoint_id

    async def restart_or_swap_endpoint(self, endpoint: EndpointInfo) -> None:
        if self.service_id is not None:
            if self._owner_token is None:
                raise RuntimeError("Service controller has no active owner")
            result = await self.connection_executor.release_endpoint(
                self._owner_token, endpoint.endpoint_id
            )
            self._state.details["endpoint_recovery"] = {
                "endpoint_id": endpoint.endpoint_id,
                "disposition": "retained" if result.retained else "released",
                "physical_reconnect": "not_performed" if result.retained else "eligible_on_next_use",
            }
        elif not self.connection_executor.dry_run:
            await self.connection_executor.disconnect(endpoint)
        self.vpn_registry.update_scoring_metrics(
            endpoint.endpoint_id,
            {"success_rate": 0.0, "latency_ms": 0.0, "connection_drops": 1.0},
        )

    async def report_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        return result

    async def _record_success(
        self,
        transaction_id: str,
        endpoint: EndpointInfo,
        latency_ms: float,
        result: Dict[str, Any],
    ) -> None:
        metrics = {
            "status": "success",
            "transaction_id": transaction_id,
            "endpoint": endpoint.endpoint_id,
            "latency_ms": latency_ms,
            "success": True,
            "status_code": result.get("status_code", 200),
        }
        await self.connection_tracer.record_connection_status(metrics)
        self.vpn_registry.update_scoring_metrics(
            endpoint.endpoint_id,
            {
                "success_rate": 1.0,
                "latency_ms": latency_ms,
                "connection_drops": 0.0,
            },
        )
        self.logger.debug(
            "Connection success",
            endpoint=endpoint.endpoint_id,
            transaction_id=transaction_id,
            latency_ms=latency_ms,
        )

    async def _record_failure(
        self,
        transaction_id: str,
        endpoint: EndpointInfo,
        message: str,
        latency_ms: float,
        attempt: int,
        *,
        status_code: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
        exc: Optional[BaseException] = None,
    ) -> StructuredError:
        failure_extra: Dict[str, Any] = {
            "latency_ms": latency_ms,
            "attempt": attempt,
        }
        if status_code is not None:
            failure_extra["status_code"] = status_code
        if details:
            failure_extra["details"] = details
        if exc:
            failure_extra["exception_type"] = type(exc).__name__
        error_obj = build_structured_error(
            endpoint=endpoint.endpoint_id,
            status_code=status_code,
            message=message,
            retry_count=attempt,
            transaction_id=transaction_id,
            origin_module=self.__class__.__name__,
            extra=failure_extra,
        )
        await self.connection_tracer.record_connection_status(
            {
                "status": "failure",
                "transaction_id": transaction_id,
                "endpoint": endpoint.endpoint_id,
                "latency_ms": latency_ms,
                "success": False,
                "status_code": status_code or 0,
                "error": message,
            }
        )
        self.vpn_registry.update_scoring_metrics(
            endpoint.endpoint_id,
            {
                "success_rate": 0.0,
                "latency_ms": latency_ms,
                "connection_drops": 1.0,
            },
        )
        await self.restart_or_swap_endpoint(endpoint)
        self._handle_pool_failure(endpoint)
        log_context: Dict[str, Any] = {
            "endpoint": endpoint.endpoint_id,
            "transaction_id": transaction_id,
            "latency_ms": latency_ms,
            "error": message,
            "retry_count": attempt,
            "structured_error": error_obj.to_dict(),
        }
        if status_code is not None:
            log_context["status_code"] = status_code
        if details:
            log_context["details"] = details
        if exc is not None:
            log_context["exception_type"] = type(exc).__name__
        status_fragment = status_code if status_code is not None else "unknown"
        details_fragment = f" | details={details}" if details else ""
        self.logger.error(
            f"Connection failure (attempt {attempt}, latency {latency_ms:.3f}ms, status_code={status_fragment}): {message}{details_fragment}",
            **log_context,
            exception=exc,
        )
        return error_obj

    def set_dry_run(self, value: bool) -> None:
        super().set_dry_run(value)
        self.connection_executor.set_dry_run(value)
        self.connection_tracer.set_dry_run(value)
        self._update_status()

    # ------------------------------------------------------------------
    # Pool management helpers
    def _candidate_endpoints(self) -> List[EndpointInfo]:
        """Resolve one admissible population for every pool and dispatch path."""
        if self.endpoint_ids is None:
            return self.vpn_registry.get_endpoints(self.region)
        return list(self.vpn_registry.resolve_selected_endpoints(self.endpoint_ids).endpoints)

    def _prune_cached_endpoints(self, candidates: List[EndpointInfo]) -> None:
        current = {endpoint.endpoint_id: endpoint for endpoint in candidates}
        self._main_pool = deque(
            endpoint for endpoint in self._main_pool
            if current.get(endpoint.endpoint_id) is endpoint
        )
        if self._backup is not None and current.get(self._backup.endpoint_id) is not self._backup:
            self._backup = None
        if self._discovery is not None and current.get(self._discovery.endpoint_id) is not self._discovery:
            self._discovery = None

    def _seed_pools(self) -> None:
        self._main_pool.clear()
        self._backup = None
        self._discovery = None
        endpoints = self._candidate_endpoints()
        remaining = list(endpoints)
        mains: List[EndpointInfo] = []
        while len(mains) < self.role_counts.main and remaining:
            chosen = self._choose_from_top(remaining)
            mains.append(chosen)
            remaining.remove(chosen)
        self._main_pool = deque(mains)
        if self.role_counts.backup > 0 and remaining:
            self._backup = remaining.pop(0)
        if self.role_counts.discovery > 0 and remaining:
            self._discovery = remaining.pop(0)
        self._rebalance_main_pool()
        self._update_status()

    def _backfill_missing_roles(self) -> None:
        candidates = self._candidate_endpoints()
        self._prune_cached_endpoints(candidates)
        assigned_ids = {endpoint.endpoint_id for endpoint in self._main_pool}
        if self._backup:
            assigned_ids.add(self._backup.endpoint_id)
        if self._discovery:
            assigned_ids.add(self._discovery.endpoint_id)

        remaining = [
            endpoint for endpoint in candidates if endpoint.endpoint_id not in assigned_ids
        ]

        while len(self._main_pool) < self.role_counts.main and remaining:
            chosen = self._choose_from_top(remaining)
            self._main_pool.append(chosen)
            assigned_ids.add(chosen.endpoint_id)
            remaining.remove(chosen)

        for endpoint in list(remaining):
            if self.role_counts.backup > 0 and self._backup is None:
                self._backup = endpoint
                assigned_ids.add(endpoint.endpoint_id)
                remaining.remove(endpoint)
                continue
            if self.role_counts.discovery > 0 and self._discovery is None:
                self._discovery = endpoint
                assigned_ids.add(endpoint.endpoint_id)
                remaining.remove(endpoint)
                continue
            if (
                self.role_counts.main > 0
                and self._main_pool
                and endpoint.current_score
                > min(self._main_pool, key=lambda item: item.current_score).current_score
            ):
                worst = min(self._main_pool, key=lambda item: item.current_score, default=None)
                if worst:
                    self._main_pool = deque(
                        item for item in self._main_pool if item.endpoint_id != worst.endpoint_id
                    )
                    assigned_ids.discard(worst.endpoint_id)
                    self._main_pool.append(endpoint)
                    assigned_ids.add(endpoint.endpoint_id)
                    remaining.remove(endpoint)

        self._rebalance_main_pool()
        self._update_status()

    def _rebalance_main_pool(self) -> None:
        if not self._main_pool:
            return
        unique: Dict[str, EndpointInfo] = {}
        for endpoint in list(self._main_pool):
            unique[endpoint.endpoint_id] = endpoint
        mains: List[EndpointInfo] = sorted(
            unique.values(), key=lambda endpoint: endpoint.current_score, reverse=True
        )
        if mains:
            top_score = mains[0].current_score
            top_bucket = [
                endpoint
                for endpoint in mains
                if self._scores_within_tolerance(endpoint.current_score, top_score)
            ]
            if len(top_bucket) > 1:
                chosen = self._rng.choice(top_bucket)
                mains.remove(chosen)
                mains.insert(0, chosen)
        limited = mains[: self.role_counts.main]
        self._main_pool = deque(limited)

    def _handle_pool_failure(self, endpoint: EndpointInfo) -> None:
        self._prune_cached_endpoints(self._candidate_endpoints())
        endpoint_id = endpoint.endpoint_id
        if any(item.endpoint_id == endpoint_id for item in self._main_pool):
            self._main_pool = deque(
                item for item in self._main_pool if item.endpoint_id != endpoint_id
            )
            demoted = endpoint
            promoted_backup = self._backup
            promoted_discovery = self._discovery
            if promoted_backup is not None:
                self._main_pool.append(promoted_backup)
                self._backup = None
            if promoted_discovery is not None and self.role_counts.backup > 0:
                self._backup = promoted_discovery
                self._discovery = None
            if self.role_counts.discovery > 0 and (
                self.endpoint_ids is None or self._main_pool
            ):
                self._discovery = demoted
        elif self._backup and self._backup.endpoint_id == endpoint_id:
            self._backup = None
            if self._discovery is not None and self.role_counts.backup > 0:
                self._backup = self._discovery
                self._discovery = None
        elif self._discovery and self._discovery.endpoint_id == endpoint_id:
            self._discovery = None

        self._backfill_missing_roles()

    def _refresh_assignments(self) -> None:
        endpoints = self._candidate_endpoints()
        if not endpoints:
            self._main_pool.clear()
            self._backup = None
            self._discovery = None
            self._update_status()
            return

        remaining = list(endpoints)
        new_main: List[EndpointInfo] = []
        while len(new_main) < self.role_counts.main and remaining:
            chosen = self._choose_from_top(remaining)
            new_main.append(chosen)
            remaining.remove(chosen)

        new_backup: Optional[EndpointInfo] = remaining.pop(0) if (
            self.role_counts.backup > 0 and remaining
        ) else None
        new_discovery: Optional[EndpointInfo] = remaining.pop(0) if (
            self.role_counts.discovery > 0 and remaining
        ) else None

        self._main_pool = deque(new_main)
        self._backup = new_backup if self.role_counts.backup > 0 else None
        if self.role_counts.discovery > 0:
            if new_discovery is not None:
                self._discovery = new_discovery
            else:
                additional = [
                    endpoint
                    for endpoint in endpoints
                    if endpoint.endpoint_id
                    not in {item.endpoint_id for item in self._main_pool}
                    and (not self._backup or endpoint.endpoint_id != self._backup.endpoint_id)
                ]
                self._discovery = additional[0] if additional else None
        else:
            self._discovery = None

        self._rebalance_main_pool()
        self._update_status()

    async def _rotation_loop(self) -> None:
        try:
            while True:
                await asyncio.sleep(self.rotation_interval)
                self._refresh_assignments()
        except asyncio.CancelledError:
            raise

    def _update_status(self) -> None:
        pools = {
            "main": [endpoint.endpoint_id for endpoint in self._main_pool],
            "backup": [self._backup.endpoint_id] if self._backup else [],
            "discovery": [self._discovery.endpoint_id] if self._discovery else [],
        }
        self._state.details.update({
            "region": self.region,
            "pool_key": self.pool_key,
            "role_counts": self.role_counts.to_dict(),
            "rotation_interval": self.rotation_interval,
            "pools": pools,
        })

    def _choose_from_top(self, candidates: List[EndpointInfo]) -> EndpointInfo:
        ordered = sorted(candidates, key=lambda endpoint: endpoint.current_score, reverse=True)
        top_score = ordered[0].current_score
        top_bucket = [
            endpoint
            for endpoint in ordered
            if self._scores_within_tolerance(endpoint.current_score, top_score)
        ]
        if len(top_bucket) == 1:
            return top_bucket[0]
        return self._rng.choice(top_bucket)
