"""Offline least-authority boundary replay; no actual sockets or privileged I/O."""
import asyncio
from dataclasses import asdict, replace
import json
from types import SimpleNamespace

import pytest

from nexus.management import probe_broker as broker
from nexus.management.qualification import ProbeCleanup, ProbeObservation, ProbeTarget, QualificationAcquirer, QualificationError
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry
from tests.test_qualification_acquisition import setup, FakeProbe  # noqa: F401

TICKET = "a" * 48


def wire(target):
    return json.loads(json.dumps(asdict(target)))


def request(operation, **fields):
    return dict(version=1, ticket=TICKET, operation=operation, **fields)


@pytest.fixture
def boundary(setup):
    s = setup
    records = ProfileInventory(VPNRegistry(regions_dir=s.profiles, dry_run=True),
                               allow_managed_auth=True).snapshot()
    intent = s.control._intent(s.control.store.snapshot(), "a")
    target = ProbeTarget(intent, records[0].endpoint_id, records[0].evidence_sha256,
                         s.accounts.snapshot()["account_revision"], "synthetic-environment", 100.)
    permission = [True]
    helper = broker.ProbeBroker(
        s.accounts, s.profiles, s.probe, management_uid=1001,
        environment_revision="synthetic-environment",
        authorization_provider=lambda uid, target: permission[0], clock=lambda: 100.)
    messages = []
    class Transport:
        async def call(self, message):
            messages.append(message)
            return await helper.dispatch(1001, message)
    client = broker.BrokerProbe(Transport())
    return SimpleNamespace(state=s, target=target, helper=helper, permission=permission,
                           messages=messages, client=client)


@pytest.mark.asyncio
async def test_boundary_full_acquisition_canonical_accounts_no_secret_wire(boundary):
    b = boundary
    acquirer = QualificationAcquirer(b.state.control, b.state.accounts, b.state.registry,
                                    probe=b.client, clock=lambda: 100.)
    result = await acquirer.acquire("a", b.state.control.store.snapshot()["revision"], 0)
    assert result["outcome"] == "qualified" and result["endpoint_count"] == 2
    assert acquirer.cleanup_pending is False
    assert b.helper._target is None and len(b.helper._receipts) == 2
    assert len(b.messages) == 12
    assert not any(x in json.dumps(b.messages) for x in (
        "synthetic-user", "synthetic-password", str(b.state.profiles), "credentials", "authorized"))
    assert b.state.registry.lookup(b.state.control._intent(b.state.control.store.snapshot(), "a"))


@pytest.mark.parametrize("extra", [
    {"uid": 1001}, {"authorized": True}, {"credentials": ["u", "p"]},
    {"namespace": "nexus-probe-forged"}, {"profiles_path": "/etc"},
    {"command": ["sh", "-c", "x"]}, {"scope": "live"}, {"isolated": True},
])
@pytest.mark.asyncio
async def test_requests_cannot_supply_authority_paths_or_credentials(boundary, extra):
    b = boundary
    reply = await b.helper.dispatch(1001, request("open", target=wire(b.target)) | extra)
    assert reply["result"] == "denied"
    assert not b.state.probe.calls and b.helper._target is None


@pytest.mark.parametrize("uid", [0, 1002, True, "1001", None])
@pytest.mark.asyncio
async def test_only_exact_nonroot_kernel_uid_can_dispatch(boundary, uid):
    b = boundary
    assert (await b.helper.dispatch(uid, request("open", target=wire(b.target))))["result"] == "denied"
    assert not b.state.probe.calls


@pytest.mark.parametrize("kind", ["no_permission", "truthy", "config", "account", "environment",
                                  "fingerprint", "member", "stale", "future", "desired", "dryrun"])
