from __future__ import annotations

import asyncio
import socket
import types
from pathlib import Path

import pytest
from aiohttp import ClientTimeout, client_exceptions
from aiohttp.client_reqrep import ConnectionKey
from yarl import URL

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


@pytest.mark.asyncio
async def test_probe_egress_identity_binds_interface(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    executor._egress_probe_urls = ("https://egress.test",)
    endpoint = _create_endpoint(tmp_path)
    connection = _stub_connection(tmp_path, interface_name="tun42")

    observed_payload_ip = "203.0.113.55"
    created_sessions: list[object] = []

    class FakeResponse:
        status = 200
        reason = "OK"
        headers = {"Content-Type": "application/json"}

        def __init__(self, url: str) -> None:
            self.url = url

        async def __aenter__(self) -> "FakeResponse":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def text(self) -> str:
            return f"{{\"ip\": \"{observed_payload_ip}\"}}"

    class FakeSession:
        def __init__(self, *, timeout, connector=None) -> None:  # type: ignore[no-untyped-def]
            self.timeout = timeout
            self.connector = connector
            created_sessions.append(self)

        async def __aenter__(self) -> "FakeSession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        def get(self, url: str, *, allow_redirects: bool = False) -> FakeResponse:
            assert allow_redirects is False
            return FakeResponse(url)

    monkeypatch.setattr(
        connection_executor_module.aiohttp,
        "ClientSession",
        FakeSession,
    )

    bound_sockets: list[object] = []

    class BoundSocket:
        def __init__(self, family: int, sock_type: int, proto: int) -> None:
            self.family = family
            self.sock_type = sock_type
            self.proto = proto
            self.options: list[tuple[int, int, bytes]] = []

        def setsockopt(self, level: int, optname: int, value: bytes) -> None:
            self.options.append((level, optname, value))

    def fake_socket(family: int, sock_type: int, proto: int) -> BoundSocket:
        sock = BoundSocket(family, sock_type, proto)
        bound_sockets.append(sock)
        return sock

    monkeypatch.setattr(connection_executor_module.socket, "socket", fake_socket)

    observed_ip, diagnostics = await executor._probe_egress_identity(endpoint, connection)

    assert observed_ip == observed_payload_ip
    assert diagnostics and diagnostics[0]["success"] is True

    assert created_sessions, "egress probe should create a client session"
    session = created_sessions[0]
    connector = getattr(session, "connector", None)
    assert connector is not None, "connector should be configured when interface is known"

    addr_info = (
        socket.AF_INET,
        socket.SOCK_STREAM,
        socket.IPPROTO_TCP,
        "",
        ("198.51.100.10", 443),
    )
    created_socket = connector._socket_factory(addr_info)  # type: ignore[attr-defined]

    assert created_socket is bound_sockets[0]
    assert any(
        opt == socket.SO_BINDTODEVICE and value == b"tun42\0"
        for _, opt, value in created_socket.options
    )


@pytest.mark.asyncio
async def test_probe_egress_identity_warns_without_interface(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    executor._egress_probe_urls = ("https://egress.test",)
    endpoint = _create_endpoint(tmp_path)
    connection = _stub_connection(tmp_path, interface_name=None)

    observed_payload_ip = "198.51.100.77"
    created_sessions: list[object] = []

    class FakeResponse:
        status = 200
        reason = "OK"
        headers = {"Content-Type": "application/json"}

        def __init__(self, url: str) -> None:
            self.url = url

        async def __aenter__(self) -> "FakeResponse":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def text(self) -> str:
            return f"{{\"ip\": \"{observed_payload_ip}\"}}"

    class FakeSession:
        def __init__(self, *, timeout, connector=None) -> None:  # type: ignore[no-untyped-def]
            self.timeout = timeout
            self.connector = connector
            created_sessions.append(self)

        async def __aenter__(self) -> "FakeSession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        def get(self, url: str, *, allow_redirects: bool = False) -> FakeResponse:
            assert allow_redirects is False
            return FakeResponse(url)

    monkeypatch.setattr(
        connection_executor_module.aiohttp,
        "ClientSession",
        FakeSession,
    )

    warnings: list[tuple[str, dict[str, object]]] = []

    class RecorderLogger:
        def warning(self, message: str, **fields: object) -> None:
            warnings.append((message, fields))

        def info(self, *args: object, **kwargs: object) -> None:  # pragma: no cover - helper
            return None

        def debug(self, *args: object, **kwargs: object) -> None:  # pragma: no cover - helper
            return None

    executor.logger = RecorderLogger()  # type: ignore[assignment]

    observed_ip, diagnostics = await executor._probe_egress_identity(endpoint, connection)

    assert observed_ip == observed_payload_ip
    assert diagnostics and diagnostics[0]["success"] is True

    assert warnings, "warning should be emitted when interface is unknown"
    warning_messages = [message for message, _ in warnings]
    assert any("Cannot enforce egress leak test" in message for message in warning_messages)

    session = created_sessions[0]
    assert getattr(session, "connector", None) is None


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

        async def close(self) -> None:
            return None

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

        async def close(self) -> None:
            return None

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

        async def close(self) -> None:
            return None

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

        async def close(self) -> None:
            return None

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
async def test_probe_egress_identity_binds_interface(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "198.51.100.10")
    connection = _stub_connection(tmp_path, interface_name="tun0")
    executor._egress_probe_urls = ("https://probe.test/ip",)

    connectors: list[object] = []
    # Explicit simulated supported capability; never a claim about this host.
    bind_option = 0x7F01
    monkeypatch.setattr(connection_executor_module.socket, "SO_BINDTODEVICE", bind_option, raising=False)
    bound_sockets = []

    class FakeSocket:
        def __init__(self, **kwargs):
            self.options = []
            bound_sockets.append(self)

        def setsockopt(self, level, option, value):
            self.options.append((level, option, value))

        def close(self):
            pass

    monkeypatch.setattr(connection_executor_module.socket, "socket", FakeSocket)

    class DummyConnector:
        def __init__(self, *, socket_factory=None, **_: object) -> None:
            self.socket_factory = socket_factory
            connectors.append(self)

        async def close(self) -> None:
            return None

    class DummyResponse:
        def __init__(self, body: str) -> None:
            self._body = body
            self.status = 200
            self.reason = "OK"
            self.headers = {"Content-Type": "text/plain"}

        async def text(self) -> str:
            return self._body

    class DummyRequestContext:
        def __init__(self, response: DummyResponse) -> None:
            self._response = response

        async def __aenter__(self) -> DummyResponse:
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(
            self, *, timeout: ClientTimeout, connector: object | None = None
        ) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def close(self) -> None:
            return None

        def get(self, url: str, *, allow_redirects: bool = False) -> DummyRequestContext:
            assert self.connector is not None
            self.connector.socket_factory((socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP))
            return DummyRequestContext(DummyResponse("198.51.100.10"))

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.TCPConnector",
        DummyConnector,
    )
    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    observed_ip, diagnostics = await executor._probe_egress_identity(endpoint, connection)

    assert observed_ip == "198.51.100.10"
    assert diagnostics and diagnostics[0]["success"] is True
    assert connectors and getattr(connectors[0], "socket_factory") is not None
    assert bound_sockets[0].options == [(socket.SOL_SOCKET, bind_option, b"tun0\0")]
    assert diagnostics[0]["binding_status"] == "bound"
    assert diagnostics[0]["binding_attempts"][0]["bound_sockets"] == 1


@pytest.mark.asyncio
async def test_probe_egress_identity_short_circuits_plain_http(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "198.51.100.10")
    connection = _stub_connection(tmp_path, interface_name="tun0")
    executor._egress_probe_urls = (
        "https://probe.test/ip",
        "http://probe.test/ip",
    )

    requested: list[str] = []

    class DummyResponse:
        def __init__(self, body: str) -> None:
            self._body = body
            self.status = 200
            self.reason = "OK"
            self.headers = {"Content-Type": "text/plain"}

        async def text(self) -> str:
            return self._body

    class DummyRequestContext:
        def __init__(self, response: DummyResponse) -> None:
            self._response = response

        async def __aenter__(self) -> DummyResponse:
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(
            self, *, timeout: ClientTimeout, connector: object | None = None
        ) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def close(self) -> None:
            return None

        def get(self, url: str, *, allow_redirects: bool = False) -> DummyRequestContext:
            requested.append(url)
            return DummyRequestContext(DummyResponse("198.51.100.10"))

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    observed_ip, diagnostics = await executor._probe_egress_identity(endpoint, connection)

    assert observed_ip == "198.51.100.10"
    assert [URL(url).scheme for url in requested] == ["https"]
    assert diagnostics and len(diagnostics) == 1


@pytest.mark.asyncio
async def test_probe_egress_identity_falls_back_to_http(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "198.51.100.10")
    connection = _stub_connection(tmp_path, interface_name="tun0")
    executor._egress_probe_urls = (
        "https://probe.test/ip",
        "http://probe.test/ip",
    )

    requested: list[str] = []

    class DummyResponse:
        def __init__(self, body: str) -> None:
            self._body = body
            self.status = 200
            self.reason = "OK"
            self.headers = {"Content-Type": "text/plain"}

        async def text(self) -> str:
            return self._body

    class DummyRequestContext:
        def __init__(self, response: DummyResponse) -> None:
            self._response = response

        async def __aenter__(self) -> DummyResponse:
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(
            self, *, timeout: ClientTimeout, connector: object | None = None
        ) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def close(self) -> None:
            return None

        def get(self, url: str, *, allow_redirects: bool = False) -> DummyRequestContext:
            requested.append(url)
            if url.startswith("https://"):
                return DummyRequestContext(DummyResponse("unavailable"))
            return DummyRequestContext(DummyResponse("198.51.100.10"))

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    observed_ip, diagnostics = await executor._probe_egress_identity(endpoint, connection)

    assert observed_ip == "198.51.100.10"
    assert requested == list(executor._egress_probe_urls)
    assert diagnostics[0]["success"] is False
    assert diagnostics[1]["success"] is True


@pytest.mark.asyncio
async def test_run_leak_test_confirms_expected_ip(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "198.51.100.10")
    connection = _stub_connection(
        tmp_path,
        dns_servers=("10.0.0.2",),
        interface_name="tun0",
    )
    executor._connections[endpoint.endpoint_id] = connection
    executor._egress_probe_urls = ("https://probe.test/ip",)

    calls: list[str] = []

    class DummyResponse:
        def __init__(self, body: str) -> None:
            self._body = body
            self.status = 200

        async def text(self) -> str:
            return self._body

    class DummyRequestContext:
        def __init__(self, response: DummyResponse) -> None:
            self._response = response

        async def __aenter__(self) -> DummyResponse:
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(
            self, *, timeout: ClientTimeout, connector: object | None = None
        ) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def close(self) -> None:
            return None

        def get(self, url: str, *, allow_redirects: bool = False) -> DummyRequestContext:
            calls.append(url)
            return DummyRequestContext(DummyResponse("198.51.100.10"))

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    result = await executor.run_leak_test(endpoint)

    assert result["leak_detected"] is False
    assert result["indicators"] == []
    assert result["warnings"] == []
    assert result["expected_ip"] == "198.51.100.10"
    assert result["observed_ip"] == "198.51.100.10"
    assert result["detected_ip"] == "198.51.100.10"
    assert result["probe_results"][0]["success"] is True
    assert calls == list(executor._egress_probe_urls)


@pytest.mark.asyncio
async def test_run_leak_test_flags_ip_mismatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "198.51.100.10")
    connection = _stub_connection(
        tmp_path,
        dns_servers=("10.0.0.2",),
        interface_name="tun0",
    )
    executor._connections[endpoint.endpoint_id] = connection
    executor._egress_probe_urls = ("https://probe.test/ip",)

    class DummyResponse:
        def __init__(self, body: str) -> None:
            self._body = body
            self.status = 200

        async def text(self) -> str:
            return self._body

    class DummyRequestContext:
        def __init__(self, response: DummyResponse) -> None:
            self._response = response

        async def __aenter__(self) -> DummyResponse:
            return self._response

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

    class DummySession:
        def __init__(
            self, *, timeout: ClientTimeout, connector: object | None = None
        ) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def close(self) -> None:
            return None

        def get(self, url: str, *, allow_redirects: bool = False) -> DummyRequestContext:
            return DummyRequestContext(DummyResponse("203.0.113.7"))

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    result = await executor.run_leak_test(endpoint)

    assert result["leak_detected"] is True
    assert "ip_mismatch" in result["indicators"]
    assert result["expected_ip"] == "198.51.100.10"
    assert result["observed_ip"] == "203.0.113.7"
    assert result["detected_ip"] == "203.0.113.7"
    assert result["warnings"] == []


