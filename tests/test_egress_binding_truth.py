"""Actual executor/runtime diagnostic branches with fake sockets/HTTP, no I/O."""
from collections import defaultdict
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio

from nexus.executors import connection_executor as module
from nexus.runtime import NexusRuntime
from tests.test_connection_executor import _create_endpoint, _stub_connection


class Log:
    def __init__(self):
        self.messages = []

    def __getattr__(self, level):
        return lambda message, **fields: self.messages.append((level, message, fields))

    def set_dry_run(self, value):
        pass


@pytest_asyncio.fixture
async def diagnostic(tmp_path, monkeypatch):
    executor = module.ConnectionExecutor(dry_run=False)
    endpoint = _create_endpoint(tmp_path, "198.51.100.10")
    connection = _stub_connection(tmp_path, dns_servers=("192.0.2.53",), interface_name="tun0")
    executor._connections[endpoint.endpoint_id] = connection
    executor._egress_probe_urls = ("https://probe.test/ip",)
    executor.logger = Log()
    state = SimpleNamespace(executor=executor, endpoint=endpoint, connection=connection,
                            mode="bound", status=200, body="198.51.100.10",
                            sockets=[], connectors=[], requests=[], closed=[])
    option = 0x7F01  # Simulated capability only; never a host support claim.
    monkeypatch.setattr(module.socket, "SO_BINDTODEVICE", option, raising=False)

    class FakeSocket:
        def __init__(self, **kwargs):
            self.options = []
            self.closed = False
            state.sockets.append(self)

        def setsockopt(self, level, name, value):
            self.options.append((level, name, value))
            assert (level, name, value) == (module.socket.SOL_SOCKET, option, b"tun0\0")
            if state.mode in ("denied", "request_binding_error") or (
                    state.mode == "mixed_fallback" and len(state.sockets) == 2):
                raise PermissionError("synthetic binding denied")

        def close(self):
            self.closed = True

    class Connector:
        def __init__(self, *, socket_factory, force_close):
            assert callable(socket_factory) and force_close is True
            if state.mode == "unsupported":
                raise module._InterfaceBindingUnsupported("synthetic unsupported connector")
            if state.mode == "connector_typeerror":
                raise TypeError("synthetic unsupported socket_factory keyword")
            self.factory = socket_factory
            state.connectors.append(self)
            if state.mode == "denied":
                self.factory((module.socket.AF_INET, module.socket.SOCK_STREAM, module.socket.IPPROTO_TCP))

        async def close(self):
            state.closed.append(self)

    class Response:
        def __init__(self, body):
            self.status = state.status
            self.reason = "Synthetic"
            self.headers = {"Content-Type": "text/plain"}
            self.body = body

        async def text(self):
            return self.body

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

    class Session:
        def __init__(self, *, timeout, connector=None):
            self.connector = connector

        def get(self, url, *, allow_redirects):
            assert allow_redirects is False
            state.requests.append(url)
            if self.connector is not None and state.mode != "not_invoked":
                self.connector.factory((module.socket.AF_INET, module.socket.SOCK_STREAM, module.socket.IPPROTO_TCP))
            if state.mode == "request_error":
                raise RuntimeError("synthetic request failure")
            body = ("203.0.113.7" if state.mode == "mixed_conflict" and url.startswith("https://")
                    else state.body)
            return Response(body)

        async def close(self):
            pass

    monkeypatch.setattr(module.socket, "socket", FakeSocket)
    monkeypatch.setattr(module.aiohttp, "TCPConnector", Connector)
    monkeypatch.setattr(module.aiohttp, "ClientSession", Session)
    yield state
    monkeypatch.undo()  # Restore socket doubles before the owned event loop closes.


def verified_log(state):
    return any("verified tunnel egress" in message for _, message, _ in state.executor.logger.messages)


@pytest.mark.asyncio
@pytest.mark.parametrize("branch,reason,binding", [
    ("missing_option", "binding_option_unavailable", "unbound"),
    ("no_interface", "missing_interface", "unbound"),
    ("unsupported", "binding_unsupported", "unbound"),
    ("denied", "interface_binding_failed", "unbound"),
    ("request_binding_error", "interface_binding_failed", "unbound"),
    ("not_invoked", "binding_not_observed", "unknown"),
    ("http_error", "http_success_unverified", "bound"),
    ("unknown_expected", "expected_ip_unknown", "bound"),
])
async def test_matching_observation_never_verifies_without_required_evidence(diagnostic, monkeypatch, branch, reason, binding):
    d = diagnostic
    d.mode = branch
    if branch == "missing_option":
        monkeypatch.delattr(module.socket, "SO_BINDTODEVICE")
    if branch == "no_interface":
        d.connection.interface_name = None
    if branch == "http_error":
        d.status = 500
    if branch == "unknown_expected":
        d.endpoint.hostname = "synthetic.invalid"
    result = await d.executor.run_leak_test(d.endpoint)
    assert result["observed_ip"] == result["detected_ip"] == "198.51.100.10"
    assert result["leak_detected"] is False and result["indicators"] == []  # Legacy meaning retained.
    assert result["identity_verified"] is False
    assert result["unverified_reason"] == reason
    assert result["binding_status"] == binding
    assert result["verification_scope"] == "unverified_diagnostic"
    assert result["probe_results"][0]["success"] is True
    assert not verified_log(d)
    assert d.requests == ["https://probe.test/ip"] * (2 if branch == "request_binding_error" else 1)
    if branch in ("denied", "request_binding_error"):
        assert d.sockets[0].closed is True
        assert [v["binding_status"] for v in result["probe_results"][0]["binding_attempts"]] == ["failed", "unbound"]


