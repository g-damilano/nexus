"""Simulated trusted claims and fake adapters only; no live qualification acquired."""
import asyncio
from dataclasses import replace
import json
from types import SimpleNamespace

import pytest

from nexus.management.configuration import ConfigurationStore
from nexus.management.service_control import (
    ControlError, ExecutionContext, ManagedServiceControl, QualificationProof,
)
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry
from nexus.executors.connection_executor import ReleaseResult


class Adapter:
    scope = "live"  # A simulated contract claim, NOT an actual live runtime.
    def __init__(self):
        self.calls, self.active, self.dependents = [], set(), {}
    def validate(self, intent):
        return True
    @property
    def active_service_ids(self):
        return frozenset(self.active)
    def routing_dependents(self, service_id):
        return self.dependents.get(service_id, ())
    def profile_fingerprints(self, intent):
        return self.fingerprints
    def reconnect_blocked(self, intent):
        return False
    async def start(self, intent):
        self.calls.append(("start", intent.service_id))
        self.active.add(intent.service_id)
    async def stop(self, intent):
        self.calls.append(("stop", intent.service_id))
        self.active.discard(intent.service_id)
        return ReleaseResult(intent.endpoint_ids, ())


@pytest.fixture
def rig(tmp_path):
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({
        "host": "127.0.0.1", "port_map": {"19080": "east", "19081": "east"},
        "services": {
            "19080": {"service_id": "a", "desired_revision": 1, "endpoint_ids": ["east:alpha"]},
            "19081": {"service_id": "b", "desired_revision": 1, "endpoint_ids": ["east:alpha"]},
        },
    }))
    profiles = tmp_path / "profiles"
    folder = profiles / "east"
    folder.mkdir(parents=True)
    content = "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC CA\n</ca>\n"
    (folder / "alpha.ovpn").write_text(content)
    (folder / "outside.ovpn").write_text(content)
    store, adapter = ConfigurationStore(path), Adapter()
    context = [ExecutionContext("account-1", "environment-1", True)]
    now = [1000.0]
    records = {r.endpoint_id: r for r in ProfileInventory(VPNRegistry(regions_dir=profiles)).snapshot()}
    adapter.fingerprints = (("east:alpha", records["east:alpha"].evidence_sha256),)
    revision = store.snapshot()["revision"]
    proofs = {
        name: QualificationProof(
            name, revision, 1, (("east:alpha", records["east:alpha"].evidence_sha256),),
            "account-1", "environment-1", 990.0, 1100.0,
            scope="live",
            checks=ManagedServiceControl.REQUIRED_CHECKS,
        ) for name in ("a", "b")
    }
    control = ManagedServiceControl(
        store, profiles, adapter=adapter, qualification_provider=lambda intent: proofs[intent.service_id],
        context_provider=lambda: context[0], clock=lambda: now[0],
    )
    def args(name="a", action="start"):
        desired = control.snapshot()
        return dict(service_id=name, action=action,
                    expected_configuration_revision=desired["configuration_revision"] or "",
                    expected_control_revision=desired["control_revision"])
    return SimpleNamespace(control=control, store=store, adapter=adapter, profiles=profiles,
                           proofs=proofs, context=context, now=now, args=args)


def row(control, name="a"):
    return next(s for s in control.snapshot()["services"] if s["service_id"] == name)


@pytest.mark.asyncio
async def test_default_is_disabled_and_saved_applied_claim_is_not_observation(rig):
    document = json.loads(rig.store.path.read_text())
    document["services"]["19080"]["applied_revision"] = 1
    rig.store.path.write_text(json.dumps(document))
    control = ManagedServiceControl(rig.store, rig.profiles)
    state = row(control)
    assert state["desired"]["recorded_applied_revision"] == 1
    assert state["applied"] is None
    assert not state["runtime_applied"]
    assert state["observed"]["availability"] == "unknown"
    assert state["observed"]["observed_at"] is None
    args = rig.args()
    plan = await control.plan(**args)
    assert not plan["allowed"] and plan["blocker"] == "live_runtime_unavailable"
    with pytest.raises(ControlError, match="live_runtime_unavailable"):
        await control.act(**args)


