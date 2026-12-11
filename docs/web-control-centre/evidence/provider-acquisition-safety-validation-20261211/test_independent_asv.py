"""Frozen compact ASV controls; real setup/Requests, isolated owned fixtures."""
import asyncio
import hashlib
import json

import pytest

from nexus.providers import acquisition as module
from nexus.providers.acquisition import CandidatePlanV1, READY
from nexus.providers.library import ProviderLibrary
from tests import test_provider_inactive_acquisition as fixtures


def facts(control, **values):
    print("ASV_FACT " + json.dumps(dict(control=control, **values), sort_keys=True))


def tree(root):
    """Compare names/types/content hashes; never print raw key/secret bytes."""
    return {
        path.relative_to(root).as_posix(): (
            "directory" if path.is_dir() else hashlib.sha256(path.read_bytes()).hexdigest()
        )
        for path in root.rglob("*")
    }


def critical(state):
    return tuple(hashlib.sha256(path.read_bytes()).hexdigest()
                 for path in (state.config_path, state.key_path))


@pytest.mark.parametrize("kind", ["sample", "full"])
@pytest.mark.parametrize("condition", ["within", "expired", "unconfirmed"])
def test_original_close_budget_and_uncertainty(tmp_path, monkeypatch, kind, condition):
    state, _, acq, transport, now, setup, browser = fixtures.fixture(tmp_path)
    critical_before_login = critical(state)
    stream_factory = transport.sample_chunks if kind == "sample" else transport.release_chunks
    real_wait_for = asyncio.wait_for
    cutoff, close_calls, supplied, confirmed = [], [], [], []

    class Closing:
        def __init__(self, inner):
            self.inner = inner

        def __aiter__(self):
            return self

        async def __anext__(self):
            try:
                return await anext(self.inner)
            except StopAsyncIteration:
                now[0] = cutoff[0] if condition == "expired" else cutoff[0] - 0.125
                raise

        def aclose(self):
            close_calls.append(cutoff[0] - now[0])
            return close(self)

    async def close(wrapper):
        # Cooperative pending close across a genuine await; no fake success.
        release = asyncio.Event()
        asyncio.get_running_loop().call_soon(release.set)
        await release.wait()
        if condition == "unconfirmed":
            raise OSError("synthetic-close-private-canary")
        await wrapper.inner.aclose()
        confirmed.append(True)

    async def observe_wait(awaitable, timeout):
        if getattr(awaitable, "cr_code", None) is close.__code__:
            supplied.append([cutoff[0] - now[0], timeout])
        return await real_wait_for(awaitable, timeout=timeout)

    async def scenario():
        revision = (await fixtures.verify(browser, state) if kind == "full"
                    else await fixtures.stage(browser, state))
        draft = next(iter(setup._drafts.values()))
        cutoff.append(draft.verified_until if kind == "full"
                      else draft.created + setup.DRAFT_SECONDS)
        before = tree(state.directory)
        monkeypatch.setattr(
            transport, "sample_chunks" if kind == "sample" else "release_chunks",
            lambda *a, **kw: Closing(stream_factory(*a, **kw)),
        )
        monkeypatch.setattr(module.asyncio, "wait_for", observe_wait)
        response = await fixtures.operation(
            browser, "complete" if kind == "full" else "sample", revision,
            **({} if kind == "full" else {"consent": True}),
        )
        value = json.loads(response.text)
        ready = (acq.plan.destination / READY).exists()
        facts(
            "ASV-B", kind=kind, condition=condition, cutoff=cutoff[0], clock=now[0],
            close_calls=close_calls, supplied=supplied, close_confirmed=bool(confirmed),
            status=response.status, phase=fixtures.row(value)["phase"], ready=ready,
            proofs=len(setup._acquisition_proofs), state_unchanged=tree(state.directory) == before,
        )
        assert response.status == 200
        assert supplied == ([] if condition == "expired" else [[0.125, 0.125]])
        assert close_calls == ([] if condition == "expired" else [0.125])
        assert "synthetic-close-private-canary" not in response.text
        assert tree(state.directory) == before
        assert critical(state) == critical_before_login
        if condition == "within":
            assert confirmed == [True] and now[0] < cutoff[0]
            if kind == "sample":
                assert fixtures.row(value)["phase"] == "sample_verified"
                proof = next(iter(setup._acquisition_proofs.values()))
                assert proof.draft_deadline == cutoff[0] and proof.proof_deadline <= cutoff[0]
                assert [k for k, _ in transport.calls] == ["sample"]
                assert not ready and not acq.plan.destination.exists()
            else:
                assert fixtures.row(value)["phase"] == "candidate_ready" and ready
                assert setup._acquisition_proofs == {}
                module.read_candidate(acq.plan.destination, acq.release)
        else:
            # No explicit close at expiry is NOT a claim of confirmed cleanup.
            assert confirmed == [] and not ready
            assert setup._acquisition_proofs == {}
            assert not draft.username and not draft.password and draft.verified_until == 0
            assert not fixtures.row(value)["can_complete"]
            if kind == "sample":
                assert setup._cleanup_hold
                assert [k for k, _ in transport.calls] == ["sample"]
                assert not acq.plan.destination.exists()
            else:
                assert fixtures.row(value)["phase"] == "candidate_rejected"
            count = len(transport.calls)
            assert (await fixtures.operation(browser, "complete", revision)).status == 409
            assert len(transport.calls) == count
        await browser.app.cleanup()

    asyncio.run(scenario())


