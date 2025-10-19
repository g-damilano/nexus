from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

import pytest

from nexus.proxy.proxy_controller import ProxyController
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.wrappers.http_wrapper import HTTPWrapper
from nexus.wrappers.https_wrapper import HTTPSWrapper
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.runtime_config import RegionRoleSettings, RoleCounts
from nexus.utilities.vpn_registry import EndpointInfo


class StubProxyExecutor:
    def __init__(self, result: Dict[str, Any]):
        self.result = result
        self.calls = 0

    async def execute_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        self.calls += 1
        return self.result


class StubRegistry:
    def resolve_region_for_port(self, port: int) -> str:
        return "test-region"

    def __init__(self):
        self.port_region_map = {8080: "test-region"}

    def get_endpoints(self, region: str, *, ordered: bool = True):
        return [
            SimpleNamespace(endpoint_id="test-region:one", region=region, current_score=1.0)
        ]


@pytest.mark.asyncio
async def test_wrap_transaction_injects_defaults(monkeypatch):
    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper()},
        vpn_registry=StubRegistry(),
        dry_run=True,
    )

    raw = {
        "method": "GET",
        "path": "/hello",
        "headers": {"Host": "example"},
        "body": b"",
        "protocol": "http",
    }

    tx = await controller.wrap_transaction(raw, port=8081)

    assert tx["request"]["path"] == "/hello"
    assert tx["region"] == "test-region"
    metadata = tx["wrap_metadata"]
    assert metadata["max_retries"] == 3
    assert metadata["transaction_retries"] == 3
    assert metadata["per_vpn_retry"] == 2
    assert metadata["connection_retries"] == 2
    assert metadata["upstream_host"] == "example"
    assert metadata["upstream_scheme"] == "http"
    assert metadata.get("upstream_port") is None
    assert tx["history"]
    assert tx["ingress_port"] == 8081
    history_entry = tx["history"][-1]
    assert history_entry["ingress_port"] == 8081
    assert history_entry["proxy_port_route"] == 8081


@pytest.mark.asyncio
async def test_wrap_transaction_https_metadata_defaults():
    controller = ProxyController(
        wrapper_registry={
            "http": HTTPWrapper(),
            "https": HTTPSWrapper(),
        },
        vpn_registry=StubRegistry(),
        dry_run=True,
    )

    raw = {
        "method": "GET",
        "path": "/secure",
        "headers": {"Host": "secure.example"},
        "body": b"",
        "protocol": "https",
    }

    tx = await controller.wrap_transaction(raw, port=8443)

    metadata = tx["wrap_metadata"]
    assert metadata["upstream_host"] == "secure.example"
    assert metadata["upstream_port"] == 443
    assert metadata["upstream_scheme"] == "https"


@pytest.mark.asyncio
async def test_wrap_transaction_parses_absolute_target():
    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper()},
        vpn_registry=StubRegistry(),
        dry_run=True,
    )

    raw = {
        "method": "GET",
        "path": "http://example.com:8080/hello",
        "headers": {},
        "body": b"",
        "protocol": "http",
    }

    tx = await controller.wrap_transaction(raw, port=8080)

    metadata = tx["wrap_metadata"]
    assert metadata["upstream_host"] == "example.com:8080"
    assert metadata["upstream_port"] == 8080
    assert metadata["upstream_scheme"] == "http"
    assert tx["request"]["headers"]["Host"] == "example.com:8080"


@pytest.mark.asyncio
async def test_execute_transaction_records_history():
    result = {"transaction_id": "tx-1", "status": "success"}
    stub_executor = StubProxyExecutor(result)
    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper()},
        proxy_executor=stub_executor,
        dry_run=False,
    )

    tx = {
        "transaction_id": "tx-1",
        "request": {"method": "GET", "path": "/", "headers": {}, "body": b""},
        "wrap_metadata": {"max_retries": 1, "per_vpn_retry": 1},
        "history": [],
    }

    out = await controller.execute_transaction(tx)
    assert out == result
    assert any(entry["stage"] == "proxy.execute" for entry in tx["history"])
    assert stub_executor.calls == 1


@pytest.mark.asyncio
async def test_wrap_transaction_redistributes_port():
    class MappingRegistry:
        def __init__(self, mapping):
            self.mapping = mapping

        def resolve_region_for_port(self, port: int) -> str:
            return self.mapping.get(port)

    selected: list[tuple[int, ...]] = []

    def selector(options):
        chosen = tuple(options)
        selected.append(chosen)
        return max(options)

    registry = MappingRegistry({8081: "us", 8082: "uk"})
    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper()},
        vpn_registry=registry,
        port_redistribution={9000: [8081, 8082]},
        redistribution_selector=selector,
        dry_run=True,
    )

    raw = {
        "method": "GET",
        "path": "/hello",
        "headers": {"Host": "example"},
        "body": b"",
        "protocol": "http",
    }

    tx = await controller.wrap_transaction(raw, port=9000)

    assert tx["proxy_port_route"] == 8082
    assert tx["ingress_port"] == 9000
    assert tx["region"] == "uk"
    history_entry = tx["history"][-1]
    assert history_entry["proxy_port_route"] == 8082
    assert history_entry["ingress_port"] == 9000
    assert selected == [(8081, 8082)]


def test_proxy_controller_status_flags_missing_endpoints():
    class EmptyRegistry(StubRegistry):
        def __init__(self):
            super().__init__()
            self.port_region_map = {8080: "missing"}

        def get_endpoints(self, region: str, *, ordered: bool = True):
            return []

    controller = ProxyController(vpn_registry=EmptyRegistry(), dry_run=True)

    status = controller.status()

    assert not status["healthy"]
    assert status["details"]["regions_without_endpoints"]