@pytest.mark.asyncio
async def test_run_leak_test_marks_unverified_on_errors(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "198.51.100.10")
    connection = _stub_connection(
        tmp_path,
        dns_servers=("10.0.0.2",),
        interface_name="tun0",
    )
    executor._connections[endpoint.endpoint_id] = connection
    executor._egress_probe_urls = (
        "https://probe.test/ip",
        "https://second-probe.test/ip",
    )

    class DummySession:
        def __init__(
            self, *, timeout: ClientTimeout, connector: object | None = None
        ) -> None:
            self.timeout = timeout
            self.connector = connector

        async def __aenter__(self) -> "DummySession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def close(self) -> None:
            return None

        def get(self, url: str, *, allow_redirects: bool = False) -> DummyRequestContext:
            raise RuntimeError("probe failure")

    monkeypatch.setattr(
        "nexus.executors.connection_executor.aiohttp.ClientSession",
        DummySession,
    )

    result = await executor.run_leak_test(endpoint)

    assert result["leak_detected"] is True
    assert result["indicators"] == ["egress_unverified"]
    assert result["observed_ip"] is None
    assert result["detected_ip"] is None
    assert result["warnings"] == []
    assert len(result["probe_results"]) == len(executor._egress_probe_urls)
    assert all(not entry["success"] for entry in result["probe_results"])


