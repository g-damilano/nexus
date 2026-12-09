"""Applied-revision boundary: fail-closed persistence at the managed success point.

Synthetic fixtures only; no network, no live VPN, no diagnostics. The store
cases exercise ConfigurationStore.record_applied_revision directly; the
runtime cases prove the writer fires only at the managed success boundary.
"""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from nexus.management.configuration import ConfigurationError, ConfigurationStore, RevisionConflict
from nexus.runtime import NexusRuntime
from nexus.runtime_config import ServiceConfig


async def bounded(awaitable):
    return await asyncio.wait_for(awaitable, 2)


def seeded(path):
    path.write_text(json.dumps({
        "host": "127.0.0.1",
        "port_map": {"19080": "east", "19081": "east"},
        "services": {
            "19080": {"service_id": "a", "desired_revision": 1, "endpoint_ids": ["east:alpha"]},
            "19081": {"service_id": "b", "desired_revision": 1, "endpoint_ids": ["east:alpha"]},
        },
    }), encoding="utf-8")
    return path


def row(snapshot, service_id):
    return next(entry for entry in snapshot["services"] if entry["service_id"] == service_id)


@pytest.fixture
def store(tmp_path):
    return ConfigurationStore(seeded(tmp_path / "configuration.json"))


@pytest.fixture
def managed_runtime(tmp_path, monkeypatch):
    """Unbound peer runtime sharing the managed fixture's synthetic registry/executor."""
    from collections import defaultdict

    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utilities.vpn_registry import EndpointInfo, VPNRegistry

    registry = VPNRegistry(regions_dir=tmp_path, port_region_map={18080: "north", 18081: "north"})
    endpoint = EndpointInfo("north:a", "north", tmp_path / "a.ovpn", "synthetic.invalid")
    endpoint.ovpn_path.write_text("# synthetic only\n")
    registry._endpoint_index = {endpoint.endpoint_id: endpoint}
    registry._endpoints = defaultdict(list, north=[endpoint])
    executor = ConnectionExecutor(
        dry_run=False, state_path=tmp_path / "state.json",
        credentials_store=SimpleNamespace(get_credentials=lambda _: ("synthetic", "synthetic")),
    )

    async def spawn(endpoint, credentials):
        ready = asyncio.get_running_loop().create_future()
        ready.set_result(None)
        return SimpleNamespace(process=SimpleNamespace(returncode=None), ready=ready)

    async def terminate(endpoint_id, connection):
        connection.process.returncode = 0

    async def execute(transaction, endpoint):
        return {"status": "success", "endpoint": endpoint.endpoint_id}

    monkeypatch.setattr(executor, "_spawn_openvpn", spawn)
    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    monkeypatch.setattr(executor, "_execute_connection", execute)
    for method in ("run_dns_diagnostics", "run_leak_test", "run_latency_test"):
        monkeypatch.setattr(executor, method, AsyncMock(side_effect=AssertionError("no diagnostics")))
    return SimpleNamespace(registry=registry, executor=executor)


def peer_runtime(bundle, monkeypatch, writer):
    runtime = NexusRuntime(
        port_map={18080: "north", 18081: "north"},
        port_redistribution={18080: [18081]}, dry_run=False,
        services={18080: ServiceConfig("a", ("north:a",), desired_revision=2),
                  18081: ServiceConfig("b", ("north:a",), desired_revision=2)},
        applied_revision_writer=writer,
    )
    runtime.vpn_registry = bundle.registry
    runtime.connection_executor = bundle.executor
    # Same stub surface as the managed fixture template: the real factory would
    # build a ConnectionTracer bound to db/metrics state, which these tests must
    # never touch.
    runtime._connection_tracer_for_region = lambda _: SimpleNamespace(
        start=AsyncMock(), record_connection_status=AsyncMock())
    monkeypatch.setattr("nexus.runtime.ProxyListener", lambda **_: SimpleNamespace(
        start=AsyncMock(), stop=AsyncMock()))
    return runtime


# --- store-level mutator cases -------------------------------------------------

