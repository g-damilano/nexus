"""LOG-Q real protected caller, synthetic retry/facade setup, no sockets/browser.

Reuses canonical Requests streaming dispatcher and qualified real-Loguru preload.
Owned source attachment and generated state happen before the read boundary.
"""
import asyncio
from copy import deepcopy
from datetime import datetime, timezone
from functools import partial
import hashlib
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch, call

from multidict import CIMultiDict
import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.server import create_app, SESSION_HEADER
from nexus.observability.runtime_logs import RuntimeLogSource
from nexus.utilities.logger import _logger
from tests.test_management_service_control_http import Requests
from tests.test_runtime_log_api import assert_protected


PATH = "/api/runtime-logs/query"
QUERY = {"from_utc": None, "to_utc": None, "severity": "error", "limit": 64, "export": False}
INVALID = {"error": "Invalid runtime log query.", "reason": "invalid_runtime_log_query"}
UNAVAILABLE = {"error": "Runtime log source unavailable.", "state": "unavailable",
               "coverage": "connection_executor_attempt_failure_only"}
ATTACHMENT = 'attachment; filename="nexus-runtime-retry-log-query.json"'
T0, T1, T2 = ("2026-12-11T12:00:00.000000Z", "2026-12-11T12:00:00.000001Z",
              "2026-12-11T12:00:00.000002Z")


@pytest.fixture
def env(tmp_path, monkeypatch):
    import tests.test_management_service_control_http as canonical
    source = RuntimeLogSource()
    state = prepare_state(tmp_path / "state")
    with patch.object(canonical, "create_app", partial(create_app, runtime_log_source=source)):
        browser = Requests(state)
    manager = inspect.getclosurevars(browser.app.middlewares[0]).nonlocals["manager"]
    e = SimpleNamespace(source=source, state=state, browser=browser, manager=manager,
                        request=None, hook=None)
    original = canonical.make_mocked_request
    def request(*args, **kwargs):
        # The canonical mock dispatcher has no real transport. Give this caller
        # an explicit not-closing transport, not an unknown truthy Mock answer.
        kwargs["transport"] = Mock(is_closing=Mock(return_value=False),
                                   get_extra_info=Mock(return_value=None))
        req = original(*args, **kwargs)
        e.request = req
        if e.hook is not None:
            e.hook(req)
        return req
    monkeypatch.setattr(canonical, "make_mocked_request", request)
    source.attach(_logger)
    try:
        yield e
    finally:
        source.close()


def seed(e, stamps=(T0,)):
    for attempt, text in enumerate(stamps, 1):
        stamp = datetime.fromisoformat(text[:-1] + "+00:00")
        _logger.patch(lambda record, stamp=stamp: record.update(time=stamp)).bind(
            module="ConnectionExecutor").error("Executor attempt failed", attempt=attempt, dry_run=True)


def envelope(snapshot, query=QUERY, selected=None, matched=None):
    rows = snapshot["rows"] if selected is None else selected
    return {
        "contract": "nexus.runtime-log-query/1", "rows": rows,
        "query": {key: query[key] for key in ("from_utc", "to_utc", "severity", "limit")},
        "query_coverage": "retrieved_snapshot64_only_not_complete_window_or_history",
        "retrieved_count": len(snapshot["rows"]),
        "matched_count": len(rows) if matched is None else matched, "returned_count": len(rows),
        "query_truncated": (len(rows) if matched is None else matched) - len(rows),
        "source_snapshot": {key: value for key, value in snapshot.items() if key != "rows"},
    }


def safe(response):
    assert_protected(response)
    assert "Set-Cookie" not in response.headers
    assert "PRIVATE-CANARY" not in response.text


async def query(e, **changes):
    return await e.browser.request("POST", PATH, dict(QUERY, **changes))


