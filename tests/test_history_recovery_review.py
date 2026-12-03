"""Round 19 independent offline review; no listener, network, process or VPN.

Production-byte snapshot and manifest were captured before these counterexamples
under private Temp/opencode/round19-independent-review-bc343964.
"""
from copy import deepcopy
import json
import os
from types import SimpleNamespace

import pytest
from cryptography.fernet import InvalidToken

from nexus.management.bootstrap import prepare_state, private_write
from nexus.management.configuration import ConfigurationStore
from nexus.management.diagnostic_history import DiagnosticHistoryStore
from nexus.management.diagnostics import ServiceDiagnostics
from nexus.management.history_recovery import HistoryRecovery
from nexus.management.service_control import ControlError, ServiceIntent


@pytest.fixture
def recovery_case(tmp_path):
    state = prepare_state(tmp_path / "instance")
    clock = SimpleNamespace(wall=1_000_000.0, tick=100.0)
    store = DiagnosticHistoryStore(state, clock=lambda: clock.wall)
    store.load()
    row = dict(service_id="retained", history=[dict(sequence=1,
        observed_at=clock.wall - 10, availability="degraded", desired_revision=1,
        configuration_revision="a" * 64, evidence="passive_runtime_request",
        generation="b" * 64, epoch="c" * 32)], incidents=[dict(
        incident_id=1, started_at=clock.wall - 10, last_observed_at=clock.wall - 10,
        resolved_at=None, state="open", reason="request_failed_or_upstream_error",
        generation="b" * 64, epoch="c" * 32)], gaps=[],
        history_truncated=False, incidents_truncated=False, gaps_truncated=False)
    store.save([row])
    diagnostics = ServiceDiagnostics(None, clock=lambda: clock.wall,
                                     monotonic=lambda: clock.tick)
    diagnostics.attach_store(store)
    configuration = ConfigurationStore(state.config_path)
    recovery = HistoryRecovery(state, diagnostics, configuration,
                               monotonic=lambda: clock.tick)
    return SimpleNamespace(state=state, clock=clock, store=store, row=row,
        diagnostics=diagnostics, configuration=configuration, recovery=recovery)


def reviewed(case):
    return case.recovery.preview(case.recovery.backup(), "session-one")["preview_token"]


@pytest.mark.parametrize("change", [
    "main_bytes", "main_inode", "pending", "archive", "memory", "epoch", "configuration",
])
def test_review_stale_context_never_overwrites_or_creates_evidence(recovery_case, change):
    c = recovery_case
    token = reviewed(c)
    if change == "main_bytes":
        private_write(c.store.path, b"corrupt newer private evidence")
    elif change == "main_inode":
        replacement = c.store.directory / "review-replacement"
        private_write(replacement, c.store.path.read_bytes())
        os.replace(replacement, c.store.path)
    elif change == "pending":
        private_write(c.store.directory / ".history-later", b"pending later evidence")
    elif change == "archive":
        private_write(c.store.directory / "recovery-later.nxbak", b"later evidence")
    elif change == "memory":
        c.diagnostics._records["retained"]["history"][0]["sequence"] += 1
    elif change == "epoch":
        c.diagnostics._epoch = "d" * 32
    else:
        document = json.loads(c.state.config_path.read_bytes())
        document["host"] = "localhost"
        private_write(c.state.config_path, json.dumps(document).encode())
    before = c.store.path.read_bytes()
    archives = list(c.store.directory.glob("recovery-*.nxbak"))
    with pytest.raises(ControlError, match="history_preview_changed"):
        c.recovery.confirm(token, "session-one")
    assert c.store.path.read_bytes() == before
    assert list(c.store.directory.glob("recovery-*.nxbak")) == archives
    with pytest.raises(ControlError, match="history_preview_required"):
        c.recovery.confirm(token, "session-one")


