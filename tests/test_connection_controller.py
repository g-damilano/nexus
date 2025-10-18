import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, List
from types import MethodType

import pytest

from nexus.controllers.connection_controller import ConnectionController
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.runtime_config import RoleCounts
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.utils.structured_error import StructuredError


class SequenceRandom:
    def __init__(self, indices):
        self.indices = list(indices)
        self.calls = []

    def choice(self, seq):
        self.calls.append(tuple(endpoint.endpoint_id for endpoint in seq))
        if not seq:
            raise IndexError("Cannot choose from an empty sequence")
        index = self.indices.pop(0) if self.indices else 0
        return seq[index % len(seq)]


class StubRegistry:
    def __init__(self, endpoints: List[EndpointInfo]) -> None:
        self._endpoints = endpoints
        self.metrics_updates: List[Dict[str, Any]] = []

    def get_endpoints(self, region: str) -> List[EndpointInfo]:  # pragma: no cover - simple stub
        return sorted(self._endpoints, key=lambda endpoint: endpoint.current_score, reverse=True)

    def select_endpoint(self, region: str) -> EndpointInfo:  # pragma: no cover - compatibility
        return self._endpoints[0]

    def update_scoring_metrics(self, endpoint_id: str, metrics: Dict[str, float]) -> None:
        self.metrics_updates.append({"endpoint": endpoint_id, "metrics": metrics})

    def resolve_region_for_port(self, port: int) -> str:  # pragma: no cover
        return "region"


class ScriptedConnectionExecutor(ConnectionExecutor):
    def __init__(self, outcomes: List[Any]):
        super().__init__(dry_run=False)
        self._outcomes = asyncio.Queue()
        for outcome in outcomes:
            self._outcomes.put_nowait(outcome)

    async def perform_connection(self, transaction, endpoint):
        outcome = await self._outcomes.get()
        if isinstance(outcome, Exception):
            raise outcome
        sleep_for = outcome.get("sleep", 0.0) if isinstance(outcome, dict) else 0.0
        if sleep_for:
            await asyncio.sleep(sleep_for)
        return {
            "transaction_id": transaction.get("transaction_id"),
            "endpoint": endpoint.endpoint_id,
            "status": outcome.get("status", "success"),
            "status_code": outcome.get("status_code", 200),
            "latency_ms": outcome.get("latency_ms", 25.0),
        }


@pytest.mark.asyncio
async def test_connection_controller_rotates_endpoints_on_failure():
    endpoints = [
        EndpointInfo(endpoint_id="region:first", region="region", ovpn_path=Path("first.ovpn"), hostname="first"),
        EndpointInfo(endpoint_id="region:second", region="region", ovpn_path=Path("second.ovpn"), hostname="second"),
    ]
    registry = StubRegistry(endpoints)
    executor = ScriptedConnectionExecutor([
        RuntimeError("crash"),
        {"status": "success", "latency_ms": 12.0},
    ])
    tracer_records: List[Dict[str, Any]] = []

    async def sink(record):
        tracer_records.append(record)

    tracer = ConnectionTracer(dry_run=True, metric_sink=lambda record: tracer_records.append(record))
    controller = ConnectionController(
        region="region",
        pool_key="region:8000",
        vpn_registry=registry,
        connection_executor=executor,
        connection_tracer=tracer,
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.5,
        dry_run=False,
        rng=SequenceRandom([0]),
    )

    transaction = {
        "transaction_id": "tx-1",
        "wrap_metadata": {"transaction_retries": 3, "per_vpn_retry": 1, "retry_delay": 0},
    }

    result = await controller.queue_transaction(transaction)
    assert result["endpoint"] == "region:second"
    assert any(not record["success"] for record in tracer_records)
    assert any(record["success"] for record in tracer_records)
    assert len(registry.metrics_updates) >= 2
    pools = controller.status()["details"]["pools"]
    assert pools["main"] == ["region:second"]
    assert pools["backup"] == []
    assert pools["discovery"] == ["region:first"]

    await controller.shutdown()
    await tracer.stop()


