"""Independent round-16 counterexamples: offline files and mocked lifecycle only."""
from __future__ import annotations

import asyncio
import io
import struct
from types import SimpleNamespace
from unittest.mock import AsyncMock
import zipfile

import pytest

from nexus.management import probe_service as service
from nexus.management import service_packaging as packaging
from tests.test_service_packaging import synthetic_wheel


def wheel(*, metadata=True, corrupt_code=False, suffix=""):
    """Synthetic archive, never installed/imported/executed."""
    buffer = io.BytesIO()
    if metadata:
        buffer.write(synthetic_wheel(suffix))
    else:
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
            for name in ("probe_service", "probe_supervisor", "probe_custody"):
                archive.writestr(f"nexus/management/{name}.py", f"# fixture {suffix}\n")
            for name in packaging.ASSET_NAMES:
                archive.writestr(
                    "nexus/management/service_assets/" + name,
                    (packaging.ASSETS / name).read_bytes(),
                )
    raw = bytearray(buffer.getvalue())
    if corrupt_code:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            member = archive.getinfo("nexus/management/probe_service.py")
            offset = member.header_offset
            name_size, extra_size = struct.unpack_from("<HH", raw, offset + 26)
            raw[offset + 30 + name_size + extra_size] ^= 1
        # Prove that this fixture has a bad executable-member CRC, not a bad asset.
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            assert archive.testzip() == "nexus/management/probe_service.py"
    return bytes(raw)


def test_review_rejects_crc_corruption_in_executable_member(tmp_path):
    workspace = packaging.create_workspace(tmp_path / "candidate")
    with pytest.raises(packaging.PackagingError):
        packaging.stage_release(workspace, wheel(corrupt_code=True), source_commit="a" * 40)


def test_review_rejects_zip_without_wheel_metadata(tmp_path):
    workspace = packaging.create_workspace(tmp_path / "candidate")
    with pytest.raises(packaging.PackagingError):
        packaging.stage_release(workspace, wheel(metadata=False), source_commit="a" * 40)


def test_review_candidate_rollback_cas_preserves_sibling_custody(tmp_path):
    custody = tmp_path / "persistent"
    custody.mkdir()
    sentinel = b"opaque configuration / key / custody fixture"
    (custody / "state").write_bytes(sentinel)
    workspace = packaging.create_workspace(tmp_path / "candidate")
    first = packaging.stage_release(workspace, wheel(suffix="one"), source_commit="a" * 40)
    second = packaging.stage_release(workspace, wheel(suffix="two"), source_commit="b" * 40)
    selected = packaging.select_release(workspace, first["release"], expected_revision=0)
    assert selected["applied"] is False
    selected = packaging.select_release(workspace, second["release"], expected_revision=1)
    assert selected["previous"] == first["release"]
    before = (workspace / "selection.json").read_bytes()
    with pytest.raises(packaging.PackagingError, match="selection_changed"):
        packaging.select_release(workspace, first["release"], expected_revision=1)
    assert (workspace / "selection.json").read_bytes() == before
    selected = packaging.select_release(workspace, first["release"], expected_revision=2)
    assert selected["revision"] == 3
    assert selected["previous"] == second["release"]
    assert selected["applied"] is False
    assert (custody / "state").read_bytes() == sentinel


def lifecycle(monkeypatch):
    """Mock privilege, activation and supervisor; no Linux operations occur."""
    listener = SimpleNamespace(close=lambda: None)
    owner = SimpleNamespace(
        _active=True,
        prepare=AsyncMock(return_value={"state": "ready"}),
        serve=AsyncMock(),
        shutdown=AsyncMock(return_value={"state": "cleanup_required"}),
    )
    monkeypatch.setattr(service.sys, "platform", "linux")
    monkeypatch.setattr(service.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(service, "activation_socket", lambda: listener)
    monkeypatch.setattr(service, "build_supervisor", lambda source: owner)
    source = SimpleNamespace(current=lambda: object())
    return source, owner


@pytest.mark.asyncio
async def test_review_shutdown_has_one_total_budget(monkeypatch):
    stop = asyncio.Event()
    stop.set()
    source, owner = lifecycle(monkeypatch)
    assert await service.run_service(source, stop=stop) == 75
    # A timeout must not restart the entire wait in finally: the unit's
    # TimeoutStopSec is 135s, while two calls can wait 240s.
    assert owner.shutdown.await_count == 1


@pytest.mark.asyncio
async def test_review_signal_drain_installed_before_admission(monkeypatch):
    source, owner = lifecycle(monkeypatch)
    events = []
    fake_loop = SimpleNamespace(
        add_signal_handler=lambda *args: events.append("signal"),
        remove_signal_handler=lambda *args: events.append("remove"),
    )
    monkeypatch.setattr(service.asyncio, "get_running_loop", lambda: fake_loop)

    class Stop:
        def set(self):
            pass

        async def wait(self):
            pass

        def is_set(self):
            return False

    monkeypatch.setattr(service.asyncio, "Event", Stop)

    async def serve(*args):
        events.append("serve")

    owner.serve.side_effect = serve
    await service.run_service(source)
    assert events.index("signal") < events.index("serve")
    assert events.count("remove") == 2


def test_review_invalid_activation_does_not_mutate_original_fd(monkeypatch):
    effects = []
    monkeypatch.setattr(service.os, "getpid", lambda: 123)
    monkeypatch.setattr(service.os, "dup", lambda fd: 303)
    monkeypatch.setattr(service.os, "set_inheritable", lambda fd, value: effects.append((fd, value)))
    monkeypatch.setattr(service.os, "close", lambda fd: effects.append(("close", fd)))
    monkeypatch.setattr(service.socket, "AF_UNIX", 9999, raising=False)
    invalid = SimpleNamespace(
        family=service.socket.AF_INET, type=service.socket.SOCK_STREAM,
        close=lambda: effects.append(("close", 303)),
    )
    monkeypatch.setattr(service.socket, "socket", lambda **kw: invalid)
    from nexus.management import probe_socket
    monkeypatch.setattr(probe_socket, "_protected_socket_path", lambda path: None)
    environ = {"LISTEN_PID": "123", "LISTEN_FDS": "1", "LISTEN_FDNAMES": "nexus-probe"}
    with pytest.raises(service.ServiceError):
        service.activation_socket(environ)
    assert effects.count(("close", 303)) == 1
    assert (3, False) not in effects
    assert environ["LISTEN_FDS"] == "1"


@pytest.mark.asyncio
async def test_review_shutdown_exception_closes_listener_without_retry(monkeypatch):
    source, owner = lifecycle(monkeypatch)
    closed = []
    listener = SimpleNamespace(close=lambda: closed.append(True))
    monkeypatch.setattr(service, "activation_socket", lambda: listener)
    owner.shutdown.side_effect = RuntimeError("synthetic shutdown failure")
    stop = asyncio.Event()
    stop.set()
    with pytest.raises(RuntimeError, match="synthetic shutdown failure"):
        await service.run_service(source, stop=stop)
    assert owner.shutdown.await_count == 1
    assert closed == [True]
    owner.serve.assert_not_awaited()
