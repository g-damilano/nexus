"""PSO bounded offline replay. Synthetic begin/completion precedes poisoned GET.

No listener/VPN/probe; existing fixtures generate isolated profiles/state only.
Private parity reference is the literal baseline snapshot algorithm at a1f17bcd.
"""
import asyncio
from collections import OrderedDict, deque
from copy import deepcopy
import hashlib
import inspect
import json
import math
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from aiohttp.test_utils import make_mocked_request
from multidict import CIMultiDict
import pytest

from nexus.management.diagnostics import ServiceDiagnostics
from nexus.management.diagnostic_history import DiagnosticHistoryStore
from nexus.management.service_control import ServiceIntent
from nexus.management.status_projection import (
    empty_public_observation, project_public_status, StatusProjectionRefusal,
)
from nexus.management.server import SESSION_HEADER
from tests.test_service_diagnostics import diagnostic, request
from tests.test_service_diagnostics_review import rig, observe, success
from tests.test_management_status_route import EXPECTED_STATUS


def view(r):
    return r.diagnostics.observation_view(wall=r.clock.wall, monotonic=r.clock.tick)


def state(d):
    """Copy value evidence, never deepcopy controller/binding objects."""
    return (
        [(name, id(row["binding"]), row["tick"], row.get("invalidated"),
          deepcopy({k: v for k, v in row.items() if k not in {"binding", "tick", "invalidated"}}))
         for name, row in d._records.items()],
        d._sequence, d._epoch, d.storage_state, id(d._store),
    )


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob("*") if p.is_file()}


def management(browser):
    return inspect.getclosurevars(browser.app.middlewares[0]).nonlocals["manager"]


def unknown_health(payload):
    assert payload["overall"] == payload["request_path"]["state"] == "unknown"
    assert [row["state"] for row in payload["components"]] == [
        "operational", "unknown", "unknown", "unknown"]
    assert all(flag is False for flag in payload["flags"].values())


@pytest.mark.parametrize("age,expected", [
    (0, "unverified"), (59.999, "unverified"), (60, "stale"), (61, "stale"),
    (-1, "unknown"), (float("nan"), "unknown"), (float("inf"), "unknown"),
    (None, "unknown"), (True, "unknown"),
])
def test_ttl_only_classifies_evidence_with_null_currentness(rig, monkeypatch, age, expected):
    observe(rig)
    d = rig.diagnostics
    tick = d._records["review"]["tick"]
    rig.clock.tick = tick + age if type(age) in (int, float) else age
    spy = Mock(wraps=d._evaluate_currentness)
    monkeypatch.setattr(d, "_evaluate_currentness", spy)
    before = state(d)
    result = view(rig)
    assert result == dict(state="unknown", evidence_kind="passive_runtime_request",
                         last_observed_minute=960, freshness=expected, binding="unknown",
                         incidents={"current": "unknown", "previous": "unknown"})
    assert spy.call_count == 1 and spy.call_args.kwargs == {"context": None}
    assert state(d) == before
    result["incidents"]["previous"] = "CANARY"
    assert view(rig)["incidents"]["previous"] == "unknown"


@pytest.mark.parametrize("wall", [None, True, -1, float("nan"), float("inf"), 10**12 + 1, 999])
def test_bad_wall_or_future_event_never_salvages_older_sample(rig, wall):
    observe(rig)
    rig.clock.wall = 1001
    observe(rig)
    rig.clock.wall = wall
    assert view(rig) == empty_public_observation(unknown=True)


@pytest.mark.parametrize("mutation", ["restore", "epoch", "invalidated", "adapter"])
def test_historical_precedes_ttl(rig, mutation):
    observe(rig, success(status_code=503))
    d = rig.diagnostics
    if mutation == "restore":
        d._restore_records(d._export_records(), "restart")
    elif mutation == "epoch":
        d._epoch = "a" * 32
    elif mutation == "invalidated":
        d._records["review"]["invalidated"] = True
    else:
        d.adapter = None
    rig.clock.tick = float("nan")
    before = state(d)
    result = view(rig)
    assert result["freshness"] == result["binding"] == "historical"
    assert result["last_observed_minute"] == 960
    assert result["incidents"] == {"current": "unknown", "previous": "request_issue_observed"}
    assert state(d) == before


