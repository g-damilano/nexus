"""Independent Round 20 offline custody counterexamples; never a listening server."""
from copy import deepcopy
import hashlib
import json
import os
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet

from nexus.management.archive_custody import ArchiveCustody
from nexus.management.bootstrap import private_write
from nexus.management.service_control import ControlError
from tests.test_history_recovery_review import recovery_case


@pytest.fixture
def custody_case(recovery_case):
    c = recovery_case
    backup = c.recovery.backup()
    private_write(c.store.path, b"PRIVATE CORRUPT ORIGINAL")
    token = c.recovery.preview(backup, "operator")["preview_token"]
    c.recovery.confirm(token, "operator")
    c.custody = ArchiveCustody(c.recovery)
    c.recovery.archive_custody = c.custody
    c.archive, = c.store.directory.glob("recovery-*.nxbak")
    c.archive_id = c.archive.name.removeprefix("recovery-").removesuffix(".nxbak")
    c.raw = c.archive.read_bytes()
    c.canonical = {p: p.read_bytes() for p in
        (c.state.config_path, c.state.identity_path, c.state.key_path, c.store.path)}
    return c


def exported(c):
    return c.custody.export(c.archive_id, "operator")["export_token"]


def reviewed(c):
    return c.custody.preview(exported(c), "operator", True)["preview_token"]


def unchanged(c):
    assert c.archive.read_bytes() == c.raw
    assert all(p.read_bytes() == raw for p, raw in c.canonical.items())


def test_review_export_exact_ciphertext_no_raw_evidence_or_restore_authority(custody_case):
    c = custody_case
    metadata = c.custody.inventory()
    item, = metadata["archives"]
    assert item["sha256"] == hashlib.sha256(c.raw).hexdigest()
    assert item["bytes"] == len(c.raw)
    assert not metadata["automatic_deletion"] and metadata["capacity"] == 3
    assert "content" not in json.dumps(metadata) and "PRIVATE" not in json.dumps(metadata)
    value = c.custody.export(c.archive_id, "operator")
    download = value["download"]
    assert download["content"].encode("ascii") == c.raw
    assert download["kind"] == "encrypted-preserved-evidence"
    assert "export_token" not in download and "PRIVATE" not in json.dumps(value)
    assert c.recovery._evidence_cipher.decrypt(c.raw)
    with pytest.raises(ControlError, match="history_backup_rejected"):
        c.recovery.preview(download, "operator")
    # Even stripping the export wrapper does not make evidence a history backup.
    with pytest.raises(ControlError, match="history_backup_rejected"):
        c.recovery.preview(dict(format=1, content=download["content"]), "operator")
    unchanged(c)


@pytest.mark.parametrize("ack", [False, None, 1, "true", [], {}])
def test_review_saved_copy_requires_literal_true_and_failed_attempt_consumes_capability(custody_case, ack):
    c = custody_case
    token = exported(c)
    with pytest.raises(ControlError, match="archive_saved_copy_acknowledgement_required"):
        c.custody.preview(token, "operator", ack)
    with pytest.raises(ControlError, match="archive_review_required"):
        c.custody.preview(token, "operator", True)
    unchanged(c)


@pytest.mark.parametrize("phase", ["export", "remove"])
@pytest.mark.parametrize("change", ["session", "wrong_token", "expiry", "rollback", "nan", "cancel"])
def test_review_session_time_and_cancellation_bound_single_use(custody_case, phase, change):
    c = custody_case
    token = exported(c) if phase == "export" else reviewed(c)
    session = "operator"
    if change == "session":
        session = "different-session"
    elif change == "wrong_token":
        token = "wrong"
    elif change == "expiry":
        c.clock.tick += 300 if phase == "export" else 60
    elif change == "rollback":
        c.clock.tick -= 1
    elif change == "nan":
        c.clock.tick = float("nan")
    else:
        c.recovery.cancel()
    action = lambda: (c.custody.preview(token, session, True) if phase == "export"
                      else c.custody.confirm(token, session))
    with pytest.raises(ControlError):
        action()
    assert c.custody._plan is None
    unchanged(c)


@pytest.mark.parametrize("phase", ["export", "remove"])
@pytest.mark.parametrize("change", ["selected_bytes", "selected_inode", "new_archive", "peer_bytes",
                                  "peer_inode", "removed_peer", "key", "identity"])
