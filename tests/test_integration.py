# tests/test_integration.py

import asyncio
from pathlib import Path
from typing import Any, Dict

import pytest

from nexus.proxy.proxy_controller import ProxyController
from nexus.observability import PrometheusCollector
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.utilities.logger import get_logger
from nexus.tracers.transaction_tracer import TransactionTracer
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.wrappers.http_wrapper import HTTPWrapper


class StubDBHandler:
    def __init__(self) -> None:
        self.records: list[Dict[str, Any]] = []

    async def write(self, payload: Dict[str, Any]) -> None:
        self.records.append(payload)


class StubDBMapper:
    def map_transaction_attempt(self, attempt: Dict[str, Any]) -> Dict[str, Any]:
        return {"kind": "attempt", "payload": attempt}

    def map_metrics(self, result: Dict[str, Any]) -> Dict[str, Any]:
        return {"kind": "result", "payload": result}


class FakeConnectionExecutor:
    def __init__(self, outcome: Dict[str, Any]) -> None:
        self.outcome = dict(outcome)

    async def perform_connection(self, transaction: Dict[str, Any], endpoint: EndpointInfo) -> Dict[str, Any]:
        result = dict(self.outcome)
        result.setdefault("endpoint", endpoint.endpoint_id)
        result.setdefault("status", "success")
        result.setdefault("status_code", 200)
        result.setdefault("latency_ms", 25.0)
        return result


class FakeRegistry:
    def __init__(self, endpoint: EndpointInfo, port_map: Dict[int, str]) -> None:
        self.endpoint = endpoint
        self.port_map = port_map
        self.metrics_updates: list[Dict[str, Any]] = []

    def get_endpoints(self, region: str) -> list[EndpointInfo]:
        return [self.endpoint]

    def select_endpoint(self, region: str) -> EndpointInfo:
        return self.endpoint

    def update_scoring_metrics(self, endpoint_id: str, metrics: Dict[str, float]) -> None:
        self.metrics_updates.append({"endpoint": endpoint_id, "metrics": metrics})

    def resolve_region_for_port(self, port: int) -> str:
        return self.port_map[port]


async def _wait_for(predicate, *, timeout: float = 1.0) -> None:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while not predicate():
        if loop.time() > deadline:
            raise AssertionError("condition not met within timeout")
        await asyncio.sleep(0.01)


def test_proxy_controller_integration_metrics():
    asyncio.run(_run_proxy_controller_integration_metrics())


async def _run_proxy_controller_integration_metrics():
    endpoint = EndpointInfo(
        endpoint_id="region:test-endpoint",
        region="region",
        ovpn_path=Path("test.ovpn"),
        hostname="test-endpoint",
    )
    registry = FakeRegistry(endpoint, {8081: "region"})

    db_handler = StubDBHandler()
    db_mapper = StubDBMapper()
    transaction_tracer = TransactionTracer(dry_run=False, db_handler=db_handler, db_mapper=db_mapper)
    connection_tracer = ConnectionTracer(dry_run=False)
    connection_executor = FakeConnectionExecutor({"body": b"payload"})

    logger = get_logger("PrometheusTest", dry_run=False)

    metrics = []
    collector = PrometheusCollector()

    def sink(metric_record: Dict[str, Any]) -> None:
        metrics.append(metric_record)
        collector.observe_connection(
            endpoint=metric_record.get("endpoint", "unknown"),
            latency_ms=float(metric_record.get("latency_ms") or 0.0),
            success=bool(metric_record.get("success")),
        )

    connection_tracer = ConnectionTracer(dry_run=False, metric_sink=sink)

    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper(dry_run=False)},
        transaction_tracer=transaction_tracer,
        vpn_registry=registry,
        connection_executor=connection_executor,
        connection_tracer_factory=lambda region: connection_tracer,
        dry_run=False,
    )

    raw_request = {
        "method": "GET",
        "path": "/resource",
        "headers": {"Host": "example.com"},
        "body": b"",
        "protocol": "http",
    }

    transaction = await controller.wrap_transaction(raw_request, port=8081)
    result = await controller.execute_transaction(transaction)
    await controller.transaction_controller.shutdown()
    for cc in controller._connection_controllers.values():
        await cc.shutdown()

    await _wait_for(lambda: len(db_handler.records) >= 2)
    await _wait_for(lambda: len(connection_tracer._latency_histogram) >= 1)

    await transaction_tracer.stop()
    await connection_tracer.stop()

    aggregate_tx = await transaction_tracer.aggregate_transaction_metrics()
    assert aggregate_tx["attempts"] == 1
    assert aggregate_tx["success_rate"] == pytest.approx(1.0)

    aggregate_conn = await connection_tracer.aggregate_connection_metrics()
    assert aggregate_conn["observations"] == 1
    assert aggregate_conn["success_rate"] == pytest.approx(1.0)

    assert len(registry.metrics_updates) == 1
    assert registry.metrics_updates[0]["endpoint"] == endpoint.endpoint_id

    assert metrics, "expected metric sink to receive records"
    metric_names = {record["metric"] for record in metrics}
    assert "connection_latency_ms" in metric_names

    exported = collector.render()
    assert "nexus_connection_success_total" in exported