@pytest.mark.asyncio
async def test_real_executor_logger_source_query_and_export_preserve_retry_and_old_get(env, monkeypatch):
    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utils.policies import RetryPolicy
    e = env
    await e.browser.login()
    executor, calls, result = ConnectionExecutor(dry_run=True), [], object()
    failure = RuntimeError("PRIVATE-CANARY")
    async def work():
        calls.append(len(calls) + 1)
        if len(calls) == 1:
            raise failure
        return result
    assert await executor.attempt_with_retry(work, endpoint="PRIVATE-CANARY",
        transaction_id="PRIVATE-CANARY", retry_policy=RetryPolicy(attempts=2, delay_seconds=0)) is result
    assert calls == [1, 2]
    async def terminal():
        raise failure
    with pytest.raises(RuntimeError) as caught:
        await executor.attempt_with_retry(terminal, endpoint="PRIVATE-CANARY",
            retry_policy=RetryPolicy(attempts=1, delay_seconds=0))
    assert caught.value is failure
    async def cancelled():
        raise asyncio.CancelledError
    with pytest.raises(asyncio.CancelledError):
        await executor.attempt_with_retry(cancelled, endpoint="PRIVATE-CANARY",
            retry_policy=RetryPolicy(attempts=1, delay_seconds=0))
    before = e.source.snapshot(64)
    assert len(before["rows"]) == 2
    real = e.source.snapshot
    spy = Mock(wraps=real)
    monkeypatch.setattr(e.source, "snapshot", spy)
    ordinary = await query(e)
    assert ordinary.status == 200 and json.loads(ordinary.text) == envelope(before)
    exported = await query(e, export=True)
    assert exported.status == 200 and exported.body == ordinary.body
    assert exported.headers["Content-Disposition"] == ATTACHMENT
    assert "Content-Disposition" not in ordinary.headers
    assert spy.call_args_list == [call(64), call(64)]
    assert real(64) == before
    for response in (ordinary, exported):
        safe(response)
        for forbidden in (e.browser.session, e.browser.csrf, str(e.state.key_path)):
            assert forbidden not in response.text
    # Existing GET read/export must still return the unwrapped exact source.
    get = await e.browser.request("GET", "/api/runtime-logs")
    old_export = await e.browser.request("GET", "/api/runtime-logs/export")
    assert get.body == old_export.body
    assert json.loads(get.text) == before and "Content-Disposition" not in get.headers
    assert old_export.headers["Content-Disposition"] == 'attachment; filename="nexus-runtime-retry-logs.json"'
    assert e.manager.events.sequence == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("lower,upper,limit,sequences,matched", [
    (T0, T2, 64, [1, 2, 3], 3), (T1, T1, 64, [2], 1),
    (T1, T2, 1, [3], 2), (None, T1, 1, [2], 2), (T2, None, 64, [3], 1),
])
async def test_aware_inclusive_microseconds_filter_before_limit(env, monkeypatch, lower, upper, limit, sequences, matched):
    e = env
    seed(e, (T0, T1, T2))
    await e.browser.login()
    before = e.source.snapshot(64)
    spy = Mock(wraps=e.source.snapshot)
    monkeypatch.setattr(e.source, "snapshot", spy)
    response = await query(e, from_utc=lower, to_utc=upper, limit=limit)
    assert response.status == 200
    selected = [row for row in before["rows"] if row["sequence"] in sequences]
    assert json.loads(response.text) == envelope(before, dict(QUERY, from_utc=lower, to_utc=upper, limit=limit),
                                               selected, matched)
    spy.assert_called_once_with(64)