def test_review_stale_all_archive_inventory_and_installation_hold(custody_case, phase, change):
    c = custody_case
    peer = c.store.directory / ("recovery-" + "1" * 32 + ".nxbak")
    private_write(peer, c.raw, create_only=True)
    token = exported(c) if phase == "export" else reviewed(c)
    if change in {"selected_bytes", "peer_bytes"}:
        target = c.archive if change == "selected_bytes" else peer
        private_write(target, b"newer PRIVATE bytes")
    elif change in {"selected_inode", "peer_inode"}:
        target = c.archive if change == "selected_inode" else peer
        replacement = c.store.directory / "review-new-inode"
        private_write(replacement, target.read_bytes(), create_only=True)
        previous = target.stat().st_ino
        os.replace(replacement, target)
        assert target.stat().st_ino != previous
    elif change == "new_archive":
        private_write(c.store.directory / ("recovery-" + "2" * 32 + ".nxbak"), c.raw)
    elif change == "removed_peer":
        peer.unlink()
    elif change == "key":
        private_write(c.state.key_path, Fernet.generate_key() + b"\n")
    else:
        private_write(c.state.identity_path, b"22222222-2222-4222-8222-222222222222\n")
    before = {p.name: p.read_bytes() for p in c.store.directory.iterdir() if p.is_file()}
    with pytest.raises(ControlError):
        if phase == "export":
            c.custody.preview(token, "operator", True)
        else:
            c.custody.confirm(token, "operator")
    after = {p.name: p.read_bytes() for p in c.store.directory.iterdir() if p.is_file()}
    assert before == after
    assert c.custody._plan is None


@pytest.mark.parametrize("archive_id", ["../history.json", "0" * 31, "0" * 33,
                                     "A" * 32, "0" * 32 + "/../x", None, 1, {}, ""])
def test_review_fixed_id_path_bounds(custody_case, archive_id):
    c = custody_case
    with pytest.raises(ControlError, match="archive_id_rejected"):
        c.custody.export(archive_id, "operator")
    unchanged(c)


@pytest.mark.parametrize("damage", ["malformed_name", "oversized", "hardlink", "tamper",
                                  "backup_domain", "foreign_cipher", "unknown_kind", "over_capacity"])
def test_review_unknown_unsafe_archive_is_never_deleted_or_plaintext_exported(custody_case, damage):
    c = custody_case
    if damage == "malformed_name":
        private_write(c.store.directory / "recovery-not-an-id.nxbak", c.raw)
    elif damage == "oversized":
        private_write(c.archive, b"x" * (c.recovery.MAX_EVIDENCE_BYTES + 1))
    elif damage == "hardlink":
        original = c.store.directory / "review-original"
        c.archive.rename(original)
        try:
            os.link(original, c.archive)
        except OSError:
            pytest.skip("Hardlinks unavailable")
    elif damage == "tamper":
        private_write(c.archive, b"X" + c.raw[1:])
    elif damage == "backup_domain":
        private_write(c.archive, c.recovery._backup_cipher.encrypt(b"PRIVATE payload"))
    elif damage == "foreign_cipher":
        private_write(c.archive, Fernet(Fernet.generate_key()).encrypt(b"PRIVATE payload"))
    elif damage == "unknown_kind":
        private_write(c.archive, c.recovery._evidence_cipher.encrypt(
            json.dumps(dict(schema=1, kind="future-evidence", instance=c.store.identity,
                            saved_at=c.clock.wall)).encode()))
    else:
        for n in range(3):
            private_write(c.store.directory / ("recovery-" + str(n) * 32 + ".nxbak"), c.raw)
    before = {p.name: p.read_bytes() for p in c.store.directory.iterdir() if p.is_file()}
    with pytest.raises(ControlError):
        c.custody.inventory()
    with pytest.raises(ControlError) as error:
        c.custody.export(c.archive_id, "operator")
    assert "PRIVATE" not in str(error.value) and not c.custody._plan
    assert before == {p.name: p.read_bytes() for p in c.store.directory.iterdir() if p.is_file()}


