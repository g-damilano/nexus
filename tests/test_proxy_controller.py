import asyncio
from datetime import datetime
from types import SimpleNamespace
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

    def __init__(self):
        self.port_region_map = {8080: "test-region"}

    def get_endpoints(self, region: str, *, ordered: bool = True):
        return [
            SimpleNamespace(endpoint_id="test-region:one", region=region, current_score=1.0)
        ]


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
    assert tx["ingress_port"] == 8081
    history_entry = tx["history"][-1]
    assert history_entry["ingress_port"] == 8081
    assert history_entry["proxy_port_route"] == 8081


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


@pytest.mark.asyncio
async def test_wrap_transaction_redistributes_port():
    class MappingRegistry:
        def __init__(self, mapping):
            self.mapping = mapping

        def resolve_region_for_port(self, port: int) -> str:
            return self.mapping.get(port)

    selected: list[tuple[int, ...]] = []

    def selector(options):
        chosen = tuple(options)
        selected.append(chosen)
        return max(options)

    registry = MappingRegistry({8081: "us", 8082: "uk"})
    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper()},
        vpn_registry=registry,
        port_redistribution={9000: [8081, 8082]},
        redistribution_selector=selector,
        dry_run=True,
    )

    raw = {
        "method": "GET",
        "path": "/hello",
        "headers": {"Host": "example"},
        "body": b"",
        "protocol": "http",
    }

    tx = await controller.wrap_transaction(raw, port=9000)

    assert tx["proxy_port_route"] == 8082
    assert tx["ingress_port"] == 9000
    assert tx["region"] == "uk"
    history_entry = tx["history"][-1]
    assert history_entry["proxy_port_route"] == 8082
    assert history_entry["ingress_port"] == 9000
    assert selected == [(8081, 8082)]


def test_proxy_controller_status_flags_missing_endpoints():
    class EmptyRegistry(StubRegistry):
        def __init__(self):
            super().__init__()
            self.port_region_map = {8080: "missing"}

        def get_endpoints(self, region: str, *, ordered: bool = True):
            return []

    controller = ProxyController(vpn_registry=EmptyRegistry(), dry_run=True)

    status = controller.status()

    assert not status["healthy"]
    assert status["details"]["regions_without_endpoints"]
