import asyncio
import json
from datetime import datetime, timezone
from types import SimpleNamespace


class DummyURL:
    def __init__(self, value: str):
        self._value = value

    def __str__(self) -> str:  # pragma: no cover - simple data holder
        return self._value


class DummyRequest:
    def __init__(self, path: str = "/", method: str = "GET", body: bytes = b"", headers=None):
        self.path = path
        self.method = method
        self._body = body
        self.headers = headers or {}
        self.rel_url = DummyURL(path)

    async def read(self):  # pragma: no cover - simple helper
        return self._body

import pytest

from nexus.proxy.proxy_listener import ProxyListener
from nexus.utils.async_tools import QueuePolicy


class StubProxyController:
    def __init__(self):
        self.wrap_calls = []
        self.execute_calls = []
        self._status = {
            "name": "StubProxyController",
            "healthy": True,
            "details": {},
            "queue_depth": 0,
            "dry_run": True,
        }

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

    def status(self):  # pragma: no cover - interface requirement
        return dict(self._status)


class FailingProxyController(StubProxyController):
    async def execute_transaction(self, transaction):  # pragma: no cover - test stub
        raise RuntimeError("No endpoints available for transaction")


class UnhealthyProxyController(StubProxyController):
    def __init__(self):
        super().__init__()
        self._status = {
            "name": "StubProxyController",
            "healthy": False,
            "details": {"issues": ["regions_without_endpoints"]},
            "queue_depth": 0,
            "dry_run": True,
        }


class DummyTracer:
    def __init__(self):
        self.attempts = []
        self.results = []

    async def record_transaction_attempt(self, attempt):  # pragma: no cover - test helper
        self.attempts.append(attempt)

    async def record_transaction_result(self, transaction_id, result):  # pragma: no cover - test helper
        self.results.append((transaction_id, result))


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


@pytest.mark.asyncio
async def test_proxy_listener_returns_structured_error_on_failure():
    controller = FailingProxyController()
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

    assert response.startswith(b"HTTP/1.1 503")
    assert b"No endpoints available" in response

    await listener.stop()


@pytest.mark.asyncio
async def test_proxy_listener_healthcheck_get_returns_status():
    controller = StubProxyController()
    listener = ProxyListener(controller=controller, dry_run=False)

    request = SimpleNamespace(path="/healthcheck", method="GET")
    response = await listener._handle_http(request)

    assert response.status == 200
    data = json.loads(response.text)
    assert data["status"] == "ok"
    assert data["listener"]["port"] == listener.port


def test_proxy_listener_healthcheck_head_is_empty():
    controller = StubProxyController()
    listener = ProxyListener(controller=controller, dry_run=False)

    response = listener._healthcheck_response(SimpleNamespace(method="HEAD"))

    assert response.status == 200
    assert response.body in (b"", None)


@pytest.mark.asyncio
async def test_proxy_listener_healthcheck_path_is_normalised():
    controller = StubProxyController()
    listener = ProxyListener(controller=controller, dry_run=False)

    request = SimpleNamespace(path="/HealthCheck/", method="GET")
    response = await listener._handle_http(request)

    assert response.status == 200


@pytest.mark.asyncio
async def test_record_connect_metrics_success_updates_tracer():
    tracer = DummyTracer()
    controller = StubProxyController()
    controller.transaction_tracer = tracer
    listener = ProxyListener(controller=controller, dry_run=True)

    start_wall = datetime.now(timezone.utc)
    await listener._record_connect_metrics(
        transaction_id="tx-123",
        attempt_id="tx-123-connect-1",
        host="example.com",
        port=443,
        start_wall=start_wall,
        latency_ms=12.5,
        status="success",
        status_code=200,
        error_obj=None,
    )

    assert tracer.attempts, "Attempt should be recorded"
    assert tracer.results, "Result should be recorded"
    attempt = tracer.attempts[-1]
    result_tx, result_payload = tracer.results[-1]

    assert attempt["status"] == "success"
    assert attempt["protocol"] == "https"
    assert result_tx == "tx-123"
    assert result_payload["status"] == "success"
    assert result_payload["protocol"] == "https"


@pytest.mark.asyncio
async def test_record_connect_metrics_failure_tracks_error():
    tracer = DummyTracer()
    controller = StubProxyController()
    controller.transaction_tracer = tracer
    listener = ProxyListener(controller=controller, dry_run=True)

    error_obj = {"message": "boom"}
    start_wall = datetime.now(timezone.utc)
    await listener._record_connect_metrics(
        transaction_id="tx-456",
        attempt_id="tx-456-connect-1",
        host="example.com",
        port=8443,
        start_wall=start_wall,
        latency_ms=7.2,
        status="failure",
        status_code=502,
        error_obj=error_obj,
    )

    attempt = tracer.attempts[-1]
    _, result_payload = tracer.results[-1]

    assert attempt["status"] == "failure"
    assert attempt["error_obj"] == error_obj
    assert result_payload["status"] == "error"
    assert result_payload["error"] == error_obj


@pytest.mark.asyncio
async def test_proxy_listener_healthcheck_reports_degraded_status():
    controller = UnhealthyProxyController()
    listener = ProxyListener(controller=controller, dry_run=False)

    request = SimpleNamespace(path="/healthcheck", method="GET")
    response = await listener._handle_http(request)

    assert response.status == 503
    data = json.loads(response.text)
    assert data["status"] == "degraded"
    assert "issues" in data["controller"].get("details", {})


@pytest.mark.asyncio
async def test_proxy_listener_handles_unexpected_listener_errors():
    controller = StubProxyController()
    listener = ProxyListener(controller=controller, dry_run=False)

    async def failing_request(_raw_request):  # pragma: no cover - behaviour test
        raise RuntimeError("boom")

    listener.on_request_received = failing_request

    request = DummyRequest(path="/", method="GET")
    response = await listener._handle_http(request)

    assert response.status == 503
    assert response.text == "boom"
