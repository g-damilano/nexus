"""SL-6 oracle: server-served per-action impact preview on snapshot rows.

Fixtures model tests/test_managed_control_review.py (two services a/b sharing
endpoint east:alpha, synthetic runtime, never live operations). The preview must
carry the same server-computed facts as the plan, never a token/allowed/blocker,
and snapshot() must never raise because of preview computation.
"""
import json
from types import SimpleNamespace

import pytest

from nexus.management.configuration import ConfigurationStore
from nexus.management.runtime_adapter import RuntimeServiceAdapter
from nexus.management.service_control import (
    ExecutionContext, ManagedServiceControl, QualificationProof,
)
from nexus.runtime_config import ServiceConfig
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


PREVIEW_ACTIONS = ("start", "stop", "reconnect")
PREVIEW_KEYS = {
    "shared_endpoint_services", "routing_dependents", "untracked_shared_use",
    "requires_acknowledgement", "impact_complete", "safety_disclosures",
}
SAFETY_DISCLOSURE_KEYS = {"validation", "recovery"}
VALIDATION_KEYS = {"required_checks", "max_proof_seconds"}
ROW_KEYS = {
    "service_id", "desired", "applied", "retained_intent", "applied_scope",
    "runtime_applied", "operation_pending", "cleanup_required", "observed",
    "action_impact_preview",
}


def _row(control, service_id):
    return next(s for s in control.snapshot()["services"] if s["service_id"] == service_id)


@pytest.fixture
def rig(tmp_path):
    profiles = tmp_path / "approved"
    (profiles / "east").mkdir(parents=True)
    content = (
        "client\ndev tun\nproto udp\nremote approved.invalid 1194\n"
        "<ca>\nSYNTHETIC CA\n</ca>\n"
    )
    (profiles / "east/alpha.ovpn").write_text(content)
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({
        "host": "127.0.0.1",
        "port_map": {"19080": "east", "19081": "east"},
        "port_redistribution": {"19081": [19080]},
        "services": {
            str(port): {"service_id": name, "desired_revision": 1,
                        "endpoint_ids": ["east:alpha"]}
            for port, name in ((19080, "a"), (19081, "b"))
        },
    }))
    store = ConfigurationStore(path)
    revision = store.snapshot()["revision"]
    active = set()
    runtime = SimpleNamespace(
        dry_run=False,
        connection_executor=SimpleNamespace(dry_run=False),
        services={port: ServiceConfig(name, ("east:alpha",), desired_revision=1)
                  for port, name in ((19080, "a"), (19081, "b"))},
        port_map={19080: "east", 19081: "east"},
        port_redistribution={19081: (19080,)},
        active_service_ids=active,
        vpn_registry=VPNRegistry(regions_dir=profiles, dry_run=True),
    )

    async def start(name, **kwargs):
        active.add(name)

    async def stop(name, **kwargs):
        active.discard(name)

    runtime.start_service, runtime.stop_service = start, stop
    runtime.bind_service_control = lambda token: None
    adapter = RuntimeServiceAdapter(runtime, revision)
    record = ProfileInventory(VPNRegistry(regions_dir=profiles)).snapshot()[0]

    def proof(intent):
        return QualificationProof(
            intent.service_id, revision, 1,
            (("east:alpha", record.evidence_sha256),),
            "account", "environment", 990.0, 1100.0,
            scope="live",
            checks=ManagedServiceControl.REQUIRED_CHECKS,
        )

    control = ManagedServiceControl(
        store, profiles, adapter=adapter, qualification_provider=proof,
        context_provider=lambda: ExecutionContext("account", "environment", True),
        clock=lambda: 1000.0,
    )

    def args(service_id="a", action="start"):
        state = control.snapshot()
        return dict(service_id=service_id, action=action,
                    expected_configuration_revision=state["configuration_revision"],
                    expected_control_revision=state["control_revision"])

    return SimpleNamespace(control=control, adapter=adapter, active=active, args=args)