@pytest.mark.parametrize("offset,eligible", [(0, True), (-0.001, False)])
def test_seven_day_memory_only_filter_does_not_retire_bytes(rig, offset, eligible):
    rig.clock.wall = 1_000_000
    observe(rig, success(status_code=503))
    rig.clock.wall += DiagnosticHistoryStore.RETENTION_SECONDS - offset
    assert rig.diagnostics._store is None
    before = state(rig.diagnostics)
    result = view(rig)
    assert (result["last_observed_minute"] is not None) is eligible
    assert result["incidents"]["previous"] == ("request_issue_observed" if eligible else "unknown")
    assert state(rig.diagnostics) == before


@pytest.mark.parametrize("incident_state", ["open", "resolved", "coverage_lost"])
def test_incidents_are_fixed_previous_only_and_independent_of_sample(rig, incident_state):
    observe(rig, success(status_code=503))
    record = rig.diagnostics._records["review"]
    record["incidents"][0]["state"] = incident_state
    record["history"].clear()
    before = state(rig.diagnostics)
    result = view(rig)
    assert result == dict(empty_public_observation(),
                         incidents={"current": "unknown", "previous": "request_issue_observed"})
    assert state(rig.diagnostics) == before


@pytest.mark.parametrize("bad", [
    "records", "history_bound", "incident_bound", "record_bound", "history_shape",
    "event_bool", "event_negative", "event_inf", "event_bound", "event_missing",
    "kind", "outcome", "epoch", "incident_time", "incident_reason", "incident_state",
])
def test_malformed_and_overflow_fail_closed_without_partial_projection(rig, bad):
    observe(rig, success(status_code=503))
    d = rig.diagnostics
    record = d._records["review"]
    event = record["history"][-1]
    if bad == "records":
        d._records = []
    elif bad == "history_bound":
        record["history"] = [deepcopy(event)] * 65
    elif bad == "incident_bound":
        record["incidents"] = list(record["incidents"]) * 33
    elif bad == "record_bound":
        d._records = OrderedDict((str(i), record) for i in range(129))
    elif bad == "history_shape":
        record["history"] = {}
    elif bad.startswith("event_"):
        values = {"event_bool": True, "event_negative": -1, "event_inf": float("inf"),
                  "event_bound": 10**12 + 1, "event_missing": None}
        event["observed_at"] = values[bad]
    elif bad == "kind":
        event["evidence"] = "CANARY"
    elif bad == "outcome":
        event["availability"] = "operational"
    elif bad == "epoch":
        event["epoch"] = None
    elif bad == "incident_time":
        record["incidents"][0]["last_observed_at"] = True
    elif bad == "incident_reason":
        record["incidents"][0]["reason"] = "CANARY"
    else:
        record["incidents"][0]["state"] = "CANARY"
    assert view(rig) == empty_public_observation(unknown=True)


@pytest.mark.parametrize("other,expected", [
    ("unknown", "unknown"), ("historical", "historical"), ("stale", "stale"),
    ("unverified", "unverified"),
])
def test_ties_are_conservative_outcome_order_and_identity_neutral(rig, other, expected):
    observe(rig)
    d = rig.diagnostics
    first = d._records["review"]
    second = {**first, "history": deepcopy(first["history"]), "incidents": deque()}
    second["history"][0]["availability"] = "degraded"
    if other == "unknown":
        second["tick"] = None
    elif other == "historical":
        second["binding"] = None
    elif other == "stale":
        second["tick"] -= 60
    for reverse in (False, True):
        rows = [("PRIVATE-A", first), ("PRIVATE-B", second)]
        d._records = OrderedDict(reversed(rows) if reverse else rows)
        result = view(rig)
        assert result["freshness"] == expected and result["binding"] == "unknown"
        assert result["last_observed_minute"] == 960
        unknown_health(project_public_status(result))
    first["binding"] = second["binding"] = None
    assert view(rig)["binding"] == "historical"


def test_zero_time_latest_outcome_neutral_and_read_does_not_refresh(rig):
    rig.clock.wall = 0
    observe(rig, success(status_code=503))
    assert view(rig)["last_observed_minute"] == 0
    rig.clock.wall = 121
    rig.clock.tick += 1
    observe(rig)
    for now in (121, 122, 180):
        rig.clock.wall = now
        result = view(rig)
        assert result["last_observed_minute"] == 120
        assert result["incidents"]["previous"] == "request_issue_observed"
        unknown_health(project_public_status(result))


