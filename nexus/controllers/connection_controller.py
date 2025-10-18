"""ConnectionController managing per-endpoint execution and scoring."""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from random import Random
from typing import Any, Dict, Optional

from nexus.controllers.base_controller import BaseController
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.logger import get_logger
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.utils.async_tools import QueuePolicy
from nexus.utils.structured_error import StructuredError, build_structured_error
from nexus.utilities.vpn_registry import EndpointInfo, VPNRegistry


class ConnectionController(BaseController):
    queue_policy = QueuePolicy(max_size=200, concurrency=8, backpressure="drop")
    latency_viability_threshold_ms: Optional[float] = None

    def __init__(
        self,
        *,
        region: str,
        vpn_registry: VPNRegistry,
        connection_executor: ConnectionExecutor,
        connection_tracer: Optional[ConnectionTracer] = None,
        dry_run: bool = True,
        rng: Optional[Random] = None,
    ) -> None:
        super().__init__(queue_policy=self.queue_policy, dry_run=dry_run)
        self.region = region
        self.vpn_registry = vpn_registry
        self.connection_executor = connection_executor
        self.connection_tracer = connection_tracer or ConnectionTracer(dry_run=dry_run)
        self.logger = get_logger(f"{self.__class__.__name__}:{region}", dry_run=dry_run)
        self._workers_started = False
        self._rng = rng or Random()

    async def start(self) -> None:
        if self._workers_started:
            return
        await self.connection_tracer.start()

        async def worker() -> None:
            while True:
                async with self._queue.worker() as item:
                    transaction, future = item
                    try:
                        result = await self._process_transaction(transaction)
                    except Exception as exc:  # pragma: no cover - escalation
                        if not future.done():
                            future.set_exception(exc)
                    else:
                        if not future.done():
                            future.set_result(result)

        task = asyncio.create_task(
            worker(),
            name=f"ConnectionController-{self.region}-worker",
        )
        self.track_task(task)
        self._workers_started = True

    async def queue_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        await self.start()
        loop = asyncio.get_running_loop()
        future: asyncio.Future[Dict[str, Any]] = loop.create_future()
        accepted = await self.submit((transaction, future))
        if not accepted:
            error = build_structured_error(
                endpoint=None,
                status_code=429,
                message="Connection queue drop",
                retry_count=0,
                transaction_id=transaction.get("transaction_id"),
                origin_module=self.__class__.__name__,
            )
            future.set_exception(RuntimeError(error.message))
        return await future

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
                available = self.vpn_registry.get_endpoints(self.region)
                if available:
                    message = "Endpoint retry budget exhausted"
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
                result = await self.connection_executor.perform_connection(transaction, endpoint)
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
        return self._select_endpoint(endpoint_attempts, per_vpn_retry)

    def _select_endpoint(self, endpoint_attempts: Dict[str, int], per_vpn_retry: int) -> Optional[EndpointInfo]:
        candidates = list(self.vpn_registry.get_endpoints(self.region))
        if not candidates:
            return None
        eligible = [
            endpoint
            for endpoint in sorted(candidates, key=lambda e: e.current_score, reverse=True)
            if endpoint_attempts.get(endpoint.endpoint_id, 0) < per_vpn_retry
        ]
        if not eligible:
            return None
        chosen = self._select_from_eligible(eligible)
        chosen.last_used = time.time()
        return chosen

    def _select_from_eligible(self, eligible: list[EndpointInfo]) -> EndpointInfo:
        eligible.sort(key=lambda endpoint: endpoint.current_score, reverse=True)
        top_score = eligible[0].current_score
        top_bucket = [
            endpoint
            for endpoint in eligible
            if self._scores_within_tolerance(endpoint.current_score, top_score)
        ]
        if len(top_bucket) == 1:
            return top_bucket[0]
        return self._rng.choice(top_bucket)

    @staticmethod
    def _scores_within_tolerance(score: float, reference: float, tolerance: float = 1e-6) -> bool:
        return abs((score or 0.0) - (reference or 0.0)) <= tolerance

    def verify_connection_status(self, result: Dict[str, Any], endpoint: EndpointInfo) -> bool:
        return result.get("status") == "success" and result.get("endpoint", endpoint.endpoint_id) == endpoint.endpoint_id

    async def restart_or_swap_endpoint(self, endpoint: EndpointInfo) -> None:
        if not self.connection_executor.dry_run:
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
