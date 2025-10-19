from __future__ import annotations

import asyncio
import types
from pathlib import Path

import pytest
from aiohttp import ClientTimeout, client_exceptions
from aiohttp.client_reqrep import ConnectionKey

import nexus.executors.connection_executor as connection_executor_module
from nexus.executors.connection_executor import ConnectionExecutor, _VPNConnection
from nexus.utilities.credentials_store import CredentialsStore
from nexus.utilities.vpn_registry import EndpointInfo


def _create_endpoint(tmp_path: Path, hostname: str = "vpn-endpoint") -> EndpointInfo:
    ovpn_path = tmp_path / "endpoint.ovpn"
    ovpn_path.write_text("client\n", encoding="utf-8")
    return EndpointInfo(
        endpoint_id="region:endpoint",
        region="region",
        ovpn_path=ovpn_path,
        hostname=hostname,
    )


def _stub_connection(
    tmp_path: Path,
    *,
    ready: asyncio.Future[None] | None = None,
    dns_servers: tuple[str, ...] = (),
    interface_name: str | None = None,
) -> _VPNConnection:
    loop = asyncio.get_running_loop()
    ready_future = ready or loop.create_future()
    if not ready_future.done():
        ready_future.set_result(None)

    class _Process:
        def __init__(self) -> None:
            self.returncode: int | None = None
            self._wait_future: asyncio.Future[int] = loop.create_future()

        async def wait(self) -> int:
            return await self._wait_future

        def terminate(self) -> None:
            if not self._wait_future.done():
                self.returncode = 0
                self._wait_future.set_result(0)

        def kill(self) -> None:
            if not self._wait_future.done():
                self.returncode = -9
                self._wait_future.set_result(-9)

    work_dir = tmp_path / "vpn-work"
    work_dir.mkdir(exist_ok=True)
    auth_file = work_dir / "auth.txt"
    auth_file.write_text("user\npass\n", encoding="utf-8")

    return _VPNConnection(
        process=_Process(),
        ready=ready_future,
        readers=tuple(),
        monitor=None,
        work_dir=work_dir,
        auth_file=auth_file,
        dns_servers=dns_servers,
        interface_name=interface_name,
    )


@pytest.mark.asyncio
async def test_connection_executor_dry_run_returns_structure(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=True)
    endpoint = _create_endpoint(tmp_path, "example")
    result = await executor.perform_connection({"transaction_id": "tx"}, endpoint)
    assert result["status"] == "success"
    assert result["endpoint"] == endpoint.endpoint_id
    assert "latency_ms" in result
    assert "headers" in result


@pytest.mark.asyncio
async def test_connection_executor_non_dry_run_uses_credentials(tmp_path: Path) -> None:
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path, "example")
    await executor.inject_credentials(endpoint, "user", "pass")

    async def fake_execute(_transaction, _endpoint):
        return {
            "transaction_id": _transaction.get("transaction_id"),
            "status": "success",
            "status_code": 200,
            "endpoint": _endpoint.endpoint_id,
            "latency_ms": 5.0,
        }

    executor._execute_connection = fake_execute  # type: ignore

    async def noop(self, _endpoint):
        return None

    executor._ensure_connection = types.MethodType(noop, executor)  # type: ignore

    result = await executor.perform_connection({"transaction_id": "tx", "request": {}}, endpoint)
    assert result["status"] == "success"
    assert result["endpoint"] == endpoint.endpoint_id
    assert result["headers"] == {}


@pytest.mark.asyncio
async def test_record_dns_servers_captures_ipv4_and_ipv6(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path)
    connection = _stub_connection(tmp_path)

    executor._record_dns_servers(
        connection,
        "dhcp-option DNS 10.0.0.53",
        endpoint,
    )
    executor._record_dns_servers(
        connection,
        "dhcp-option DNS6 2001:db8::1",
        endpoint,
    )
    executor._record_dns_servers(
        connection,
        "dhcp-option DNS6 2001:db8::1",
        endpoint,
    )

    assert set(connection.dns_servers) == {"10.0.0.53", "2001:db8::1"}
    assert len(connection.dns_servers) == 2