@pytest.mark.asyncio
async def test_nonmonotonic_timestamps_keep_sequence_tail_and_real_ring_loss(env):
    e = env
    seed(e, (T2, T0, T1, T2))
    await e.browser.login()
    response = await query(e, from_utc=T2, to_utc=T2, limit=1)
    page = json.loads(response.text)
    assert [row["sequence"] for row in page["rows"]] == [4]
    assert (page["retrieved_count"], page["matched_count"], page["returned_count"], page["query_truncated"]) == (4, 2, 1, 1)
    # Actual facade records, not a claim that this volume setup used retry.
    e.source.close()
    e.source.attach(_logger)
    seed(e, [T0] * 270)
    before = e.source.snapshot(64)
    response = await query(e, from_utc=T1, limit=1)
    assert response.status == 200
    page = json.loads(response.text)
    assert page["rows"] == [] and page["retrieved_count"] == 64
    assert page["matched_count"] == page["query_truncated"] == 0
    assert page["source_snapshot"] == {key: value for key, value in before.items() if key != "rows"}
    assert page["source_snapshot"]["evicted"] == 14 and page["source_snapshot"]["truncated"] == 192
    assert page["source_snapshot"]["oldest_sequence"] == 19  # Prior4 sequences never reset.
    assert page["source_snapshot"]["latest_sequence"] == 274


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value", [
    ("from_utc", ""), ("from_utc", True), ("from_utc", 0), ("from_utc", []),
    ("from_utc", "2026-12-11"), ("from_utc", "2026-12-11T12:00:00Z"),
    ("from_utc", "2026-12-11T12:00:00.000001+00:00"),
    ("from_utc", "2026-12-11T12:00:00.000001z"),
    ("from_utc", "2026-12-11T12:00:60.000000Z"),
    ("from_utc", "2026-02-30T12:00:00.000000Z"),
    ("from_utc", "1969-12-31T23:59:59.999999Z"),
    ("to_utc", "9999-01-01T00:00:00.000000Z"),
    ("to_utc", "２０２６-12-11T12:00:00.000000Z"),
    ("severity", None), ("severity", "ERROR"), ("severity", "info"), ("severity", {}),
    ("limit", True), ("limit", 1.0), ("limit", "1"), ("limit", None), ("limit", 0), ("limit", 65),
    ("export", None), ("export", 0), ("export", 1), ("export", "false"),
])
async def test_invalid_semantics_never_reads_source(env, monkeypatch, field, value):
    e = env
    await e.browser.login()
    spy = Mock(side_effect=AssertionError("PRIVATE-CANARY"))
    monkeypatch.setattr(e.source, "snapshot", spy)
    response = await query(e, **{field: value})
    assert response.status == 400 and json.loads(response.text) == INVALID
    assert "Content-Disposition" not in response.headers
    safe(response)
    spy.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("field", list(QUERY))
async def test_all_fields_required(env, monkeypatch, field):
    e = env
    await e.browser.login()
    spy = Mock(side_effect=AssertionError("source"))
    monkeypatch.setattr(e.source, "snapshot", spy)
    body = dict(QUERY)
    body.pop(field)
    response = await e.browser.request("POST", PATH, body)
    assert response.status == 400 and json.loads(response.text) == INVALID
    spy.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["service", "correlation", "search", "path", "filename", "source", "credentials"])
async def test_no_unsupported_field_expansion(env, monkeypatch, field):
    e = env
    await e.browser.login()
    spy = Mock(side_effect=AssertionError("source"))
    monkeypatch.setattr(e.source, "snapshot", spy)
    response = await query(e, **{field: "PRIVATE-CANARY"})
    assert response.status == 400 and json.loads(response.text) == INVALID
    spy.assert_not_called()


@pytest.mark.asyncio
async def test_json_media_size_encoding_and_time_order(env, monkeypatch):
    e = env
    await e.browser.login()
    spy = Mock(side_effect=AssertionError("source"))
    monkeypatch.setattr(e.source, "snapshot", spy)
    for raw in (b'[]', b'null', b'{"x":1,"x":2}', b'{"x":{"a":1,"a":2}}', b'{"x":NaN}', b'not-json'):
        response = await e.browser.request("POST", PATH, raw=raw)
        assert response.status == 400 and json.loads(response.text) == INVALID
    assert (await query(e, from_utc=T2, to_utc=T0)).status == 400
    assert (await e.browser.request("POST", PATH, QUERY, headers={"Content-Type": "text/plain"})).status == 415
    assert (await e.browser.request("POST", PATH, raw=b" " * 17000)).status == 413
    assert (await e.browser.request("POST", PATH, QUERY, headers={"Content-Encoding": "gzip"})).status == 400
    spy.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("headers,status", [
    ({SESSION_HEADER: ""}, 401), ({SESSION_HEADER: "PRIVATE-CANARY"}, 401),
    ({SESSION_HEADER: "", "Cookie": "nexus_management_session=PRIVATE-CANARY"}, 401),
    ({"Host": "foreign.invalid"}, 403), ({"Origin": "http://foreign.invalid"}, 403),
    ({"Origin": ""}, 403), ({"Sec-Fetch-Site": "cross-site"}, 403),
    ({"Forwarded": "PRIVATE-CANARY"}, 403), ({"X-Nexus-CSRF": "PRIVATE-CANARY"}, 403),
])
async def test_shared_post_admission_precedes_source(env, monkeypatch, headers, status):
    e = env
    await e.browser.login()
    spy = Mock(side_effect=AssertionError("source"))
    monkeypatch.setattr(e.source, "snapshot", spy)
    response = await e.browser.request("POST", PATH, QUERY, headers=headers)
    assert response.status == status
    safe(response)
    spy.assert_not_called()


