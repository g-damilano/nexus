import os
import sys
import types


os.environ.setdefault("ANYIO_BACKENDS", "asyncio")


class _DummyLoguruLogger:
    def add(self, *args, **kwargs):
        return 0

    def remove(self, *args, **kwargs):  # pragma: no cover - noop
        return None

    def bind(self, **kwargs):
        return self

    def log(self, *args, **kwargs):  # pragma: no cover - noop
        return None

    def debug(self, *args, **kwargs):  # pragma: no cover - noop
        return None

    def info(self, *args, **kwargs):  # pragma: no cover - noop
        return None

    def warning(self, *args, **kwargs):  # pragma: no cover - noop
        return None

    def error(self, *args, **kwargs):  # pragma: no cover - noop
        return None


_dummy_module = types.ModuleType("loguru")
_dummy_module.logger = _DummyLoguruLogger()
sys.modules.setdefault("loguru", _dummy_module)

import asyncio
from pathlib import Path
from typing import Any, Dict

import pytest

from nexus.controllers.connection_controller import ConnectionController
from nexus.controllers.transaction_controller import TransactionController
from nexus.runtime_config import RoleCounts
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.tracers.transaction_tracer import TransactionTracer
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.utils.async_tools import AsyncQueue, QueuePolicy


class StubTransactionTracer:
    def __init__(self) -> None:
        self.attempts = []
        self.results = []

    async def start(self) -> None:  # pragma: no cover - simple stub
        return None

    async def record_transaction_attempt(self, attempt):
        self.attempts.append(attempt)
        return True

    async def record_transaction_result(self, transaction_id, result):
        self.results.append((transaction_id, result))
        return True


class StubConnectionTracer:
    def __init__(self) -> None:
        self.statuses = []

    async def start(self) -> None:  # pragma: no cover - simple stub
        return None

    async def record_connection_status(self, status):
        self.statuses.append(status)
        return True

    async def aggregate_connection_metrics(self):  # pragma: no cover - not used here
        return {}


class FailThenSuccessExecutor:
    def __init__(self) -> None:
        self.calls = 0

    async def execute_transaction(self, transaction):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("transient failure")
        return {"status": "success", "endpoint": transaction.get("vpn_endpoint", "")}


class FakeRegistry:
    def __init__(self, endpoints):
        self.endpoints = endpoints
        self.index = 0
        self.metrics_updates = []

    def get_endpoints(self, region):
        return list(self.endpoints)

    def select_endpoint(self, region):
        endpoint = self.endpoints[self.index % len(self.endpoints)]
        self.index += 1
        return endpoint

    def update_scoring_metrics(self, endpoint_id, metrics):
        self.metrics_updates.append((endpoint_id, metrics))

    def resolve_region_for_port(self, port):  # pragma: no cover - not used in tests
        return "region"


class FakeConnectionExecutor:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.dry_run = False

    async def perform_connection(self, transaction, endpoint):
        if not self.outcomes:
            raise RuntimeError("no outcome configured")
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        result = dict(outcome)
        result.setdefault("endpoint", endpoint.endpoint_id)
        return result

    async def disconnect(self, _endpoint):  # pragma: no cover - simple stub
        return None


class StubDBHandler:
    def __init__(self) -> None:
        self.records = []

    async def write(self, payload):
        self.records.append(payload)


class StubDBMapper:
    def map_transaction_attempt(self, attempt: Dict[str, Any]):
        return {"kind": "attempt", "payload": attempt}

    def map_metrics(self, result: Dict[str, Any]):
        return {"kind": "result", "payload": result}


async def _wait_for(predicate, *, timeout: float = 1.0) -> None:
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while not predicate():
        if loop.time() > end:
            raise AssertionError("condition not met within timeout")
        await asyncio.sleep(0.01)


def test_transaction_controller_retries_until_success():
    asyncio.run(_run_transaction_retry_test())


async def _run_transaction_retry_test():
    tracer = StubTransactionTracer()
    executor = FailThenSuccessExecutor()
    controller = TransactionController(
        transaction_executor=executor,
        transaction_tracer=tracer,
        dry_run=True,
    )

    transaction = {
        "transaction_id": "tx-001",
        "wrap_metadata": {"max_retries": 2, "per_vpn_retry": 1, "retry_delay": 0},
    }

    result = await controller.receive_wrapped_transaction(transaction)

    assert result["status"] == "success"
    assert executor.calls == 2
    assert len(tracer.attempts) == 2
    assert tracer.results[-1][1]["status"] == "success"

    await controller.shutdown()


