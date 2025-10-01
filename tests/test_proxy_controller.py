import asyncio
from datetime import datetime
from typing import Any, Dict

import pytest

from nexus.proxy.proxy_controller import ProxyController
from nexus.wrappers.http_wrapper import HTTPWrapper


class StubProxyExecutor:
    def __init__(self, result: Dict[str, Any]):
        self.result = result
        self.calls = 0

    async def execute_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        self.calls += 1
        return self.result


class StubRegistry:
    def resolve_region_for_port(self, port: int) -> str:
        return "test-region"


@pytest.mark.asyncio
async def test_wrap_transaction_injects_defaults(monkeypatch):
    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper()},
        vpn_registry=StubRegistry(),
        dry_run=True,
    )

    raw = {
        "method": "GET",
        "path": "/hello",
        "headers": {"Host": "example"},
        "body": b"",
        "protocol": "http",
    }

    tx = await controller.wrap_transaction(raw, port=8081)

    assert tx["request"]["path"] == "/hello"
    assert tx["region"] == "test-region"
    assert tx["wrap_metadata"]["max_retries"] == 3
    assert tx["history"]


@pytest.mark.asyncio
async def test_execute_transaction_records_history():
    result = {"transaction_id": "tx-1", "status": "success"}
    stub_executor = StubProxyExecutor(result)
    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper()},
        proxy_executor=stub_executor,
        dry_run=False,
    )

    tx = {
        "transaction_id": "tx-1",
        "request": {"method": "GET", "path": "/", "headers": {}, "body": b""},
        "wrap_metadata": {"max_retries": 1, "per_vpn_retry": 1},
        "history": [],
    }

    out = await controller.execute_transaction(tx)
    assert out == result
    assert any(entry["stage"] == "proxy.execute" for entry in tx["history"])
    assert stub_executor.calls == 1
