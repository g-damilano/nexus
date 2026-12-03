"""Private durable bytes and authenticated app restarts; execution is mocked."""
from copy import deepcopy
import json
import os
import time
from unittest.mock import patch

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.diagnostic_history import DiagnosticHistoryStore, HistoryError
from nexus.management.server import create_app
from tests.test_management_server import Browser
from tests.test_service_diagnostics import diagnostic, request, snapshot


@pytest.fixture
def durable(diagnostic):
    d = diagnostic
    d.clock.wall = time.time()
    return d


def restored(d):
    state = prepare_state(d.state.directory)
    app = create_app(state)
    app.freeze()
    return state, Browser(app)


async def status(browser):
    response = await browser.request("GET", "/api/status")
    assert response.status == 200, response.text
    return next(row for row in json.loads(response.text)["services"] if row["service_id"] == "a")


@pytest.mark.asyncio
async def test_restart_auth_boundary_preserves_history_but_not_current_authority(durable):
    d = durable
    d.result["status_code"] = 503
    await request(d)
    assert snapshot(d)["history_storage"] == "durable"
    canonical = {p: p.read_bytes() for p in (d.state.config_path, d.state.key_path, d.state.identity_path)}
    state, browser = restored(d)
    assert (await browser.request("GET", "/api/status")).status == 401
    await browser.login(state)
    row = await status(browser)
    assert row["availability"] == "unknown" and row["fresh_for_seconds"] == 0
    assert row["history"][0]["before_restart"]
    assert row["incidents"][0]["state"] == "coverage_lost"
    assert row["incidents"][0]["resolved_at"] is None
    assert row["gaps"][-1]["reason"] == "restart"
    assert row["history_storage"] == "durable"
    assert all(p.read_bytes() == raw for p, raw in canonical.items())


@pytest.mark.asyncio
async def test_fenced_old_writer_cannot_clobber_new_restart_history(durable):
    d = durable
    await request(d)
    state, browser = restored(d)
    await browser.login(state)
    path = d.adapter.diagnostics._store.path
    before = path.read_bytes()
    await request(d)
    assert path.read_bytes() == before
    assert snapshot(d)["history_storage"] == "unavailable"
    assert len((await status(browser))["history"]) == 1


@pytest.mark.asyncio
async def test_seven_day_expiry_purges_projected_and_stored_samples(durable):
    d = durable
    await request(d)
    d.clock.wall += 8 * 24 * 60 * 60
    d.clock.tick += 8 * 24 * 60 * 60
    row = snapshot(d)
    assert row["history"] == [] and row["incidents"] == []
    assert json.loads(d.adapter.diagnostics._store.path.read_bytes())["records"] == []