@pytest.mark.asyncio
async def test_query_strings_duplicate_security_headers_and_wrong_method(env, monkeypatch):
    e = env
    await e.browser.login()
    spy = Mock(side_effect=AssertionError("source"))
    monkeypatch.setattr(e.source, "snapshot", spy)
    for path in (PATH, "/api/runtime-logs", "/api/runtime-logs/export"):
        response = await e.browser.request("POST" if path == PATH else "GET", path + "?x=PRIVATE-CANARY", QUERY)
        assert response.status == 400
    from aiohttp.test_utils import make_mocked_request
    for name in ("Host", "Origin", SESSION_HEADER, "X-Nexus-CSRF", "Sec-Fetch-Site"):
        headers = CIMultiDict({"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                              SESSION_HEADER: e.browser.session, "X-Nexus-CSRF": e.browser.csrf})
        headers.add(name.lower(), "PRIVATE-CANARY")
        headers.add(name, "PRIVATE-CANARY")
        req = make_mocked_request("POST", PATH, headers=headers, app=e.browser.app)
        assert (await e.browser.app._handle(req)).status == 400
    assert (await e.browser.request("GET", PATH)).status == 405
    spy.assert_not_called()


class Hostile:
    def __init__(self):
        self.calls = []
    def __str__(self):
        self.calls.append("str")
        raise AssertionError
    def __repr__(self):
        self.calls.append("repr")
        raise AssertionError
    def __eq__(self, other):
        self.calls.append("eq")
        raise AssertionError
    __hash__ = object.__hash__


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", ["top", "keys", "extra", "rows", "overflow", "metadata_type",
    "metadata_value", "negative_count", "counter_overflow", "row_keys", "row_extra", "row_hostile",
    "row_bool", "row_time", "row_message", "row_context", "row_generation", "row_sequence",
    "sequence_latest", "sequence_oldest", "short_truncated", "empty_bounds"])
async def test_malformed_capture_fails_closed_before_even_nonmatching_rows(env, monkeypatch, bad):
    e = env
    seed(e)
    await e.browser.login()
    snapshot = e.source.snapshot(64)
    hostile = Hostile()
    if bad == "top": snapshot = hostile
    elif bad == "keys": snapshot[hostile] = "PRIVATE-CANARY"
    elif bad == "extra": snapshot["private"] = "PRIVATE-CANARY"
    elif bad == "rows": snapshot["rows"] = hostile
    elif bad == "overflow": snapshot["rows"] *= 65
    elif bad == "metadata_type": snapshot["state"] = hostile
    elif bad == "metadata_value": snapshot["coverage"] = "PRIVATE-CANARY"
    elif bad == "negative_count": snapshot["rejected"] = -1
    elif bad == "counter_overflow": snapshot["evicted"] = 1 << 63
    elif bad == "row_keys": snapshot["rows"][0] = {hostile: "PRIVATE-CANARY"}
    elif bad == "row_extra": snapshot["rows"][0]["private"] = "PRIVATE-CANARY"
    elif bad == "row_hostile": snapshot["rows"][0]["severity"] = hostile
    elif bad == "row_bool": snapshot["rows"][0]["attempt"] = True
    elif bad == "row_time": snapshot["rows"][0]["timestamp"] = "PRIVATE-CANARY"
    elif bad == "row_message": snapshot["rows"][0]["message"] = "PRIVATE-CANARY"
    elif bad == "row_context": snapshot["rows"][0]["execution_context"] = "non_dry_run_not_live_proof"
    elif bad == "row_generation": snapshot["rows"][0]["attach_generation"] += 1
    elif bad == "row_sequence": snapshot["rows"].append(dict(snapshot["rows"][0]))
    elif bad == "sequence_latest": snapshot["latest_sequence"] += 1
    elif bad == "sequence_oldest": snapshot["oldest_sequence"] = 2
    elif bad == "short_truncated": snapshot["truncated"] = 1
    else: snapshot["rows"] = []
    spy = Mock(return_value=snapshot)
    monkeypatch.setattr(e.source, "snapshot", spy)
    response = await query(e, from_utc=T2, export=True)
    assert response.status == 503 and json.loads(response.text) == UNAVAILABLE
    assert "Content-Disposition" not in response.headers and hostile.calls == []
    safe(response)
    spy.assert_called_once_with(64)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["none", "duck", "subclass", "failure", "serialize"])
