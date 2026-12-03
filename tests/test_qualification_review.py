"""Independent round-12 counterexamples; synthetic files, no live qualification."""
from hashlib import sha256
import asyncio
from dataclasses import replace
import json
from pathlib import Path

from cryptography.fernet import Fernet
import pytest

from nexus.management.configuration import ConfigurationStore
from nexus.management.accounts import AccountStore
from nexus.management.integration import QualificationRegistry, build_managed_control
from nexus.management.qualification import (
    ProbeCleanup, ProbeObservation, QualificationAcquirer, QualificationError,
)
from nexus.management.service_control import QualificationProof
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


BASE = b"client\ndev tun\nremote synthetic.invalid 1194\nca ca.pem\n"


def profiles(tmp_path, content):
    root = tmp_path / "profiles"
    folder = root / "North"
    folder.mkdir(parents=True)
    path = folder / "a.ovpn"
    path.write_bytes(content)
    (folder / "ca.pem").write_bytes(b"SYNTHETIC CA")
    registry = VPNRegistry(regions_dir=root, dry_run=True)
    return root, path, registry


@pytest.mark.parametrize("suffix", [
    b'--auth-user-pass "synthetic-account.txt"\n',
    b'auth-user-pass ""\n',
    b"auth-user-pass\t../synthetic-account.txt\n",
    b"auth-user-pass\n--auth-user-pass\n",
    b"--auth-user-pass\n'auth-user-pass'\n",
    b"auth-user-pass\naskpass\n",
    b"auth-user-pass\n--up synthetic-command\n",
    b"auth-user-pass\nmanagement-client-auth\n",
    b"auth-user-pass\n<auth-user-pass>\nSYNTHETIC SECRET\n</auth-user-pass>\n",
    b"auth-user-pass\nscript-security 2\n",
])
def test_review_auth_disguises_cannot_read_account_or_skip_tail(tmp_path, monkeypatch, suffix):
    _, path, registry = profiles(tmp_path, BASE + suffix)
    inventory = ProfileInventory(registry, allow_managed_auth=True)
    original = inventory._read
    reads = []

    def read(candidate):
        reads.append(Path(candidate))
        assert Path(candidate) in {path, path.parent / "ca.pem"}
        return original(candidate)

    monkeypatch.setattr(inventory, "_read", read)
    record, = inventory.snapshot()
    assert record.status == "blocked"
    assert record.connectivity == "unverified"
    assert "SYNTHETIC SECRET" not in repr(record)
    assert reads == [path, path.parent / "ca.pem"]


def test_review_certificate_dependency_evidence_keeps_legacy_digest(tmp_path):
    root, path, registry = profiles(tmp_path, BASE + b"cert cert.pem\nkey key.pem\n")
    (path.parent / "cert.pem").write_bytes(b"SYNTHETIC CERT")
    (path.parent / "key.pem").write_bytes(b"SYNTHETIC KEY")
    strict = ProfileInventory(registry)
    managed = ProfileInventory(registry, allow_managed_auth=True)
    old, = strict.snapshot()
    new, = managed.snapshot()
    expected = sha256(json.dumps([
        "nexus-static-profile-v1", 1024 * 1024, "North:a", "North", "static_valid",
        sha256(path.read_bytes()).hexdigest(),
        [(p.relative_path, p.sha256) for p in old.dependencies], (),
    ], separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest()
    assert old.status == new.status == "static_valid"
    assert old.evidence_sha256 == new.evidence_sha256 == expected
    assert managed.is_current(old)
    (path.parent / "cert.pem").write_bytes(b"CHANGED SYNTHETIC CERT")
    assert not strict.is_current(old)
    assert not managed.is_current(new)


def test_review_managed_syntax_and_forged_live_claim_do_not_supply_missing_account(tmp_path):
    root, _, registry = profiles(tmp_path, BASE + b"auth-user-pass\n")
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"18080": "North"}, "port_redistribution": {},
        "services": {"18080": {"service_id": "review", "endpoint_ids": ["North:a"]}},
        "metrics_server": {"enabled": False},
    }))
    key = tmp_path / "instance.key"
    key.write_bytes(Fernet.generate_key())
    store = ConfigurationStore(path)
    proofs = QualificationRegistry()
    control = build_managed_control(
        store, root, key_path=key, environment_revision="synthetic-environment",
        authorization_provider=lambda: True, qualification_registry=proofs,
    )
    target = control._intent(store.snapshot(), "review")
    record, = ProfileInventory(registry, allow_managed_auth=True).snapshot()
    assert record.status == "static_valid"
    assert record.credential_requirement == "managed_account"
    now = control.clock()
    proofs.record(QualificationProof(
        target.service_id, target.configuration_revision, target.desired_revision,
        ((record.endpoint_id, record.evidence_sha256),),
        control.context_provider().account_revision, "synthetic-environment",
        now - 1, now + 60, scope="live", checks=control.REQUIRED_CHECKS,
    ))
    assert control.adapter.validate(target) is False
    assert control._qualification_failure(target) == "runtime_configuration_mismatch"
    assert not control.adapter.runtime.active_service_ids
    assert not control.adapter.runtime._listeners