@pytest.mark.asyncio
async def test_old_history_cannot_be_assigned_to_changed_configuration(durable):
    d = durable
    await request(d)
    value = json.loads(d.state.config_path.read_bytes())
    value["services"]["19080"]["desired_revision"] = 2
    d.state.config_path.write_text(json.dumps(value))
    state, browser = restored(d)
    await browser.login(state)
    row = await status(browser)
    assert row["desired_revision"] == 2
    assert row["history"][0]["desired_revision"] == 1
    assert row["history"][0]["before_restart"]
    assert row["availability"] == "unknown" and row["current_generation"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize("damage", ["truncated", "duplicate", "schema", "instance", "secret", "nan", "oversize"])
async def test_corrupt_or_unknown_history_is_preserved_and_disclosed(durable, damage):
    d = durable
    await request(d)
    path = d.adapter.diagnostics._store.path
    value = json.loads(path.read_bytes())
    if damage == "truncated":
        raw = b'{"schema":1,'
    elif damage == "duplicate":
        raw = b'{"schema":1,"schema":1}'
    elif damage == "nan":
        raw = b'{"saved_at":NaN}'
    elif damage == "oversize":
        raw = b"x" * (DiagnosticHistoryStore.MAX_BYTES + 1)
    else:
        if damage == "schema":
            value["schema"] = 999
        elif damage == "instance":
            value["instance"] = "other"
        else:
            value["records"][0]["history"][0]["headers"] = {"Authorization": "PRIVATE"}
        raw = json.dumps(value).encode()
    path.write_bytes(raw)
    state, browser = restored(d)
    await browser.login(state)
    row = await status(browser)
    assert row["history_storage"] == "unavailable" and row["availability"] == "unknown"
    assert row["history"] == []
    assert path.read_bytes() == raw and "PRIVATE" not in json.dumps(row)


@pytest.mark.asyncio
async def test_replace_failure_keeps_prior_bytes_and_execution_result(durable):
    d = durable
    await request(d)
    path = d.adapter.diagnostics._store.path
    before = path.read_bytes()
    with patch("nexus.management.diagnostic_history.os.replace", side_effect=OSError("PRIVATE")):
        assert await request(d) is d.result
    assert path.read_bytes() == before
    assert snapshot(d)["history_storage"] == "unavailable"
    assert not list(path.parent.glob(".history-*"))


@pytest.mark.asyncio
async def test_save_clock_rollback_never_replaces_a_newer_snapshot(durable):
    d = durable
    await request(d)
    store = d.adapter.diagnostics._store
    before = store.path.read_bytes()
    d.clock.wall -= 1
    with pytest.raises(HistoryError, match="clock"):
        store.save(json.loads(before)["records"])
    assert store.path.read_bytes() == before


@pytest.mark.asyncio
async def test_history_path_hardlink_rejected_without_modifying_original(durable, tmp_path):
    d = durable
    await request(d)
    path = d.adapter.diagnostics._store.path
    unrelated = tmp_path / "unrelated-private"
    unrelated.mkdir()
    other = unrelated / "other-private"
    path.rename(other)
    try:
        os.link(other, path)
    except OSError:
        pytest.skip("Hard links unavailable on test filesystem")
    before = other.read_bytes()
    state, browser = restored(d)
    await browser.login(state)
    assert (await status(browser))["history_storage"] == "unavailable"
    assert other.read_bytes() == before


@pytest.mark.asyncio
async def test_persisted_file_contains_only_projected_metadata(durable):
    d = durable
    await request(d)
    raw = d.adapter.diagnostics._store.path.read_bytes()
    assert b"PRIVATE" not in raw and b"headers" not in raw and b"body" not in raw
    value = json.loads(raw)
    assert value["schema"] == 1
    assert len(value["records"][0]["history"][0]["generation"]) == 64


@pytest.mark.asyncio
async def test_retention_pruning_cannot_keep_removed_service_alive_with_only_restart_gaps(durable):
    d = durable
    await request(d)
    store = d.adapter.diagnostics._store
    before = json.loads(store.path.read_bytes())
    before["records"][0]["gaps"] = [dict(observed_at=d.clock.wall, reason="restart")]
    d.clock.wall += store.RETENTION_SECONDS + 1
    # A new recent gap is not evidence of recent observations.
    before["records"][0]["gaps"][0]["observed_at"] = d.clock.wall
    store.save(before["records"])
    assert store.load() == []


@pytest.mark.asyncio
async def test_missing_snapshot_after_previous_start_is_not_silently_initialized(durable):
    d = durable
    await request(d)
    path = d.adapter.diagnostics._store.path
    path.unlink()
    state, browser = restored(d)
    await browser.login(state)
    assert (await status(browser))["history_storage"] == "unavailable"
    assert not path.exists()


@pytest.mark.asyncio
async def test_interrupted_snapshot_is_held_without_accumulating_or_deleting_files(durable):
    d = durable
    await request(d)
    store = d.adapter.diagnostics._store
    pending = store.directory / ".history-interrupted"
    pending.write_bytes(b"synthetic uncommitted private bytes")
    previous = store.path.read_bytes()
    await request(d)
    await request(d)
    assert store.path.read_bytes() == previous
    assert pending.read_bytes() == b"synthetic uncommitted private bytes"
    assert list(store.directory.glob(".history-*")) == [pending]
    assert snapshot(d)["history_storage"] == "unavailable"


@pytest.mark.asyncio
async def test_authenticated_empty_configuration_still_retires_expired_bytes(durable):
    d = durable
    await request(d)
    await d.browser.login(d.state)
    d.state.config_path.write_text('{"port_map":{},"services":{}}')
    d.clock.wall += 8 * 24 * 60 * 60
    response = await d.browser.request("GET", "/api/status")
    assert response.status == 200
    assert json.loads(response.text)["services"] == []
    assert json.loads(d.adapter.diagnostics._store.path.read_bytes())["records"] == []
