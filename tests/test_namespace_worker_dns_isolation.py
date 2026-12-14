"""DNS-state isolation oracle for the private namespace worker.

The worker must bind canonical ConnectionExecutor DNS state to its own
private attempt bundle. An inherited NEXUS_DNS_STATE pointing elsewhere, or
the shared global temporary default, must never be read or contaminated by
the worker; DNS metadata is written ONLY inside the owned bundle and removed
with it on the paths where existing finally semantics guarantee cleanup.

All OS, network and process operations are synthetic: no OpenVPN, netns,
provider, credential or real HOME access. The engine DNS write exercised in
``connect`` is the actual ``_persist_dns_servers`` used by the canonical
runtime, not a structural stand-in.
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

# Logger sinks must stay inside a disposable directory before any nexus import
# so this population never touches real HOME or repository log files.
os.environ["NEXUS_LOG_DIR"] = tempfile.mkdtemp(prefix="nexus-dns-isolation-logs-")

import pytest

from nexus.executors import connection_executor
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.management import namespace_worker as worker
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


PROFILE_BODY = (
    b"client\ndev tun\nproto udp\nremote vpn.example.invalid 1194\n"
    b"ca material/ca.pem\ncert material/client.pem\n"
    b"key material/client.key\nauth-user-pass\n"
)
REGIONS = ("Unclassified", "Reserved")
CANARY_ENDPOINT = "OtherRegion:legacy"
CANARY_BYTES = b'{\n  "OtherRegion:legacy": ["198.51.100.53"]\n}\n'


def _registry(tmp_path):
    """Two independent sample profiles with actual registry/inventory hashes."""
    root = tmp_path / "profiles"
    for region in REGIONS:
        material = root / region / "material"
        material.mkdir(parents=True)
        (material / "ca.pem").write_bytes(b"SYNTHETIC CA")
        (material / "client.pem").write_bytes(b"SYNTHETIC CERTIFICATE")
        (material / "client.key").write_bytes(b"SYNTHETIC PRIVATE KEY")
        (root / region / "endpoint.ovpn").write_bytes(PROFILE_BODY)
    registry = VPNRegistry(regions_dir=root, dry_run=True)
    endpoints = registry.get_endpoints("*", ordered=False)
    assert {endpoint.region for endpoint in endpoints} == set(REGIONS)
    return root, endpoints


def _request(root, endpoint):
    record = ProfileInventory(VPNRegistry(regions_dir=root, dry_run=True),
                              allow_managed_auth=True).inspect(endpoint)
    assert record.status == "static_valid"
    return {
        "namespace_identity": [1, 2],
        "expires_at": time.time() + 60,
        "destination": {"dns_server": "192.0.2.53", "hostname": "example.test",
                        "address": "192.0.2.80"},
        "profiles_path": str(root),
        "endpoint_id": endpoint.endpoint_id,
        "profile_fingerprint": record.evidence_sha256,
        "credentials": ["synthetic-user", "synthetic-password"],
        "nonce": "synthetic-nonce",
    }


class _CapturingExecutor:
    """Transport stand-in binding the REAL engine DNS writer to the worker path.

    ``connect`` performs the same ``_persist_dns_servers`` write the canonical
    runtime performs when a connection resolves DNS servers, so the oracle
    observes genuine engine state IO inside the worker-supplied path.
    """

    def __init__(self, **kwargs):
        assert "state_path" in kwargs, (
            "worker must pass an explicit private DNS state path")
        self.state_path = Path(kwargs["state_path"])
        # Canonical engine constructed ONLY against the worker-supplied path.
        self.engine = ConnectionExecutor(credentials_store=kwargs["credentials_store"],
                                         dry_run=True, state_path=self.state_path)
        self.selected = None
        self.written = None
        self.shutdown_calls = 0
        self.failure = None

    async def connect(self, selected):
        self.selected = selected
        self.engine._persist_dns_servers(selected.endpoint_id, ("192.0.2.53",))
        self.written = json.loads(self.state_path.read_text(encoding="utf-8"))

    async def shutdown(self):
        self.shutdown_calls += 1
        if self.failure is not None:
            raise self.failure


def _install(monkeypatch, request, executor):
    monkeypatch.setattr(worker, "_isolated", lambda _: True)
    monkeypatch.setattr(connection_executor, "ConnectionExecutor", executor)
    # Single-line synthetic protocol stdin for the worker's _read().
    payload = io.BytesIO(json.dumps({"nonce": request["nonce"], "close": True}).encode() + b"\n")
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(buffer=payload))


def _canonical_setup(monkeypatch, tmp_path):
    canonical_dir = tmp_path / "canonical"
    canonical_dir.mkdir()
    canary = canonical_dir / "nexus_dns_servers.json"
    canary.write_bytes(CANARY_BYTES)
    monkeypatch.setenv("NEXUS_DNS_STATE", str(canary))
    global_default = Path(tempfile.gettempdir()) / "nexus_dns_servers.json"
    before = global_default.read_bytes() if global_default.exists() else None
    return canary, canonical_dir, global_default, before


def _assert_canonical_untouched(canary, canonical_dir, names_before,
                                global_default, global_before):
    assert canary.read_bytes() == CANARY_BYTES
    assert sorted(path.name for path in canonical_dir.iterdir()) == names_before
    exists_now = global_default.exists()
    assert exists_now == (global_before is not None)
    if global_before is not None:
        assert global_default.read_bytes() == global_before


@pytest.mark.parametrize("region", REGIONS)
def test_worker_binds_dns_state_to_owned_bundle_and_leaves_canonical_untouched(
        monkeypatch, tmp_path, region):
    """Normal completion: private bundle write, inherited env ignored, cleanup."""
    root, endpoints = _registry(tmp_path)
    endpoint = next(item for item in endpoints if item.region == region)
    request = _request(root, endpoint)
    canary, canonical_dir, global_default, global_before = _canonical_setup(monkeypatch, tmp_path)
    names_before = sorted(path.name for path in canonical_dir.iterdir())

    captured = []

    class Executor(_CapturingExecutor):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            captured.append(self)

    _install(monkeypatch, request, Executor)
    replies = []
    asyncio.run(worker._run(request, replies.append))

    (executor,) = captured
    state_path = executor.state_path
    # The DNS state parent is the worker-owned bundle that holds the frozen profile.
    assert executor.selected is not None
    assert executor.selected.ovpn_path.is_relative_to(state_path.parent)
    assert state_path.parent.name.startswith("nexus-probe-profiles-")
    # Genuine engine payload at the private path, never at the inherited env path.
    assert executor.written == {endpoint.endpoint_id: ["192.0.2.53"]}
    assert executor.engine._dns_state_path == state_path
    assert CANARY_ENDPOINT not in executor.engine._persisted_dns_servers
    assert state_path != canary
    assert state_path.parent != Path(tempfile.gettempdir())
    # Existing finally semantics: shutdown then bundle cleanup on normal completion.
    assert executor.shutdown_calls == 1
    assert not state_path.exists()
    assert not state_path.parent.exists()
    assert replies == [
        {"nonce": request["nonce"], "state": "ready"},
        {"nonce": request["nonce"], "state": "closed"},
    ]
    _assert_canonical_untouched(canary, canonical_dir, names_before,
                                global_default, global_before)


def test_two_sample_profiles_use_distinct_private_dns_state(monkeypatch, tmp_path):
    """Both sample profiles: each attempt binds its own bundle, canonically untouched."""
    root, endpoints = _registry(tmp_path)
    canary, canonical_dir, global_default, global_before = _canonical_setup(monkeypatch, tmp_path)
    names_before = sorted(path.name for path in canonical_dir.iterdir())

    parents = []
    for endpoint in endpoints:
        request = _request(root, endpoint)
        captured = []

        class Executor(_CapturingExecutor):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                captured.append(self)

        _install(monkeypatch, request, Executor)
        asyncio.run(worker._run(request, lambda _: None))
        (executor,) = captured
        assert executor.written == {endpoint.endpoint_id: ["192.0.2.53"]}
        assert not executor.state_path.exists()
        parents.append(executor.state_path.parent)

    assert parents[0] != parents[1]
    assert all(parent.name.startswith("nexus-probe-profiles-") for parent in parents)
    _assert_canonical_untouched(canary, canonical_dir, names_before,
                                global_default, global_before)


def test_worker_dns_state_private_when_global_env_absent(monkeypatch, tmp_path):
    """No inherited env: the shared global default is neither read nor created."""
    root, endpoints = _registry(tmp_path)
    endpoint = endpoints[0]
    request = _request(root, endpoint)
    monkeypatch.delenv("NEXUS_DNS_STATE", raising=False)
    global_default = Path(tempfile.gettempdir()) / "nexus_dns_servers.json"
    before = global_default.read_bytes() if global_default.exists() else None

    captured = []

    class Executor(_CapturingExecutor):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            captured.append(self)

    _install(monkeypatch, request, Executor)
    asyncio.run(worker._run(request, lambda _: None))

    (executor,) = captured
    assert executor.written == {endpoint.endpoint_id: ["192.0.2.53"]}
    assert executor.state_path != global_default
    assert executor.engine._dns_state_path == executor.state_path
    assert not executor.state_path.exists()
    exists_now = global_default.exists()
    assert exists_now == (before is not None)
    if before is not None:
        assert global_default.read_bytes() == before


def test_shutdown_exception_keeps_isolation_and_failure_visible(monkeypatch, tmp_path):
    """Existing custody semantics: failure propagates; workspace cleanup unqualified.

    The canonical state stays untouched and the private write stays bound to
    the bundle. This path does NOT assert bundle removal: the existing finally
    skips cleanup when shutdown raises, and that behaviour is preserved.
    """
    root, endpoints = _registry(tmp_path)
    endpoint = endpoints[0]
    request = _request(root, endpoint)
    canary, canonical_dir, global_default, global_before = _canonical_setup(monkeypatch, tmp_path)
    names_before = sorted(path.name for path in canonical_dir.iterdir())

    captured = []

    class Executor(_CapturingExecutor):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.failure = RuntimeError("synthetic-shutdown-failure")
            captured.append(self)

    _install(monkeypatch, request, Executor)
    replies = []
    with pytest.raises(RuntimeError, match="synthetic-shutdown-failure"):
        asyncio.run(worker._run(request, replies.append))

    (executor,) = captured
    assert executor.written == {endpoint.endpoint_id: ["192.0.2.53"]}
    assert executor.state_path != canary
    # No false success: the closed receipt is never emitted when shutdown fails.
    assert replies == [{"nonce": request["nonce"], "state": "ready"}]
    _assert_canonical_untouched(canary, canonical_dir, names_before,
                                global_default, global_before)


def test_cancellation_keeps_isolation_and_existing_cleanup_order(monkeypatch, tmp_path):
    """Cancel during connect: shutdown awaited, then existing bundle cleanup runs."""
    root, endpoints = _registry(tmp_path)
    endpoint = endpoints[0]
    request = _request(root, endpoint)
    canary, canonical_dir, global_default, global_before = _canonical_setup(monkeypatch, tmp_path)
    names_before = sorted(path.name for path in canonical_dir.iterdir())

    captured = []
    entered = asyncio.Event()

    class Executor(_CapturingExecutor):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            captured.append(self)

        async def connect(self, selected):
            await super().connect(selected)
            entered.set()
            await asyncio.Future()

    _install(monkeypatch, request, Executor)

    async def exercise():
        task = asyncio.create_task(worker._run(request, lambda _: None))
        try:
            # Bounded: a worker that fails before connect must not hang this oracle.
            await asyncio.wait_for(entered.wait(), timeout=10)
        except TimeoutError:
            task.cancel()
            with pytest.raises(BaseException):
                await task
            raise AssertionError("worker never reached connect; isolation not exercised")
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(exercise())
    (executor,) = captured
    assert executor.written == {endpoint.endpoint_id: ["192.0.2.53"]}
    assert executor.shutdown_calls == 1
    assert not executor.state_path.exists()
    assert not executor.state_path.parent.exists()
    _assert_canonical_untouched(canary, canonical_dir, names_before,
                                global_default, global_before)


def test_canonical_executor_state_path_semantics_unchanged(monkeypatch, tmp_path):
    """Non-worker executor: explicit path binds; env/default resolution preserved."""
    explicit = tmp_path / "explicit-state.json"
    monkeypatch.setenv("NEXUS_DNS_STATE", str(tmp_path / "env-state.json"))
    executor = ConnectionExecutor(dry_run=True, state_path=explicit)
    assert executor._dns_state_path == explicit
    executor._persist_dns_servers("region:sample", ("192.0.2.53",))
    assert json.loads(explicit.read_text(encoding="utf-8")) == {
        "region:sample": ["192.0.2.53"]}

    monkeypatch.delenv("NEXUS_DNS_STATE", raising=False)
    fallback = ConnectionExecutor(dry_run=True)
    assert fallback._dns_state_path == Path(tempfile.gettempdir()) / "nexus_dns_servers.json"