def test_record_applied_revision_roundtrip(store, tmp_path):
    path = store.path
    before = store.snapshot()
    result = store.record_applied_revision(service_id="a", desired_revision=1)
    assert row(result["snapshot"], "a")["recorded_applied_revision"] == 1
    assert result["rollback_token"]
    # Fresh reader sees the persisted claim; the untouched sibling is unchanged.
    fresh = ConfigurationStore(path).snapshot()
    assert row(fresh, "a")["recorded_applied_revision"] == 1
    assert row(fresh, "b")["recorded_applied_revision"] is None
    assert row(fresh, "b")["endpoint_ids"] == ["east:alpha"]
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["services"]["19080"]["applied_revision"] == 1
    assert document["services"]["19081"] == {
        "service_id": "b", "desired_revision": 1, "endpoint_ids": ["east:alpha"],
    }
    assert fresh["revision"] != before["revision"]
    assert fresh["state"] == "persisted_desired" and fresh["runtime_applied"] is False


def test_record_applied_revision_preserves_legacy_port_key_spelling(tmp_path):
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({
        "host": "127.0.0.1",
        "port_map": {"019080": "east"},
        "services": {"019080": {"service_id": "a", "desired_revision": 1,
                                "endpoint_ids": ["east:alpha"]}},
    }), encoding="utf-8")
    store = ConfigurationStore(path)
    store.record_applied_revision(service_id="a", desired_revision=1)
    document = json.loads(path.read_text(encoding="utf-8"))
    assert "019080" in document["port_map"] and "019080" in document["services"]
    assert document["services"]["019080"]["applied_revision"] == 1


def test_record_applied_revision_unknown_service_writes_nothing(store, tmp_path):
    before = store.path.read_bytes()
    with pytest.raises(ConfigurationError, match="Service was not found."):
        store.record_applied_revision(service_id="ghost", desired_revision=1)
    assert store.path.read_bytes() == before


@pytest.mark.parametrize("bad", [True, "1", 0, -1])
def test_record_applied_revision_rejects_non_positive_int_desired(store, tmp_path, bad):
    before = store.path.read_bytes()
    with pytest.raises(ConfigurationError, match="positive integer"):
        store.record_applied_revision(service_id="a", desired_revision=bad)
    assert store.path.read_bytes() == before


def test_record_applied_revision_stale_desired_writes_nothing(store, tmp_path):
    before = store.path.read_bytes()
    with pytest.raises(ConfigurationError, match="Saved desired revision changed"):
        store.record_applied_revision(service_id="a", desired_revision=2)
    assert store.path.read_bytes() == before


def test_record_applied_revision_cas_conflict_writes_nothing(store, tmp_path, monkeypatch):
    path = store.path
    real_snapshot = store.snapshot

    def racing_snapshot():
        before = real_snapshot()
        document = json.loads(path.read_text(encoding="utf-8"))
        document["services"]["19080"]["desired_revision"] = 2
        path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        return before

    monkeypatch.setattr(store, "snapshot", racing_snapshot)
    with pytest.raises(RevisionConflict):
        store.record_applied_revision(service_id="a", desired_revision=1)
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["services"]["19080"]["desired_revision"] == 2
    assert "applied_revision" not in document["services"]["19080"]


def test_record_applied_revision_idempotent_short_circuit_keeps_pending_rollback(store, tmp_path):
    first = store.record_applied_revision(service_id="a", desired_revision=1)
    revision = first["snapshot"]["revision"]
    bytes_after_first = store.path.read_bytes()
    second = store.record_applied_revision(service_id="a", desired_revision=1)
    assert second["rollback_token"] is None
    assert second["snapshot"]["revision"] == revision
    assert store.path.read_bytes() == bytes_after_first
    # The no-op must not discard the still-pending rollback slot.
    rolled = store.rollback(expected_revision=revision, rollback_token=first["rollback_token"])
    assert row(rolled, "a")["recorded_applied_revision"] is None


def test_record_applied_revision_empty_selection_guard_writes_nothing(tmp_path):
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({
        "host": "127.0.0.1",
        "port_map": {"19080": "east"},
        "services": {"19080": {"service_id": "a", "desired_revision": 1, "endpoint_ids": []}},
    }), encoding="utf-8")
    store = ConfigurationStore(path)
    before = path.read_bytes()
    with pytest.raises(ConfigurationError, match="explicit service selection is empty"):
        store.record_applied_revision(service_id="a", desired_revision=1)
    assert path.read_bytes() == before