@pytest.mark.asyncio
async def test_independent_helper_reconstructs_scope_before_driver_use(boundary, kind):
    b = boundary
    target = b.target
    if kind == "no_permission":
        b.permission[0] = False
    elif kind == "truthy":
        b.permission[0] = 1
    elif kind == "config":
        target = replace(target, intent=replace(target.intent, configuration_revision="foreign"))
    elif kind == "account":
        target = replace(target, account_revision="foreign")
    elif kind == "environment":
        target = replace(target, environment_revision="foreign")
    elif kind == "fingerprint":
        target = replace(target, profile_fingerprint="foreign")
    elif kind == "member":
        target = replace(target, endpoint_id="north:unselected")
    elif kind == "stale":
        target = replace(target, started_at=-201.)
    elif kind == "future":
        target = replace(target, started_at=101.)
    elif kind == "desired":
        target = replace(target, intent=replace(target.intent, desired_revision=99))
    elif kind == "dryrun":
        document = json.loads(b.state.path.read_text())
        document["dry_run"] = True
        b.state.path.write_text(json.dumps(document))
    reply = await b.helper.dispatch(1001, request("open", target=wire(target)))
    assert reply["result"] == "denied"
    assert not b.state.probe.calls
    if b.helper._target is not None:
        # Admission failures allocated no driver resource, so explicit cleanup
        # can settle without granting permission or invoking driver.abort.
        assert (await b.helper.dispatch(1001, request("cleanup")))["complete"] is True


@pytest.mark.asyncio
async def test_revocation_and_profile_mutation_block_observation_not_cleanup(boundary):
    b = boundary
    session = await b.client.open(b.target, ("NEVER", "TRANSMITTED"))
    b.permission[0] = False
    with pytest.raises(broker.ProbeBrokerError):
        await session.check("authentication")
    assert b.state.probe.calls == [("open", b.target.endpoint_id)]
    assert (await session.close()).complete is True
    # A prior token is a cleanup receipt, never a fresh-open authority.
    reply = await b.helper.dispatch(1001, b.messages[0])
    assert reply["result"] == "denied"


@pytest.mark.asyncio
async def test_cleanup_unknown_restart_and_foreign_uid_are_not_success(boundary):
    b = boundary
    assert (await b.helper.dispatch(1001, request("cleanup")))["result"] == "denied"
    await b.helper.dispatch(1001, request("open", target=wire(b.target)))
    assert (await b.helper.dispatch(1002, request("cleanup")))["result"] == "denied"
    assert b.helper._target is not None
    assert (await b.helper.dispatch(1001, request("cleanup")))["complete"] is True
    assert (await b.helper.dispatch(1001, request("cleanup")))["complete"] is True
    replacement = broker.ProbeBroker(
        b.state.accounts, b.state.profiles, b.state.probe, management_uid=1001,
        environment_revision="synthetic-environment")
    assert (await replacement.dispatch(1001, request("cleanup")))["result"] == "denied"


@pytest.mark.asyncio
async def test_receipt_capacity_fails_closed_instead_of_evicting(boundary):
    b = boundary
    b.helper.max_receipts = 1
    await b.helper.dispatch(1001, request("open", target=wire(b.target)))
    await b.helper.dispatch(1001, request("cleanup"))
    reply = await b.helper.dispatch(1001, request("open", target=wire(b.target)) | {"ticket": "b" * 48})
    assert reply["result"] == "denied"
    assert len(b.state.probe.calls) == 2
    assert (await b.helper.dispatch(1001, request("cleanup")))["complete"] is True


@pytest.mark.asyncio
async def test_disconnect_pending_open_holds_both_sides_until_verified_cleanup(boundary):
    b = boundary
    entered, release = asyncio.Event(), asyncio.Event()
    original = b.state.probe.open
    async def pending(target, credentials):
        entered.set()
        await release.wait()
        return await original(target, credentials)
    b.state.probe.open = pending
    task = asyncio.create_task(b.client.open(b.target, ("unused", "unused")))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    # Neither a lost connection nor an unfinished open is a cleanup receipt.
    assert (await b.client.abort(b.target)).complete is False
    assert (await b.helper.dispatch(1001, request("cleanup") | {"ticket": b.client._ticket}))["result"] == "held"
    release.set()
    await asyncio.gather(*b.client._pending)
    assert (await b.client.abort(b.target)).complete is True
    assert b.helper._target is None


