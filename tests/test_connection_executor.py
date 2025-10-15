import asyncio

import pytest

from nexus.executors.connection_executor import ConnectionExecutor
from nexus.utilities.credentials_store import CredentialsStore
from nexus.utilities.vpn_registry import EndpointInfo


@pytest.mark.asyncio
async def test_connection_executor_dry_run_returns_structure():
    executor = ConnectionExecutor(dry_run=True)
    endpoint = EndpointInfo(endpoint_id="region:example", region="region", ovpn_path=None, hostname="example")
    result = await executor.perform_connection({"transaction_id": "tx"}, endpoint)
    assert result["status"] == "success"
    assert result["endpoint"] == endpoint.endpoint_id
    assert "latency_ms" in result
    assert "headers" in result


@pytest.mark.asyncio
async def test_connection_executor_non_dry_run_uses_credentials():
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = EndpointInfo(endpoint_id="region:example", region="region", ovpn_path=None, hostname="example")
    await executor.inject_credentials(endpoint, "user", "pass")

    async def fake_execute(transaction, endpoint):
        return {
            "transaction_id": transaction.get("transaction_id"),
            "status": "success",
            "status_code": 200,
            "endpoint": endpoint.endpoint_id,
            "latency_ms": 5.0,
        }

    executor._execute_connection = fake_execute  # type: ignore

    result = await executor.perform_connection({"transaction_id": "tx", "request": {}}, endpoint)
    assert result["status"] == "success"
    assert result["endpoint"] == endpoint.endpoint_id
    assert result["headers"] == {}