def test_review_explicit_capacity_recovery_removes_one_only_and_never_claims_copy_verified(custody_case):
    c = custody_case
    for n in range(2):
        private_write(c.store.directory / ("recovery-" + str(n) * 32 + ".nxbak"), c.raw)
    assert len(c.custody.inventory()["archives"]) == 3
    before = {p: p.read_bytes() for p in c.store.directory.glob("recovery-*.nxbak")}
    memory = deepcopy(c.diagnostics._export_records())
    preview = c.custody.preview(exported(c), "operator", True)
    assert preview["downloaded_copy_verified"] is False
    assert preview["removes_local_copy"] and not preview["runtime_applied"]
    assert all(p.read_bytes() == raw for p, raw in before.items())
    result = c.custody.confirm(preview["preview_token"], "operator")
    assert result["local_archive_removed"] and result["history_changed"] is False
    assert not result["runtime_applied"] and not c.archive.exists()
    assert all(p.read_bytes() == raw for p, raw in before.items() if p != c.archive)
    assert len(c.custody.inventory()["archives"]) == 2
    assert all(p.read_bytes() == raw for p, raw in c.canonical.items())
    assert c.diagnostics._export_records() == memory
    with pytest.raises(ControlError, match="archive_review_required"):
        c.custody.confirm(preview["preview_token"], "operator")


@pytest.mark.parametrize("failure", ["unlink", "sync"])
def test_review_uncertain_removal_has_no_retry_or_collateral_deletion(custody_case, monkeypatch, failure):
    c = custody_case
    import nexus.management.archive_custody as module
    token = reviewed(c)
    if failure == "sync":
        monkeypatch.setattr(module, "_sync",
            lambda *args: (_ for _ in ()).throw(OSError("PRIVATE synthetic failure")))
    else:
        unlink = type(c.archive).unlink
        def fail_selected(path, *args, **kwargs):
            if path == c.archive:
                raise OSError("PRIVATE synthetic failure")
            return unlink(path, *args, **kwargs)
        monkeypatch.setattr(type(c.archive), "unlink", fail_selected)
    with pytest.raises(ControlError, match="archive_removal_uncertain_refresh_required"):
        c.custody.confirm(token, "operator")
    assert c.archive.exists() is (failure == "unlink")
    assert c.custody._plan is None
    assert all(p.read_bytes() == raw for p, raw in c.canonical.items())
    with pytest.raises(ControlError, match="archive_review_required"):
        c.custody.confirm(token, "operator")


def test_review_replaced_inode_during_authentication_is_not_deleted(custody_case, monkeypatch):
    """Counterexample: authentication happens after the current identity check."""
    c = custody_case
    token = reviewed(c)
    decrypt = c.recovery._evidence_cipher.decrypt
    old_inode = c.archive.stat().st_ino
    def replace_while_authenticating(raw, *args, **kwargs):
        result = decrypt(raw, *args, **kwargs)
        replacement = c.store.directory / "review-replacement"
        private_write(replacement, raw, create_only=True)
        os.replace(replacement, c.archive)
        assert c.archive.stat().st_ino != old_inode
        return result
    monkeypatch.setattr(c.recovery, "_evidence_cipher",
                        SimpleNamespace(decrypt=replace_while_authenticating))
    try:
        c.custody.confirm(token, "operator")
    except ControlError:
        pass
    assert c.archive.exists(), "Confirmation deleted a post-check replacement inode"
    assert c.archive.read_bytes() == c.raw


@pytest.mark.parametrize("installation_file", ["key", "identity"])
def test_review_installation_change_during_authentication_blocks_delete(custody_case, monkeypatch, installation_file):
    c = custody_case
    token = reviewed(c)
    decrypt = c.recovery._evidence_cipher.decrypt
    def change_installation_while_authenticating(raw, *args, **kwargs):
        value = decrypt(raw, *args, **kwargs)
        if installation_file == "key":
            private_write(c.state.key_path, Fernet.generate_key() + b"\n")
        else:
            private_write(c.state.identity_path, b"33333333-3333-4333-8333-333333333333\n")
        return value
    monkeypatch.setattr(c.recovery, "_evidence_cipher",
                        SimpleNamespace(decrypt=change_installation_while_authenticating))
    with pytest.raises(ControlError):
        c.custody.confirm(token, "operator")
    assert c.archive.read_bytes() == c.raw


@pytest.mark.parametrize("wrong_phase", ["export_as_confirm", "remove_as_export"])
def test_review_phase_capabilities_not_interchangeable(custody_case, wrong_phase):
    c = custody_case
    if wrong_phase == "export_as_confirm":
        token = exported(c)
        action = lambda: c.custody.confirm(token, "operator")
    else:
        token = reviewed(c)
        action = lambda: c.custody.preview(token, "operator", True)
    with pytest.raises(ControlError, match="archive_review_required"):
        action()
    assert c.custody._plan is None
    unchanged(c)