class _StubRegistry:
    def __init__(self, endpoint: EndpointInfo) -> None:
        self._endpoint = endpoint
        self.port_region_map = {1080: endpoint.region}

    def resolve_region_for_port(self, port: int) -> Optional[str]:
        return self.port_region_map.get(port)

    def get_endpoints(self, region: str, *, ordered: bool = True):
        if region != self._endpoint.region:
            return []
        return [self._endpoint]

    def update_scoring_metrics(self, endpoint_id: str, metrics: Dict[str, float]) -> None:
        return None


class _StubConnectionExecutor(ConnectionExecutor):
    def __init__(self) -> None:
        super().__init__(dry_run=False)
        self.invocations: list[tuple[Dict[str, Any], EndpointInfo]] = []

    async def perform_connection(self, transaction: Dict[str, Any], endpoint: EndpointInfo) -> Dict[str, Any]:
        snapshot = {
            **transaction,
            "request": dict(transaction.get("request", {})),
        }
        self.invocations.append((snapshot, endpoint))
        return {
            "transaction_id": transaction.get("transaction_id"),
            "status": "success",
            "status_code": 200,
            "endpoint": endpoint.endpoint_id,
            "latency_ms": 1.0,
            "headers": {},
            "body": b"",
        }


@pytest.mark.asyncio
async def test_proxy_pipeline_reaches_connection_executor(tmp_path: Path) -> None:
    ovpn_path = tmp_path / "demo.ovpn"
    ovpn_path.write_text("client\n", encoding="utf-8")
    endpoint = EndpointInfo(
        endpoint_id="demo:endpoint",
        region="demo",
        ovpn_path=ovpn_path,
        hostname="demo",
    )

    registry = _StubRegistry(endpoint)
    executor = _StubConnectionExecutor()

    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper(dry_run=False)},
        vpn_registry=registry,
        connection_executor=executor,
        connection_tracer_factory=lambda region: ConnectionTracer(dry_run=True),
        dry_run=False,
    )
    controller.transaction_tracer.set_dry_run(True)

    raw_request = {
        "method": "GET",
        "path": "/health",
        "headers": {"Host": "demo"},
        "body": b"",
        "protocol": "http",
    }

    transaction = await controller.wrap_transaction(raw_request, port=1080)
    result = await controller.execute_transaction(transaction)

    assert result["status"] == "success"
    assert executor.invocations
    recorded_tx, recorded_endpoint = executor.invocations[0]
    assert recorded_endpoint is endpoint
    assert recorded_tx.get("vpn_endpoint") == endpoint.endpoint_id
    recorded_metadata = recorded_tx.get("wrap_metadata", {})
    assert recorded_metadata.get("upstream_host") == "demo"
    assert recorded_metadata.get("upstream_scheme") == "http"

    await controller.transaction_controller.shutdown()
    await controller.transaction_tracer.stop()
    for child in controller.connection_controllers.values():
        await child.shutdown()
        await child.connection_tracer.stop()


@pytest.mark.asyncio
async def test_wildcard_listener_uses_configured_role_policy(tmp_path: Path) -> None:
    primary = tmp_path / "primary.ovpn"
    secondary = tmp_path / "secondary.ovpn"
    primary.write_text("client\n", encoding="utf-8")
    secondary.write_text("client\n", encoding="utf-8")

    endpoints: List[EndpointInfo] = [
        EndpointInfo(
            endpoint_id="any:first",
            region="any",
            ovpn_path=primary,
            hostname="first",
        ),
        EndpointInfo(
            endpoint_id="any:second",
            region="any",
            ovpn_path=secondary,
            hostname="second",
        ),
    ]
    endpoints[0].current_score = 0.9
    endpoints[1].current_score = 0.6

    class WildcardRegistry:
        def __init__(self, population: List[EndpointInfo]) -> None:
            self._population = population
            self.port_region_map = {9000: "*"}

        def resolve_region_for_port(self, port: int) -> Optional[str]:
            return self.port_region_map.get(port)

        def get_endpoints(self, region: str, *, ordered: bool = True):
            items = list(self._population)
            if ordered:
                items.sort(key=lambda info: info.current_score, reverse=True)
            return items

        def update_scoring_metrics(self, endpoint_id: str, metrics: Dict[str, float]) -> None:
            return None

    registry = WildcardRegistry(endpoints)
    wildcard_policy = RegionRoleSettings(
        default=RoleCounts(main=2, backup=1, discovery=1),
        rotation_interval=300.0,
    )

    controller = ProxyController(
        wrapper_registry={"http": HTTPWrapper(dry_run=True)},
        vpn_registry=registry,
        connection_executor=ConnectionExecutor(dry_run=True),
        connection_tracer_factory=lambda region: ConnectionTracer(dry_run=True),
        vpn_pool_roles={"*": wildcard_policy},
        dry_run=True,
    )

    raw_request = {
        "method": "GET",
        "path": "/status",
        "headers": {"Host": "example"},
        "body": b"",
        "protocol": "http",
    }

    transaction = await controller.wrap_transaction(raw_request, port=9000)
    assert transaction["region"] == "*"

    connection_controller = controller._connection_controller_for_transaction(transaction)
    pools = connection_controller.status()["details"]["pools"]
    assert len(pools["main"]) == 2
    assert connection_controller.role_counts.main == 2
    assert connection_controller.rotation_interval == 300.0

    port_snapshot = controller.status()["details"]["port_map"]["9000"]
    assert port_snapshot["region"] == "*"
    assert port_snapshot["role_policy"]["counts"]["main"] == 2
    assert port_snapshot["role_policy"]["rotation_interval"] == 300.0

    await connection_controller.shutdown()
    await connection_controller.connection_tracer.stop()