@pytest.mark.parametrize("dns,state_name", [(None, "unknown"), (False, "unconfigured"), (True, "unknown")])
def test_v2_dns_exact_tristate(dns, state_name):
    assert project_public_status(dns_configured=dns)["components"][-1] == {
        "component": "dns", "state": state_name, "evidence": "unavailable"}


@pytest.mark.parametrize("dns", [0, 1, "", [], {}, "False"])
def test_v2_dns_rejects_other_falsy_types(dns):
    with pytest.raises(StatusProjectionRefusal):
        project_public_status(dns_configured=dns)


@pytest.mark.asyncio
@pytest.mark.parametrize("route", [19080, 19081])
@pytest.mark.parametrize("code", [200, 503])
async def test_actual_get_head_consumes_canonical_memory_with_whole_route_poison(
        diagnostic, monkeypatch, route, code):
    d = diagnostic
    # Real observer begin/completion, including redistribution, before poison.
    diag = d.adapter.diagnostics
    if route != 19080:
        # The shared fixture deliberately configures self-routing only. Qualify
        # synthetic redistribution explicitly; do not weaken canonical validation.
        d.proxy._port_redistribution[19080] = (route,)
    complete = diag.begin(d.proxy, {"proxy_port_route": route})
    assert complete is not None
    complete(dict(d.result, status_code=code))
    manager = management(d.browser)
    token = "synthetic-expired"
    manager.sessions[hashlib.sha256(token.encode()).hexdigest()] = (-1, "synthetic-csrf")
    sessions = dict(manager.sessions)
    binding = diag._records["a"]["binding"]
    before = state(diag), files(d.state.directory), dict(vars(manager.store))
    runtime_before = (dict(d.runtime._controllers), set(d.runtime.active_service_ids))
    calls = []
    evaluator = diag._evaluate_currentness
    def evaluate(*args, **kwargs):
        calls.append(kwargs["context"])
        return evaluator(*args, **kwargs)
    monkeypatch.setattr(diag, "_evaluate_currentness", evaluate)
    poisons = []
    def poison(obj, name):
        if hasattr(obj, name):
            mock = Mock(side_effect=AssertionError("PRIVATE POISON " + name))
            monkeypatch.setattr(obj, name, mock)
            poisons.append(mock)
    for obj, names in [
        (manager, ["session", "service_status"]),
        (manager.store, ["_read", "snapshot"]),
        (manager.control, ["snapshot", "action", "plan"]),
        (diag, ["snapshot", "_binding", "_retention", "_persist", "begin", "attach_store"]),
        (diag._store, ["load", "save"]),
        (d.adapter, ["validate", "profile_fingerprints", "snapshot", "start", "stop"]),
        (d.proxy, ["_validate_service_route"]),
        (asyncio, ["create_task", "ensure_future"]),
    ]:
        for name in names:
            poison(obj, name)
    # Exercise the admin-private dependency too, without installing credentials.
    manager.admin = SimpleNamespace(load=Mock(side_effect=AssertionError("PRIVATE AUTH")),
                                    session=Mock(side_effect=AssertionError("PRIVATE AUTH SESSION")))
    poisons.extend([manager.admin.load, manager.admin.session])
    expected = deepcopy(EXPECTED_STATUS)
    expected["request_path"] = {
        "state": "unknown", "evidence_kind": "passive_runtime_request",
        "last_observed_minute": 960, "freshness": "unverified", "binding": "unknown",
        "incidents": {"current": "unknown",
                      "previous": "request_issue_observed" if code == 503 else "unknown"},
    }
    for method in ("GET", "HEAD"):
        for supplied in ("", token, "malformed"):
            response = await d.browser.request(method, "/status", origin=None, csrf=False,
                headers={SESSION_HEADER: supplied, "Cookie": "nexus=malformed"})
            assert response.status == 200
            assert json.loads(response.text) == expected
            assert response.headers["Cache-Control"] == "no-store"
            assert "Set-Cookie" not in response.headers
    assert calls == [None] * 6
    for mock in poisons:
        mock.assert_not_called()
    assert manager.sessions == sessions
    assert state(diag) == before[0] and files(d.state.directory) == before[1]
    # Poison function assignments are the only intentional store differences.
    for name, value in before[2].items():
        assert vars(manager.store)[name] is value
    assert diag._records["a"]["binding"] is binding
    assert (dict(d.runtime._controllers), set(d.runtime.active_service_ids)) == runtime_before


