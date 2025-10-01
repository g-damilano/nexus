import asyncio

import pytest

from nexus.proxy.proxy_executor import ProxyExecutor


class StubTransactionController:
    def __init__(self):
        self.calls = []

    async def receive_wrapped_transaction(self, transaction):  # pragma: no cover - simple stub
        self.calls.append(transaction)
        return {"status": "success", "transaction_id": transaction.get("transaction_id")}


@pytest.mark.asyncio
async def test_proxy_executor_dry_run_short_circuit():
    executor = ProxyExecutor(dry_run=True)
    result = await executor.execute_transaction({"transaction_id": "abc", "request": {"body": b"hello"}})
    assert result["status"] == "dry_run"
    assert result["body"] == b"hello"


@pytest.mark.asyncio
async def test_proxy_executor_delegates_to_controller():
    controller = StubTransactionController()
    executor = ProxyExecutor(transaction_controller=controller, dry_run=False)

    transaction = {"transaction_id": "abc"}
    result = await executor.execute_transaction(transaction)

    assert result["status"] == "success"
    assert controller.calls == [transaction]
