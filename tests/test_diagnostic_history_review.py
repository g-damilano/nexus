"""Independent synthetic storage counterexamples; never live VPN qualification."""
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
import json
import os
import threading
import time
from types import SimpleNamespace

import pytest

from nexus.management import diagnostic_history as history_module
from nexus.management.bootstrap import BootstrapError, prepare_state, private_write
from nexus.management.diagnostic_history import DiagnosticHistoryStore, HistoryError
from nexus.management.diagnostics import ServiceDiagnostics
from nexus.management.service_control import ServiceIntent
from nexus.management.server import create_app
from tests.test_management_server import Browser


@pytest.fixture
def rig(tmp_path):
    state = prepare_state(tmp_path)
    clock = SimpleNamespace(wall=1_000_000.0, tick=100.0)
    store = DiagnosticHistoryStore(state, clock=lambda: clock.wall)
    diagnostics = ServiceDiagnostics(None, clock=lambda: clock.wall,
                                     monotonic=lambda: clock.tick)
    intent = ServiceIntent("review", "a" * 64, 1, 8000, ("one",), "north")
    binding = ((intent, intent), ((("one", "profile"),), (("one", "profile"),)),
               object(), object())
    row = dict(service_id="review", desired_revision=1, port=8000,
               endpoint_ids=["one"], region="north")
    return SimpleNamespace(state=state, clock=clock, store=store,
                           diagnostics=diagnostics, binding=binding, row=row)


def record(rig, outcome="degraded"):
    rig.diagnostics._record("review", rig.binding, outcome, rig.clock.wall, rig.clock.tick)


def view(rig):
    return rig.diagnostics.snapshot(rig.row, "a" * 64, historical_only=True)


def seed(rig):
    rig.diagnostics.attach_store(rig.store)
    record(rig)
    assert rig.diagnostics.storage_state == "durable"
    return rig.store.path.read_bytes()


def restore(rig):
    diagnostics = ServiceDiagnostics(None, clock=lambda: rig.clock.wall,
                                     monotonic=lambda: rig.clock.tick)
    diagnostics.attach_store(DiagnosticHistoryStore(rig.state, clock=lambda: rig.clock.wall))
    return diagnostics


def test_restart_never_restores_freshness_and_preserves_incident_identity(rig):
    seed(rig)
    rig.clock.wall += 1
    restored = restore(rig)
    snapshot = restored.snapshot(rig.row, "a" * 64)
    assert snapshot["availability"] == "unknown"
    assert snapshot["fresh_for_seconds"] == 0
    assert snapshot["history"][0]["before_restart"] is True
    assert snapshot["incidents"][0]["state"] == "coverage_lost"
    assert snapshot["gaps"][-1]["reason"] == "restart"
    rig.diagnostics = restored
    record(rig, "available")
    snapshot = view(rig)
    assert snapshot["incidents"][0]["state"] == "coverage_lost"
    assert snapshot["history"][-1]["before_restart"] is False
    assert snapshot["history"][-1]["epoch"] != snapshot["history"][0]["epoch"]


def test_two_loaded_writers_cannot_overwrite_each_other(rig):
    seed(rig)
    other = DiagnosticHistoryStore(rig.state, clock=lambda: rig.clock.wall)
    other_rows = other.load()
    rows = rig.store.load()
    rows[0]["history_truncated"] = True
    rig.store.save(rows)
    first = rig.store.path.read_bytes()
    with pytest.raises(HistoryError, match="history_writer_changed"):
        other.save(other_rows)
    assert rig.store.path.read_bytes() == first


def test_second_empty_writer_cannot_reset_an_established_history_directory(rig):
    other = DiagnosticHistoryStore(rig.state, clock=lambda: rig.clock.wall)
    assert rig.store.load() == []
    with pytest.raises(HistoryError, match="history_snapshot_missing"):
        other.load()
    rig.store.save([])
    first = rig.store.path.read_bytes()
    with pytest.raises(HistoryError, match="history_unverified"):
        other.save([])
    assert rig.store.path.read_bytes() == first