@pytest.mark.asyncio
async def test_supported_success_requires_actual_fake_socket_binding_and_HTTP_match(diagnostic):
    d = diagnostic
    result = await d.executor.run_leak_test(d.endpoint)
    assert result["identity_verified"] is True
    assert result["binding_status"] == "bound"
    assert result["verification_scope"] == "interface_bound_identity"
    assert result["unverified_reason"] is None
    assert verified_log(d) and len(d.sockets) == 1 and d.sockets[0].options
    assert result["probe_results"][0]["http_success"] is True
    assert result["probe_results"][0]["binding_attempts"] == [
        {"binding_status": "bound", "reason": None, "bound_sockets": 1, "failed_sockets": 0}]


@pytest.mark.asyncio
@pytest.mark.parametrize("mode,legacy_indicator,reason", [
    ("request_error", "egress_unverified", "egress_unverified"),
    ("connector_typeerror", "unexpected_exception", "probe_error"),
    ("mismatch", "ip_mismatch", "ip_mismatch"),
])
async def test_original_error_and_mismatch_flags_preserved_without_verified_claim(diagnostic, mode, legacy_indicator, reason):
    d = diagnostic
    d.mode = mode
    if mode == "mismatch":
        d.body = "203.0.113.7"
    result = await d.executor.run_leak_test(d.endpoint)
    assert result["leak_detected"] is True
    assert result["indicators"] == [legacy_indicator]
    assert result["identity_verified"] is False and result["unverified_reason"] == reason
    assert not verified_log(d)
    if mode == "connector_typeerror":
        assert d.requests == []  # No new fallback traffic added to this legacy exception path.


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["dry_run", "no_connection", "no_probes"])
async def test_skipped_and_unobserved_cases_have_explicit_nonverification(diagnostic, mode):
    d = diagnostic
    if mode == "dry_run":
        d.executor.set_dry_run(True)
    elif mode == "no_connection":
        d.executor._connections.clear()
    else:
        d.executor._egress_probe_urls = ()
    result = await d.executor.run_leak_test(d.endpoint)
    assert result["identity_verified"] is False and result["verification_scope"] == "unverified_diagnostic"
    assert result["unverified_reason"] in ("dry_run", "no_active_connection", "egress_unverified")
    assert result["skipped"] is (mode == "dry_run")
    assert not d.requests and not verified_log(d)


@pytest.mark.asyncio
@pytest.mark.parametrize("mode,reason", [
    ("mixed_conflict", "conflicting_observations"), ("mixed_fallback", "interface_binding_failed"),
])
async def test_mixed_probe_order_first_IP_and_same_URL_fallback_preserved(diagnostic, mode, reason):
    d = diagnostic
    d.mode = mode
    d.executor._egress_probe_urls = ("http://probe.test/ip", "https://second.test/ip")
    result = await d.executor.run_leak_test(d.endpoint)
    assert result["observed_ip"] == "198.51.100.10" and result["leak_detected"] is False
    assert len(result["probe_results"]) == 2
    assert d.requests == ["http://probe.test/ip", "https://second.test/ip"] + (
        ["https://second.test/ip"] if mode == "mixed_fallback" else [])
    assert result["identity_verified"] is False and result["unverified_reason"] == reason
    assert not verified_log(d)


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", [
    "valid", "legacy_only", "identity_verified", "binding_status", "verification_scope",
    "unverified_reason", "probe_binding", "http_success", "socket_count", "truthy_flag", "skipped",
])
async def test_actual_runtime_warmup_consumer_rejects_missing_or_false_verification_evidence(diagnostic, monkeypatch, mutation):
    d = diagnostic
    actual = await d.executor.run_leak_test(d.endpoint)
    result = deepcopy(actual)
    if mutation == "legacy_only":
        result = {"leak_detected": False, "indicators": []}
    elif mutation in ("identity_verified", "binding_status", "verification_scope", "unverified_reason"):
        del result[mutation]
    elif mutation == "probe_binding":
        del result["probe_results"][0]["binding_attempts"]
    elif mutation == "http_success":
        del result["probe_results"][0]["http_success"]
    elif mutation == "socket_count":
        result["probe_results"][0]["binding_attempts"][0]["bound_sockets"] = 0
    elif mutation == "truthy_flag":
        result["identity_verified"] = 1
    elif mutation == "skipped":
        result["skipped"] = True
    runtime = NexusRuntime(port_map={19080: "region"}, dry_run=False, enable_metrics_server=False)
    runtime.logger = Log()
    runtime.vpn_registry._endpoints = defaultdict(list, {"region": [d.endpoint]})
    runtime.vpn_registry._endpoint_index = {d.endpoint.endpoint_id: d.endpoint}
    runtime.vpn_registry.port_region_map = {19080: "region"}
    monkeypatch.setattr(runtime.connection_executor, "connect", AsyncMock(return_value=None))
    monkeypatch.setattr(runtime.connection_executor, "run_leak_test", AsyncMock(return_value=result))
    monkeypatch.setattr(runtime.connection_executor, "run_latency_test", AsyncMock(return_value={"success": True, "latency_ms": 1}))
    monkeypatch.setattr(runtime, "_run_dns_diagnostics", AsyncMock(return_value={"success": True}))
    await runtime._warm_initial_connections()
    runtime.connection_executor.connect.assert_awaited_once()
    fields = [fields for _, msg, fields in runtime.logger.messages if msg == "Post warm-up diagnostics completed"]
    assert len(fields) == 1
    assert fields[0]["egress_identity_verified"] is (mutation == "valid")
    assert "leak=clear" not in fields[0]["diagnostic_summary"]
    assert ("leak=identity_verified" if mutation == "valid" else "leak=unverified") in fields[0]["diagnostic_summary"]