@pytest.mark.asyncio
async def test_connection_controller_logs_failure_message(caplog):
    endpoints = [
        EndpointInfo(endpoint_id="region:first", region="region", ovpn_path=Path("first.ovpn"), hostname="first"),
        EndpointInfo(endpoint_id="region:second", region="region", ovpn_path=Path("second.ovpn"), hostname="second"),
    ]
    registry = StubRegistry(endpoints)
    executor = ScriptedConnectionExecutor([
        RuntimeError("boom"),
        {"status": "success", "latency_ms": 12.0},
    ])
    tracer = ConnectionTracer(dry_run=True)
    controller = ConnectionController(
        region="region",
        pool_key="region:8000",
        vpn_registry=registry,
        connection_executor=executor,
        connection_tracer=tracer,
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.5,
        dry_run=False,
        rng=SequenceRandom([0]),
    )

    transaction = {
        "transaction_id": "tx-log",
        "wrap_metadata": {"transaction_retries": 2, "per_vpn_retry": 1, "retry_delay": 0},
    }

    original_error = controller.logger.error
    emitted_logs: List[Dict[str, Any]] = []

    def patched_error(self, message: str, **fields: Any) -> None:
        logging.getLogger("nexus.test.log").error(message)
        emitted_logs.append({"message": message, "fields": dict(fields)})
        original_error(message, **fields)

    controller.logger.error = MethodType(patched_error, controller.logger)

    try:
        with caplog.at_level("ERROR"):
            await controller.queue_transaction(transaction)
    finally:
        controller.logger.error = original_error

    error_messages = [record.getMessage() for record in caplog.records]
    assert any("boom" in message for message in error_messages)
    assert any("attempt 1" in message for message in error_messages)
    assert any("details={'exception_args': ('boom',)}" in message for message in error_messages)
    assert any(
        entry["fields"].get("structured_error", {}).get("message") == "boom"
        for entry in emitted_logs
    )

    await controller.shutdown()
    await tracer.stop()


@pytest.mark.asyncio
async def test_connection_controller_raises_when_all_endpoints_fail():
    endpoints = [
        EndpointInfo(endpoint_id="region:first", region="region", ovpn_path=Path("first.ovpn"), hostname="first"),
    ]
    registry = StubRegistry(endpoints)
    executor = ScriptedConnectionExecutor([RuntimeError("down"), RuntimeError("still down")])
    tracer = ConnectionTracer(dry_run=True)
    controller = ConnectionController(
        region="region",
        vpn_registry=registry,
        connection_executor=executor,
        connection_tracer=tracer,
        dry_run=False,
        rng=SequenceRandom([0]),
    )

    transaction = {
        "transaction_id": "tx-fail",
        "wrap_metadata": {"transaction_retries": 2, "per_vpn_retry": 1, "retry_delay": 0},
    }

    with pytest.raises(StructuredError) as exc:
        await controller.queue_transaction(transaction)

    assert "region" in exc.value.extra

    await controller.shutdown()
    await tracer.stop()


def test_select_endpoint_randomizes_ties():
    endpoints = [
        EndpointInfo(endpoint_id="region:first", region="region", ovpn_path=Path("first.ovpn"), hostname="first"),
        EndpointInfo(endpoint_id="region:second", region="region", ovpn_path=Path("second.ovpn"), hostname="second"),
    ]
    registry = StubRegistry(endpoints)
    rng = SequenceRandom([1])
    controller = ConnectionController(
        region="region",
        pool_key="region:8000",
        vpn_registry=registry,
        connection_executor=ConnectionExecutor(dry_run=True),
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.5,
        dry_run=True,
        rng=rng,
    )

    chosen = controller.select_endpoint({}, per_vpn_retry=2)
    assert chosen.endpoint_id == "region:second"
    assert rng.calls == [("region:first", "region:second")]

    endpoints[0].current_score = 0.9
    endpoints[1].current_score = 0.1
    rng.calls.clear()
    rng.indices.append(0)

    controller._refresh_assignments()

    chosen = controller.select_endpoint({}, per_vpn_retry=2)
    assert chosen.endpoint_id == "region:first"
    assert rng.calls == []