@pytest.mark.asyncio
async def test_preview_present_for_each_action_when_intent_available(rig):
    r = rig
    await r.control.act(**r.args())
    preview = _row(r.control, "a")["action_impact_preview"]
    assert set(preview) == set(PREVIEW_ACTIONS)
    for action in PREVIEW_ACTIONS:
        assert preview[action] is not None, f"{action} preview missing with intent available"
        assert set(preview[action]) == PREVIEW_KEYS


@pytest.mark.asyncio
async def test_preview_null_when_intent_missing(rig):
    r = rig
    # No retained runtime record yet: stop/reconnect have no intent.
    preview = _row(r.control, "a")["action_impact_preview"]
    assert preview["stop"] is None and preview["reconnect"] is None
    assert preview["start"] is not None
    # Once managed, stop/reconnect regain an intent.
    await r.control.act(**r.args())
    preview = _row(r.control, "a")["action_impact_preview"]
    assert preview["stop"] is not None and preview["reconnect"] is not None
    # With desired configuration unavailable, start has no intent.
    r.control._desired = lambda: None
    preview = _row(r.control, "a")["action_impact_preview"]
    assert preview["start"] is None


@pytest.mark.asyncio
async def test_preview_fact_parity_with_plan_on_shared_endpoint_rig(rig):
    r = rig
    await r.control.act(**r.args())
    # Canonical runtime dependent: b admitted through the manager (and hence the
    # runtime active set), mirroring test_managed_control_review.py:123-136.
    await r.control.act(**r.args("b"))
    plan = await r.control.plan(**r.args("a", "stop"))
    preview = _row(r.control, "a")["action_impact_preview"]["stop"]
    assert preview["shared_endpoint_services"] == plan["impact"]["shared_endpoint_services"]
    assert preview["routing_dependents"] == plan["impact"]["routing_dependents"]
    assert preview["untracked_shared_use"] == plan["impact"]["untracked_shared_use"]
    assert preview["requires_acknowledgement"] == plan["impact"]["requires_acknowledgement"]
    assert preview["shared_endpoint_services"] == ["b"]
    assert "b" in preview["routing_dependents"]
    assert preview["requires_acknowledgement"] is True
    assert preview["impact_complete"] is True


@pytest.mark.asyncio
async def test_start_preview_never_requires_acknowledgement(rig):
    r = rig
    await r.control.act(**r.args())
    await r.control.act(**r.args("b"))
    preview = _row(r.control, "a")["action_impact_preview"]["start"]
    assert preview["requires_acknowledgement"] is False
    # Same rule even with served dependents present.
    assert preview["routing_dependents"] == ["b"]


@pytest.mark.asyncio
async def test_dependent_query_failure_marks_preview_incomplete_without_raising(rig, monkeypatch):
    r = rig
    await r.control.act(**r.args())

    def boom(service_id):
        raise RuntimeError("dependent lookup unavailable")

    monkeypatch.setattr(r.adapter, "routing_dependents", boom)
    row = _row(r.control, "a")  # snapshot() must still return
    preview = row["action_impact_preview"]
    for action in PREVIEW_ACTIONS:
        assert preview[action] is not None
        assert preview[action]["impact_complete"] is False
        assert preview[action]["routing_dependents"] == []
        assert preview[action]["requires_acknowledgement"] is False


@pytest.mark.asyncio
async def test_reconnect_query_failure_marks_preview_incomplete(rig):
    r = rig
    await r.control.act(**r.args())

    def boom(intent):
        raise RuntimeError("reconnect probe unavailable")

    r.adapter.reconnect_blocked = boom
    preview = _row(r.control, "a")["action_impact_preview"]
    assert preview["reconnect"]["impact_complete"] is False
    assert preview["start"]["impact_complete"] is True
    assert preview["stop"]["impact_complete"] is True


@pytest.mark.asyncio
async def test_preview_never_carries_token_allowed_or_blocker(rig):
    r = rig
    await r.control.act(**r.args())
    await r.control.act(**r.args("b"))
    preview = _row(r.control, "a")["action_impact_preview"]
    for action in PREVIEW_ACTIONS:
        assert set(preview[action]) == PREVIEW_KEYS
        for forbidden in ("impact_token", "allowed", "blocker"):
            assert forbidden not in preview[action]
        # SL-7: the served disclosure subtree carries only its own keys and
        # never a token/allowed/blocker verdict at any depth.
        disclosures = preview[action]["safety_disclosures"]
        assert set(disclosures) == SAFETY_DISCLOSURE_KEYS
        assert set(disclosures["validation"]) == VALIDATION_KEYS
        for forbidden in ("impact_token", "allowed", "blocker"):
            assert forbidden not in disclosures
            assert forbidden not in disclosures["validation"]


