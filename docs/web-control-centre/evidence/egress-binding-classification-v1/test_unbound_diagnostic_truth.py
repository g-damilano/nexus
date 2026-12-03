"""A05 synthetic-only diagnostic truth; no socket, DNS or process operation."""
import logging

import pytest

from nexus.executors import connection_executor as module
from tests.test_connection_executor import _create_endpoint, _stub_connection


@pytest.fixture(autouse=True)
def close_own_process_logs():
    yield
    logging.shutdown()


@pytest.mark.asyncio
async def test_unbound_matching_ip_is_not_logged_as_verified_tunnel(tmp_path, monkeypatch):
    executor = module.ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "198.51.100.10")
    connection = _stub_connection(tmp_path, interface_name="tun0")
    executor._connections[endpoint.endpoint_id] = connection
    executor._egress_probe_urls = ("https://probe.test/ip",)
    monkeypatch.delattr(module.socket, "SO_BINDTODEVICE", raising=False)
    messages = []

    class Log:
        def __getattr__(self, level):
            return lambda message, **fields: messages.append((level, message))

    executor.logger = Log()

    class Response:
        status = 200
        reason = "OK"
        headers = {"Content-Type": "text/plain"}

        async def text(self):
            return "198.51.100.10"

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

    class Session:
        def __init__(self, **kwargs):
            assert "connector" not in kwargs

        def get(self, url, *, allow_redirects):
            assert url == "https://probe.test/ip" and allow_redirects is False
            return Response()

        async def close(self):
            pass

    monkeypatch.setattr(module.aiohttp, "ClientSession", Session)
    result = await executor.run_leak_test(endpoint)
    assert result["observed_ip"] == "198.51.100.10"
    assert any("default routing" in text for _, text in messages)
    assert not any("verified tunnel egress" in text for _, text in messages)
