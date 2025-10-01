import asyncio

import pytest

from nexus.observability import MetricsServer, PrometheusCollector


def test_prometheus_collector_renders_metrics():
    collector = PrometheusCollector()
    collector.observe_connection(endpoint="endpoint-a", latency_ms=50, success=True)
    collector.observe_connection(endpoint="endpoint-a", latency_ms=70, success=False)
    collector.observe_transaction(latency_ms=10, success=True)

    rendered = collector.render()
    assert "nexus_connection_success_total" in rendered
    assert "nexus_connection_failure_total" in rendered
    assert 'endpoint="endpoint-a"' in rendered
    assert "nexus_transaction_success_total" in rendered


def test_metrics_server_serves_collector_output():
    asyncio.run(_run_metrics_server_test())


async def _run_metrics_server_test():
    collector = PrometheusCollector()
    collector.observe_connection(endpoint="endpoint-a", latency_ms=42, success=True)
    server = MetricsServer(collector, host="127.0.0.1", port=0)
    try:
        port = await server.start_http_server()
    except PermissionError:
        pytest.skip("socket binding not permitted in test environment")

    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(b"GET /metrics HTTP/1.1\r\nHost: localhost\r\n\r\n")
    await writer.drain()
    data = await reader.read(65536)
    writer.close()
    await writer.wait_closed()
    await server.stop()

    text = data.decode("utf-8")
    assert "HTTP/1.1 200 OK" in text
    assert "nexus_connection_success_total" in text
