"""Independent Round14 offline counterexamples; no real privileged/socket I/O."""
import asyncio
from dataclasses import replace

import pytest

from nexus.management import probe_broker as broker
from nexus.management import probe_socket as rpc
from nexus.management.qualification import ProbeCleanup
from tests.test_probe_broker import boundary, request, setup, wire  # noqa: F401


@pytest.mark.asyncio
async def test_denied_open_cannot_later_supply_observations_without_new_open(boundary):
    """A post-open revocation leaves cleanup custody, not a usable session."""
    b = boundary
    original = b.state.probe.open

    async def revoke_during_open(target, credentials):
        session = await original(target, credentials)
        b.permission[0] = False
        return session

    b.state.probe.open = revoke_during_open
    opened = await b.helper.dispatch(1001, request("open", target=wire(b.target)))
    assert opened["result"] == "denied"
    assert b.helper._session is not None  # Ambiguous resources must be retained.
    b.permission[0] = True
    observation = await b.helper.dispatch(1001, request("check", check="authentication"))
    cleanup = await b.helper.dispatch(1001, request("cleanup"))
    assert cleanup["complete"] is True
    assert observation["result"] == "denied", (
        "A denied open became a live observation source without successful open admission"
    )


@pytest.mark.asyncio
async def test_ambiguous_open_uses_exact_abort_target_and_retains_false_cleanup(boundary):
    b = boundary
    targets = []

    async def failed_open(target, credentials):
        targets.append(target)
        raise RuntimeError("synthetic lost-open response")

    async def abort(target):
        assert target is targets[0]
        return ProbeCleanup(replace(target), True)

    b.state.probe.open = failed_open
    b.state.probe.abort = abort
    assert (await b.helper.dispatch(1001, request("open", target=wire(b.target))))["result"] == "denied"
    assert (await b.helper.dispatch(1001, request("cleanup")))["result"] == "held"
    assert b.helper._target is targets[0]

    async def exact_abort(target):
        return ProbeCleanup(target, True)

    b.state.probe.abort = exact_abort
    assert (await b.helper.dispatch(1001, request("cleanup")))["complete"] is True


@pytest.mark.parametrize("check", ["tunnel", "dns", "traffic"])
@pytest.mark.asyncio
async def test_helper_rejects_out_of_order_and_replayed_checks(boundary, check):
    b = boundary
    assert (await b.helper.dispatch(1001, request("open", target=wire(b.target))))["result"] == "opened"
    assert (await b.helper.dispatch(1001, request("check", check=check)))["result"] == "denied"
    assert (await b.helper.dispatch(1001, request("check", check="authentication")))["result"] == "observed"
    assert (await b.helper.dispatch(1001, request("check", check="authentication")))["result"] == "denied"
    assert (await b.helper.dispatch(1001, request("cleanup")))["complete"] is True


@pytest.mark.asyncio
async def test_lost_open_response_never_clears_client_or_helper_custody(boundary):
    b = boundary

    class LostResponse:
        async def call(self, message):
            result = await b.helper.dispatch(1001, message)
            if message["operation"] == "open":
                assert result["result"] == "opened"
                raise ConnectionError("synthetic lost response")
            return result

    client = broker.BrokerProbe(LostResponse())
    with pytest.raises(ConnectionError):
        await client.open(b.target, ("unused", "unused"))
    assert client._target is b.target and b.helper._target is not None
    assert (await client.abort(b.target)).complete is True
    assert b.helper._target is None


@pytest.mark.asyncio
async def test_helper_restart_receipt_cannot_be_reused_as_proof(boundary):
    b = boundary
    session = await b.client.open(b.target, ("unused", "unused"))
    replacement = broker.ProbeBroker(
        b.state.accounts, b.state.profiles, b.state.probe, management_uid=1001,
        environment_revision="synthetic-environment",
        authorization_provider=lambda uid, target: True, clock=lambda: 100.,
    )
    previous = b.helper
    b.helper = replacement
    # The fixture transport closes over its helper, so replace transport explicitly.
    class Restarted:
        async def call(self, message):
            return await replacement.dispatch(1001, message)

    b.client.transport = Restarted()
    assert (await session.close()).complete is False
    assert b.client._target is b.target and previous._target is not None
    b.helper = previous
    assert (await previous.dispatch(1001, request("cleanup") | {"ticket": b.client._ticket}))["complete"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("layer", ["transport", "adapter"])
async def test_pending_population_is_bounded_across_caller_cancellation(monkeypatch, layer):
    """Replay 65 admissions against the corrected one-inflight boundary."""
    entered = asyncio.Event()
    release = asyncio.Event()

    async def stalled_call(raw):
        entered.set()
        await release.wait()
        return {"version": 1, "ticket": "a" * 48, "result": "denied"}

    if layer == "transport":
        owner = rpc.UnixProbeTransport("/synthetic/probe.sock")
        monkeypatch.setattr(owner, "_call", stalled_call)
        busy = "probe_broker_transport_busy"

        async def call():
            return await owner.call(request("cleanup"))
    else:
        class Transport:
            async def call(self, message):
                return await stalled_call(message)

        owner = broker.BrokerProbe(Transport())
        owner._ticket = "a" * 48
        busy = "probe_broker_request_busy"

        async def call():
            return await owner._call("cleanup")

    first = asyncio.create_task(call())
    try:
        await entered.wait()
        rejected = await asyncio.gather(*(call() for _ in range(64)), return_exceptions=True)
        assert all(type(error) is broker.ProbeBrokerError and str(error) == busy
                   for error in rejected)
        assert len(owner._pending) == 1
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        # Cancellation retains custody but cannot admit a second in-flight call.
        assert len(owner._pending) == 1
        with pytest.raises(broker.ProbeBrokerError, match=f"^{busy}$"):
            await call()
        assert len(owner._pending) <= 1
    finally:
        release.set()
        await asyncio.gather(first, *tuple(owner._pending), return_exceptions=True)
    assert not owner._pending
    assert (await call())["result"] == "denied"


@pytest.mark.parametrize("change", ["account", "profile"])
@pytest.mark.asyncio
async def test_independent_state_drift_blocks_check_and_still_allows_cleanup(boundary, change):
    b = boundary
    session = await b.client.open(b.target, ("unused", "unused"))
    if change == "account":
        b.state.accounts.save(
            expected_revision=b.state.control.store.snapshot()["revision"],
            endpoint_ids=["north:a", "north:b"], username="synthetic-new",
            password="synthetic-replacement",
        )
    else:
        path = b.state.profiles / "north" / "a.ovpn"
        path.write_text(path.read_text() + "\nremote synthetic-replacement.invalid 443\n")
    with pytest.raises(broker.ProbeBrokerError):
        await session.check("authentication")
    assert b.state.probe.calls == [("open", b.target.endpoint_id)]
    assert (await session.close()).complete is True
