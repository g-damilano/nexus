"""Independent offline counterexamples; synthetic results are not live qualification."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from nexus.management.diagnostics import ServiceDiagnostics
from nexus.proxy.proxy_controller import ProxyController


@pytest.fixture
def rig():
    clock = SimpleNamespace(wall=1000.0, tick=10.0)
    service = SimpleNamespace(service_id="review", desired_revision=1, endpoint_ids=("one",))
    component = lambda: SimpleNamespace(dry_run=False)
    proxy = SimpleNamespace(
        _ingress_port=8000, _admission_closed=False, dry_run=False,
        proxy_executor=component(), transaction_executor=component(),
        transaction_controller=component(), _validate_service_route=lambda *args: None,
    )
    runtime = SimpleNamespace(
        services={8000: service}, _controllers={8000: proxy},
        active_service_ids={"review"}, port_map={8000: "region"},
        connection_executor=component(),
    )
    adapter = SimpleNamespace(
        runtime=runtime, scope="live", configuration_revision="config",
        profile_fingerprints=lambda intent: (("one", "profile-hash"),),
    )
    diagnostics = ServiceDiagnostics(adapter, clock=lambda: clock.wall, monotonic=lambda: clock.tick)
    row = dict(service_id="review", desired_revision=1, port=8000,
               endpoint_ids=["one"], region="region")
    return SimpleNamespace(clock=clock, proxy=proxy, runtime=runtime,
                           adapter=adapter, diagnostics=diagnostics, row=row)


def success(**changes):
    return dict(dict(status="success", execution_scope="live", endpoint="one",
                     status_code=200), **changes)


def observe(rig, result=None, **kwargs):
    complete = rig.diagnostics.begin(rig.proxy, {"proxy_port_route": 8000})
    assert complete is not None
    complete(success() if result is None else result, **kwargs)


def snapshot(rig):
    return rig.diagnostics.snapshot(rig.row, "config")


@pytest.mark.parametrize("change", [
    {"execution_scope": "dry_run"}, {"execution_scope": None},
    {"status": "dry_run"}, {"endpoint": "unselected"},
    {"status_code": True}, {"status_code": 600},
])
def test_unbound_result_cannot_create_available_observation(rig, change):
    observe(rig, success(**change))
    assert snapshot(rig)["availability"] == "unknown"
    assert snapshot(rig)["history"] == []


@pytest.mark.parametrize("mutation", ["stop", "generation", "profile", "revision", "mode"])
def test_inflight_context_change_drops_observation(rig, mutation):
    complete = rig.diagnostics.begin(rig.proxy, {"proxy_port_route": 8000})
    if mutation == "stop":
        rig.runtime.active_service_ids.clear()
    elif mutation == "generation":
        rig.runtime._controllers[8000] = object()
    elif mutation == "profile":
        rig.adapter.profile_fingerprints = lambda intent: (("one", "changed"),)
    elif mutation == "revision":
        rig.runtime.services[8000].desired_revision += 1
    else:
        rig.proxy.transaction_executor.dry_run = True
    complete(success())
    assert snapshot(rig)["history"] == []


def test_bounded_history_secrets_and_snapshot_copy(rig):
    for _ in range(rig.diagnostics.MAX_HISTORY + 4):
        observe(rig, success(headers={"Authorization": "secret-value"},
                             body=b"secret-body", url="https://secret-url"))
    view = snapshot(rig)
    assert len(view["history"]) == rig.diagnostics.MAX_HISTORY
    assert view["history_truncated"]
    assert "secret-" not in json.dumps(view)
    view["history"].clear()
    assert len(snapshot(rig)["history"]) == rig.diagnostics.MAX_HISTORY


def test_stale_incident_is_not_resolved_by_later_sample(rig):
    observe(rig, success(status_code=503))
    rig.clock.tick += rig.diagnostics.TTL + 1
    assert snapshot(rig)["incidents"][0]["state"] == "coverage_lost"
    observe(rig)
    assert snapshot(rig)["incidents"][0]["state"] == "coverage_lost"
    assert snapshot(rig)["availability"] == "available"


def test_incident_retention_is_bounded(rig):
    for _ in range(rig.diagnostics.MAX_INCIDENTS + 3):
        observe(rig, success(status_code=503))
        observe(rig)
    incidents = snapshot(rig)["incidents"]
    assert len(incidents) == rig.diagnostics.MAX_INCIDENTS
    assert all(item["state"] == "resolved" for item in incidents)


def test_config_change_invalidates_observation_even_with_same_service_revision(rig):
    observe(rig)
    assert rig.diagnostics.snapshot(rig.row, "new-config")["availability"] == "unknown"
    # An observed invalidation cannot resurrect old evidence on configuration rollback.
    assert snapshot(rig)["availability"] == "unknown"


def test_redistribution_target_restart_discards_inflight_result(rig):
    rig.runtime.services[8001] = SimpleNamespace(
        service_id="target", desired_revision=1, endpoint_ids=("one",))
    rig.runtime.port_map[8001] = "region"
    rig.runtime.active_service_ids.add("target")
    rig.runtime._controllers[8001] = object()
    complete = rig.diagnostics.begin(rig.proxy, {"proxy_port_route": 8001})
    assert complete is not None
    rig.runtime._controllers[8001] = object()
    complete(success())
    assert snapshot(rig)["history"] == []


@pytest.mark.parametrize("endpoints", [("outside",), ("one", "outside")])
def test_strict_redistribution_validator_prevents_wider_evidence(rig, endpoints):
    rig.runtime.services[8001] = SimpleNamespace(
        service_id="target", desired_revision=1, endpoint_ids=endpoints)
    rig.runtime.port_map[8001] = "region"
    rig.runtime.active_service_ids.add("target")
    rig.proxy._services = rig.runtime.services
    rig.proxy._port_redistribution = {8000: [8001]}
    rig.proxy._validate_service_route = lambda ingress, target: (
        ProxyController._validate_service_route(rig.proxy, ingress, target))
    with pytest.raises(ValueError, match="widen"):
        rig.diagnostics.begin(rig.proxy, {"proxy_port_route": 8001})
    assert snapshot(rig)["history"] == []


@pytest.mark.parametrize("wall", [float("nan"), float("inf"), float("-inf"), 999.0])
def test_invalid_or_rolled_back_wall_clock_cannot_keep_fresh_badge(rig, wall):
    observe(rig)
    rig.clock.wall = wall
    assert snapshot(rig)["availability"] == "unknown"


@pytest.mark.parametrize("phase", ["begin", "complete"])
def test_observer_exceptions_do_not_change_dispatch(phase):
    result = success()
    transaction = {"transaction_id": "review", "proxy_port_route": 8000}

    def raises(*args, **kwargs):
        raise RuntimeError("observer failure")

    async def execute(value):
        assert value is transaction
        return result

    proxy = SimpleNamespace(
        _outcome_observer=raises if phase == "begin" else lambda *args: raises,
        proxy_executor=SimpleNamespace(execute_transaction=execute),
    )
    assert asyncio.run(ProxyController.execute_transaction(proxy, transaction)) is result


def test_completion_exception_does_not_replace_dispatch_exception():
    original = ValueError("original dispatch failure")

    def complete(*args, **kwargs):
        raise RuntimeError("observer failure")

    async def execute(value):
        raise original

    proxy = SimpleNamespace(
        _outcome_observer=lambda *args: complete,
        proxy_executor=SimpleNamespace(execute_transaction=execute),
    )
    with pytest.raises(ValueError) as caught:
        asyncio.run(ProxyController.execute_transaction(proxy, {}))
    assert caught.value is original