@pytest.mark.parametrize("change", ["wrong_session", "expiry", "rollback", "retention", "cancel"])
def test_review_session_time_and_retention_are_bound(recovery_case, change):
    c = recovery_case
    token = reviewed(c)
    session = "session-one"
    if change == "wrong_session":
        session = "session-two"
    elif change == "expiry":
        c.clock.tick += 60
    elif change == "rollback":
        c.clock.tick -= 1
    elif change == "retention":
        c.clock.wall += c.store.RETENTION_SECONDS
    else:
        c.recovery.cancel()
    before = c.store.path.read_bytes()
    with pytest.raises(ControlError):
        c.recovery.confirm(token, session)
    assert c.store.path.read_bytes() == before
    assert not list(c.store.directory.glob("recovery-*.nxbak"))
    with pytest.raises(ControlError, match="history_preview_required"):
        c.recovery.confirm(token, "session-one")


@pytest.mark.parametrize("foreign", ["identity", "key", "purpose", "tamper", "unknown_field", "oversize"])
def test_review_crypto_domains_and_envelope_fail_closed(recovery_case, foreign):
    c = recovery_case
    envelope = c.recovery.backup()
    if foreign in {"identity", "key"}:
        other = prepare_state(c.state.directory.parent / "other")
        if foreign == "identity":
            private_write(other.key_path, c.state.key_path.read_bytes())
        else:
            private_write(other.identity_path, c.state.identity_path.read_bytes())
        other_store = DiagnosticHistoryStore(other, clock=lambda: c.clock.wall)
        other_store.load()
        other_store.save([])
        other_diagnostics = ServiceDiagnostics(None, clock=lambda: c.clock.wall)
        other_diagnostics.attach_store(other_store)
        envelope = HistoryRecovery(other, other_diagnostics,
            ConfigurationStore(other.config_path)).backup()
    elif foreign == "purpose":
        envelope["content"] = c.recovery._evidence_cipher.encrypt(c.store.path.read_bytes()).decode()
    elif foreign == "tamper":
        envelope["content"] = "X" + envelope["content"][1:]
    elif foreign == "unknown_field":
        envelope["private"] = "must not echo"
    else:
        envelope["content"] = "A" * (c.recovery.MAX_TRANSFER + 1)
    before = c.store.path.read_bytes()
    with pytest.raises(ControlError) as error:
        c.recovery.preview(envelope, "session-one")
    assert error.value.reason == "history_backup_rejected"
    assert c.store.path.read_bytes() == before and c.recovery._plan is None


def test_review_corrupt_main_and_pending_preserved_exactly_before_historical_restore(recovery_case):
    c = recovery_case
    backup = c.recovery.backup()
    corrupt = b'{"broken":"PRIVATE CORRUPT ORIGINAL"\x00'
    pending_raw = b"PRIVATE PENDING ORIGINAL"
    private_write(c.store.path, corrupt)
    pending = c.store.directory / ".history-interrupted"
    private_write(pending, pending_raw)
    canonical = {p: p.read_bytes() for p in
        (c.state.config_path, c.state.key_path, c.state.identity_path)}
    old_epoch = c.diagnostics._epoch
    memory = deepcopy(c.diagnostics._export_records())
    preview = c.recovery.preview(backup, "session-one")
    assert "PRIVATE" not in json.dumps(preview)
    assert preview["preserved_files"] == 2
    result = c.recovery.confirm(preview["preview_token"], "session-one")
    assert result["historical_only"] and not result["runtime_applied"]
    assert not pending.exists() and c.diagnostics._epoch != old_epoch
    archive, = c.store.directory.glob("recovery-*.nxbak")
    encrypted = archive.read_bytes()
    assert b"PRIVATE" not in encrypted
    with pytest.raises(InvalidToken):
        c.recovery._backup_cipher.decrypt(encrypted)
    evidence = json.loads(c.recovery._evidence_cipher.decrypt(encrypted))
    import base64
    assert base64.b64decode(evidence["main"]) == corrupt
    assert base64.b64decode(evidence["pending"][0]["content"]) == pending_raw
    assert evidence["memory"] == memory
    restored = c.diagnostics._export_records()[0]
    assert restored["incidents"][0]["state"] == "coverage_lost"
    assert restored["gaps"][-1]["reason"] == "history_restore"
    assert c.diagnostics._records["retained"]["binding"] is None
    assert c.diagnostics._records["retained"]["invalidated"]
    assert all(p.read_bytes() == raw for p, raw in canonical.items())


