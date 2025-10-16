import asyncio

import pytest

from nexus.executors.connection_executor import ConnectionExecutor
from nexus.utilities.credentials_store import CredentialsStore
from nexus.utilities.vpn_registry import EndpointInfo


def _build_endpoint(hostname: str = "vpn-endpoint") -> EndpointInfo:
    return EndpointInfo(
        endpoint_id="region:endpoint",
        region="region",
        ovpn_path=None,
        hostname=hostname,
    )


@pytest.mark.asyncio
async def test_connection_executor_dry_run_returns_structure():
    executor = ConnectionExecutor(dry_run=True)
    endpoint = _build_endpoint("example")
    result = await executor.perform_connection({"transaction_id": "tx"}, endpoint)
    assert result["status"] == "success"
    assert result["endpoint"] == endpoint.endpoint_id
    assert "latency_ms" in result
    assert "headers" in result


@pytest.mark.asyncio
async def test_connection_executor_non_dry_run_uses_credentials():
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _build_endpoint("example")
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


def test_build_target_url_prefers_absolute_path() -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _build_endpoint("vpn-host")
    url, host = executor._build_target_url(
        "https://service.internal/path?query=1",
        headers={"Host": "vpn-host"},
        metadata={},
        endpoint=endpoint,
    )
    assert url == "https://service.internal/path?query=1"
    assert host == "service.internal"


def test_build_target_url_uses_host_header_for_relative_path() -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _build_endpoint("vpn-host")
    url, host = executor._build_target_url(
        "/api/v1/items",
        headers={"Host": "api.service.local:8080"},
        metadata={},
        endpoint=endpoint,
    )
    assert url == "http://api.service.local:8080/api/v1/items"
    assert host == "api.service.local:8080"


def test_build_target_url_falls_back_to_endpoint_hostname() -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _build_endpoint("origin.internal")
    url, host = executor._build_target_url(
        "status",
        headers={},
        metadata={"upstream_scheme": "https"},
        endpoint=endpoint,
    )
    assert url == "https://origin.internal/status"
    assert host == "origin.internal"