def test_concurrent_continue_preserves_one_attempt_and_control_lock(tmp_path):
    state, _, acq, transport, _, setup, browser = fixtures.fixture(tmp_path)
    critical_before_login = critical(state)
    started, release = asyncio.Event(), asyncio.Event()

    async def pause(kind):
        if kind == "full":
            started.set()
            await release.wait()

    transport.hook = pause

    async def scenario():
        revision = await fixtures.verify(browser, state)
        before = tree(state.directory)
        job = asyncio.create_task(fixtures.operation(browser, "complete", revision))
        try:
            await started.wait()
            key = next(iter(setup._drafts))
            attempt = setup._inflight[key]
            proof_consumed = not setup._acquisition_proofs
            lock_available = not browser.control.lock.locked()
            assert lock_available  # Avoid an unbounded await if the source regresses.
            async with browser.control.lock:
                pass
            duplicate = await fixtures.operation(browser, "complete", revision)
            same_attempt = setup._inflight.get(key) is attempt
            facts(
                "ASV-P1", duplicate_status=duplicate.status,
                full_fetches=sum(k == "full" for k, _ in transport.calls),
                same_reserved_attempt=same_attempt, proof_consumed=proof_consumed,
                control_lock_available=lock_available, ready=(acq.plan.destination / READY).exists(),
            )
            assert duplicate.status == 409 and same_attempt and proof_consumed
            assert [k for k, _ in transport.calls] == ["sample", "full"]
            assert not (acq.plan.destination / READY).exists()
            assert tree(state.directory) == before
            assert critical(state) == critical_before_login
            release.set()
            response = await job
            assert response.status == 200
            assert fixtures.row(json.loads(response.text))["phase"] == "candidate_ready"
            assert transport.calls[0][1] == transport.calls[1][1]
            assert [k for k, _ in transport.calls] == ["sample", "full"]
            assert setup._inflight == {} and setup._acquisition_proofs == {}
            assert tree(state.directory) == before
        finally:
            release.set()
            if not job.done():
                job.cancel()
                try:
                    await job
                except asyncio.CancelledError:
                    pass
            await browser.app.cleanup()

    asyncio.run(scenario())


@pytest.mark.parametrize("kind", ["sample", "full"])
@pytest.mark.parametrize("revocation", ["logout", "task"])
def test_actual_revocation_while_stream_is_paused(tmp_path, kind, revocation):
    state, _, acq, transport, _, setup, browser = fixtures.fixture(tmp_path)
    critical_before_login = critical(state)
    started, release = asyncio.Event(), asyncio.Event()

    async def pause(current):
        if current == kind:
            started.set()
            await release.wait()

    transport.hook = pause

    async def scenario():
        revision = (await fixtures.verify(browser, state) if kind == "full"
                    else await fixtures.stage(browser, state))
        draft = next(iter(setup._drafts.values()))
        before = tree(state.directory)
        job = asyncio.create_task(fixtures.operation(
            browser, "complete" if kind == "full" else "sample", revision,
            **({} if kind == "full" else {"consent": True}),
        ))
        status = None
        cancelled = False
        try:
            await started.wait()
            if revocation == "logout":
                assert (await browser.request("POST", "/api/logout", {})).status == 200
                assert (await browser.request("GET", fixtures.ROUTE)).status == 401
                release.set()
                response = await job
                status = response.status
                assert status in {401, 503}
            else:
                job.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await job
                cancelled = True
            ready = (acq.plan.destination / READY).exists()
            facts(
                "ASV-A", kind=kind, revocation=revocation, status=status,
                request_cancelled=cancelled, stream_closed=kind in transport.closed,
                ready=ready, proofs=len(setup._acquisition_proofs),
                secrets_cleared=not draft.username and not draft.password,
                state_unchanged=tree(state.directory) == before,
            )
            assert kind in transport.closed and not ready
            assert not draft.username and not draft.password and draft.verified_until == 0
            assert setup._acquisition_proofs == {} and setup._inflight == {}
            assert tree(state.directory) == before
            assert critical(state) == critical_before_login
            count = len(transport.calls)
            response = await fixtures.operation(browser, "complete", revision)
            assert response.status == (401 if revocation == "logout" else 409)
            assert len(transport.calls) == count
            assert [k for k, _ in transport.calls] == (
                ["sample"] if kind == "sample" else ["sample", "full"])
            if kind == "full":
                assert acq.plan.destination.exists()
                assert acq.observe()["state"] in {"incomplete", "unconfirmed"}
        finally:
            release.set()
            if not job.done():
                job.cancel()
                try:
                    await job
                except asyncio.CancelledError:
                    pass
            await browser.app.cleanup()

    asyncio.run(scenario())