@pytest.mark.parametrize("mutation", [
    "unknown_schema", "wrong_instance", "extra_root", "extra_event", "duplicate_service",
    "bad_revision", "bad_epoch", "bad_reason", "bad_order", "boolean_sequence",
    "future_sample", "oversized_history",
])
def test_schema_rejection_preserves_original_bytes_and_cannot_reset(rig, mutation):
    raw = seed(rig)
    value = json.loads(raw)
    event = value["records"][0]["history"][0]
    incident = value["records"][0]["incidents"][0]
    if mutation == "unknown_schema":
        value["schema"] = 999
    elif mutation == "wrong_instance":
        value["instance"] = "another-instance"
    elif mutation == "extra_root":
        value["secret"] = "PRIVATE-INJECTED"
    elif mutation == "extra_event":
        event["authorization"] = "PRIVATE-INJECTED"
    elif mutation == "duplicate_service":
        value["records"].append(deepcopy(value["records"][0]))
    elif mutation == "bad_revision":
        event["configuration_revision"] = "PRIVATE-INJECTED"
    elif mutation == "bad_epoch":
        event["epoch"] = "PRIVATE-INJECTED"
    elif mutation == "bad_reason":
        incident["reason"] = "PRIVATE-INJECTED"
    elif mutation == "bad_order":
        incident["started_at"] = incident["last_observed_at"] + 1
    elif mutation == "boolean_sequence":
        event["sequence"] = True
    elif mutation == "future_sample":
        event["observed_at"] = value["saved_at"] + 1
    else:
        value["records"][0]["history"] *= 65
    corrupt = json.dumps(value).encode()
    private_write(rig.store.path, corrupt)
    restored = restore(rig)
    assert restored.storage_state == "unavailable"
    assert not restored._records
    assert rig.store.path.read_bytes() == corrupt
    with pytest.raises(HistoryError, match="history_writer_changed"):
        rig.store.save([])
    assert rig.store.path.read_bytes() == corrupt


@pytest.mark.parametrize("raw", [
    b"not-json PRIVATE-INJECTED",
    b'{"schema":1,"schema":2}',
    b'{"saved_at":NaN}',
    b"\xff\xfe",
])
def test_bad_json_never_clobbered_or_exposed(rig, raw):
    seed(rig)
    private_write(rig.store.path, raw)
    rig.diagnostics = restore(rig)
    assert rig.diagnostics.storage_state == "unavailable"
    assert "PRIVATE-INJECTED" not in json.dumps(view(rig))
    record(rig)
    assert rig.store.path.read_bytes() == raw
    assert rig.diagnostics.storage_state == "unavailable"


def test_clock_rollback_preserves_file_and_has_no_loaded_write_authority(rig):
    raw = seed(rig)
    rig.clock.wall -= 1
    restored = restore(rig)
    assert restored.storage_state == "unavailable"
    assert not restored._records
    assert rig.store.path.read_bytes() == raw
    with pytest.raises(HistoryError, match="history_clock_unverified"):
        rig.store.save([])
    assert rig.store.path.read_bytes() == raw


def test_deleted_snapshot_is_not_reinitialized_by_restart(rig):
    seed(rig)
    rig.store.path.unlink()
    restored = restore(rig)
    assert restored.storage_state == "unavailable"
    assert not restored._records
    rig.diagnostics = restored
    record(rig)
    assert not rig.store.path.exists()
    assert rig.diagnostics.storage_state == "unavailable"


@pytest.mark.parametrize("failure", ["write", "replace"])
def test_failed_atomic_write_preserves_old_bytes_and_retry_is_possible(rig, monkeypatch, failure):
    raw = seed(rig)
    original = history_module.private_write if failure == "write" else os.replace

    def fail(*args, **kwargs):
        raise OSError("PRIVATE-INJECTED storage exception")

    if failure == "write":
        monkeypatch.setattr(history_module, "private_write", fail)
    else:
        monkeypatch.setattr(history_module.os, "replace", fail)
    rig.clock.wall += 1
    record(rig, "available")
    assert rig.store.path.read_bytes() == raw
    assert rig.diagnostics.storage_state == "unavailable"
    assert not list(rig.store.directory.glob(".history-*"))
    assert "PRIVATE-INJECTED" not in json.dumps(view(rig))
    if failure == "write":
        monkeypatch.setattr(history_module, "private_write", original)
    else:
        monkeypatch.setattr(history_module.os, "replace", original)
    rig.clock.wall += 1
    record(rig)
    assert rig.diagnostics.storage_state == "durable"
    assert len(json.loads(rig.store.path.read_bytes())["records"][0]["history"]) == 3


def test_hardlinked_file_is_rejected_without_touching_content(rig, tmp_path):
    raw = seed(rig)
    linked = tmp_path / "hardlinked-copy"
    try:
        os.link(rig.store.path, linked)
    except OSError as error:
        pytest.skip(f"Hardlink unavailable: {error.winerror if os.name == 'nt' else error.errno}")
    with pytest.raises(HistoryError, match="history_file_rejected"):
        rig.store.load()
    assert rig.store.path.read_bytes() == linked.read_bytes() == raw


def test_linked_history_file_is_rejected_without_following_it(rig, tmp_path):
    raw = seed(rig)
    target = tmp_path / "symlink-target"
    private_write(target, raw)
    rig.store.path.unlink()
    try:
        rig.store.path.symlink_to(target)
    except OSError as error:
        pytest.skip(f"Symlink unavailable: {error.winerror if os.name == 'nt' else error.errno}")
    with pytest.raises(BootstrapError, match="Linked"):
        rig.store.load()
    assert target.read_bytes() == raw


