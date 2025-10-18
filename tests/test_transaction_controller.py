import asyncio
from pathlib import Path
from typing import Any, Dict, List

import pytest

from nexus.controllers.transaction_controller import TransactionController
from nexus.utils.structured_error import StructuredError


class RecordingTransactionTracer:
    def __init__(self) -> None:
        self.attempts: List[Dict[str, Any]] = []
        self.results: List[Dict[str, Any]] = []

    async def start(self) -> None:  # pragma: no cover - simple stub
        return None

    async def stop(self) -> None:  # pragma: no cover - simple stub
        return None

    async def record_transaction_attempt(self, attempt: Dict[str, Any]) -> bool:
        self.attempts.append(attempt)
        return True

    async def record_transaction_result(self, transaction_id: str, result: Dict[str, Any]) -> bool:
        payload = dict(result)
        payload.setdefault("transaction_id", transaction_id)
        self.results.append(payload)
        return True


class StubTransactionExecutor:
    def __init__(self, outcomes: List[Any]) -> None:
        self.outcomes = asyncio.Queue()
        for outcome in outcomes:
            self.outcomes.put_nowait(outcome)
        self.dry_run = False

    async def execute_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        outcome = await self.outcomes.get()
        if isinstance(outcome, Exception):
            raise outcome
        if isinstance(outcome, tuple) and outcome[0] == "timeout":
            await asyncio.sleep(outcome[1])
            raise asyncio.TimeoutError("simulated timeout")
        result = {"transaction_id": transaction.get("transaction_id"), "status": "success"}
        if isinstance(outcome, dict):
            result.update(outcome)
        return result


@pytest.mark.asyncio
async def test_transaction_controller_success_single_attempt():
    tracer = RecordingTransactionTracer()
    executor = StubTransactionExecutor([{"status": "success"}])
    controller = TransactionController(transaction_executor=executor, transaction_tracer=tracer, dry_run=False)

    transaction = {
        "transaction_id": "tx-1",
        "request": {"method": "GET"},
        "wrap_metadata": {"max_retries": 2},
    }

    result = await controller.receive_wrapped_transaction(transaction)

    assert result["status"] == "success"
    assert len(tracer.attempts) == 1
    assert tracer.results[-1]["status"] == "success"

    await controller.shutdown()


@pytest.mark.asyncio
async def test_transaction_controller_retries_then_succeeds():
    tracer = RecordingTransactionTracer()
    executor = StubTransactionExecutor([RuntimeError("boom"), {"status": "success"}])
    controller = TransactionController(transaction_executor=executor, transaction_tracer=tracer, dry_run=False)

    transaction = {
        "transaction_id": "tx-retry",
        "request": {"method": "GET"},
        "wrap_metadata": {"max_retries": 2, "retry_delay": 0},
    }

    result = await controller.receive_wrapped_transaction(transaction)

    assert result["status"] == "success"
    assert len(tracer.attempts) == 2
    assert tracer.attempts[0]["status"] == "failure"

    await controller.shutdown()


@pytest.mark.asyncio
async def test_transaction_controller_raises_after_final_failure():
    tracer = RecordingTransactionTracer()
    executor = StubTransactionExecutor([RuntimeError("fatal")])
    controller = TransactionController(transaction_executor=executor, transaction_tracer=tracer, dry_run=False)

    transaction = {
        "transaction_id": "tx-fail",
        "request": {"method": "GET"},
        "wrap_metadata": {"max_retries": 0},
    }

    with pytest.raises(StructuredError):
        await controller.receive_wrapped_transaction(transaction)

    assert tracer.attempts and tracer.attempts[-1]["status"] == "failure"

    await controller.shutdown()


@pytest.mark.asyncio
async def test_transaction_controller_enforces_timeout():
    tracer = RecordingTransactionTracer()
    executor = StubTransactionExecutor([( "timeout", 0.05 )])
    controller = TransactionController(transaction_executor=executor, transaction_tracer=tracer, dry_run=False)

    transaction = {
        "transaction_id": "tx-timeout",
        "request": {"method": "GET"},
        "wrap_metadata": {"timeout_ms": 10, "max_retries": 0},
    }

    with pytest.raises(StructuredError) as exc:
        await controller.receive_wrapped_transaction(transaction)
    assert "timeout" in str(exc.value).lower()

    await controller.shutdown()
