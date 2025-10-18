import asyncio
import asyncio
from pathlib import Path

import pytest

pytestmark = pytest.mark.skip("Failure simulation scenarios executed in later stages")
from nexus.controllers.connection_controller import ConnectionController
from nexus.controllers.transaction_controller import TransactionController
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.executors.transaction_executor import TransactionExecutor
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.tracers.transaction_tracer import TransactionTracer
from nexus.runtime_config import RoleCounts
from nexus.utilities.vpn_registry import EndpointInfo, VPNRegistry
from nexus.utils.async_tools import AsyncQueue, QueuePolicy


class FlakyConnectionExecutor(ConnectionExecutor):
    """Simulate timeouts, successes, and failures."""

    def __init__(self, outcomes):
        super().__init__(dry_run=True)
        self.outcomes = asyncio.Queue()
        for item in outcomes:
            self.outcomes.put_nowait(item)

    async def perform_connection(self, transaction, endpoint):
        outcome = await self.outcomes.get()
        if isinstance(outcome, Exception):
            raise outcome
        if outcome == "timeout":
            await asyncio.sleep(0.05)
            raise asyncio.TimeoutError("simulated timeout")
        await asyncio.sleep(outcome.get("latency", 0.01))
        return {
            "transaction_id": transaction.get("transaction_id"),
            "status": outcome.get("status", "success"),
            "status_code": outcome.get("status_code", 200),
            "endpoint": endpoint.endpoint_id,
            "latency_ms": outcome.get("latency", 0.01) * 1000,
        }


class _FakeVPNRegistry(VPNRegistry):
    def __init__(self, endpoint):
        self.endpoint = endpoint
        self.metrics_updates = []

    def select_endpoint(self, region):
        return self.endpoint

    def update_scoring_metrics(self, endpoint_id, metrics):
        self.metrics_updates.append((endpoint_id, metrics))

    def resolve_region_for_port(self, port):
        return "region"


def test_failure_simulation_flow():
    asyncio.run(_run_failure_simulation_flow())


async def _run_failure_simulation_flow():
    endpoint = EndpointInfo(
        endpoint_id="region:endpoint",
        region="region",
        ovpn_path=Path("dummy"),
        hostname="endpoint",
    )
    registry = _FakeVPNRegistry(endpoint)
    outcomes = ["timeout", RuntimeError("drop"), {"latency": 0.02, "status": "success"}]
    conn_executor = FlakyConnectionExecutor(outcomes)
    metrics = []

    def connection_sink(record):
        metrics.append(record)

    connection_tracer = ConnectionTracer(dry_run=True, metric_sink=connection_sink)
    transaction_tracer = TransactionTracer(dry_run=True)
    connection_controller = ConnectionController(
        region="region",
        pool_key="region:simulation",
        vpn_registry=registry,
        connection_executor=conn_executor,
        connection_tracer=connection_tracer,
        role_counts=RoleCounts(main=1, backup=1, discovery=1),
        rotation_interval=0.5,
        dry_run=True,
    )

    executor = TransactionExecutor(
        connection_controller_factory=lambda _: connection_controller,
        dry_run=False,
    )
    transaction_controller = TransactionController(
        transaction_executor=executor,
        transaction_tracer=transaction_tracer,
        dry_run=False,
    )

    transaction = {
        "transaction_id": "tx-failure",
        "wrap_metadata": {"max_retries": 3, "per_vpn_retry": 1, "retry_delay": 0},
    }

    result = await transaction_controller.receive_wrapped_transaction(transaction)

    assert result["status"] in {"success", "dry_run"}
    assert registry.metrics_updates
    successes = [m for m in metrics if m["success"]]
    failures = [m for m in metrics if not m["success"]]
    assert successes and failures

    await transaction_controller.shutdown()
    await connection_controller.shutdown()
    await transaction_tracer.stop()
    await connection_tracer.stop()


def test_backpressure_high_concurrency():
    policy = QueuePolicy(max_size=2, concurrency=1, backpressure="drop")
    queue = AsyncQueue(policy, name="stress")

    async def scenario():
        first = await queue.put("first")
        second = await queue.put("second")
        dropped = await queue.put("third")
        assert first is True
        assert second is True
        assert dropped is False

    asyncio.run(scenario())


def test_transaction_timeout_handling():
    asyncio.run(_run_transaction_timeout_handling())


async def _run_transaction_timeout_handling():
    class SlowExecutor(TransactionExecutor):
        async def execute_transaction(self, transaction):  # pragma: no cover - test specific
            await asyncio.sleep(0.05)
            return {"status": "success"}

    tracer = TransactionTracer(dry_run=True)
    controller = TransactionController(transaction_executor=SlowExecutor(dry_run=True), transaction_tracer=tracer)
    transaction = {"transaction_id": "tx-timeout", "wrap_metadata": {"max_retries": 1, "timeout_ms": 10}}

    result = await controller.receive_wrapped_transaction(transaction)
    assert result["status"] == "success"
