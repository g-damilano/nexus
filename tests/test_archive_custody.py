"""Explicit authenticated archive export/ack/review/capacity recovery."""
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from nexus.management.archive_custody import ArchiveCustody
from nexus.management.service_control import ControlError
from tests.test_history_recovery import repair, durable, diagnostic, request


@pytest.fixture
def custody(repair):
    repair.custody = ArchiveCustody(repair.recovery)
    repair.recovery.archive_custody = repair.custody
    return repair


async def archives(d, count=3):
    await request(d)
    backup = d.recovery.backup()
    for _ in range(count):
        preview = d.recovery.preview(backup, "operator")
        d.recovery.confirm(preview["preview_token"], "operator")
    return backup


def reviewed(d, archive_id, session="operator"):
    exported = d.custody.export(archive_id, session)
    return d.custody.preview(exported["export_token"], session, True)


@pytest.mark.asyncio
async def test_full_capacity_export_ack_and_single_explicit_removal_unlock_repair(custody):
    d = custody
    backup = await archives(d)
    items = d.custody.inventory()["archives"]
    assert len(items) == 3
    with pytest.raises(ControlError, match="capacity"):
        d.recovery.preview(backup, "operator")
    selected = items[0]["archive_id"]
    original = {p: p.read_bytes() for p in d.recovery.store.directory.glob("recovery-*")}
    protected = {p: p.read_bytes() for p in (d.state.key_path, d.state.identity_path,
                                            d.state.config_path, d.recovery.store.path)}
    memory = json.dumps(d.adapter.diagnostics._export_records())
    epoch = d.adapter.diagnostics._epoch
    exported = d.custody.export(selected, "operator")
    assert "export_token" not in exported["download"]
    assert "north:alpha" not in json.dumps(exported["download"])
    raw = d.custody._path(selected).read_bytes()
    assert exported["download"]["content"].encode() == raw
    assert exported["download"]["sha256"] == items[0]["sha256"]
    # This is evidence ciphertext, not an importable history backup.
    with pytest.raises(ControlError):
        d.recovery.preview(exported["download"], "operator")
    preview = d.custody.preview(exported["export_token"], "operator", True)
    assert preview["downloaded_copy_verified"] is False
    assert all(p.read_bytes() == raw for p, raw in original.items())
    result = d.custody.confirm(preview["preview_token"], "operator")
    assert result["local_archive_removed"] and not result["history_changed"] and not result["runtime_applied"]
    assert not d.custody._path(selected).exists()
    assert all(p.read_bytes() == raw for p, raw in original.items() if p != d.custody._path(selected))
    assert all(p.read_bytes() == raw for p, raw in protected.items())
    assert json.dumps(d.adapter.diagnostics._export_records()) == memory
    assert d.adapter.diagnostics._epoch == epoch
    with pytest.raises(ControlError):
        d.custody.confirm(preview["preview_token"], "operator")
    assert d.recovery.preview(backup, "operator")["archive_slots_left"] == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("ack", [False, None, 1, "true"])
async def test_export_never_authorizes_deletion_without_literal_saved_copy_ack(custody, ack):
    d = custody
    await archives(d, 1)
    entry = d.custody.inventory()["archives"][0]
    value = d.custody.export(entry["archive_id"], "operator")
    with pytest.raises(ControlError, match="acknowledgement"):
        d.custody.preview(value["export_token"], "operator", ack)
    assert d.custody._path(entry["archive_id"]).exists()
    with pytest.raises(ControlError):
        d.custody.preview(value["export_token"], "operator", True)


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["session", "expiry", "replacement", "other", "key", "cancel"])
async def test_removal_preview_is_session_time_inventory_identity_and_installation_bound(custody, change):
    d = custody
    await archives(d, 2)
    items = d.custody.inventory()["archives"]
    selected = items[0]["archive_id"]
    preview = reviewed(d, selected)
    session = "operator"
    if change == "session":
        session = "other"
    elif change == "expiry":
        d.recovery.monotonic = lambda: 10**12
    elif change == "replacement":
        path = d.custody._path(selected)
        raw = path.read_bytes()
        path.rename(path.with_suffix(".retained"))
        path.write_bytes(raw)
    elif change == "other":
        d.custody._path(items[1]["archive_id"]).write_bytes(b"changed")
    elif change == "key":
        from cryptography.fernet import Fernet
        d.state.key_path.write_bytes(Fernet.generate_key())
    else:
        d.recovery.cancel()
    before = d.custody._path(selected).read_bytes()
    with pytest.raises(ControlError):
        d.custody.confirm(preview["preview_token"], session)
    assert d.custody._path(selected).read_bytes() == before


@pytest.mark.asyncio
@pytest.mark.parametrize("archive_id", ["../history", "", "A"*32, "0"*31, "x"*1000])
async def test_caller_cannot_select_arbitrary_paths(custody, archive_id):
    d = custody
    await archives(d, 1)
    with pytest.raises(ControlError):
        d.custody.export(archive_id, "operator")
    assert len(d.custody.inventory()["archives"]) == 1


@pytest.mark.asyncio
async def test_sync_failure_reports_uncertain_and_never_retries_removal(custody):
    d = custody
    await archives(d, 1)
    selected = d.custody.inventory()["archives"][0]["archive_id"]
    preview = reviewed(d, selected)
    with patch("nexus.management.archive_custody._sync", side_effect=OSError("private error")):
        with pytest.raises(ControlError, match="uncertain"):
            d.custody.confirm(preview["preview_token"], "operator")
    assert not d.custody._path(selected).exists()
    with pytest.raises(ControlError, match="required"):
        d.custody.confirm(preview["preview_token"], "operator")
    assert d.custody.inventory()["archives"] == []


@pytest.mark.asyncio
async def test_replacement_during_cipher_authentication_is_not_deleted(custody):
    d = custody
    await archives(d, 1)
    selected = d.custody.inventory()["archives"][0]["archive_id"]
    preview = reviewed(d, selected)
    path = d.custody._path(selected)
    raw = path.read_bytes()
    decrypt = d.recovery._evidence_cipher.decrypt
    def replace_while_authenticating(value):
        result = decrypt(value)
        path.rename(path.with_suffix(".retained"))
        path.write_bytes(raw)
        return result
    with patch.object(d.recovery, "_evidence_cipher", SimpleNamespace(decrypt=replace_while_authenticating)):
        with pytest.raises(ControlError):
            d.custody.confirm(preview["preview_token"], "operator")
    assert path.read_bytes() == raw


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["list", "export", "preview", "confirm"])
async def test_fixed_custody_routes_enforce_auth_before_parsing(tmp_path, operation):
    from nexus.management.bootstrap import prepare_state
    from tests.test_management_service_control_http import Requests
    state = prepare_state(tmp_path)
    client = Requests(state)
    path = "/api/history/archives/" + operation
    assert (await client.request("POST", path, raw=b"not json")).status == 401
    await client.login(state)
    assert (await client.request("POST", path, {}, headers={"X-Nexus-CSRF": "wrong"})).status == 403
    assert (await client.request("POST", path, {"path": "../private"})).status == 400
    assert (await client.request("POST", path, raw=b"x" * (17*1024))).status == 413