@pytest.mark.parametrize("stage", ["archive", "temporary", "replace"])
def test_review_partial_write_failures_preserve_original_and_fence_callbacks(recovery_case, monkeypatch, stage):
    c = recovery_case
    import nexus.management.history_recovery as module
    token = reviewed(c)
    before = c.store.path.read_bytes()
    old_epoch = c.diagnostics._epoch
    write = module.private_write
    def fail_write(path, raw, **kwargs):
        target = path.name.startswith("recovery-") if stage == "archive" else path.name.startswith(".restore-")
        if target:
            write(path, raw[:16], **kwargs)
            raise OSError("synthetic interrupted private write")
        return write(path, raw, **kwargs)
    if stage == "replace":
        monkeypatch.setattr(module.os, "replace",
            lambda *args: (_ for _ in ()).throw(OSError("synthetic failed replace")))
    else:
        monkeypatch.setattr(module, "private_write", fail_write)
    with pytest.raises(ControlError, match="history_repair_uncertain_refresh_required"):
        c.recovery.confirm(token, "session-one")
    assert c.store.path.read_bytes() == before
    assert c.diagnostics._epoch != old_epoch
    assert c.diagnostics.storage_state == "unavailable"
    assert not list(c.store.directory.glob(".restore-*"))
    if stage != "archive":
        archive, = c.store.directory.glob("recovery-*.nxbak")
        assert json.loads(c.recovery._evidence_cipher.decrypt(archive.read_bytes()))["main"]


def test_review_archive_count_bound_and_oversized_evidence_hold(recovery_case, monkeypatch):
    c = recovery_case
    backup = c.recovery.backup()
    before = c.store.path.read_bytes()
    monkeypatch.setattr(c.recovery, "MAX_EVIDENCE_BYTES", 32)
    token = c.recovery.preview(backup, "session-one")["preview_token"]
    with pytest.raises(ControlError, match="history_evidence_capacity_reached"):
        c.recovery.confirm(token, "session-one")
    assert c.store.path.read_bytes() == before
    assert not list(c.store.directory.glob("recovery-*.nxbak"))
    for n in range(3):
        private_write(c.store.directory / f"recovery-{n}.nxbak", b"private retained archive")
    with pytest.raises(ControlError, match="history_evidence_capacity_reached"):
        c.recovery.preview(backup, "session-one")


def test_review_inflight_callback_fenced_and_new_callback_cannot_resolve_old_incident(recovery_case, monkeypatch):
    c = recovery_case
    intent = ServiceIntent("retained", "a" * 64, 1, 19080, ("north:alpha",), "north")
    binding = ((intent, intent), (("fingerprint",), ("fingerprint",)), object(), object())
    monkeypatch.setattr(c.diagnostics, "_binding", lambda proxy, route: binding)
    old_complete = c.diagnostics.begin(object(), {"proxy_port_route": 19080})
    assert callable(old_complete)
    token = reviewed(c)
    c.recovery.confirm(token, "session-one")
    before = c.store.path.read_bytes()
    memory = deepcopy(c.diagnostics._export_records())
    old_complete(dict(execution_scope="live", status="success",
                      endpoint="north:alpha", status_code=200))
    old_complete(failed=True)
    assert c.store.path.read_bytes() == before
    assert c.diagnostics._export_records() == memory
    projection = c.diagnostics.snapshot(dict(service_id="retained", desired_revision=1,
        port=19080, endpoint_ids=["north:alpha"], region="north"), "a" * 64)
    assert projection["availability"] == "unknown"
    assert projection["current_generation"] is None
    assert projection["incidents"][0]["state"] == "coverage_lost"
    new_complete = c.diagnostics.begin(object(), {"proxy_port_route": 19080})
    new_complete(dict(execution_scope="live", status="success",
                      endpoint="north:alpha", status_code=200))
    rows = c.diagnostics._export_records()
    assert len(rows[0]["history"]) == len(memory[0]["history"]) + 1
    assert rows[0]["history"][-1]["epoch"] == c.diagnostics._epoch
    assert rows[0]["incidents"][0]["state"] == "coverage_lost"
    assert rows[0]["incidents"][0]["resolved_at"] is None


@pytest.mark.parametrize("damage", ["duplicate_key", "unknown_field", "foreign_plaintext",
                                  "nan", "boolean_schema", "too_many_samples"])