@pytest.mark.asyncio
async def test_run_latency_test_parses_average_latency(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "latency.example")
    connection = _stub_connection(tmp_path, interface_name="tun42")
    executor._connections[endpoint.endpoint_id] = connection

    class _PingProcess:
        def __init__(self) -> None:
            self.returncode = 0

        async def communicate(self) -> tuple[bytes, bytes]:
            output = (
                "PING latency.example (203.0.113.1) 56(84) bytes of data\n"
                "--- latency.example ping statistics ---\n"
                "rtt min/avg/max/mdev = 10.000/20.500/30.000/5.000 ms\n"
            )
            return output.encode("utf-8"), b""

        def kill(self) -> None:  # pragma: no cover - not exercised here
            pass

    async def _fake_create_subprocess_exec(*args: object, **kwargs: object) -> _PingProcess:
        return _PingProcess()

    monkeypatch.setattr(
        connection_executor_module.aio_subprocess,
        "create_subprocess_exec",
        _fake_create_subprocess_exec,
    )

    result = await executor.run_latency_test(endpoint)

    assert result["success"] is True
    assert result["host"] == "latency.example"
    assert result["latency_ms"] == pytest.approx(20.5)
    assert result["error"] is None
    assert result["duration_ms"] is not None


@pytest.mark.asyncio
async def test_run_latency_test_falls_back_when_unparsed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "fallback.example")
    connection = _stub_connection(tmp_path)
    executor._connections[endpoint.endpoint_id] = connection

    class _PingProcess:
        def __init__(self) -> None:
            self.returncode = 0

        async def communicate(self) -> tuple[bytes, bytes]:
            return b"PING fallback.example\n", b""

        def kill(self) -> None:  # pragma: no cover - not exercised here
            pass

    async def _fake_create_subprocess_exec(*args: object, **kwargs: object) -> _PingProcess:
        return _PingProcess()

    monkeypatch.setattr(
        connection_executor_module.aio_subprocess,
        "create_subprocess_exec",
        _fake_create_subprocess_exec,
    )

    times = iter([1.0, 1.123])
    monkeypatch.setattr(connection_executor_module.time, "perf_counter", lambda: next(times))

    result = await executor.run_latency_test(endpoint)

    assert result["latency_ms"] == pytest.approx(41.0)
    assert result["host"] == "fallback.example"
    assert result["success"] is True
    assert result["error"] is None


