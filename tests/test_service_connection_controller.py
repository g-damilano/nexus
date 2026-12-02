"""Service membership checks use synthetic profiles and never open tunnels."""
from collections import deque
from dataclasses import replace

import pytest

from nexus.controllers.connection_controller import ConnectionController
from nexus.runtime_config import RoleCounts
from nexus.utilities.vpn_registry import VPNRegistry
from nexus.utils.structured_error import StructuredError


class RecordingExecutor:
    dry_run = True

    def __init__(self, outcomes=()):
        self.calls = []
        self.outcomes = iter(outcomes)

    async def perform_connection(self, transaction, endpoint):
        self.calls.append(endpoint)
        outcome = next(self.outcomes, "success")
        if isinstance(outcome, Exception):
            raise outcome
        return {"status": outcome, "endpoint": endpoint.endpoint_id}


class RecordingTracer:
    def __init__(self):
        self.records = []

    async def record_connection_status(self, record):
        self.records.append(record)


@pytest.fixture
def registry(tmp_path):
    for region, names in {"north": ("a", "b", "c", "excluded"), "south": ("d", "e")}.items():
        directory = tmp_path / region
        directory.mkdir()
        for name in names:
            (directory / f"{name}.ovpn").write_text("# synthetic, never connected\n")
    registry = VPNRegistry(regions_dir=tmp_path, dry_run=True)
    for index, endpoint in enumerate(registry.get_endpoints("*")):
        endpoint.current_score = 0.8 - index * 0.1
    registry._endpoint_index["north:excluded"].current_score = 1.0
    return registry


def controller_for(registry, endpoint_ids=None, *, outcomes=(), region="north", **kwargs):
    return ConnectionController(
        region=region,
        endpoint_ids=endpoint_ids,
        vpn_registry=registry,
        connection_executor=RecordingExecutor(outcomes),
        connection_tracer=RecordingTracer(),
        rotation_interval=0,
        dry_run=True,
        **kwargs,
    )


def pool_ids(controller):
    return {
        endpoint_id
        for members in controller.status()["details"]["pools"].values()
        for endpoint_id in members
    }


def transaction(**metadata):
    return {
        "transaction_id": "service-test",
        "wrap_metadata": {
            "transaction_retries": 10,
            "per_vpn_retry": 1,
            "retry_delay": 0,
            **metadata,
        },
    }


def test_explicit_seed_backfill_refresh_and_selection_exclude_higher_score(registry):
    selected = ("north:a", "north:b", "north:c")
    controller = controller_for(registry, selected)
    assert pool_ids(controller) == set(selected)
    for _ in range(3):
        controller._refresh_assignments()
        controller._backfill_missing_roles()
        assert pool_ids(controller) == set(selected)
        attempts = {}
        for _ in selected:
            endpoint = controller.select_endpoint(attempts, 1)
            assert endpoint.endpoint_id in selected
            attempts[endpoint.endpoint_id] = 1
        assert controller.select_endpoint(attempts, 1) is None


def test_mixed_and_same_location_disjoint_services(registry):
    first = controller_for(registry, ("north:a", "south:d"), pool_key="first")
    second = controller_for(registry, ("north:b", "north:c"), pool_key="second")
    for _ in range(3):
        for controller, selected in (
            (first, {"north:a", "south:d"}),
            (second, {"north:b", "north:c"}),
        ):
            controller._refresh_assignments()
            assert pool_ids(controller) == selected
            assert controller.select_endpoint({}, 1).endpoint_id in selected
    assert first._backup.region == "south"


@pytest.mark.parametrize("selected", [(), ("north:missing",), ("north:missing", "south:missing")])
@pytest.mark.asyncio
async def test_empty_or_all_missing_fails_closed(registry, selected):
    controller = controller_for(registry, selected)
    assert pool_ids(controller) == set()
    controller._refresh_assignments()
    assert controller.select_endpoint({}, 2) is None
    with pytest.raises(StructuredError, match="No selected endpoints available"):
        await controller._process_transaction(transaction())
    assert controller.connection_executor.calls == []


def test_none_retains_region_and_wildcard_behavior(registry):
    regional = controller_for(registry)
    wildcard = controller_for(registry, region="*", role_counts=RoleCounts(main=6, backup=1, discovery=1))
    assert regional.select_endpoint({}, 1).endpoint_id == "north:excluded"
    assert pool_ids(wildcard) == set(registry._endpoint_index)