@pytest.mark.parametrize("change", ["dict", "foreign", "truthy", "not_bound", "nan", "scope"])
@pytest.mark.asyncio
async def test_helper_rejects_false_or_foreign_driver_observations(boundary, change):
    b = boundary
    def transform(observation):
        if change == "dict":
            return vars(observation)
        return replace(observation, **{
            "foreign": {"target": replace(observation.target)}, "truthy": {"passed": 1},
            "not_bound": {"route_bound": False}, "nan": {"checked_at": float("nan")},
            "scope": {"scope": "dry_run"},
        }[change])
    b.state.probe.transform = transform
    session = await b.client.open(b.target, ("unused", "unused"))
    with pytest.raises(broker.ProbeBrokerError):
        await session.check("authentication")
    assert (await session.close()).complete is True


@pytest.mark.parametrize("value", [False, 1, None])
@pytest.mark.asyncio
async def test_incomplete_or_truthy_driver_cleanup_retains_broker_owner(boundary, value):
    b = boundary
    session = await b.client.open(b.target, ("unused", "unused"))
    b.state.probe.cleanup_complete = value
    assert (await session.close()).complete is False
    assert b.helper._target is not None and b.client._target is b.target
    b.state.probe.cleanup_complete = True
    assert (await session.close()).complete is True


@pytest.mark.asyncio
async def test_revoke_while_check_pending_discards_late_positive(boundary):
    b = boundary
    session = await b.client.open(b.target, ("unused", "unused"))
    async def revoke(session, check):
        b.permission[0] = False
    b.state.probe.hook = revoke
    with pytest.raises(broker.ProbeBrokerError):
        await session.check("authentication")
    assert (await session.close()).complete is True


@pytest.mark.asyncio
async def test_helper_does_not_forward_driver_exception_secrets(boundary):
    b = boundary
    async def fail(*args):
        raise RuntimeError("SYNTHETIC-SENSITIVE-DETAIL")
    b.state.probe.open = fail
    reply = await b.helper.dispatch(1001, request("open", target=wire(b.target)))
    assert "SYNTHETIC" not in repr(reply)
    assert reply["result"] == "denied"
    # Ambiguous failed-open custody is retained without a trusted abort method.
    assert (await b.helper.dispatch(1001, request("cleanup")))["result"] == "denied"
    assert b.helper._target is not None


@pytest.mark.parametrize("handle", [None, SimpleNamespace(close=lambda: None)])
@pytest.mark.asyncio
async def test_invalid_open_handle_requires_verified_abort_not_false_cleanup(boundary, handle):
    b = boundary
    async def invalid(*args):
        return handle
    b.state.probe.open = invalid
    with pytest.raises(broker.ProbeBrokerError):
        await b.client.open(b.target, ("unused", "unused"))
    assert b.helper._session is None and b.helper._open_attempted is True
    assert (await b.client.abort(b.target)).complete is False
    async def abort(target):
        return ProbeCleanup(target, True)
    b.state.probe.abort = abort
    assert (await b.client.abort(b.target)).complete is True


@pytest.mark.parametrize("changes", [
    {"version": True}, {"operation": "exec"}, {"ticket": "bad"},
    {"operation": "check", "check": "shell"}, {"target": {}},
])
def test_strict_wire_vocabulary(changes, boundary):
    message = request("open", target=wire(boundary.target)) | changes
    with pytest.raises(ValueError):
        broker._request(message)


def test_wire_preserves_printable_unicode_location_and_endpoint_identity(boundary):
    target = boundary.target
    intent = replace(target.intent, region="Éire", endpoint_ids=("Éire:a", "West:b"))
    target = replace(target, intent=intent, endpoint_id="Éire:a")
    assert broker._target(wire(target)) == target