@pytest.mark.asyncio
async def test_connection_controller_allows_high_latency_without_threshold():
    endpoints = [
        EndpointInfo(endpoint_id="region:first", region="region", ovpn_path=Path("first.ovpn"), hostname="first"),
        EndpointInfo(endpoint_id="region:second", region="region", ovpn_path=Path("second.ovpn"), hostname="second"),
    ]
    registry = StubRegistry(endpoints)
    executor = ScriptedConnectionExecutor(
        [
            {"status": "success", "latency_ms": 25.0, "sleep": 0.3},
        ]
    )
    tracer_records: List[Dict[str, Any]] = []

    tracer = ConnectionTracer(
        dry_run=True, metric_sink=lambda record: tracer_records.append(record)
    )
    controller = ConnectionController(
        region="region",
        pool_key="region:8000",
        vpn_registry=registry,
        connection_executor=executor,
        connection_tracer=tracer,
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.5,
        dry_run=False,
        rng=SequenceRandom([0]),
    )

    transaction = {
        "transaction_id": "tx-latency-free",
        "wrap_metadata": {
            "transaction_retries": 1,
            "per_vpn_retry": 1,
            "retry_delay": 0,
        },
    }

    result = await controller.queue_transaction(transaction)

    assert result["endpoint"] == "region:first"
    assert tracer_records
    assert all(record["success"] for record in tracer_records)
    measured = [record.get("latency_ms", 0.0) for record in tracer_records]
    assert max(measured) >= 150.0

    await controller.shutdown()
    await tracer.stop()


@pytest.mark.asyncio
async def test_connection_controller_respects_latency_override():
    endpoints = [
        EndpointInfo(endpoint_id="region:first", region="region", ovpn_path=Path("first.ovpn"), hostname="first"),
        EndpointInfo(endpoint_id="region:second", region="region", ovpn_path=Path("second.ovpn"), hostname="second"),
    ]
    registry = StubRegistry(endpoints)
    executor = ScriptedConnectionExecutor(
        [
            {"status": "success", "latency_ms": 25.0, "sleep": 0.02},
            {"status": "success", "latency_ms": 5.0, "sleep": 0.0},
        ]
    )
    tracer_records: List[Dict[str, Any]] = []

    tracer = ConnectionTracer(dry_run=True, metric_sink=lambda record: tracer_records.append(record))
    controller = ConnectionController(
        region="region",
        pool_key="region:8000",
        vpn_registry=registry,
        connection_executor=executor,
        connection_tracer=tracer,
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.5,
        dry_run=False,
        rng=SequenceRandom([0]),
    )

    transaction = {
        "transaction_id": "tx-latency",
        "wrap_metadata": {
            "transaction_retries": 3,
            "per_vpn_retry": 1,
            "retry_delay": 0,
            "max_latency_ms": 10.0,
        },
    }

    result = await controller.queue_transaction(transaction)

    assert result["endpoint"] == "region:second"
    assert any(not record["success"] for record in tracer_records)
    assert any(
        (not record["success"]) and record.get("endpoint") == "region:first"
        for record in tracer_records
    )

    first_metrics = next(
        (entry["metrics"] for entry in registry.metrics_updates if entry["endpoint"] == "region:first"),
        None,
    )
    assert first_metrics is not None
    assert first_metrics["success_rate"] == 0.0

    await controller.shutdown()
    await tracer.stop()