def _deep_keys(value):
    """Every mapping key at any depth inside a JSON value."""
    found = set()
    if isinstance(value, dict):
        for key, child in value.items():
            found.add(key)
            found |= _deep_keys(child)
    elif isinstance(value, list):
        for child in value:
            found |= _deep_keys(child)
    return found


@pytest.mark.asyncio
async def test_safety_disclosures_validation_matches_the_server_constants(rig):
    """Served verbatim from REQUIRED_CHECKS / MAX_PROOF_SECONDS, nothing else."""
    r = rig
    await r.control.act(**r.args())
    preview = _row(r.control, "a")["action_impact_preview"]
    for action in PREVIEW_ACTIONS:
        entry = preview[action]
        assert entry is not None
        disclosures = entry["safety_disclosures"]
        assert set(disclosures) == SAFETY_DISCLOSURE_KEYS
        validation = disclosures["validation"]
        assert set(validation) == VALIDATION_KEYS
        assert validation["required_checks"] == sorted(ManagedServiceControl.REQUIRED_CHECKS)
        assert validation["max_proof_seconds"] == ManagedServiceControl.MAX_PROOF_SECONDS


@pytest.mark.asyncio
async def test_safety_disclosures_recovery_differs_between_stop_and_start(rig):
    """Per-action honest recovery text; operator-initiated retry only."""
    r = rig
    await r.control.act(**r.args())
    preview = _row(r.control, "a")["action_impact_preview"]
    start = preview["start"]["safety_disclosures"]["recovery"]
    stop = preview["stop"]["safety_disclosures"]["recovery"]
    reconnect = preview["reconnect"]["safety_disclosures"]["recovery"]
    assert isinstance(start, str) and start
    assert stop != start
    # Stop and reconnect share the retained-intent behavior, so one served text.
    assert stop == reconnect
    # The retry contract is pinned: operator-initiated, never automatic, and
    # the start text never claims retained-intent start recovery.
    for text in (start, stop):
        assert "operator-initiated" in text
        assert "automatically" in text
    assert "No retained-intent start recovery is claimed" in start


@pytest.mark.asyncio
async def test_safety_disclosures_present_for_every_served_action_without_token(rig):
    """Every non-null preview entry carries the pair; no token at any depth."""
    r = rig
    await r.control.act(**r.args())
    await r.control.act(**r.args("b"))
    preview = _row(r.control, "a")["action_impact_preview"]
    for action in PREVIEW_ACTIONS:
        entry = preview[action]
        assert entry is not None, f"{action} preview missing with intent available"
        assert "safety_disclosures" in entry
        assert set(entry["safety_disclosures"]) == SAFETY_DISCLOSURE_KEYS
        assert isinstance(entry["safety_disclosures"]["recovery"], str)
        assert "impact_token" not in _deep_keys(entry)
    assert "impact_token" not in _deep_keys(preview)


@pytest.mark.asyncio
async def test_plan_shape_unchanged_and_disclosures_never_leak_into_plan(rig):
    """The plan keeps its exact served shape; disclosures are preview-only."""
    r = rig
    await r.control.act(**r.args())
    await r.control.act(**r.args("b"))
    plan = await r.control.plan(**r.args("a", "stop"))
    assert set(plan) == {
        "service_id", "action", "control_revision", "configuration_revision",
        "target", "allowed", "blocker", "impact", "impact_token",
    }
    assert set(plan["impact"]) == {
        "shared_endpoint_services", "routing_dependents",
        "untracked_shared_use", "requires_acknowledgement",
    }
    assert "safety_disclosures" not in _deep_keys(plan)


@pytest.mark.asyncio
async def test_existing_snapshot_row_keys_all_still_present(rig):
    r = rig
    await r.control.act(**r.args())
    row = _row(r.control, "a")
    assert set(row) == ROW_KEYS