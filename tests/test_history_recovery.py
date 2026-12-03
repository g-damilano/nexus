"""Encrypted history repair, real private files and authenticated in-process API."""
import asyncio
import base64
import json
import os
import stat
from unittest.mock import patch

import pytest

from nexus.management.configuration import ConfigurationStore
from nexus.management.bootstrap import private_write
from nexus.management.history_recovery import HistoryRecovery
from nexus.management.service_control import ControlError
from tests.test_diagnostic_history import durable, diagnostic, request, snapshot, restored, status
from tests.test_management_service_control_http import Requests


@pytest.fixture
def repair(durable):
    d = durable
    d.recovery = HistoryRecovery(d.state, d.adapter.diagnostics, ConfigurationStore(d.state.config_path))
    return d


@pytest.mark.asyncio
async def test_encrypted_backup_preview_corrupt_repair_and_historical_projection(repair):
    d = repair
    d.result["status_code"] = 503
    await request(d)
    backup = d.recovery.backup()
    assert "north:alpha" not in json.dumps(backup)
    path = d.adapter.diagnostics._store.path
    corrupt = b'{"schema":999,"synthetic-private":"preserve these exact bytes"}'
    path.write_bytes(corrupt)
    pending = path.parent / ".history-synthetic-interrupted"
    private_write(pending, b"PRIVATE pending bytes", create_only=True)
    assert pending.read_bytes() == b"PRIVATE pending bytes"
    if os.name != "nt":
        assert stat.S_IMODE(pending.stat().st_mode) == 0o600
    canonical = {p: p.read_bytes() for p in (d.state.key_path, d.state.identity_path, d.state.config_path)}
    preview = d.recovery.preview(backup, "operator")
    assert preview["samples"] == 1 and preview["incidents"] == 1
    assert preview["preserved_files"] == 2 and preview["historical_only"]
    assert path.read_bytes() == corrupt  # Preview is not replacement.
    outcome = d.recovery.confirm(preview["preview_token"], "operator")
    assert outcome == dict(history_restored=True, preserved_evidence=True,
                           historical_only=True, runtime_applied=False)
    row = snapshot(d)
    assert row["availability"] == "unknown" and row["fresh_for_seconds"] == 0
    assert row["history"][0]["before_restart"]
    assert row["incidents"][0]["state"] == "coverage_lost"
    assert row["gaps"][-1]["reason"] == "history_restore"
    assert not pending.exists()
    archive = next(path.parent.glob("recovery-*.nxbak"))
    preserved = json.loads(d.recovery._evidence_cipher.decrypt(archive.read_bytes()))
    assert base64.b64decode(preserved["main"]) == corrupt
    assert base64.b64decode(preserved["pending"][0]["content"]) == b"PRIVATE pending bytes"
    assert b"PRIVATE" not in archive.read_bytes()
    assert all(p.read_bytes() == raw for p, raw in canonical.items())
    with pytest.raises(ControlError, match="preview_required"):
        d.recovery.confirm(preview["preview_token"], "operator")


@pytest.mark.asyncio
async def test_pending_history_permissions_follow_platform_contract(repair):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    path = d.adapter.diagnostics._store.path
    original = path.read_bytes()
    pending = path.parent / ".history-permission-counterexample"
    raw = b"PRIVATE pending bytes"
    private_write(pending, raw, create_only=True)
    if os.name != "nt":
        pending.chmod(0o644)
        assert stat.S_IMODE(pending.stat().st_mode) == 0o644
        with pytest.raises(ControlError, match="history_backup_rejected"):
            d.recovery.preview(backup, "operator")
        assert not list(path.parent.glob("recovery-*.nxbak"))
    else:
        # Windows uses the canonical private writer's DACL, not POSIX mode bits.
        preview = d.recovery.preview(backup, "operator")
        assert preview["preserved_files"] == 2 and preview["historical_only"]
    assert path.read_bytes() == original and pending.read_bytes() == raw


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", ["data", "pending", "config", "traffic", "session", "expiry"])
async def test_stale_or_wrong_context_cannot_confirm(repair, mutation):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    preview = d.recovery.preview(backup, "operator")
    session = "operator"
    if mutation == "data":
        d.recovery.store.path.write_bytes(b"changed private bytes")
    elif mutation == "pending":
        (d.recovery.store.directory / ".history-later").write_bytes(b"later")
    elif mutation == "config":
        d.state.config_path.write_text(d.state.config_path.read_text() + "\n")
    elif mutation == "traffic":
        await request(d)
    elif mutation == "session":
        session = "other"
    else:
        d.recovery.monotonic = lambda: 10**9
    before = d.recovery.store.path.read_bytes()
    with pytest.raises(ControlError):
        d.recovery.confirm(preview["preview_token"], session)
    assert d.recovery.store.path.read_bytes() == before
    assert not list(d.recovery.store.directory.glob("recovery-*.nxbak"))


@pytest.mark.asyncio
async def test_cancel_and_foreign_or_modified_backups_rejected(repair, tmp_path):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    preview = d.recovery.preview(backup, "operator")
    d.recovery.cancel()
    with pytest.raises(ControlError):
        d.recovery.confirm(preview["preview_token"], "operator")
    from nexus.management.bootstrap import prepare_state
    from nexus.management.server import Management
    other = Management(prepare_state(tmp_path / "other"), 8765)
    foreign = HistoryRecovery(other.state, other.diagnostics, other.store)
    with pytest.raises(ControlError, match="backup_rejected"):
        foreign.preview(backup, "operator")
    tampered = dict(backup, content=backup["content"][:-5] + "abcde")
    with pytest.raises(ControlError, match="backup_rejected"):
        d.recovery.preview(tampered, "operator")