async def test_unavailable_does_not_activate_or_export(env, monkeypatch, kind):
    import nexus.management.server as server
    e = env
    await e.browser.login()
    spy = Mock(side_effect=RuntimeError("PRIVATE-CANARY"))
    if kind == "none": e.manager.runtime_log_source = None
    elif kind == "duck": e.manager.runtime_log_source = SimpleNamespace(snapshot=spy)
    elif kind == "subclass":
        class Derived(RuntimeLogSource): pass
        e.manager.runtime_log_source = Derived()
        monkeypatch.setattr(e.manager.runtime_log_source, "snapshot", spy)
    elif kind == "failure": monkeypatch.setattr(e.source, "snapshot", spy)
    else:
        original = server.web.json_response
        def serialize(data, **kwargs):
            if data.get("contract") == "nexus.runtime-log-query/1":
                raise ValueError("PRIVATE-CANARY")
            return original(data, **kwargs)
        monkeypatch.setattr(server.web, "json_response", serialize)
    response = await query(e, export=True)
    assert response.status == 503 and json.loads(response.text) == UNAVAILABLE
    assert "Content-Disposition" not in response.headers
    safe(response)
    assert spy.call_count == (1 if kind == "failure" else 0)


@pytest.mark.asyncio
@pytest.mark.parametrize("drift", ["close", "reattach", "replace"])
async def test_one_snapshot_drift_never_merges_or_retries(env, monkeypatch, drift):
    e = env
    seed(e)
    await e.browser.login()
    real = e.source.snapshot
    before = real(64)
    other = RuntimeLogSource()
    other_spy = Mock(side_effect=AssertionError("replacement must not be read"))
    monkeypatch.setattr(other, "snapshot", other_spy)
    def capture(limit):
        value = real(limit)
        if drift == "replace":
            e.manager.runtime_log_source = other
        else:
            e.source.close()
            if drift == "reattach":
                e.source.attach(_logger)
        return value
    spy = Mock(side_effect=capture)
    monkeypatch.setattr(e.source, "snapshot", spy)
    response = await query(e)
    assert response.status == (503 if drift == "replace" else 200)
    if drift != "replace":
        assert json.loads(response.text) == envelope(before)
    spy.assert_called_once_with(64)
    other_spy.assert_not_called()


@pytest.mark.asyncio
async def test_detached_retained_and_reattached_empty_are_honest(env):
    e = env
    await e.browser.login()
    assert json.loads((await query(e)).text) == envelope(e.source.snapshot(64))
    seed(e)
    e.source.close()
    snapshot = e.source.snapshot(64)
    response = await query(e, export=True)
    assert json.loads(response.text) == envelope(snapshot)
    assert snapshot["state"] == "detached" and response.headers["Content-Disposition"] == ATTACHMENT
    e.source.attach(_logger)
    snapshot = e.source.snapshot(64)
    assert snapshot["discarded_on_attach"] == 1 and snapshot["rows"] == []
    assert json.loads((await query(e)).text) == envelope(snapshot)