def test_connection_controller_retries_and_updates_scoring():
    asyncio.run(_run_connection_controller_test())


async def _run_connection_controller_test():
    endpoints = [
        EndpointInfo(
            endpoint_id="region:one",
            region="region",
            ovpn_path=Path("one.ovpn"),
            hostname="one",
            current_score=1.0,
        ),
        EndpointInfo(
            endpoint_id="region:two",
            region="region",
            ovpn_path=Path("two.ovpn"),
            hostname="two",
            current_score=0.5,
        ),
    ]
    registry = FakeRegistry(endpoints)
    tracer = StubConnectionTracer()
    executor = FakeConnectionExecutor([
        RuntimeError("failure"),
        {"status": "success", "status_code": 200},
    ])

    controller = ConnectionController(
        region="region",
        pool_key="region:async",
        vpn_registry=registry,
        connection_executor=executor,
        connection_tracer=tracer,
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.5,
        dry_run=True,
    )

    transaction = {
        "transaction_id": "tx-connection",
        "wrap_metadata": {"transaction_retries": 3, "per_vpn_retry": 1, "retry_delay": 0},
    }

    result = await controller.queue_transaction(transaction)

    assert result["status"] == "success"
    assert [status["status"] for status in tracer.statuses] == ["failure", "success"]
    assert registry.metrics_updates[0][0] == "region:one"
    assert registry.metrics_updates[-1][0] == "region:two"

    await controller.shutdown()


def test_async_queue_drop_backpressure():
    asyncio.run(_run_async_queue_backpressure_test())


async def _run_async_queue_backpressure_test():
    policy = QueuePolicy(max_size=1, concurrency=1, backpressure="drop")
    queue = AsyncQueue(policy, name="test-queue")

    accepted_first = await queue.put("first")
    accepted_second = await queue.put("second")

    assert accepted_first is True
    assert accepted_second is False

    # Drain the queue to leave a clean state
    item = await queue.get()
    queue.task_done()
    assert item == "first"


def test_transaction_tracer_persists_and_aggregates():
    asyncio.run(_run_transaction_tracer_persists_and_aggregates())


async def _run_transaction_tracer_persists_and_aggregates():
    handler = StubDBHandler()
    mapper = StubDBMapper()
    tracer = TransactionTracer(dry_run=True, db_handler=handler, db_mapper=mapper)
    await tracer.start()

    await tracer.record_transaction_attempt({
        "attempt_id": "attempt-1",
        "transaction_id": "tx-db",
        "latency_ms": 42,
    })
    await tracer.record_transaction_result("tx-db", {"status": "success"})

    await _wait_for(lambda: len(handler.records) >= 2)

    aggregate = await tracer.aggregate_transaction_metrics()
    assert aggregate["attempts"] == 1
    assert aggregate["success_rate"] == pytest.approx(1.0)

    kinds = [entry["kind"] for entry in handler.records]
    assert kinds == ["attempt", "result"]

    await tracer.stop()


def test_connection_tracer_aggregates_metrics():
    asyncio.run(_run_connection_tracer_aggregates_metrics())


async def _run_connection_tracer_aggregates_metrics():
    tracer = ConnectionTracer(dry_run=True)
    await tracer.start()

    await tracer.record_connection_status({
        "status": "success",
        "transaction_id": "tx-1",
        "endpoint": "endpoint-a",
        "latency_ms": 20,
        "success": True,
        "status_code": 200,
    })
    await tracer.record_connection_status({
        "status": "failure",
        "transaction_id": "tx-2",
        "endpoint": "endpoint-b",
        "latency_ms": 40,
        "success": False,
        "status_code": 500,
    })

    await _wait_for(lambda: len(tracer._latency_histogram) >= 2)

    aggregate = await tracer.aggregate_connection_metrics()
    assert aggregate["observations"] == 2
    assert aggregate["success_rate"] == pytest.approx(0.5)
    assert aggregate["avg_latency_ms"] == pytest.approx(30.0)

    await tracer.stop()
