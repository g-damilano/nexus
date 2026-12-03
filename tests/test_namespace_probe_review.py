"""Independent Round13 counterexamples; all OS/network operations are replaced."""
import asyncio
import struct
import time
from types import SimpleNamespace

import pytest

from nexus.management import namespace_probe as probe
from nexus.management import namespace_worker as worker
from nexus.management.qualification import ProbeTarget
from nexus.management.service_control import ServiceIntent


def target():
    intent = ServiceIntent("service", "configuration", 1, 8080, ("endpoint",), "*")
    return ProbeTarget(intent, "endpoint", "approved", "account", "environment", 100.0)


def driver(tmp_path, **kwargs):
    return probe.LinuxNamespaceProbe(
        "nexus-probe-review", tmp_path,
        probe.ProbeDestination("192.0.2.53", "example.test", "192.0.2.80"),
        **kwargs,
    )


def test_spawn_uses_refreshed_not_superseded_permit(monkeypatch, tmp_path):
    """A shorter renewed authority must replace the initially granted expiry."""
    async def exercise():
        item = target()
        permits = [
            probe.NamespacePermit(item, (1, 2), 300.0, True),
            probe.NamespacePermit(item, (1, 2), 101.0, True),
        ]
        calls = iter(permits)
        adapter = driver(tmp_path, authorization_provider=lambda _: next(calls), clock=lambda: 100.0)
        monkeypatch.setattr(adapter, "_namespace_identity", lambda: (1, 2))
        captured = []

        async def prepare(_session):
            pass

        async def start(_session, _credentials, permit):
            captured.append(permit)

        monkeypatch.setattr(probe._NamespaceSession, "prepare", prepare)
        monkeypatch.setattr(probe._NamespaceSession, "start", start)
        await adapter.open(item, ("synthetic-user", "synthetic-password"))
        assert captured == [permits[1]]

    asyncio.run(exercise())


def test_cleanup_rejects_residual_ipv6_route(monkeypatch, tmp_path):
    """Model ip's default IPv4 family: an IPv6-only leak is otherwise invisible."""
    async def exercise():
        adapter = driver(tmp_path)
        item = target()
        session = probe._NamespaceSession(adapter, item, (1, 2))
        adapter._target, adapter._session = item, session
        monkeypatch.setattr(adapter, "_namespace_identity", lambda: (1, 2))
        changed = False
        inspected = []

        async def command(*args):
            inspected.append(args)
            if args[:2] == ("netns", "pids"):
                return b""
            if "-6" in args and "route" in args:
                return b'[{"dst":"2001:db8::/32","dev":"eth0"}]' if changed else b"[]"
            return b"[]"

        monkeypatch.setattr(adapter, "_command", command)
        session.baseline = await adapter._snapshot()
        changed = True
        session.process = SimpleNamespace(returncode=0)
        session.spawn = asyncio.get_running_loop().create_future()
        session.spawn.set_result(session.process)
        receipt = await session.close()
        assert receipt.complete is False, f"Residual IPv6 route missed; inspected {inspected}"

    asyncio.run(exercise())


def test_dns_rejects_truncated_declared_answer_section():
    """One matching RR must not validate a packet claiming a missing second RR."""
    name = b"\x07example\x04test\0"
    question = name + b"\0\1\0\1"
    answer = b"\xc0\x0c" + struct.pack("!HHIH", 1, 1, 60, 4) + b"\xc0\0\x02\x50"
    packet = struct.pack("!6H", 123, 0x8180, 1, 2, 0, 0) + question + answer
    assert worker._dns_answer(packet, 123, "example.test", "192.0.2.80") is False


def test_profile_changed_after_inspection_is_not_consumed(monkeypatch, tmp_path):
    """Replace originals after real private-bundle validation, before connect."""
    from nexus.executors import connection_executor
    from nexus.utilities.profile_inventory import ProfileInventory

    endpoint, record, approved, dependency, request = profile_request(tmp_path)
    consumed, private_paths, replaced = [], [], []
    inspect = ProfileInventory.inspect

    def inspect_then_replace(inventory, selected):
        result = inspect(inventory, selected)
        if selected.ovpn_path != endpoint.ovpn_path:
            assert result.status == "static_valid"
            assert result.evidence_sha256 == record.evidence_sha256
            endpoint.ovpn_path.write_text(
                "client\nscript-security 2\nup unexpected-command\n", encoding="utf-8")
            dependency.write_bytes(b"UNAPPROVED REPLACEMENT KEY")
            replaced.append(True)
        return result

    class Executor:
        def __init__(self, **kwargs):
            pass

        async def connect(self, selected):
            assert replaced == [True]
            assert selected.ovpn_path != endpoint.ovpn_path
            consumed.append((selected.ovpn_path.read_bytes(),
                             (selected.ovpn_path.parent / "material/client.key").read_bytes()))
            private_paths.append(selected.ovpn_path)
            raise RuntimeError("offline-stop-before-any-process")

        async def shutdown(self):
            pass

    monkeypatch.setattr(ProfileInventory, "inspect", inspect_then_replace)
    monkeypatch.setattr(connection_executor, "ConnectionExecutor", Executor)
    monkeypatch.setattr(worker, "_isolated", lambda _: True)
    with pytest.raises(RuntimeError, match="offline-stop"):
        asyncio.run(worker._run(request, lambda _: None))
    assert consumed == [(approved, b"SYNTHETIC PRIVATE KEY")]
    assert all(not path.exists() for path in private_paths)