@pytest.mark.asyncio
@pytest.mark.parametrize("where", ["body", "snapshot", "serialize", "csrf", "transport", "cancel"])
async def test_authority_rechecked_after_body_capture_serialization(env, monkeypatch, where):
    import nexus.management.server as server
    e = env
    await e.browser.login()
    real = e.source.snapshot
    def revoke():
        if where == "csrf":
            key = hashlib.sha256(e.browser.session.encode()).hexdigest()
            value = e.manager.admin.load()
            # The canonical store admits only 43-character CSRF values.
            value["sessions"][key]["csrf"] = "changed-csrf" + "x" * 31
            e.manager.admin.save(value)
        elif where == "transport":
            e.request.transport.is_closing.return_value = True
        elif where == "cancel":
            asyncio.current_task().cancel()
        else:
            e.manager.admin.revoke(e.browser.session)
    if where == "body":
        def hook(req):
            chunks = iter(e.browser.payload.readany.side_effect)
            async def read():
                chunk = next(chunks)
                revoke()
                return chunk
            e.browser.payload.readany.side_effect = read
        e.hook = hook
    def capture(limit):
        data = real(limit)
        if where in ("snapshot", "cancel"):
            revoke()
        return data
    spy = Mock(side_effect=capture)
    monkeypatch.setattr(e.source, "snapshot", spy)
    if where in ("serialize", "csrf", "transport"):
        original = server.web.json_response
        def serialize(data, **kwargs):
            response = original(data, **kwargs)
            if data.get("contract") == "nexus.runtime-log-query/1":
                revoke()
            return response
        monkeypatch.setattr(server.web, "json_response", serialize)
    if where == "cancel":
        task = asyncio.create_task(query(e, export=True))
        with pytest.raises(asyncio.CancelledError):
            await task
    else:
        response = await query(e, export=True)
        assert response.status == 401 and response.text == "Local login required."
        assert "Content-Disposition" not in response.headers
    assert spy.call_count == (0 if where == "body" else 1)


@pytest.mark.asyncio
async def test_read_noninterference_closed_copies_and_import_mirror_custody(env, monkeypatch):
    import nexus.management.server as server
    e = env
    seed(e)
    await e.browser.login()
    before, handle = e.source.snapshot(64), e.source._handle
    rows = e.source._rows
    source_identity = (id(e.source._rows), e.source._sequence, e.source._generation)
    files = {str(p.relative_to(e.state.directory)): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in e.state.directory.rglob("*") if p.is_file()}
    result = server._log_query_result(before, QUERY, None, None)
    result["rows"][0]["message"] = "PRIVATE-CANARY"
    result["source_snapshot"]["evicted"] = 999
    assert e.source.snapshot(64) == before
    poison = Mock(side_effect=AssertionError("PRIVATE-CANARY forbidden effect"))
    with monkeypatch.context() as scoped:
        for obj, names in [(e.source, ["attach", "close"]), (e.manager, ["service_status", "record_event"]),
                           (e.manager.store, ["snapshot", "_read", "_transact"]),
                           (e.manager.control, ["snapshot", "plan", "act"]),
                           (asyncio, ["create_task", "ensure_future"])]:
            for name in names:
                scoped.setattr(obj, name, poison)
        response = await query(e)
        assert response.status == 200
        poison.assert_not_called()
    assert e.source.snapshot(64) == before and e.source._handle == handle
    assert e.source._rows is rows
    assert (id(e.source._rows), e.source._sequence, e.source._generation) == source_identity
    assert e.manager.events.sequence == 0
    assert {str(p.relative_to(e.state.directory)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in e.state.directory.rglob("*") if p.is_file()} == files
    root = Path(__file__).resolve().parents[1]
    assert Path(server.__file__).resolve() == root / "src/nexus/management/server.py"
    assert (root / "src/nexus/management/server.py").read_bytes() == (root / "nexus/management/server.py").read_bytes()