@pytest.mark.asyncio
async def test_status_admission_preserves_host_origin_query_duplicate_and_api_gates(diagnostic, monkeypatch):
    d = diagnostic
    manager = management(d.browser)
    resolver = Mock(return_value=None)
    monkeypatch.setattr(manager, "session", resolver)
    for kwargs, path, code in [
        ({"host": "hostile.invalid"}, "/status", 403),
        ({"origin": "http://hostile.invalid"}, "/status", 403),
        ({"headers": {"Sec-Fetch-Site": "cross-site"}}, "/status", 403),
        ({"headers": {"X-Forwarded-For": "127.0.0.1"}}, "/status", 403),
        ({}, "/status?token=CANARY", 400),
    ]:
        for method in ("GET", "HEAD"):
            response = await d.browser.request(method, path, **kwargs)
            assert response.status == code and response.headers["Cache-Control"] == "no-store"
    for header in ("Host", "Origin", "Sec-Fetch-Site", SESSION_HEADER, "X-Nexus-CSRF"):
        headers = CIMultiDict({"Host": manager.host})
        headers.add(header, "duplicate")
        headers.add(header.lower(), "duplicate")
        for method in ("GET", "HEAD"):
            req = make_mocked_request(method, "/status", headers=headers, app=d.browser.app)
            match = await d.browser.app.router.resolve(req)
            req._match_info = match
            handler = d.browser.app._handle
            response = await handler(req)
            assert response.status == 400
    resolver.assert_not_called()
    assert (await d.browser.request("GET", "/api/status")).status == 401
    assert resolver.call_count == 1
    assert (await d.browser.request("POST", "/status")).status == 403
    assert resolver.call_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["clock", "monotonic", "view", "missing"])
async def test_route_fallback_never_echoes_failure_or_invents_time(diagnostic, monkeypatch, failure):
    manager = management(diagnostic.browser)
    if failure == "missing":
        manager.diagnostics = None
    else:
        name = {"clock": "clock", "monotonic": "monotonic", "view": "observation_view"}[failure]
        monkeypatch.setattr(manager.diagnostics, name, Mock(side_effect=RuntimeError("PRIVATE CANARY")))
    response = await diagnostic.browser.request("GET", "/status")
    expected = deepcopy(EXPECTED_STATUS)
    expected["request_path"]["freshness"] = "unknown"
    assert response.status == 200 and json.loads(response.text) == expected


def test_allowlist_detached_from_every_private_canary(rig):
    observe(rig, success(status_code=503))
    d = rig.diagnostics
    record = d._records.pop("review")
    d._records["CANARY service/address/port/profile/user/client/secret"] = record
    for row in [record, *record["history"], *record["incidents"]]:
        row["PRIVATE CANARY"] = {"raw": ["CANARY", "CANARY"]}
    for key in ("configuration_revision", "generation", "desired_revision", "sequence"):
        record["history"][0][key] = "CANARY"
    for key in ("incident_id", "started_at", "resolved_at", "generation", "epoch"):
        record["incidents"][0][key] = "CANARY"
    result = view(rig)
    assert result["incidents"]["previous"] == "request_issue_observed"
    assert "CANARY" not in json.dumps(project_public_status(result))
    result["incidents"]["previous"] = "CANARY"
    assert "CANARY" not in json.dumps(project_public_status(view(rig)))
    hostile = dict(view(rig), private="CANARY")
    assert project_public_status(hostile)["request_path"] == empty_public_observation(unknown=True)