@pytest.mark.asyncio
async def test_backup_does_not_export_corrupt_evidence_and_archive_cap_holds(repair):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    d.recovery.store.path.write_bytes(b"PRIVATE corrupt data")
    with pytest.raises(ControlError, match="backup_unavailable"):
        d.recovery.backup()
    for i in range(3):
        (d.recovery.store.directory / f"recovery-{i}.nxbak").write_bytes(b"private retained archive")
    with pytest.raises(ControlError, match="capacity"):
        d.recovery.preview(backup, "operator")
    assert d.recovery.store.path.read_bytes() == b"PRIVATE corrupt data"


@pytest.mark.asyncio
async def test_old_inflight_completion_is_fenced_by_restore_epoch(repair):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    entered, finish = asyncio.Event(), asyncio.Event()
    async def delayed(transaction):
        entered.set()
        await finish.wait()
        return d.result
    d.proxy.proxy_executor.execute_transaction.side_effect = delayed
    task = asyncio.create_task(request(d))
    await entered.wait()
    preview = d.recovery.preview(backup, "operator")
    d.recovery.confirm(preview["preview_token"], "operator")
    finish.set()
    assert await task is d.result
    assert snapshot(d)["availability"] == "unknown"
    assert len(snapshot(d)["history"]) == 1


@pytest.mark.asyncio
async def test_failed_replacement_keeps_original_and_preserved_archive(repair):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    d.recovery.store.path.write_bytes(b"PRIVATE original")
    preview = d.recovery.preview(backup, "operator")
    with patch("nexus.management.history_recovery.os.replace", side_effect=OSError("PRIVATE error")):
        with pytest.raises(ControlError, match="uncertain"):
            d.recovery.confirm(preview["preview_token"], "operator")
    assert d.recovery.store.path.read_bytes() == b"PRIVATE original"
    assert len(list(d.recovery.store.directory.glob("recovery-*.nxbak"))) == 1
    assert snapshot(d)["availability"] == "unknown"
    assert snapshot(d)["history_storage"] == "unavailable"


@pytest.mark.asyncio
async def test_restored_bytes_survive_new_authenticated_app_without_live_binding(repair):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    preview = d.recovery.preview(backup, "operator")
    d.recovery.confirm(preview["preview_token"], "operator")
    state, browser = restored(d)
    await browser.login(state)
    row = await status(browser)
    assert row["availability"] == "unknown"
    assert row["history"][0]["before_restart"]
    assert any(gap["reason"] == "history_restore" for gap in row["gaps"])


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["backup", "preview", "confirm", "cancel"])
async def test_history_routes_authenticate_before_parsing_or_mutating(tmp_path, path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    response = await browser.request("POST", f"/api/history/{path}", raw=b"not JSON")
    assert response.status == 401
    await browser.login(state)
    response = await browser.request("POST", f"/api/history/{path}", {}, headers={"X-Nexus-CSRF": "wrong"})
    assert response.status == 403
    assert not list((state.directory / "diagnostic-history").glob("recovery-*"))


@pytest.mark.asyncio
async def test_real_parser_oversize_duplicate_fields_and_unknown_fields(tmp_path):
    from nexus.management.bootstrap import prepare_state
    state = prepare_state(tmp_path)
    browser = Requests(state)
    await browser.login(state)
    assert (await browser.request("POST", "/api/history/preview", raw=b'{"backup":1,"backup":2}')).status == 400
    assert (await browser.request("POST", "/api/history/confirm", {"preview_token": "x", "path": "unsafe"})).status == 400
    assert (await browser.request("POST", "/api/history/preview",
        raw=b'{"backup":"' + b"x" * (HistoryRecovery.MAX_TRANSFER+1024) + b'"}')).status == 413


@pytest.mark.asyncio
async def test_repair_preparation_uses_one_wall_time_for_gap_and_snapshot(repair):
    d = repair
    await request(d)
    value = d.clock.wall
    def advancing_clock():
        nonlocal value
        value += 0.01
        return value
    d.adapter.diagnostics.clock = advancing_clock
    preview = d.recovery.preview(d.recovery.backup(), "operator")
    result = d.recovery.confirm(preview["preview_token"], "operator")
    assert result["history_restored"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["key", "identity"])
async def test_installation_identity_or_key_change_invalidates_repair(repair, field):
    d = repair
    await request(d)
    preview = d.recovery.preview(d.recovery.backup(), "operator")
    if field == "key":
        from cryptography.fernet import Fernet
        d.state.key_path.write_bytes(Fernet.generate_key() + b"\n")
    else:
        import uuid
        d.state.identity_path.write_text(str(uuid.uuid4()) + "\n")
    before = d.recovery.store.path.read_bytes()
    with pytest.raises(ControlError):
        d.recovery.confirm(preview["preview_token"], "operator")
    assert d.recovery.store.path.read_bytes() == before
    assert not list(d.recovery.store.directory.glob("recovery-*.nxbak"))
