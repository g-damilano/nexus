"""Minimal PSO counterexamples; synthetic state/requests only, no sockets."""
from copy import deepcopy
import hashlib
import json
import stat
from unittest.mock import Mock

import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.diagnostics import ServiceDiagnostics
from nexus.management.server import SESSION_HEADER
from nexus.management.status_projection import empty_public_observation
from tests.test_public_status_observation import baseline_snapshot, management, state
from tests.test_service_diagnostics import diagnostic
from tests.test_service_diagnostics_review import rig, observe, success


def facts(control, **values):
    print("PSO_FACT " + json.dumps(dict(control=control, **values), sort_keys=True))


def file_state(root):
    return {
        p.relative_to(root).as_posix(): (
            hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns,
            stat.S_IMODE(p.stat().st_mode),
        )
        for p in root.rglob("*") if p.is_file()
    }


def identity(store):
    return (
        store._identity_revision, id(store._incarnations), dict(store._incarnations),
        id(store._rollbacks), deepcopy(store._rollbacks),
    )


@pytest.mark.asyncio
async def test_real_private_admin_and_identity_state_untouched_by_public_reads(diagnostic, monkeypatch):
    d = diagnostic
    diag, manager = d.adapter.diagnostics, management(d.browser)
    complete = diag.begin(d.proxy, {"proxy_port_route": 19080})
    assert complete is not None
    complete(d.result)
    # All writes/setup precede the public-read boundary.
    admin = AdminAuthentication(d.state.directory)
    admin.set_password("synthetic private administrator password")
    token, _ = admin.issue(False)
    auth = admin.load()
    digest = hashlib.sha256(token.encode()).hexdigest()
    auth["sessions"][digest]["expires"] = 1.0
    admin.save(auth)
    manager.admin = admin
    manager.sessions[digest] = (-1.0, "synthetic expired csrf")
    canonical = manager.store.management_snapshot()
    manager.store._rollbacks["synthetic-retained-token"] = (
        canonical["revision"], manager.store.path.read_bytes())
    assert manager.store._incarnations and manager.store._rollbacks
    before = state(diag), identity(manager.store), dict(manager.sessions), file_state(d.state.directory)
    original_load = admin.load
    no_private_load = Mock(side_effect=AssertionError("SYNTHETIC PRIVATE AUTH LOAD"))
    resolver = Mock(wraps=manager.session)
    monkeypatch.setattr(admin, "load", no_private_load)
    monkeypatch.setattr(manager, "session", resolver)
    clock, monotonic = diag.clock, diag.monotonic
    wall_reads, tick_reads = Mock(wraps=clock), Mock(wraps=monotonic)
    monkeypatch.setattr(diag, "clock", wall_reads)
    monkeypatch.setattr(diag, "monotonic", tick_reads)
    evaluator = Mock(wraps=diag._evaluate_currentness)
    monkeypatch.setattr(diag, "_evaluate_currentness", evaluator)
    for method in ("GET", "HEAD"):
        for _ in range(2):
            response = await d.browser.request(
                method, "/status", origin=None, csrf=False,
                headers={SESSION_HEADER: token, "Cookie": "nexus=malformed-private-cookie"},
            )
            assert response.status == 200
            payload = json.loads(response.text)
            assert payload["contract"] == "nexus.status-projection/2"
            assert payload["overall"] == payload["request_path"]["state"] == "unknown"
            assert payload["request_path"]["last_observed_minute"] == 960
            assert payload["components"][-1] == {
                "component": "dns", "state": "unknown", "evidence": "unavailable"}
            assert token not in response.text and "Set-Cookie" not in response.headers
    unchanged = (
        state(diag) == before[0] and identity(manager.store) == before[1]
        and manager.sessions == before[2] and file_state(d.state.directory) == before[3]
    )
    facts(
        "PSO-REAL-ADMIN", reads=4, session_calls=resolver.call_count,
        private_load_calls=no_private_load.call_count,
        wall_reads=wall_reads.call_count, monotonic_reads=tick_reads.call_count,
        null_contexts=all(call.kwargs == {"context": None} for call in evaluator.call_args_list),
        nonempty_identity_and_rollback=True, complete_state_unchanged=unchanged,
    )
    resolver.assert_not_called()
    no_private_load.assert_not_called()
    assert wall_reads.call_count == tick_reads.call_count == evaluator.call_count == 4
    assert all(call.kwargs == {"context": None} for call in evaluator.call_args_list)
    assert unchanged
    # The same real private auth dependency still applies to protected APIs.
    monkeypatch.setattr(admin, "load", original_load)
    assert (await d.browser.request("GET", "/api/status", origin=None)).status == 401
    assert resolver.call_count == 1


def test_future_latest_never_falls_back_to_older_still_valid_event(rig):
    observe(rig, success(status_code=503))  # actual event at1000
    rig.clock.wall, rig.clock.tick = 1061.0, 11.0
    observe(rig)  # actual newer success at1061, not selected by outcome
    before = state(rig.diagnostics)
    rig.clock.wall = 1000.0  # older event remains valid; newest is now future
    result = rig.diagnostics.observation_view(wall=rig.clock.wall, monotonic=rig.clock.tick)
    facts(
        "PSO-FUTURE-WITH-OLDER", minute=result["last_observed_minute"],
        freshness=result["freshness"], unchanged=state(rig.diagnostics) == before,
    )
    assert result == empty_public_observation(unknown=True)
    assert state(rig.diagnostics) == before
    rig.clock.wall = 1061.0
    result = rig.diagnostics.observation_view(wall=rig.clock.wall, monotonic=rig.clock.tick)
    assert result["last_observed_minute"] == 1020
    assert result["state"] == "unknown" and result["incidents"]["previous"] == "request_issue_observed"
    assert state(rig.diagnostics) == before


def test_private_negative_event_and_wall_parity_uses_shared_evaluator(rig, monkeypatch):
    rig.clock.wall = -10.0
    observe(rig)  # baseline private observer accepts finite negative wall clocks
    d = rig.diagnostics
    expected = baseline_snapshot(d, rig.row, "config")
    assert expected["availability"] == "available"
    before = state(d)
    public = d.observation_view(wall=-10.0, monotonic=rig.clock.tick)
    assert public == empty_public_observation(unknown=True) and state(d) == before
    evaluator = Mock(wraps=d._evaluate_currentness)
    monkeypatch.setattr(d, "_evaluate_currentness", evaluator)
    actual = ServiceDiagnostics.snapshot(d, rig.row, "config")
    facts(
        "PSO-PRIVATE-NEGATIVE", output_matches_baseline=actual == expected,
        private_availability=actual["availability"],
        shared_evaluator_calls=evaluator.call_count,
        private_context_supplied=evaluator.call_args.kwargs["context"] is not None,
        public_minute=public["last_observed_minute"], complete_state_unchanged=state(d) == before,
    )
    assert actual == expected and state(d) == before
    assert evaluator.call_count == 1 and evaluator.call_args.kwargs["context"] is not None