@pytest.mark.asyncio
async def test_run_latency_test_skips_in_dry_run(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=True)
    endpoint = _create_endpoint(tmp_path, "skip.example")
    connection = _stub_connection(tmp_path)
    executor._connections[endpoint.endpoint_id] = connection

    result = await executor.run_latency_test(endpoint)

    assert result["skipped"] is True
    assert result["latency_ms"] == 0.0
    assert result["error"] == "dry_run"
    assert result["host"] == "skip.example"


@pytest.mark.asyncio
async def test_run_latency_test_requires_active_connection(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "missing.example")

    result = await executor.run_latency_test(endpoint)

    assert result["success"] is False
    assert result["error"] == "no_active_connection"
    assert result["host"] is None
    assert result["latency_ms"] is None
    assert result["duration_ms"] is None


@pytest.mark.asyncio
async def test_run_dns_diagnostics_collects_results(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    executor.set_fallback_dns_servers(["8.8.8.8"])
    endpoint = _create_endpoint(tmp_path, "dns.example")
    connection = _stub_connection(tmp_path, dns_servers=("10.0.0.2",))
    executor._connections[endpoint.endpoint_id] = connection

    created: list[tuple[str, ...]] = []

    class DummyResolver:
        def __init__(self, *, nameservers: list[str] | None = None) -> None:
            created.append(tuple(nameservers or ()))

        async def resolve(
            self,
            host: str,
            port: int = 0,
            *,
            family: int = socket.AF_UNSPEC,
        ) -> list[dict[str, str]]:
            return [{"host": "203.0.113.10"}]

        def close(self) -> None:
            return None

    monkeypatch.setattr(
        connection_executor_module.aiohttp,
        "AsyncResolver",
        lambda nameservers=None: DummyResolver(nameservers=nameservers),
    )

    result = await executor.run_dns_diagnostics(endpoint, host="example.com")

    assert result["success"] is True
    strategies = {entry["strategy"] for entry in result["strategies"]}
    assert strategies == {"vpn", "fallback", "system"}
    assert any(entry["addresses"] for entry in result["strategies"])
    # Ensure resolvers were created for each strategy (vpn/fallback/system -> 3 entries)
    assert len(created) == 3


@pytest.mark.asyncio
async def test_run_dns_diagnostics_uses_emergency_defaults_when_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    executor = ConnectionExecutor(dry_run=False)

    endpoint = _create_endpoint(tmp_path, "dns.example")
    connection = _stub_connection(tmp_path)
    executor._connections[endpoint.endpoint_id] = connection

    created: list[tuple[str, ...]] = []

    class DummyResolver:
        def __init__(self, *, nameservers: list[str] | None = None) -> None:
            created.append(tuple(nameservers or ()))

        async def resolve(
            self,
            host: str,
            port: int = 0,
            *,
            family: int = socket.AF_UNSPEC,
        ) -> list[dict[str, str]]:
            return [{"host": "203.0.113.10"}]

        def close(self) -> None:
            return None

    class DummyConnector:
        def __init__(self, *, resolver: DummyResolver, ttl_dns_cache: int) -> None:
            self._resolver = resolver

        async def close(self) -> None:
            return None

    monkeypatch.setattr(
        connection_executor_module.aiohttp,
        "AsyncResolver",
        lambda nameservers=None: DummyResolver(nameservers=nameservers),
    )
    monkeypatch.setattr(
        connection_executor_module.aiohttp,
        "TCPConnector",
        DummyConnector,
    )

    result = await executor.run_dns_diagnostics(endpoint, host="example.com")

    assert result["success"] is True
    assert any(
        entry["strategy"] == "fallback" and entry["success"] for entry in result["strategies"]
    )
    assert executor._fallback_dns_servers == connection_executor_module._EMERGENCY_FALLBACK_DNS
    assert connection.dns_servers == executor._fallback_dns_servers
    assert connection.dns_servers
    assert any(servers for servers in created)
    assert any(
        nameservers == executor._fallback_dns_servers for nameservers in created if nameservers
    )


@pytest.mark.asyncio
async def test_run_dns_diagnostics_skips_in_dry_run(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=True)
    endpoint = _create_endpoint(tmp_path, "dryrun.example")

    result = await executor.run_dns_diagnostics(endpoint)

    assert result["skipped"] is True
    assert result["success"] is True


@pytest.mark.asyncio
async def test_spawn_openvpn_filters_redirect_gateway_by_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    await executor.inject_credentials(endpoint, "user", "pass")

    captured_args: tuple[str, ...] = ()

    class DummyStream:
        def __init__(self, lines: list[bytes]) -> None:
            self._lines = lines

        async def readline(self) -> bytes:
            await asyncio.sleep(0)
            if self._lines:
                return self._lines.pop(0)
            return b""

    class DummyProcess:
        def __init__(self) -> None:
            self.stdout = DummyStream(
                [
                    b"TUN/TAP device tun42 opened\n",
                    b"Initialization Sequence Completed\n",
                ]
            )
            self.stderr = DummyStream([b""])
            self.returncode: int | None = None

        async def wait(self) -> int:
            await asyncio.sleep(0)
            self.returncode = 0
            return 0

    async def fake_create_subprocess_exec(*args: object, **kwargs: object) -> DummyProcess:
        nonlocal captured_args
        captured_args = tuple(str(part) for part in args)
        return DummyProcess()

    monkeypatch.setattr(
        connection_executor_module.aio_subprocess,
        "create_subprocess_exec",
        fake_create_subprocess_exec,
    )

    connection = await executor._spawn_openvpn(endpoint, ("user", "pass"))
    assert connection.process is not None
    assert "--pull-filter" in captured_args
    assert "redirect-gateway" in captured_args

    # clean up tasks created by the executor
    await connection.process.wait()


@pytest.mark.asyncio
async def test_spawn_openvpn_honours_redirect_gateway_flag(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    executor = ConnectionExecutor(dry_run=False, ignore_redirect_gateway=False)
    endpoint = _create_endpoint(tmp_path, "vpn-host")
    await executor.inject_credentials(endpoint, "user", "pass")

    captured_args: tuple[str, ...] = ()

    class DummyStream:
        def __init__(self, lines: list[bytes]) -> None:
            self._lines = lines

        async def readline(self) -> bytes:
            await asyncio.sleep(0)
            if self._lines:
                return self._lines.pop(0)
            return b""

    class DummyProcess:
        def __init__(self) -> None:
            self.stdout = DummyStream(
                [
                    b"TUN/TAP device tun42 opened\n",
                    b"Initialization Sequence Completed\n",
                ]
            )
            self.stderr = DummyStream([b""])
            self.returncode: int | None = None

        async def wait(self) -> int:
            await asyncio.sleep(0)
            self.returncode = 0
            return 0

    async def fake_create_subprocess_exec(*args: object, **kwargs: object) -> DummyProcess:
        nonlocal captured_args
        captured_args = tuple(str(part) for part in args)
        return DummyProcess()

    monkeypatch.setattr(
        connection_executor_module.aio_subprocess,
        "create_subprocess_exec",
        fake_create_subprocess_exec,
    )

    connection = await executor._spawn_openvpn(endpoint, ("user", "pass"))
    assert connection.process is not None
    assert "--pull-filter" not in captured_args

    await connection.process.wait()


# ---------------------------------------------------------------------------
# P6: definitive OpenVPN authentication rejection is classified by a typed
# exception at the authoritative stream-consumption site. Embedded or loose
# AUTH/FAILED matches keep the legacy generic RuntimeError; no caller edits.
# Genuine RED against the unpatched module (the type does not exist yet).
# ---------------------------------------------------------------------------

class _LineStream:
    """Minimal asyncio.StreamReader shim for _consume_vpn_stream."""

    def __init__(self, lines: list[bytes]) -> None:
        self._lines = list(lines)

    async def readline(self) -> bytes:
        if self._lines:
            return self._lines.pop(0)
        return b""


def test_p6_typed_rejection_is_a_runtime_error_export():
    assert issubclass(
        connection_executor_module.OpenVPNAuthenticationRejected, RuntimeError
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "line",
    [
        b"AUTH_FAILED\n",
        b"Thu Dec 11 09:00:00 2026 AUTH_FAILED,client:bad username/password\n",
        b"AUTH_FAILED: bad password\n",
    ],
)
async def test_p6_definitive_auth_failed_token_is_typed(
    tmp_path: Path, line: bytes
) -> None:
    executor = ConnectionExecutor(dry_run=True)
    endpoint = _create_endpoint(tmp_path, "typed-auth")
    connection = _stub_connection(tmp_path)
    ready = asyncio.get_running_loop().create_future()

    await executor._consume_vpn_stream(
        _LineStream([line]), endpoint, ready, "stdout", connection
    )

    with pytest.raises(connection_executor_module.OpenVPNAuthenticationRejected):
        await ready


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "line",
    [
        # Embedded tokens must NOT classify as definitive.
        b"XAUTH_FAILEDY\n",
        b"MYAUTH_FAILED_TOKEN\n",
        # Loose AUTH ... FAILED keeps the legacy generic RuntimeError.
        b"AUTH sequence FAILED later\n",
    ],
)
async def test_p6_embedded_or_loose_matches_stay_generic(
    tmp_path: Path, line: bytes
) -> None:
    executor = ConnectionExecutor(dry_run=True)
    endpoint = _create_endpoint(tmp_path, "generic-auth")
    connection = _stub_connection(tmp_path)
    ready = asyncio.get_running_loop().create_future()

    await executor._consume_vpn_stream(
        _LineStream([line]), endpoint, ready, "stdout", connection
    )

    with pytest.raises(RuntimeError) as excinfo:
        await ready
    assert not isinstance(
        excinfo.value, connection_executor_module.OpenVPNAuthenticationRejected
    ), "embedded/loose match was misclassified as definitive rejection"


@pytest.mark.asyncio
async def test_p6_completed_sequence_is_not_an_auth_failure(tmp_path: Path) -> None:
    executor = ConnectionExecutor(dry_run=True)
    endpoint = _create_endpoint(tmp_path, "completed-auth")
    connection = _stub_connection(tmp_path)
    ready = asyncio.get_running_loop().create_future()

    await executor._consume_vpn_stream(
        _LineStream([b"Initialization Sequence Completed\n"]),
        endpoint, ready, "stdout", connection,
    )

    assert ready.done() and not ready.cancelled()
    assert ready.exception() is None