@pytest.mark.parametrize("role", ["main", "backup", "discovery"])
def test_removed_cached_objects_are_pruned_before_selection(registry, role):
    controller = controller_for(registry, ("north:a", "north:b", "north:c"))
    removed_id = controller.status()["details"]["pools"][role][0]
    removed = registry._endpoint_index.pop(removed_id)
    registry._endpoints[removed.region].remove(removed)
    for _ in range(3):
        assert controller.select_endpoint({}, 2) is not removed
        assert removed_id not in pool_ids(controller)
    controller._handle_pool_failure(removed)
    assert removed_id not in pool_ids(controller)


def test_registry_refresh_replaces_cached_identity(registry):
    controller = controller_for(registry, ("north:a",))
    old = controller.select_endpoint({}, 2)
    registry.refresh_from_disk()
    current = controller.select_endpoint({}, 2)
    assert current.endpoint_id == old.endpoint_id
    assert current is registry._endpoint_index[old.endpoint_id]
    assert current is not old


def test_unselected_cache_injection_is_pruned(registry):
    controller = controller_for(registry, ("north:a",))
    excluded = registry._endpoint_index["north:excluded"]
    controller._main_pool = deque([excluded])
    controller._backup = excluded
    controller._discovery = excluded
    assert controller.select_endpoint({}, 2).endpoint_id == "north:a"
    assert pool_ids(controller) == {"north:a"}


@pytest.mark.asyncio
async def test_retries_failed_promotions_and_exhaustion_never_widen(registry):
    selected = ("north:a", "north:b", "south:d")
    controller = controller_for(
        registry, selected, outcomes=(RuntimeError("offline"), "failure", "failure")
    )
    with pytest.raises(StructuredError):
        await controller._process_transaction(transaction())
    calls = controller.connection_executor.calls
    assert len(calls) == 3
    assert {endpoint.endpoint_id for endpoint in calls} == set(selected)
    assert pool_ids(controller) <= set(selected)
    controller._refresh_assignments()
    assert pool_ids(controller) == set(selected)


@pytest.mark.asyncio
async def test_success_after_failure_dispatches_selected_backup(registry):
    controller = controller_for(
        registry, ("north:a", "south:d"), outcomes=(RuntimeError("offline"), "success")
    )
    result = await controller._process_transaction(transaction())
    assert result["endpoint"] == "south:d"
    assert [endpoint.endpoint_id for endpoint in controller.connection_executor.calls] == [
        "north:a", "south:d"
    ]


@pytest.mark.asyncio
async def test_single_endpoint_retries_without_fictitious_roles(registry):
    controller = controller_for(
        registry, ("north:a",), outcomes=(RuntimeError("offline"), "success")
    )
    result = await controller._process_transaction(transaction(per_vpn_retry=2))
    assert result["endpoint"] == "north:a"
    assert controller.status()["details"]["pools"] == {
        "main": ["north:a"], "backup": [], "discovery": []
    }
    assert len(controller.connection_executor.calls) == 2


@pytest.mark.parametrize("change", ["remove", "replace", "unselected"])
@pytest.mark.asyncio
async def test_dispatch_revalidates_identity_after_selection(registry, monkeypatch, change):
    controller = controller_for(registry, ("north:a",))
    chosen = registry._endpoint_index["north:a"]

    def stale_selection(*args):
        if change == "remove":
            registry._endpoint_index.pop(chosen.endpoint_id)
        elif change == "replace":
            registry._endpoint_index[chosen.endpoint_id] = replace(chosen)
        else:
            return registry._endpoint_index["north:excluded"]
        return chosen

    monkeypatch.setattr(controller, "select_endpoint", stale_selection)
    with pytest.raises(StructuredError, match="no longer available"):
        await controller._process_transaction(transaction())
    assert controller.connection_executor.calls == []


@pytest.mark.asyncio
async def test_removal_during_failure_does_not_promote_stale_backup(registry):
    controller = controller_for(
        registry, ("north:a", "north:b"), outcomes=("failure",)
    )
    original = controller.connection_tracer.record_connection_status

    async def remove_selected_on_failure(record):
        await original(record)
        if not record["success"]:
            registry._endpoint_index.pop("north:a", None)
            registry._endpoint_index.pop("north:b", None)

    controller.connection_tracer.record_connection_status = remove_selected_on_failure
    with pytest.raises(StructuredError, match="No selected endpoints available"):
        await controller._process_transaction(transaction())
    assert len(controller.connection_executor.calls) == 1
    assert pool_ids(controller) == set()