@pytest.mark.asyncio
async def test_perform_connection_handles_missing_log_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Older runtimes may omit the connection-result logger."""

    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path, "example")
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    async def fake_execute(_transaction, _endpoint):
        return {
            "transaction_id": _transaction.get("transaction_id"),
            "status": "success",
            "status_code": 200,
            "endpoint": _endpoint.endpoint_id,
            "latency_ms": 5.0,
        }

    executor._execute_connection = fake_execute  # type: ignore[assignment]

    async def noop(self, _endpoint):
        return None

    executor._ensure_connection = types.MethodType(noop, executor)  # type: ignore[assignment]

    monkeypatch.setattr(
        ConnectionExecutor,
        "_log_connection_result",
        None,
        raising=False,
    )

    result = await executor.perform_connection(
        {"transaction_id": "tx", "request": {}}, endpoint
    )

    assert result["status"] == "success"
    assert result["endpoint"] == endpoint.endpoint_id


@pytest.mark.asyncio
async def test_record_interface_name_from_openvpn_output(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    connection = _stub_connection(tmp_path)

    executor._record_interface_name(
        connection,
        "TUN/TAP device tun123 opened",
        endpoint,
    )

    assert connection.interface_name == "tun123"

    # Subsequent log lines should not override the captured interface.
    executor._record_interface_name(
        connection,
        "net_iface = tun456",
        endpoint,
    )

    assert connection.interface_name == "tun123"


def test_build_target_url_prefers_absolute_path(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    url, host = executor._build_target_url(
        "https://service.internal/path?query=1",
        headers={"Host": "vpn-host"},
        metadata={},
        endpoint=endpoint,
    )
    assert url == "https://service.internal/path?query=1"
    assert host == "service.internal"


def test_build_target_url_uses_host_header_for_relative_path(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    url, host = executor._build_target_url(
        "/api/v1/items",
        headers={"Host": "api.service.local:8080"},
        metadata={},
        endpoint=endpoint,
    )
    assert url == "http://api.service.local:8080/api/v1/items"
    assert host == "api.service.local:8080"


def test_build_target_url_falls_back_to_endpoint_hostname(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "origin.internal")
    url, host = executor._build_target_url(
        "status",
        headers={},
        metadata={"upstream_scheme": "https"},
        endpoint=endpoint,
    )
    assert url == "https://origin.internal/status"
    assert host == "origin.internal"


@pytest.mark.asyncio
async def test_connect_waits_for_ready_event(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path)
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    connection = _stub_connection(tmp_path)

    async def fake_spawn(self, endpoint_arg, credentials):
        assert endpoint_arg == endpoint
        assert credentials == ("user", "pass")
        return connection

    monkeypatch.setattr(executor, "_spawn_openvpn", types.MethodType(fake_spawn, executor))

    await executor.connect(endpoint)
    assert endpoint.endpoint_id in executor._connections
    assert executor._connections[endpoint.endpoint_id].ready.done()


@pytest.mark.asyncio
async def test_connect_propagates_startup_errors(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path)
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    loop = asyncio.get_running_loop()
    ready = loop.create_future()
    ready.set_exception(RuntimeError("auth failure"))
    connection = _stub_connection(tmp_path, ready=ready)

    async def fake_spawn(self, endpoint_arg, _credentials):
        assert endpoint_arg == endpoint
        return connection

    monkeypatch.setattr(executor, "_spawn_openvpn", types.MethodType(fake_spawn, executor))

    with pytest.raises(RuntimeError, match="auth failure"):
        await executor.connect(endpoint)

    assert endpoint.endpoint_id not in executor._connections
    assert not connection.work_dir.exists()


def test_build_data_cipher_args_from_legacy_cipher(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    executor._openvpn_data_cipher_support = True
    endpoint = _create_endpoint(tmp_path)
    endpoint.ovpn_path.write_text("client\ncipher AES-128-CBC\n", encoding="utf-8")

    args = executor._build_data_cipher_args(endpoint)

    assert "--data-ciphers" in args
    data_idx = args.index("--data-ciphers")
    assert args[data_idx + 1].split(":")[-1] == "AES-128-CBC"
    assert "--data-ciphers-fallback" in args
    fallback_idx = args.index("--data-ciphers-fallback")
    assert args[fallback_idx + 1] == "AES-128-CBC"


def test_build_data_cipher_args_skips_when_present(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    executor._openvpn_data_cipher_support = True
    endpoint = _create_endpoint(tmp_path)
    endpoint.ovpn_path.write_text(
        "client\ndata-ciphers AES-256-GCM:AES-128-GCM\n", encoding="utf-8"
    )

    args = executor._build_data_cipher_args(endpoint)

    assert args == []


def test_build_data_cipher_args_disabled_when_openvpn_lacks_support(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    executor._openvpn_data_cipher_support = False
    endpoint = _create_endpoint(tmp_path)
    endpoint.ovpn_path.write_text("client\n", encoding="utf-8")

    args = executor._build_data_cipher_args(endpoint)

    assert args == []


@pytest.mark.asyncio
async def test_disconnect_terminates_process(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path)
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    connection = _stub_connection(tmp_path)

    async def fake_spawn(self, endpoint_arg, _credentials):
        assert endpoint_arg == endpoint
        return connection

    monkeypatch.setattr(executor, "_spawn_openvpn", types.MethodType(fake_spawn, executor))

    await executor.connect(endpoint)
    await executor.disconnect(endpoint)

    assert endpoint.endpoint_id not in executor._connections
    assert not connection.work_dir.exists()


@pytest.mark.asyncio
async def test_execute_connection_uses_connection_dns(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    connection = _stub_connection(tmp_path, dns_servers=("10.0.0.1", "10.0.0.2"))
    executor._connections[endpoint.endpoint_id] = connection

    captured_nameservers: tuple[str, ...] | None = None
    connector_closed = False

    class DummyResolver:
        def __init__(self, *, nameservers: list[str]) -> None:
            nonlocal captured_nameservers
            captured_nameservers = tuple(nameservers)

        async def close(self) -> None:  # pragma: no cover - compatibility shim
            return None

    class DummyConnector:
        def __init__(self, *, resolver: DummyResolver, ttl_dns_cache: int) -> None:
            self.resolver = resolver
            self.ttl_dns_cache = ttl_dns_cache

        async def close(self) -> None:
            nonlocal connector_closed
            connector_closed = True

    class DummyResponse:
        status = 200
        headers = {"X-Test": "1"}

        async def read(self) -> bytes:
            return b"ok"

    class DummyRequestContext:
        def __init__(self) -> None:
            self._response = DummyResponse()

        async def __aenter__(self) -> DummyResponse:
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(self, *, timeout: ClientTimeout, connector: DummyConnector | None = None) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        def request(self, *args, **kwargs) -> DummyRequestContext:
            return DummyRequestContext()

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.AsyncResolver",
        DummyResolver,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.TCPConnector",
        DummyConnector,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    transaction = {
        "transaction_id": "tx",
        "request": {
            "method": "GET",
            "path": "/",
            "headers": {"Host": "www.example.com"},
        },
    }

    result = await executor._execute_connection(transaction, endpoint)

    assert result["status_code"] == 200
    assert result["body"] == b"ok"
    assert captured_nameservers == connection.dns_servers
    assert connector_closed is True


@pytest.mark.asyncio
async def test_execute_connection_uses_ipv6_dns_servers(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    connection = _stub_connection(tmp_path)
    executor._connections[endpoint.endpoint_id] = connection

    executor._record_dns_servers(
        connection,
        "dhcp-option DNS6 2001:db8::1",
        endpoint,
    )

    captured_nameservers: tuple[str, ...] | None = None
    connector_closed = False

    class DummyResolver:
        def __init__(self, *, nameservers: list[str]) -> None:
            nonlocal captured_nameservers
            captured_nameservers = tuple(nameservers)

        async def close(self) -> None:  # pragma: no cover - compatibility shim
            return None

    class DummyConnector:
        def __init__(self, *, resolver: DummyResolver, ttl_dns_cache: int) -> None:
            self.resolver = resolver
            self.ttl_dns_cache = ttl_dns_cache

        async def close(self) -> None:
            nonlocal connector_closed
            connector_closed = True

    class DummyResponse:
        status = 200
        headers = {"X-Test": "ipv6"}

        async def read(self) -> bytes:
            return b"ok"

    class DummyRequestContext:
        def __init__(self) -> None:
            self._response = DummyResponse()

        async def __aenter__(self) -> DummyResponse:
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(self, *, timeout: ClientTimeout, connector: DummyConnector | None = None) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        def request(self, *args, **kwargs) -> DummyRequestContext:
            return DummyRequestContext()

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.AsyncResolver",
        DummyResolver,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.TCPConnector",
        DummyConnector,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    transaction = {
        "transaction_id": "tx",
        "request": {
            "method": "GET",
            "path": "/",
            "headers": {"Host": "www.example.com"},
        },
    }

    result = await executor._execute_connection(transaction, endpoint)

    assert result["status_code"] == 200
    assert result["body"] == b"ok"
    assert captured_nameservers == connection.dns_servers
    assert captured_nameservers == ("2001:db8::1",)
    assert connector_closed is True


@pytest.mark.asyncio
async def test_execute_connection_handles_resolver_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    connection = _stub_connection(tmp_path, dns_servers=("10.0.0.5",))
    executor._connections[endpoint.endpoint_id] = connection

    def failing_resolver(*, nameservers: list[str]) -> None:
        raise RuntimeError("aiodns unavailable")

    def forbidden_connector(**_kwargs) -> None:
        raise AssertionError("connector should not be created when resolver fails")

    class DummyResponse:
        status = 200
        headers = {}

        async def read(self) -> bytes:
            return b"fallback"

    class DummyRequestContext:
        def __init__(self) -> None:
            self._response = DummyResponse()

        async def __aenter__(self) -> DummyResponse:
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(self, *, timeout: ClientTimeout, connector=None) -> None:
            assert connector is None
            self.timeout = timeout

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        def request(self, *args, **kwargs) -> DummyRequestContext:
            return DummyRequestContext()

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.AsyncResolver",
        failing_resolver,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.TCPConnector",
        forbidden_connector,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    transaction = {
        "transaction_id": "tx",
        "request": {
            "method": "GET",
            "path": "/",
            "headers": {"Host": "www.example.com"},
        },
    }

    result = await executor._execute_connection(transaction, endpoint)

    assert result["status_code"] == 200
    assert result["body"] == b"fallback"


@pytest.mark.asyncio
async def test_execute_connection_raises_when_vpn_dns_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    store = CredentialsStore()
    executor = ConnectionExecutor(credentials_store=store, dry_run=False)
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    connection = _stub_connection(tmp_path, dns_servers=("10.10.10.10",))
    executor._connections[endpoint.endpoint_id] = connection

    captured_nameservers: tuple[str, ...] | None = None
    connector_instances: list[object] = []
    first_attempt = {"pending": True}

    class DummyResolver:
        def __init__(self, *, nameservers: list[str]) -> None:
            nonlocal captured_nameservers
            captured_nameservers = tuple(nameservers)

        async def close(self) -> None:
            return None

    class DummyConnector:
        def __init__(self, *, resolver: DummyResolver, ttl_dns_cache: int) -> None:
            self.resolver = resolver
            self.ttl_dns_cache = ttl_dns_cache
            connector_instances.append(self)

        async def close(self) -> None:
            return None

    class DummyResponse:
        status = 204
        headers = {"X-Test": "retry"}

        async def read(self) -> bytes:
            return b"ok"

    class DummyRequestContext:
        def __init__(self, should_fail: bool) -> None:
            self._should_fail = should_fail
            self._response = DummyResponse()

        async def __aenter__(self) -> DummyResponse:
            if self._should_fail:
                connection_key = ConnectionKey(
                    host="www.example.com",
                    port=80,
                    is_ssl=False,
                    ssl=None,
                    proxy=None,
                    proxy_auth=None,
                    proxy_headers_hash=None,
                )
                raise client_exceptions.ClientConnectorDNSError(
                    connection_key, OSError("dns")
                )
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(
            self,
            *,
            timeout: ClientTimeout,
            connector: DummyConnector | None = None,
        ) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        def request(self, *args, **kwargs) -> DummyRequestContext:
            should_fail = bool(self.connector) and first_attempt["pending"]
            if should_fail:
                first_attempt["pending"] = False
            return DummyRequestContext(should_fail)

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.AsyncResolver",
        DummyResolver,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.TCPConnector",
        DummyConnector,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    transaction = {
        "transaction_id": "tx",
        "request": {
            "method": "GET",
            "path": "/",
            "headers": {"Host": "www.example.com"},
        },
    }

    with pytest.raises(RuntimeError) as excinfo:
        await executor._execute_connection(transaction, endpoint)

    message = str(excinfo.value).lower()
    assert "cannot connect to host" in message
    assert captured_nameservers == connection.dns_servers
    assert first_attempt["pending"] is False
    assert len(connector_instances) == 1


@pytest.mark.asyncio
async def test_execute_connection_uses_fallback_dns_when_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    store = CredentialsStore()
    executor = ConnectionExecutor(
        credentials_store=store,
        dry_run=False,
        fallback_dns_servers=("8.8.8.8", "1.1.1.1", "8.8.8.8"),
    )
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    store.set_credentials(endpoint.endpoint_id, "user", "pass")

    connection = _stub_connection(tmp_path)
    executor._connections[endpoint.endpoint_id] = connection

    captured_nameservers: tuple[str, ...] | None = None

    class DummyResolver:
        def __init__(self, *, nameservers: list[str]) -> None:
            nonlocal captured_nameservers
            captured_nameservers = tuple(nameservers)

        async def close(self) -> None:  # pragma: no cover - compatibility shim
            return None

    class DummyConnector:
        def __init__(self, *, resolver: DummyResolver, ttl_dns_cache: int) -> None:
            self.resolver = resolver
            self.ttl_dns_cache = ttl_dns_cache

        async def close(self) -> None:
            return None

    class DummyResponse:
        status = 204
        headers: dict[str, str] = {}

        async def read(self) -> bytes:
            return b""

    class DummyRequestContext:
        def __init__(self) -> None:
            self._response = DummyResponse()

        async def __aenter__(self) -> DummyResponse:
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(self, *, timeout: ClientTimeout, connector: DummyConnector | None = None) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        def request(self, *args, **kwargs) -> DummyRequestContext:
            return DummyRequestContext()

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.AsyncResolver",
        DummyResolver,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.TCPConnector",
        DummyConnector,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    transaction = {
        "transaction_id": "tx",
        "request": {
            "method": "GET",
            "path": "/",
            "headers": {"Host": "www.example.com"},
        },
    }

    result = await executor._execute_connection(transaction, endpoint)

    assert result["status_code"] == 204
    assert captured_nameservers == ("8.8.8.8", "1.1.1.1")
    assert connection.dns_servers == ("8.8.8.8", "1.1.1.1")


@pytest.mark.asyncio
async def test_run_leak_test_detects_missing_configuration(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path)
    connection = _stub_connection(tmp_path)
    executor._connections[endpoint.endpoint_id] = connection

    result = await executor.run_leak_test(endpoint)

    assert result["leak_detected"] is True
    assert set(result["indicators"]) == {"missing_dns_servers", "missing_interface"}

    connection.dns_servers = ("10.0.0.5",)
    connection.interface_name = "tun0"

    result = await executor.run_leak_test(endpoint)

    assert result["leak_detected"] is False


@pytest.mark.asyncio
async def test_run_latency_test_uses_ping(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "1.1.1.1")
    connection = _stub_connection(tmp_path, interface_name="tun0")
    executor._connections[endpoint.endpoint_id] = connection

    class DummyProcess:
        def __init__(self) -> None:
            self.returncode = 0

        async def communicate(self) -> tuple[bytes, bytes]:
            output = b"rtt min/avg/max/mdev = 10.0/20.0/30.0/5.0 ms"
            return output, b""

        def kill(self) -> None:  # pragma: no cover - not triggered in test
            return None

    async def fake_create_subprocess_exec(*_args, **_kwargs):
        return DummyProcess()

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aio_subprocess.create_subprocess_exec",
        fake_create_subprocess_exec,
    )

    result = await executor.run_latency_test(endpoint)

    assert result["success"] is True
    assert result["latency_ms"] == pytest.approx(20.0)


@pytest.mark.asyncio
async def test_run_latency_test_handles_missing_ping(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "example.com")
    connection = _stub_connection(tmp_path, interface_name="tun0")
    executor._connections[endpoint.endpoint_id] = connection

    async def fake_create_subprocess_exec(*_args, **_kwargs):
        raise FileNotFoundError("ping")

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aio_subprocess.create_subprocess_exec",
        fake_create_subprocess_exec,
    )

    result = await executor.run_latency_test(endpoint)

    assert result["success"] is False
    assert result["error"] == "ping_unavailable"


@pytest.mark.asyncio
async def test_run_dns_diagnostics_validates_dhcp_servers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path)
    connection = _stub_connection(tmp_path, dns_servers=("8.8.8.8",))
    executor._connections[endpoint.endpoint_id] = connection

    async def probe_stub(self, server: str) -> dict[str, object]:
        return {"success": True, "server": server, "latency_ms": 12.5}

    monkeypatch.setattr(
        ConnectionExecutor,
        "_probe_dns_server",
        probe_stub,
    )

    result = await executor.run_dns_diagnostics(endpoint)

    assert result["success"] is True
    assert result["dhcp_dns_present"] is True
    assert result["validated_servers"] == [
        {"server": "8.8.8.8", "latency_ms": 12.5, "source": "dhcp"}
    ]
    assert connection.dns_servers == ("8.8.8.8",)


@pytest.mark.asyncio
async def test_run_dns_diagnostics_uses_fallback_when_dhcp_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False, fallback_dns_servers=("1.1.1.1", "9.9.9.9"))
    endpoint = _create_endpoint(tmp_path)
    connection = _stub_connection(tmp_path)
    executor._connections[endpoint.endpoint_id] = connection

    async def probe_stub(self, server: str) -> dict[str, object]:
        if server == "1.1.1.1":
            return {"success": True, "server": server, "latency_ms": 7.2}
        return {"success": False, "server": server, "error": "timeout"}

    monkeypatch.setattr(
        ConnectionExecutor,
        "_probe_dns_server",
        probe_stub,
    )

    result = await executor.run_dns_diagnostics(endpoint)

    assert result["success"] is True
    assert result["used_fallback"] is True
    assert result["dhcp_dns_present"] is False
    assert {step for step in result["steps"]} >= {"attempting_fallback_dns", "fallback_dns_validated"}
    assert connection.dns_servers == ("1.1.1.1",)
    assert any(reason["code"] == "missing_dhcp_dns" for reason in result["failure_reasons"])


@pytest.mark.asyncio
async def test_run_dns_diagnostics_reports_failures(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path)
    connection = _stub_connection(tmp_path, dns_servers=("8.8.4.4",))
    executor._connections[endpoint.endpoint_id] = connection

    async def probe_stub(self, server: str) -> dict[str, object]:
        return {"success": False, "server": server, "error": "connection refused"}

    monkeypatch.setattr(
        ConnectionExecutor,
        "_probe_dns_server",
        probe_stub,
    )

    result = await executor.run_dns_diagnostics(endpoint)

    assert result["success"] is False
    assert any(reason["code"] == "dns_server_unreachable" for reason in result["failure_reasons"])
    assert any(reason["code"] == "no_dns_servers_validated" for reason in result["failure_reasons"])
    assert "dhcp_dns_failed_validation" in result["steps"]