@pytest.mark.parametrize("protected", ["state", "profiles", "reader", "additional"])
def test_mandatory_roots_refuse_isolated_contained_parent(tmp_path, monkeypatch, protected):
    reader_root = tmp_path / "isolated-reader"
    reader_root.mkdir(mode=0o700)
    requests = fixtures.Requests

    def configured_requests(state, **kwargs):
        factory = kwargs["provider_setup_factory"]

        def supply_reader(accounts):
            setup = factory(accounts)
            setup.library = ProviderLibrary(reader_root)
            return setup

        return requests(state, provider_setup_factory=supply_reader)

    monkeypatch.setattr(fixtures, "Requests", configured_requests)
    state, source, acq, transport, _, setup, browser = fixtures.fixture(tmp_path)
    critical_before_login = critical(state)
    roots = {
        "state": state.directory, "profiles": state.profiles_path,
        "reader": reader_root, "additional": source,
    }
    # Real package root is observed as mandatory, NEVER a write-trial destination.
    required = {ProviderLibrary().root, reader_root, state.directory, state.profiles_path, source}
    assert required <= set(acq._roots)
    parent = roots[protected] / "isolated-candidate-parent"
    parent.mkdir(mode=0o700)
    acq.plan = CandidatePlanV1(parent)

    async def scenario():
        await browser.login(state)
        before = {name: tree(root) for name, root in roots.items()}
        revision = await fixtures.stage(browser, state)
        response = await fixtures.operation(browser, "sample", revision, consent=True)
        unchanged = {name: tree(root) for name, root in roots.items()} == before
        facts(
            "ASV-F1", protected=protected, mandatory_roots_bound=True,
            transport_calls=len(transport.calls), destination_exists=acq.plan.destination.exists(),
            protected_trees_unchanged=unchanged, status=response.status,
        )
        assert response.status == 200 and not fixtures.row(json.loads(response.text))["can_complete"]
        assert transport.calls == [] and not acq.plan.destination.exists() and unchanged
        assert critical(state) == critical_before_login
        await browser.app.cleanup()

    asyncio.run(scenario())


def test_native_linked_parent_refuses_without_mutating_target(tmp_path):
    state, source, acq, transport, _, _, browser = fixtures.fixture(tmp_path)
    critical_before_login = critical(state)
    target = tmp_path / "isolated-native-target"
    target.mkdir(mode=0o700)
    linked = tmp_path / "native-linked-parent"
    try:
        linked.symlink_to(target, target_is_directory=True)
    except OSError as error:
        if isinstance(error, PermissionError) or getattr(error, "winerror", None) == 1314:
            pytest.skip("ASV-F2 NOT_RUN: native temporary symlink privilege unavailable; no workaround")
        raise
    assert linked.is_symlink()
    acq.plan = CandidatePlanV1(linked)

    async def scenario():
        await browser.login(state)
        before = tree(target), tree(state.directory), tree(source)
        revision = await fixtures.stage(browser, state)
        response = await fixtures.operation(browser, "sample", revision, consent=True)
        unchanged = (tree(target), tree(state.directory), tree(source)) == before
        facts(
            "ASV-F2", native_link_created=True, transport_calls=len(transport.calls),
            destination_exists=acq.plan.destination.exists(), target_and_protected_unchanged=unchanged,
            status=response.status,
        )
        assert response.status == 200 and not fixtures.row(json.loads(response.text))["can_complete"]
        assert transport.calls == [] and not acq.plan.destination.exists() and unchanged
        assert critical(state) == critical_before_login
        await browser.app.cleanup()

    asyncio.run(scenario())