@pytest.fixture
def acquisition_review(tmp_path):
    root, path, _ = profiles(tmp_path, BASE + b"auth-user-pass\n")
    config = tmp_path / "configuration.json"
    config.write_text(json.dumps({
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"18080": "North", "18081": "North"}, "port_redistribution": {},
        "services": {
            "18080": {"service_id": "a", "endpoint_ids": ["North:a"]},
            "18081": {"service_id": "b", "endpoint_ids": ["North:a"]},
        }, "metrics_server": {"enabled": False},
    }))
    key = tmp_path / "instance.key"
    key.write_bytes(Fernet.generate_key())
    store = ConfigurationStore(config)
    accounts = AccountStore(store, key)
    accounts.save(expected_revision=store.snapshot()["revision"], endpoint_ids=["North:a"],
                  username="review-user", password="review-secret")
    registry = QualificationRegistry()
    authorized = [True]
    control = build_managed_control(
        store, root, key_path=key, environment_revision="review-environment",
        qualification_registry=registry, authorization_provider=lambda: authorized[0],
    )
    control.clock = lambda: 100.0

    class Probe:
        scope = "live"
        isolated = True
        transform = staticmethod(lambda observation: observation)
        close_hook = None
        opens = 0

        async def open(self, target, credentials):
            self.opens += 1
            probe = self

            class Session:
                async def check(self, check):
                    return probe.transform(ProbeObservation(target, check, True, 100.0, True, "live"))

                async def close(self):
                    if probe.close_hook:
                        probe.close_hook()
                    return ProbeCleanup(target, True)

            return Session()

    probe = Probe()
    worker = QualificationAcquirer(control, accounts, registry, probe=probe, clock=lambda: 100.0)
    return control, accounts, registry, probe, worker, authorized, path


async def run_review_acquisition(state, service="a"):
    control, _, _, _, worker, _, _ = state
    return await worker.acquire(service, control.store.snapshot()["revision"], control._revision)


@pytest.mark.asyncio
@pytest.mark.parametrize("change", [
    {"checked_at": True}, {"checked_at": float("inf")}, {"checked_at": 100.01},
    {"checked_at": 99.99}, {"passed": "true"}, {"route_bound": 1}, {"scope": "dry_run"},
])
async def test_review_invalid_observations_revoke_preexisting_proof(acquisition_review, change):
    state = acquisition_review
    control, _, registry, probe, _, _, _ = state
    await run_review_acquisition(state)
    target = control._intent(control.store.snapshot(), "a")
    assert registry.lookup(target) is not None
    probe.transform = lambda observation: replace(observation, **change)
    with pytest.raises(QualificationError):
        await run_review_acquisition(state)
    assert registry.lookup(target) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["profile", "config", "authorization", "environment"])
async def test_review_postcleanup_changes_prevent_publication(acquisition_review, kind):
    state = acquisition_review
    control, _, registry, probe, _, authorized, path = state
    target = control._intent(control.store.snapshot(), "a")

    def change():
        if kind == "profile":
            path.write_bytes(path.read_bytes() + b"\n# synthetic drift\n")
        elif kind == "config":
            control.store.path.write_bytes(control.store.path.read_bytes() + b"\n")
        elif kind == "authorization":
            authorized[0] = False
        else:
            context = control.context_provider()
            control.context_provider = lambda: replace(context, environment_revision="changed")

    probe.close_hook = change
    with pytest.raises(QualificationError):
        await run_review_acquisition(state)
    assert registry.lookup(target) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["allocated_open", "stubborn_check"])