def test_record_applied_revision_legacy_service_is_never_mutated(tmp_path):
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({
        "host": "127.0.0.1",
        "port_map": {"19080": "east", "19081": "east"},
        "services": {
            "19080": {"service_id": "legacy", "desired_revision": 1},
            "19081": {"service_id": "b", "desired_revision": 1, "endpoint_ids": ["east:alpha"]},
        },
    }), encoding="utf-8")
    store = ConfigurationStore(path)
    before = store.path.read_bytes()
    assert row(store.snapshot(), "legacy")["endpoint_ids"] is None
    with pytest.raises(ConfigurationError, match="Legacy services do not record applied revisions."):
        store.record_applied_revision(service_id="legacy", desired_revision=1)
    assert store.path.read_bytes() == before


def test_applied_revision_invariant_survives_edit_bump(store):
    store.record_applied_revision(service_id="a", desired_revision=1)
    revision = store.snapshot()["revision"]
    store.edit_service(expected_revision=revision, service_id="a")
    entry = row(store.snapshot(), "a")
    assert entry["desired_revision"] == 2
    assert entry["recorded_applied_revision"] == 1
    assert entry["recorded_applied_revision"] <= entry["desired_revision"]
    # A later activation may claim the new desired revision.
    revision = store.snapshot()["revision"]
    result = store.record_applied_revision(service_id="a", desired_revision=2)
    assert row(result["snapshot"], "a")["recorded_applied_revision"] == 2


# --- runtime-level managed-boundary cases --------------------------------------

@pytest.mark.asyncio
async def test_writer_fires_once_at_managed_success_boundary(managed_runtime, monkeypatch):
    calls = []
    writer = Mock(side_effect=lambda **kwargs: calls.append(kwargs))
    runtime = peer_runtime(managed_runtime, monkeypatch, writer)
    await bounded(runtime.start_service("a"))
    assert calls == [{"service_id": "a", "desired_revision": 2}]
    # A redundant start returns early and must not re-fire the writer.
    await bounded(runtime.start_service("a"))
    assert len(calls) == 1
    assert "a" in runtime.active_service_ids
    await bounded(runtime.stop_service("a"))


@pytest.mark.asyncio
async def test_writer_failure_propagates_and_tears_down(managed_runtime, monkeypatch):
    def writer(**kwargs):
        raise RuntimeError("synthetic writer failure")

    runtime = peer_runtime(managed_runtime, monkeypatch, writer)
    with pytest.raises(RuntimeError, match="synthetic writer failure"):
        await bounded(runtime.start_service("a"))
    assert "a" not in runtime.active_service_ids
    assert runtime.service_cleanup_incomplete == frozenset()
    assert 18080 not in runtime._listeners and 18080 not in runtime._controllers


@pytest.mark.asyncio
async def test_listener_startup_failure_never_fires_writer(managed_runtime, monkeypatch):
    calls = []
    writer = Mock(side_effect=lambda **kwargs: calls.append(kwargs))
    runtime = peer_runtime(managed_runtime, monkeypatch, writer)
    monkeypatch.setattr("nexus.runtime.ProxyListener", lambda **_: SimpleNamespace(
        start=AsyncMock(side_effect=RuntimeError("synthetic listener startup")),
        stop=AsyncMock()))
    with pytest.raises(RuntimeError, match="synthetic listener startup"):
        await bounded(runtime.start_service("a"))
    assert calls == []
    assert "a" not in runtime.active_service_ids


@pytest.mark.asyncio
async def test_empty_draft_service_cannot_activate_and_writer_stays_silent(managed_runtime, monkeypatch):
    calls = []
    writer = Mock(side_effect=lambda **kwargs: calls.append(kwargs))
    runtime = NexusRuntime(
        port_map={18080: "north"}, dry_run=False,
        services={18080: ServiceConfig("draft", ())},
        applied_revision_writer=writer,
    )
    runtime.vpn_registry = managed_runtime.registry
    runtime.connection_executor = managed_runtime.executor
    with pytest.raises(ValueError, match="empty"):
        await bounded(runtime.start_service("draft"))
    assert calls == []
    assert list(runtime._listeners) == []