def test_oversized_history_rejected_before_decode(rig):
    seed(rig)
    raw = b" " * (rig.store.MAX_BYTES + 1)
    private_write(rig.store.path, raw)
    with pytest.raises(HistoryError, match="history_file_rejected"):
        rig.store.load()
    assert rig.store.path.read_bytes() == raw


def test_retention_prunes_on_read_and_persists_prune_on_attach(rig):
    seed(rig)
    rig.clock.wall += rig.store.RETENTION_SECONDS
    assert rig.store.load()
    rig.clock.wall += 1
    assert rig.store.load() == []
    assert json.loads(rig.store.path.read_bytes())["records"]  # Read has no write side effect.
    restored = restore(rig)
    assert restored.storage_state == "durable"
    assert json.loads(rig.store.path.read_bytes())["records"] == []


@pytest.mark.parametrize("change", ["source", "target", "profile"])
def test_new_generation_does_not_resolve_previous_generation_incident(rig, change):
    seed(rig)
    old = rig.binding
    intents, fingerprints = old[:2]
    if change in {"source", "target"}:
        changed = ServiceIntent("review", "b" * 64, 1, 8000, ("one",), "north")
        intents = (changed, intents[1]) if change == "source" else (intents[0], changed)
    else:
        fingerprints = (fingerprints[0], (("one", "changed-profile"),))
    rig.binding = (intents, fingerprints, *old[2:])
    rig.clock.wall += 1
    rig.clock.tick += 1
    record(rig, "available")
    snapshot = view(rig)
    assert snapshot["incidents"][0]["state"] == "coverage_lost"
    assert snapshot["history"][0]["generation"] != snapshot["history"][1]["generation"]
    assert snapshot["gaps"][-1]["reason"] == "configuration_generation_changed"


def test_restart_gap_retention_is_bounded_and_disclosed(rig):
    seed(rig)
    for _ in range(rig.store.MAX_GAPS + 2):
        rig.clock.wall += 1
        rig.diagnostics = restore(rig)
        assert rig.diagnostics.storage_state == "durable"
    snapshot = view(rig)
    assert len(snapshot["gaps"]) == rig.store.MAX_GAPS
    assert snapshot["gaps_truncated"] is True
    assert all(item["reason"] == "restart" for item in snapshot["gaps"])


def test_overlapping_writers_lock_and_cas_preserve_the_winner(rig):
    seed(rig)
    stores = [DiagnosticHistoryStore(rig.state, clock=lambda: rig.clock.wall) for _ in range(2)]
    rows = [store.load() for store in stores]
    barrier = threading.Barrier(2)

    def save(index):
        rows[index][0]["gaps"].append(dict(observed_at=rig.clock.wall,
                                          reason="restart" if index else "observation_gap"))
        barrier.wait(timeout=10)
        try:
            stores[index].save(rows[index])
            return index
        except (HistoryError, BootstrapError):
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(save, range(2)))
    winners = [index for index in outcomes if index is not None]
    assert len(winners) == 1
    saved = json.loads(rig.store.path.read_bytes())
    assert saved["records"] == rows[winners[0]]


def test_partial_private_write_failure_cleans_temp_and_preserves_previous_file(rig, monkeypatch):
    raw = seed(rig)
    original = history_module.private_write

    def partial(path, content, **kwargs):
        original(path, content[:13], **kwargs)
        raise OSError("injected interrupted write")

    monkeypatch.setattr(history_module, "private_write", partial)
    rig.clock.wall += 1
    record(rig, "available")
    assert rig.diagnostics.storage_state == "unavailable"
    assert rig.store.path.read_bytes() == raw
    assert not list(rig.store.directory.glob(".history-*"))


@pytest.mark.asyncio
async def test_authenticated_bootstrap_projects_history_without_runtime_adapter(rig):
    rig.clock.wall = time.time()
    seed(rig)
    rig.state.config_path.write_text(json.dumps(dict(
        host="127.0.0.1", port_map={"8000": "north"},
        services={"8000": dict(service_id="review", desired_revision=1, endpoint_ids=["one"])})))
    app = create_app(rig.state)
    app.freeze()
    browser = Browser(app)
    response = await browser.request("GET", "/api/status")
    assert response.status == 401
    assert "history" not in response.text
    await browser.login(rig.state)
    response = await browser.request("GET", "/api/status")
    assert response.status == 200
    payload = json.loads(response.text)
    row = payload["services"][0]
    assert row["history_storage"] == "durable"
    assert row["availability"] == "unknown"
    assert row["history"][0]["before_restart"] is True
    assert row["incidents"][0]["state"] == "coverage_lost"
    assert row["gaps"][-1]["reason"] == "restart"
    assert row["retention_seconds"] == 604800
    assert (await browser.request("POST", "/api/status", {"history": []})).status in (404, 405)
    assert (await browser.request("GET", "/diagnostic-history/history.json")).status == 404