@pytest.mark.asyncio
@pytest.mark.parametrize("change,reason", [
    ({"scope": "static"}, "qualification_scope_mismatch"),
    ({"scope": "dry_run"}, "qualification_scope_mismatch"),
    ({"scope": "unverified"}, "qualification_scope_mismatch"),
    ({"checks": frozenset({"tunnel", "dns", "traffic"})}, "qualification_scope_mismatch"),
    ({"service_id": "other"}, "qualification_scope_mismatch"),
    ({"configuration_revision": "old"}, "qualification_scope_mismatch"),
    ({"desired_revision": 99}, "qualification_scope_mismatch"),
    ({"endpoint_fingerprints": ()}, "qualification_scope_mismatch"),
    ({"endpoint_fingerprints": (("east:outside", "hash"),)}, "qualification_scope_mismatch"),
    ({"account_revision": "old"}, "qualification_scope_mismatch"),
    ({"environment_revision": "old"}, "qualification_scope_mismatch"),
    ({"checked_at": 1001.0}, "qualification_stale"),
    ({"expires_at": 1000.0}, "qualification_stale"),
    ({"checked_at": 0.0}, "qualification_stale"),
    ({"checked_at": float("nan")}, "qualification_stale"),
    ({"expires_at": float("inf")}, "qualification_stale"),
    ({"checked_at": True}, "qualification_stale"),
])
async def test_proof_is_exact_fresh_live_context_not_a_ready_flag(rig, change, reason):
    before = rig.store.path.read_bytes()
    rig.proofs["a"] = replace(rig.proofs["a"], **change)
    plan = await rig.control.plan(**rig.args())
    assert plan["blocker"] == reason
    with pytest.raises(ControlError, match=reason):
        await rig.control.act(**rig.args())
    assert rig.adapter.calls == []
    assert rig.store.path.read_bytes() == before
    assert rig.control.snapshot()["control_revision"] == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("case,reason", [
    ("dry_run", "live_runtime_unavailable"),
    ("unauthorized", "execution_not_authorized"),
    ("account", "qualification_scope_mismatch"),
    ("environment", "qualification_scope_mismatch"),
    ("empty_context", "execution_context_unavailable"),
    ("provider", "qualification_unavailable"),
    ("binding", "runtime_configuration_mismatch"),
    ("profile_changed", "qualification_scope_mismatch"),
    ("profile_missing", "selected_profiles_unqualified"),
    ("profile_blocked", "selected_profiles_unqualified"),
])
async def test_context_profile_and_adapter_guards(rig, case, reason):
    if case == "dry_run":
        rig.adapter.scope = "dry_run"
    elif case == "unauthorized":
        rig.context[0] = replace(rig.context[0], authorized=False)
    elif case == "account":
        rig.context[0] = replace(rig.context[0], account_revision="rotated")
    elif case == "environment":
        rig.context[0] = replace(rig.context[0], environment_revision="changed")
    elif case == "empty_context":
        rig.context[0] = replace(rig.context[0], account_revision="")
    elif case == "provider":
        rig.control.qualification_provider = lambda _: None
    elif case == "binding":
        rig.adapter.validate = lambda _: False
    else:
        profile = rig.profiles / "east/alpha.ovpn"
        if case == "profile_missing":
            profile.unlink()
        else:
            with profile.open("a") as stream:
                stream.write("up /synthetic/never-run\n" if case == "profile_blocked" else "# changed\n")
            if case == "profile_changed":
                records = ProfileInventory(VPNRegistry(regions_dir=rig.profiles)).snapshot()
                rig.adapter.fingerprints = tuple(
                    (r.endpoint_id, r.evidence_sha256) for r in records if r.endpoint_id == "east:alpha")
    with pytest.raises(ControlError, match=reason):
        await rig.control.act(**rig.args())
    assert rig.adapter.calls == []


@pytest.mark.asyncio
async def test_start_stop_state_is_explicit_process_lifetime_and_does_not_rewrite_config(rig):
    before = rig.store.path.read_bytes()
    await rig.control.act(**rig.args())
    state = row(rig.control)
    assert state["applied"]["desired_revision"] == 1
    assert state["applied"]["endpoint_ids"] == ("east:alpha",)
    assert state["runtime_applied"]
    assert state["observed"]["lifecycle"] == "active"
    assert state["observed"]["availability"] == "unknown"
    assert state["observed"]["coverage"] == "lifecycle_only"
    await rig.control.act(**rig.args(action="stop"))
    assert row(rig.control)["observed"]["lifecycle"] == "stopped"
    assert not row(rig.control)["runtime_applied"]
    assert rig.store.path.read_bytes() == before
    restarted = ManagedServiceControl(rig.store, rig.profiles)
    assert row(restarted)["applied"] is None
    assert row(restarted)["observed"]["lifecycle"] == "unknown"