def test_review_authenticated_malformed_plaintext_rejected(recovery_case, damage):
    c = recovery_case
    value = json.loads(c.store.path.read_bytes())
    if damage == "duplicate_key":
        raw = b'{"schema":1,"schema":1}'
    elif damage == "nan":
        raw = b'{"saved_at":NaN}'
    else:
        if damage == "unknown_field":
            value["records"][0]["history"][0]["headers"] = {"Authorization": "PRIVATE"}
        elif damage == "foreign_plaintext":
            value["instance"] = "another-instance"
        elif damage == "boolean_schema":
            value["schema"] = True
        else:
            row = value["records"][0]
            row["history"] *= c.store.MAX_HISTORY + 1
        raw = json.dumps(value).encode()
    backup = dict(format=1, content=c.recovery._backup_cipher.encrypt(raw).decode())
    with pytest.raises(ControlError) as error:
        c.recovery.preview(backup, "session-one")
    assert error.value.reason == "history_backup_rejected"
    assert c.recovery._plan is None


@pytest.mark.parametrize("unsafe", ["two_pending", "restore_scratch", "hardlink", "oversized_main"])
def test_review_unsafe_disk_evidence_held_without_deletion(recovery_case, unsafe):
    c = recovery_case
    backup = c.recovery.backup()
    if unsafe == "two_pending":
        for name in (".history-one", ".history-two"):
            private_write(c.store.directory / name, b"unknown private snapshot")
    elif unsafe == "restore_scratch":
        private_write(c.store.directory / ".restore-interrupted", b"unknown private restore")
    elif unsafe == "hardlink":
        original = c.store.directory / "review-original"
        c.store.path.rename(original)
        try:
            os.link(original, c.store.path)
        except OSError:
            pytest.skip("Hardlinks unavailable")
    else:
        private_write(c.store.path, b"x" * (c.store.MAX_BYTES + 1))
    before = {p.name: p.read_bytes() for p in c.store.directory.iterdir() if p.is_file()}
    with pytest.raises(ControlError):
        c.recovery.preview(backup, "session-one")
    after = {p.name: p.read_bytes() for p in c.store.directory.iterdir() if p.is_file()}
    assert before == after


def test_review_pending_same_bytes_replacement_is_not_unlinked(recovery_case, monkeypatch):
    """Counterexample: same bytes do not establish custody of a replacement inode."""
    c = recovery_case
    import nexus.management.history_recovery as module
    pending = c.store.directory / ".history-interrupted"
    private_write(pending, b"pending original")
    token = reviewed(c)
    old_identity = pending.stat().st_ino
    write = module.private_write
    def replace_pending_after_snapshot(path, raw, **kwargs):
        result = write(path, raw, **kwargs)
        if path.name.startswith(".restore-"):
            replacement = c.store.directory / "review-pending-replacement"
            write(replacement, pending.read_bytes(), create_only=True)
            os.replace(replacement, pending)
            assert pending.stat().st_ino != old_identity
        return result
    monkeypatch.setattr(module, "private_write", replace_pending_after_snapshot)
    try:
        c.recovery.confirm(token, "session-one")
    except ControlError:
        pass
    assert pending.exists(), "Repair deleted a post-snapshot replacement pending inode"


def test_review_main_same_bytes_replacement_must_invalidate_commit(recovery_case, monkeypatch):
    """Counterexample: recheck at commit compares bytes but drops file identity."""
    c = recovery_case
    import nexus.management.history_recovery as module
    token = reviewed(c)
    before = c.store.path.read_bytes()
    old_identity = c.store.path.stat().st_ino
    write = module.private_write
    def replace_main_after_snapshot(path, raw, **kwargs):
        result = write(path, raw, **kwargs)
        if path.name.startswith(".restore-"):
            replacement = c.store.directory / "review-main-replacement"
            write(replacement, before, create_only=True)
            os.replace(replacement, c.store.path)
            assert c.store.path.stat().st_ino != old_identity
        return result
    monkeypatch.setattr(module, "private_write", replace_main_after_snapshot)
    with pytest.raises(ControlError):
        c.recovery.confirm(token, "session-one")
    assert c.store.path.read_bytes() == before
