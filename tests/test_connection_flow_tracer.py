import types

import pytest

from nexus.debug.connection_flow_tracer import ConnectionFlowTracer
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.utilities.credentials_store import CredentialsStore
from tests.test_connection_executor import _create_endpoint, _stub_connection


@pytest.mark.asyncio
async def test_flow_tracer_records_sequence(tmp_path):
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path)
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    async def fake_spawn(self, endpoint_arg, credentials):
        assert endpoint_arg == endpoint
        assert credentials == ("user", "pass")
        return _stub_connection(tmp_path)

    async def fake_execute(self, transaction, endpoint_arg):
        assert endpoint_arg == endpoint
        return {
            "transaction_id": transaction.get("transaction_id"),
            "status": "success",
            "status_code": 200,
            "endpoint": endpoint_arg.endpoint_id,
            "latency_ms": 1.0,
            "headers": {},
        }

    executor._spawn_openvpn = types.MethodType(fake_spawn, executor)
    executor._execute_connection = types.MethodType(fake_execute, executor)

    tracer = ConnectionFlowTracer(executor)
    with tracer:
        result = await executor.perform_connection({"transaction_id": "tx-1", "request": {}}, endpoint)

    assert result["status"] == "success"
    names = [event.name for event in tracer.events()]
    assert "perform_connection" in names
    assert "connect" in names
    assert "_execute_connection" in names
    assert any(event.stage == "end" for event in tracer.events())