def profile_request(tmp_path):
    """Use actual registry dataclasses and inventory hashes, not invented proof."""
    from nexus.utilities.profile_inventory import ProfileInventory
    from nexus.utilities.vpn_registry import VPNRegistry

    root = tmp_path / "profiles"
    region = root / "Unclassified"
    material = region / "material"
    material.mkdir(parents=True)
    (material / "ca.pem").write_bytes(b"SYNTHETIC CA")
    (material / "client.pem").write_bytes(b"SYNTHETIC CERTIFICATE")
    dependency = material / "client.key"
    dependency.write_bytes(b"SYNTHETIC PRIVATE KEY")
    approved = (b"client\ndev tun\nproto udp\nremote vpn.example.invalid 1194\n"
                b"ca material/ca.pem\ncert material/client.pem\n"
                b"key material/client.key\nauth-user-pass\n")
    profile = region / "endpoint.ovpn"
    profile.write_bytes(approved)
    registry = VPNRegistry(regions_dir=root, dry_run=True)
    endpoint, = registry.get_endpoints("*", ordered=False)
    record = ProfileInventory(registry, allow_managed_auth=True).inspect(endpoint)
    assert record.status == "static_valid"
    assert len(record.dependencies) == 3
    request = {
        "namespace_identity": [1, 2], "expires_at": time.time() + 60,
        "destination": vars(driver(tmp_path).destination),
        "profiles_path": str(root), "endpoint_id": endpoint.endpoint_id,
        "profile_fingerprint": record.evidence_sha256,
        "credentials": ["synthetic-user", "synthetic-password"],
        "nonce": "synthetic-nonce",
    }
    return endpoint, record, approved, dependency, request


@pytest.mark.parametrize("change", ["profile", "dependency"])
def test_precopy_hash_mutation_rejected_before_executor(monkeypatch, tmp_path, change):
    from nexus.executors import connection_executor

    endpoint, _record, _approved, dependency, request = profile_request(tmp_path)
    freeze = worker._freeze_profile
    constructed = []

    def mutate_then_freeze(*args):
        path = endpoint.ovpn_path if change == "profile" else dependency
        path.write_bytes(b"UNAPPROVED REPLACEMENT")
        return freeze(*args)

    class Executor:
        def __init__(self, **kwargs):
            constructed.append(True)
            raise AssertionError("Executor must not receive changed source")

    monkeypatch.setattr(worker, "_freeze_profile", mutate_then_freeze)
    monkeypatch.setattr(worker, "_isolated", lambda _: True)
    monkeypatch.setattr(connection_executor, "ConnectionExecutor", Executor)
    with pytest.raises(ValueError, match="probe_profile_changed"):
        asyncio.run(worker._run(request, lambda _: None))
    assert constructed == []


def test_worker_connect_cancellation_shuts_down_and_removes_private_bundle(monkeypatch, tmp_path):
    from nexus.executors import connection_executor

    _endpoint, _record, _approved, _dependency, request = profile_request(tmp_path)
    private_paths, calls, replies = [], [], []

    async def exercise():
        entered = asyncio.Event()

        class Executor:
            def __init__(self, **kwargs):
                pass

            async def connect(self, selected):
                private_paths.append(selected.ovpn_path)
                entered.set()
                await asyncio.Future()

            async def shutdown(self):
                calls.append("shutdown")

        monkeypatch.setattr(connection_executor, "ConnectionExecutor", Executor)
        monkeypatch.setattr(worker, "_isolated", lambda _: True)
        task = asyncio.create_task(worker._run(request, replies.append))
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(exercise())
    assert calls == ["shutdown"]
    assert replies == []
    assert len(private_paths) == 1 and not private_paths[0].exists()