async def test_review_quarantined_failed_open_must_block_peer_activation(acquisition_review, failure):
    state = acquisition_review
    control, _, registry, probe, worker, _, _ = state
    await run_review_acquisition(state, "a")
    allocated = []
    release = asyncio.Event()
    original = probe.open

    async def allocate_then_raise(target, credentials):
        allocated.append(target)
        raise RuntimeError("review-secret private allocation")

    async def open_stubborn_check(target, credentials):
        session = await original(target, credentials)
        allocated.append(target)

        async def check(name):
            try:
                await release.wait()
            except asyncio.CancelledError:
                await release.wait()
            return ProbeObservation(target, name, True, 100.0, True, "live")

        session.check = check
        return session

    probe.open = allocate_then_raise if failure == "allocated_open" else open_stubborn_check
    worker.timeout = 0.02
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await run_review_acquisition(state, "b")
    assert len(allocated) == 1 and worker._target is allocated[0]
    try:
        if failure == "stubborn_check":
            assert worker._pending is not None and not worker._pending.done()
        plan = await control.plan("a", "start", control.store.snapshot()["revision"], control._revision)
        assert plan["allowed"] is False, "Peer cached proof admits runtime while probe cleanup is quarantined"
    finally:
        if failure == "stubborn_check":
            release.set()
            await worker._pending
            worker.timeout = 0.5
            await worker.retry_cleanup()


@pytest.mark.asyncio
async def test_review_repeated_cancel_during_close_retains_one_cleanup(acquisition_review):
    state = acquisition_review
    _, _, registry, probe, worker, _, _ = state
    entered, release = asyncio.Event(), asyncio.Event()
    original = probe.open
    closes = []

    async def open_slow_close(target, credentials):
        session = await original(target, credentials)

        async def close():
            closes.append(target)
            entered.set()
            await release.wait()
            return ProbeCleanup(target, True)

        session.close = close
        return session

    probe.open = open_slow_close
    task = asyncio.create_task(run_review_acquisition(state))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    retry = asyncio.create_task(worker.retry_cleanup())
    await asyncio.sleep(0)
    retry.cancel()
    with pytest.raises(asyncio.CancelledError):
        await retry
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await run_review_acquisition(state)
    assert len(closes) == 1 and probe.opens == 1
    release.set()
    await worker._cleanup_task
    assert (await worker.retry_cleanup())["proof_recorded"] is False
    assert not registry._proofs
    assert len(closes) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("field", [
    "scope", "authorized", "authorization_provider", "qualification_registry",
    "probe", "checks", "route_bound",
])
async def test_review_http_upload_cannot_inject_acquisition_authority(tmp_path, field):
    from nexus.management.bootstrap import prepare_state
    from tests.test_management_profile_upload import Requests, upload, PROFILE

    state = prepare_state(tmp_path / "state")
    browser = Requests(state)
    await browser.login(state)
    before = state.config_path.read_bytes()
    response = await browser.request("POST", "/api/profiles", upload(
        PROFILE + b"auth-user-pass\n", credential_mode="managed",
        **{field: {"secret": "review-secret", "scope": "live"}},
    ))
    assert response.status == 400
    assert "review-secret" not in response.text
    assert not list(state.profiles_path.rglob("*.ovpn"))
    assert state.config_path.read_bytes() == before


@pytest.mark.asyncio
async def test_review_probe_quarantine_blocks_reconnect_but_preserves_retained_stop(acquisition_review):
    from nexus.management.service_control import _Record

    control, _, _, _, worker, _, _ = acquisition_review
    target = control._intent(control.store.snapshot(), "a")
    control._records["a"] = _Record(resource=target, phase="cleanup_failed")
    worker._failed_open = True
    assert control.snapshot()["qualification_acquisition"] == "resources_pending"
    stop = await control.plan("a", "stop", target.configuration_revision, control._revision)
    reconnect = await control.plan("a", "reconnect", target.configuration_revision, control._revision)
    assert stop["allowed"] is True and stop["blocker"] is None
    assert reconnect["allowed"] is False
    assert reconnect["blocker"] == "qualification_cleanup_required"