def baseline_snapshot(self, row, configuration_revision, *, historical_only=False):
    """Literal a1f17bcd snapshot reference, not a second production evaluator."""
    if self._retention():
        self._persist()
    result = dict(availability="unknown", last_observation=None, history=[], incidents=[],
                  observation_coverage="not_collected", fresh_for_seconds=0,
                  history_truncated=False, incidents_truncated=False,
                  gaps=[], gaps_truncated=False, current_generation=None,
                  history_storage=self.storage_state,
                  retention_seconds=self._store.RETENTION_SECONDS if self._store else None,
                  reason="No retained bound live runtime request observations are available.")
    record = self._records.get(row["service_id"])
    if record is None:
        return result
    tick = self.monotonic()
    age = tick - record["tick"] if record["tick"] is not None else None
    event = record["history"][-1] if record["history"] else None
    binding = record["binding"]
    valid = False
    generation_current = False
    try:
        wall = self.clock()
        intent = ServiceIntent(row["service_id"], configuration_revision,
                               row["desired_revision"], row["port"],
                               tuple(row["endpoint_ids"] or ()), row["region"])
        generation_current = (not historical_only and binding is not None
                              and intent == binding[0][0]
                              and self._binding(binding[2], binding[0][1].port) == binding)
        valid = (generation_current and event is not None
                 and not record.get("invalidated", False)
                 and type(age) in (int, float) and math.isfinite(age)
                 and 0 <= age < self.TTL
                 and type(wall) in (int, float) and math.isfinite(wall)
                 and wall >= event["observed_at"])
    except Exception:
        pass
    result.update(last_observation=deepcopy(event), history=deepcopy(list(record["history"])),
                  incidents=deepcopy(list(record["incidents"])),
                  observation_coverage="bounded_retained_request_samples",
                  history_truncated=record["dropped"] > 0,
                  incidents_truncated=record["incidents_dropped"] > 0,
                  gaps=deepcopy(list(record["gaps"])), gaps_truncated=record["gaps_dropped"] > 0,
                  current_generation=self._generation(binding) if generation_current else None,
                  reason="Observations are stale or no longer bound to current runtime intent.")
    if valid:
        result.update(availability=event["availability"], fresh_for_seconds=self.TTL - age,
                      reason="Last completed live runtime request; not continuous monitoring or uptime.")
    else:
        record["invalidated"] = True
        for incident in record["incidents"]:
            if incident["state"] == "open":
                incident["state"] = "coverage_lost"
        for incident in result["incidents"]:
            if incident["state"] == "open":
                incident["state"] = "coverage_lost"
    for item in result["history"] + result["incidents"]:
        item["before_restart"] = item["epoch"] != self._epoch
    return result


@pytest.mark.parametrize("case", [
    "valid", "ttl", "negative_age", "nan_age", "negative_wall", "bad_tick", "bad_event",
    "foreign", "member", "profile", "controller", "restore", "historical", "expired_store",
    "expired_memory",
])
def test_authenticated_matched_baseline_outputs_effects_and_public_insertion(rig, monkeypatch, case):
    observe(rig, success(status_code=503))
    d = rig.diagnostics
    revision, historical = "config", False
    if case == "ttl":
        rig.clock.tick += 60
    elif case == "negative_age":
        rig.clock.tick -= 1
    elif case == "nan_age":
        rig.clock.tick = float("nan")
    elif case == "negative_wall":
        rig.clock.wall = -1
    elif case == "bad_tick":
        rig.clock.tick = "bad"
    elif case == "bad_event":
        d._records["review"]["history"][-1]["observed_at"] = "bad"
    elif case == "foreign":
        revision = "foreign"
    elif case == "member":
        rig.row["endpoint_ids"] = ["other"]
    elif case == "profile":
        rig.adapter.profile_fingerprints = lambda intent: (("one", "changed"),)
    elif case == "controller":
        rig.runtime._controllers[8000] = object()
    elif case == "restore":
        d._restore_records(d._export_records(), "restart")
    elif case == "historical":
        historical = True
    elif case.startswith("expired"):
        rig.clock.wall += DiagnosticHistoryStore.RETENTION_SECONDS + 1
        if case == "expired_store":
            d._store = SimpleNamespace(RETENTION_SECONDS=DiagnosticHistoryStore.RETENTION_SECONDS,
                                       save=Mock())
    def copy_records():
        return OrderedDict((name, {k: v if k == "binding" else deepcopy(v)
                                   for k, v in row.items()}) for name, row in d._records.items())
    original = copy_records()
    retention, persist = d._retention, d._persist
    retention_spy, persist_spy = Mock(wraps=retention), Mock(wraps=persist)
    monkeypatch.setattr(d, "_retention", retention_spy)
    monkeypatch.setattr(d, "_persist", persist_spy)
    def run(method):
        try:
            output = method(d, rig.row, revision, historical_only=historical)
            error = None
        except Exception as exc:
            output, error = None, type(exc)
        return output, error, state(d), retention_spy.call_count, persist_spy.call_count
    expected = run(baseline_snapshot)
    d._records = original
    retention_spy.reset_mock()
    persist_spy.reset_mock()
    # Public insertion cannot affect later private output/effects, even bad clocks.
    view(rig)
    actual = run(ServiceDiagnostics.snapshot)
    assert actual == expected
    if case == "foreign":
        assert d.snapshot(rig.row, "config")["availability"] == "unknown"
