import asyncio

import pytest

from nexus.proxy.proxy_listener import ProxyListener
from nexus.utils.async_tools import AsyncQueue, QueuePolicy


class StubProxyController:
    def __init__(self):
        self.wrap_calls = []
        self.execute_calls = []

    async def wrap_transaction(self, raw_request, *, port=None):  # pragma: no cover - test stub
        self.wrap_calls.append((raw_request, port))
        return {
            "transaction_id": "tx-test",
            "request": raw_request,
            "wrap_metadata": {"max_retries": 1, "per_vpn_retry": 1},
            "history": [],
        }

    async def execute_transaction(self, transaction):  # pragma: no cover - test stub
        self.execute_calls.append(transaction)
        return {
            "transaction_id": transaction["transaction_id"],
            "status": "success",
            "headers": {"Content-Type": "text/plain"},
            "body": b"OK",
        }

    async def unwrap_result(self, result, *, transaction=None):  # pragma: no cover - test stub
        return b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK"

    def set_dry_run(self, value):  # pragma: no cover - interface requirement
        pass


@pytest.mark.asyncio
async def test_proxy_listener_processes_request():
    controller = StubProxyController()
    listener = ProxyListener(controller=controller, dry_run=True)
    await listener._ensure_workers()

    raw_request = {
        "method": "GET",
        "path": "/hello",
        "headers": {"Host": "example"},
        "body": b"",
        "port": listener.port,
        "protocol": "http",
    }

    response = await listener.on_request_received(raw_request)

    assert response.endswith(b"OK")
    assert controller.wrap_calls
    assert controller.execute_calls

    await listener.stop()


@pytest.mark.asyncio
async def test_proxy_listener_queue_drop_returns_error():
    controller = StubProxyController()
    policy = QueuePolicy(max_size=1, concurrency=1, backpressure="drop")
    listener = ProxyListener(controller=controller, dry_run=True, queue_policy=policy)

    # Saturate the queue with a dummy pending future
    dummy_future = asyncio.get_running_loop().create_future()
    await listener._queue.put(({ "dummy": True }, dummy_future))

    raw_request = {
        "method": "GET",
        "path": "/hello",
        "headers": {"Host": "example"},
        "body": b"",
        "port": listener.port,
        "protocol": "http",
    }

    response = await listener.on_request_received(raw_request)
    assert b"503" in response  # service unavailable response

    dummy_future.set_result(None)