@pytest.mark.asyncio
async def test_shared_reconnect_is_blocked_stop_is_scoped_and_reports_retention(rig):
    await rig.control.act(**rig.args())
    await rig.control.act(**rig.args("b"))
    plan = await rig.control.plan(**rig.args(action="reconnect"))
    assert plan["blocker"] == "shared_physical_reconnect_blocked"
    assert plan["impact"]["shared_endpoint_services"] == ["b"]
    before = list(rig.adapter.calls)
    with pytest.raises(ControlError, match="shared_physical_reconnect_blocked"):
        await rig.control.act(**rig.args(action="reconnect"))
    assert rig.adapter.calls == before
    await rig.control.act(**rig.args(action="stop"))
    assert rig.adapter.active == {"b"}
    await rig.control.shutdown()


@pytest.mark.asyncio
async def test_stop_dependency_impact_acknowledgement_is_revision_bound(rig):
    await rig.control.act(**rig.args())
    await rig.control.act(**rig.args("b"))
    rig.adapter.dependents["b"] = ("a",)
    args = rig.args("b", "stop")
    plan = await rig.control.plan(**args)
    assert plan["impact"]["routing_dependents"] == ["a"]
    with pytest.raises(ControlError, match="impact_acknowledgement_required"):
        await rig.control.act(**args, impact_token="wrong")
    assert rig.adapter.active == {"a", "b"}
    await rig.control.act(**args, impact_token=plan["impact_token"])
    assert rig.adapter.active == {"a"}
    with pytest.raises(ControlError, match="control_revision_changed"):
        await rig.control.act(**args, impact_token=plan["impact_token"])
    await rig.control.shutdown()


@pytest.mark.asyncio
async def test_stop_does_not_require_current_configuration_or_fresh_qualification(rig):
    await rig.control.act(**rig.args())
    rig.store.path.write_text("{invalid")
    rig.context[0] = None
    rig.proofs.clear()
    await rig.control.act(**rig.args(action="stop"))
    assert rig.adapter.active == set()
    state = row(rig.control)
    assert state["desired"] is None
    assert state["observed"]["lifecycle"] == "stopped"


@pytest.mark.asyncio
async def test_exclusive_reconnect_reuses_applied_intent_not_new_desired(rig):
    await rig.control.act(**rig.args())
    await rig.control.act(**rig.args(action="reconnect"))
    assert rig.adapter.calls == [("start", "a"), ("stop", "a"), ("start", "a")]
    before = list(rig.adapter.calls)
    current = rig.store.snapshot()
    rig.store.edit_service(expected_revision=current["revision"], service_id="a",
                           port=19082, endpoint_ids=["east:alpha"])
    with pytest.raises(ControlError, match="configuration_changed"):
        await rig.control.act(**rig.args(action="reconnect"))
    assert rig.adapter.calls == before
    await rig.control.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["context", "configuration"])
async def test_changed_inputs_during_start_roll_back_without_false_apply(rig, change):
    entered, finish = asyncio.Event(), asyncio.Event()
    original = rig.adapter.start
    async def start(intent):
        await original(intent)
        entered.set()
        await finish.wait()
    rig.adapter.start = start
    task = asyncio.create_task(rig.control.act(**rig.args()))
    await asyncio.wait_for(entered.wait(), 2)
    assert row(rig.control)["observed"]["lifecycle"] == "starting"
    if change == "context":
        rig.context[0] = replace(rig.context[0], environment_revision="new")
    else:
        current = rig.store.snapshot()
        rig.store.edit_service(expected_revision=current["revision"], service_id="a",
                               port=19082, endpoint_ids=["east:alpha"])
    finish.set()
    with pytest.raises(ControlError):
        await asyncio.wait_for(task, 2)
    assert rig.adapter.active == set()
    assert row(rig.control)["applied"] is None
    assert not row(rig.control)["runtime_applied"]


@pytest.mark.asyncio
async def test_duplicate_and_cancelled_requests_do_not_abandon_owned_start(rig):
    entered, finish = asyncio.Event(), asyncio.Event()
    original = rig.adapter.start
    async def start(intent):
        await original(intent)
        entered.set()
        await finish.wait()
    rig.adapter.start = start
    args = rig.args()
    task = asyncio.create_task(rig.control.act(**args))
    await asyncio.wait_for(entered.wait(), 2)
    duplicate = asyncio.create_task(rig.control.act(**args))
    task.cancel()
    assert rig.control.lock.locked()
    finish.set()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(task, 2)
    with pytest.raises(ControlError, match="control_revision_changed"):
        await asyncio.wait_for(duplicate, 2)
    assert rig.adapter.calls == [("start", "a")]
    assert row(rig.control)["runtime_applied"]
    await rig.control.shutdown()