@pytest.mark.asyncio
async def test_connection_controller_promotes_backup_and_discovery_on_main_failure():
    endpoints = [
        EndpointInfo(endpoint_id="region:first", region="region", ovpn_path=Path("first.ovpn"), hostname="first", current_score=0.9),
        EndpointInfo(endpoint_id="region:second", region="region", ovpn_path=Path("second.ovpn"), hostname="second", current_score=0.8),
        EndpointInfo(endpoint_id="region:third", region="region", ovpn_path=Path("third.ovpn"), hostname="third", current_score=0.7),
    ]
    registry = StubRegistry(endpoints)
    executor = ScriptedConnectionExecutor([
        RuntimeError("main offline"),
        {"status": "success", "latency_ms": 8.0},
    ])
    tracer = ConnectionTracer(dry_run=True)
    controller = ConnectionController(
        region="region",
        pool_key="region:8000",
        vpn_registry=registry,
        connection_executor=executor,
        connection_tracer=tracer,
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.5,
        dry_run=False,
    )

    transaction = {
        "transaction_id": "tx-promote",
        "wrap_metadata": {"transaction_retries": 3, "per_vpn_retry": 1, "retry_delay": 0},
    }

    result = await controller.queue_transaction(transaction)
    assert result["endpoint"] == "region:second"
    pools = controller.status()["details"]["pools"]
    assert pools["main"] == ["region:second"]
    assert pools["backup"] == ["region:third"]
    assert pools["discovery"] == ["region:first"]

    await controller.shutdown()
    await tracer.stop()


def test_connection_controller_promotes_discovery_when_backup_fails():
    endpoints = [
        EndpointInfo(endpoint_id="region:first", region="region", ovpn_path=Path("first.ovpn"), hostname="first", current_score=0.9),
        EndpointInfo(endpoint_id="region:second", region="region", ovpn_path=Path("second.ovpn"), hostname="second", current_score=0.8),
        EndpointInfo(endpoint_id="region:third", region="region", ovpn_path=Path("third.ovpn"), hostname="third", current_score=0.7),
    ]
    registry = StubRegistry(endpoints)
    controller = ConnectionController(
        region="region",
        pool_key="region:8000",
        vpn_registry=registry,
        connection_executor=ConnectionExecutor(dry_run=True),
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.5,
        dry_run=True,
    )

    original_main = controller.status()["details"]["pools"]["main"][0]
    assert original_main == "region:first"

    demoted_endpoint = controller._main_pool[0]
    controller._handle_pool_failure(demoted_endpoint)
    failing_backup = controller._backup
    assert failing_backup is not None
    controller._handle_pool_failure(failing_backup)

    pools = controller.status()["details"]["pools"]
    assert pools["main"] == ["region:second"]
    assert pools["backup"] == ["region:first"]
    assert pools["discovery"] == ["region:third"]


def test_connection_controller_refresh_assignments_reorders_main():
    endpoints = [
        EndpointInfo(endpoint_id="region:first", region="region", ovpn_path=Path("first.ovpn"), hostname="first", current_score=0.4),
        EndpointInfo(endpoint_id="region:second", region="region", ovpn_path=Path("second.ovpn"), hostname="second", current_score=0.6),
        EndpointInfo(endpoint_id="region:third", region="region", ovpn_path=Path("third.ovpn"), hostname="third", current_score=0.5),
    ]
    registry = StubRegistry(endpoints)
    controller = ConnectionController(
        region="region",
        pool_key="region:8000",
        vpn_registry=registry,
        connection_executor=ConnectionExecutor(dry_run=True),
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.1,
        dry_run=True,
    )

    pools = controller.status()["details"]["pools"]
    assert pools["main"] == ["region:second"]

    endpoints[0].current_score = 0.9
    endpoints[1].current_score = 0.2
    controller._refresh_assignments()

    updated = controller.status()["details"]["pools"]
    assert updated["main"] == ["region:first"]