@pytest.mark.asyncio
async def test_failed_rollback_is_visible_and_stop_can_retry(rig):
    original_stop = rig.adapter.stop
    async def fail_start(intent):
        rig.adapter.active.add(intent.service_id)
        raise RuntimeError("private-profile-and-credential")
    async def fail_stop(intent):
        raise RuntimeError("private-teardown")
    rig.adapter.start, rig.adapter.stop = fail_start, fail_stop
    with pytest.raises(ControlError, match="operation_failed") as error:
        await rig.control.act(**rig.args())
    assert "private" not in str(error.value)
    state = row(rig.control)
    assert state["cleanup_required"] and state["applied"] is None
    assert state["observed"]["lifecycle"] == "cleanup_failed"
    rig.adapter.stop = original_stop
    await rig.control.act(**rig.args(action="stop"))
    assert not row(rig.control)["cleanup_required"]
    assert rig.adapter.active == set()


@pytest.mark.asyncio
async def test_untracked_runtime_target_is_not_implicitly_adopted(rig):
    rig.adapter.active.add("a")
    with pytest.raises(ControlError, match="runtime_service_untracked"):
        await rig.control.act(**rig.args())
    assert rig.adapter.calls == []
    assert row(rig.control)["applied"] is None
    assert row(rig.control)["observed"]["lifecycle"] == "unknown"


@pytest.mark.asyncio
@pytest.mark.parametrize("disposition", [None, ReleaseResult((), ("east:alpha",))])
async def test_late_shared_claim_or_missing_release_evidence_cannot_fake_reconnect(rig, disposition):
    await rig.control.act(**rig.args())
    original = rig.adapter.stop
    async def stop(intent):
        await original(intent)
        return disposition
    rig.adapter.stop = stop
    with pytest.raises(ControlError, match="physical_reconnect_not_confirmed"):
        await rig.control.act(**rig.args(action="reconnect"))
    assert rig.adapter.calls.count(("start", "a")) == 1
    assert not row(rig.control)["runtime_applied"]
    assert row(rig.control)["observed"]["availability"] == "unknown"


@pytest.mark.asyncio
async def test_reconnect_checks_requested_configuration_revision_but_stop_can_ignore_it(rig):
    await rig.control.act(**rig.args())
    args = rig.args(action="reconnect")
    args["expected_configuration_revision"] = "stale"
    with pytest.raises(ControlError, match="configuration_changed"):
        await rig.control.act(**args)
    args = rig.args(action="stop")
    args["expected_configuration_revision"] = "stale"
    await rig.control.act(**args)
    assert rig.adapter.active == set()


@pytest.mark.asyncio
async def test_out_of_band_administrative_stop_does_not_leave_false_active_observation(rig):
    await rig.control.act(**rig.args())
    rig.adapter.active.clear()  # Model the runtime's permitted administrative global stop.
    observed = row(rig.control)
    assert not observed["runtime_applied"]
    assert observed["observed"]["lifecycle"] == "unknown"
    assert observed["observed"]["current_admission"] == "inactive"
    assert observed["cleanup_required"]
    await rig.control.act(**rig.args(action="stop"))
    assert row(rig.control)["observed"]["lifecycle"] == "stopped"


@pytest.mark.asyncio
async def test_adapter_success_without_runtime_admission_is_not_applied(rig):
    async def start(intent):
        pass
    rig.adapter.start = start
    with pytest.raises(ControlError, match="runtime_admission_not_confirmed"):
        await rig.control.act(**rig.args())
    assert row(rig.control)["applied"] is None


@pytest.mark.asyncio
async def test_execution_mode_change_does_not_masquerade_as_applied_live_service(rig):
    await rig.control.act(**rig.args())
    rig.adapter.scope = "dry_run"
    state = row(rig.control)
    assert not state["runtime_applied"]
    assert state["observed"]["lifecycle"] == "unknown"
    assert state["observed"]["reason"] == "runtime_execution_scope_changed"
    assert state["observed"]["execution_scope"] == "dry_run"
    await rig.control.act(**rig.args(action="stop"))
