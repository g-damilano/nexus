"""Frozen18 semantic purposes against actual candidate aiohttp/core, no sockets.

Only inventory I/O is synthetic metadata. Real ConfigurationStore transactions,
unbound ManagedServiceControl, middleware, Request parser and event core run.
Original StubControl is used ONLY for the pre-existing routing contract E18.
"""
import asyncio
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from multidict import CIMultiDict
from nexus.management import server
from nexus.management.bootstrap import prepare_state
from nexus.management.events import ManagementEvents, EventRequestError
from nexus.management.service_control import ManagedServiceControl

ROOT = Path(__file__).resolve().parent
def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
protocol = module("original_real_byte_protocol", ROOT / "protocol_requests.py")
o = module("original_events_oracles", ROOT / "oracles.py")
PATHS = ("/api/events", "/api/events/export")
CANARY = "SYNTHETIC-RAW-SECRET-TRAFFIC-PROFILE-ERROR-PATH"


def manager_of(browser):
    return next(cell.cell_contents for cell in browser.app.middlewares[0].__closure__
                if isinstance(cell.cell_contents, server.Management))


class Context:
    def __init__(self, tmp):
        self.state = prepare_state(tmp / "state")
        self.clock = [1000.0]
        # Actual supported clock constructor, same core/class constants/policy.
        factory = lambda: ManagementEvents(clock=lambda: self.clock[0])
        with patch.object(server, "ManagementEvents", factory):
            self.browser = protocol.Requests(self.state,
                factory=lambda store, profiles: ManagedServiceControl(store, profiles))
        self.manager = manager_of(self.browser)
        self.core = self.manager.events
        self.responses = []

    async def request(self, method, path, body=None, **kwargs):
        response = await self.browser.request(method, path, body, **kwargs)
        self.responses.append(response)
        return response

    async def seed(self):
        await self.browser.login(self.state)
        for i, name in enumerate(("alpha", "beta")):
            await self.create(name, 19080 + i)

    async def create(self, name, port):
        revision = self.manager.store.snapshot()["revision"]
        # Only inventory I/O substituted. No .ovpn or personal inputs created.
        with patch.object(self.manager, "inventory", return_value=[
                {"endpoint_id": "synthetic:member", "status": "static_valid"}]):
            r = await self.request("POST", "/api/services", dict(
                expected_revision=revision, service_id=name, port=port,
                endpoint_ids=["synthetic:member"], region="*"))
        assert r.status == 200, "synthetic canonical fixture create failed"
        return r

    async def page(self, path=PATHS[0], filters=None, headers=None):
        values = {"X-Nexus-Events-" + k: v for k, v in (filters or {}).items()}
        values.update(headers or {})
        r = await self.request("GET", path, headers=values)
        assert r.status == 200, "expected actual bounded page"
        return json.loads(r.text)

    def append(self, outcome="allowed", service=None):
        self.clock[0] += 1
        self.core.append("plan", outcome, 500 if outcome == "failed" else 200,
                         service_id=service, action="start")

    def protected(self):
        return {p: p.read_bytes() for p in self.state.directory.rglob("*") if p.is_file()}


async def E01(c):
    await c.seed()
    config = c.manager.store.snapshot()
    with patch.object(c.manager, "inventory", return_value=[
            {"endpoint_id": "synthetic:member", "status": "static_valid"}]):
        edit = await c.request("PUT", "/api/services", dict(
            expected_revision=config["revision"], service_id="alpha", port=19100,
            endpoint_ids=["synthetic:member"], region="*"))
    snap = c.manager.control.snapshot()
    args = dict(service_id="alpha", action="start",
                expected_configuration_revision=snap["configuration_revision"],
                expected_control_revision=snap["control_revision"])
    plan = await c.request("POST", "/api/service-control/plan", args)
    action = await c.request("POST", "/api/service-control/action", args)
    page, export = await c.page(), await c.page(PATHS[1])
    events = page["events"]
    return dict(zip(o.CASES["E01"]["facts"], (
        edit.status == plan.status == 200 and action.status == 409 and len(events) == 5,
        page == export,
        [r["kind"] for r in events] == ["management.create"] * 2 + ["management.edit", "management.plan", "management.action"]
        and [r["outcome"] for r in events] == ["saved", "saved", "saved", "blocked", "rejected"]
        and [r["sequence"] for r in events] == list(range(1, 6))
        and all(r["runtime_applied"] is False for r in events),
        page["retention"] == "process_memory_only"
        and page["coverage"] == "management_operations_only_not_runtime_logs_or_health")))


async def E02(c):
    await c.seed()
    replies = []
    with patch.object(c.core, "page", wraps=c.core.page) as reader:
        for path in PATHS:
            for headers in ({server.SESSION_HEADER: ""}, {server.SESSION_HEADER: "wrong"},
                            {server.SESSION_HEADER: "", "Cookie": "nexus_management_session=" + c.browser.session}):
                replies.append(await c.request("GET", path, headers=headers))
        calls = reader.call_count
    return dict(zip(o.CASES["E02"]["facts"], (
        all(r.status == 401 for r in replies),
        all(c.browser.session not in r.text and c.browser.csrf not in r.text and "events" not in r.text for r in replies),
        calls == 0 and c.browser.payload.readany.call_count == 0,
        all(r.status == 401 for r in replies[-3:]))))


async def E03(c):
    await c.seed()
    bad = []
    for path in PATHS:
        for headers in ({"Host": "localhost:8765"}, {"Origin": "https://other.invalid"},
                        {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"},
                        {"Forwarded": "for=synthetic"}, {"X-Forwarded-Host": "synthetic.invalid"}):
            bad.append(await c.request("GET", path, headers=headers))
    # Original Requests always supplies Origin. A mapping override with None is
    # not a real header; use real mocked Request construction for absent Origin.
    from aiohttp.test_utils import make_mocked_request
    req = make_mocked_request("GET", PATHS[0], headers={
        "Host": "127.0.0.1:8765", server.SESSION_HEADER: c.browser.session}, app=c.browser.app)
    absent = await c.browser.app._handle(req)
    post = await c.request("POST", PATHS[0], {}, headers={"Origin": ""})
    return dict(zip(o.CASES["E03"]["facts"], (
        all(r.status == 403 for r in bad), absent.status == 200,
        post.status == 403, all(r.status == 403 for r in bad))))


async def E04(c):
    await c.seed()
    statuses, unread = [], []
    for path in PATHS:
        for value in ("", "wrong", "other-session-csrf"):
            r = await c.request("POST", path, {}, headers={"X-Nexus-CSRF": value})
            statuses.append(r.status)
            unread.append(c.browser.payload.readany.call_count == 0)
    good = await c.page()
    unsupported = await c.request("POST", PATHS[0], {})
    logout = await c.request("POST", "/api/logout", {})
    return dict(zip(o.CASES["E04"]["facts"], (
        all(s == 403 for s in statuses) and all(unread),
        c.core.sequence == 2 and unsupported.status == 405,
        len(good["events"]) == 2 and logout.status == 200,
        all(c.browser.session not in r.text and c.browser.csrf not in r.text for r in c.responses))))


async def E05(c):
    await c.seed()
    replies = []
    with patch.object(c.core, "page", wraps=c.core.page) as reader:
        for path in PATHS:
            for query in ("?limit=1", "?cursor=" + CANARY, "?token=" + CANARY):
                replies.append(await c.request("GET", path + query))
        count = reader.call_count
    return dict(zip(o.CASES["E05"]["facts"], (
        all(r.status == 400 for r in replies), all(CANARY not in r.text for r in replies),
        count == 0, c.core.sequence == 2 and all(r.headers["Cache-Control"] == "no-store" for r in replies))))


async def E06(c):
    await c.seed()
    old_session, old_csrf = c.browser.session, c.browser.csrf
    with patch("nexus.management.server.time.time", return_value=10**10):
        expired = [await c.request("GET", p) for p in PATHS]
    # Supported prepare_state reissues only a private owned bootstrap capability.
    state = prepare_state(c.state.directory)
    await c.browser.login(state)
    replacement_session = c.browser.session
    stale = await c.request("GET", PATHS[0], headers={server.SESSION_HEADER: old_session})
    before = c.core.sequence
    repeated = [await c.page(PATHS[1]) for _ in range(2)]
    logout = await c.request("POST", "/api/logout", {})
    revoked = await c.request("GET", PATHS[1])
    new_browser = protocol.Requests(prepare_state(c.state.directory))
    restart_stale = await new_browser.request("GET", PATHS[0], headers={
        server.SESSION_HEADER: replacement_session, "X-Nexus-CSRF": old_csrf})
    return dict(zip(o.CASES["E06"]["facts"], (
        all(r.status == 401 for r in expired) and stale.status == revoked.status == restart_stale.status == 401,
        len(repeated[0]["events"]) == 2 and logout.status == 200,
        replacement_session != old_session and restart_stale.status == 401,
        repeated[0] == repeated[1] and before == c.core.sequence)))


async def E07(c):
    await c.seed()
    valid = [(limit, await c.page(filters={"Limit": str(limit)})) for limit in (1, 128)]
    bad = []
    for value in ("0", "129", "999999999", "-1", "True", "1.0", "01", ""):
        bad.append(await c.request("GET", PATHS[0], headers={"X-Nexus-Events-Limit": value}))
    for filters in ({"limit": True}, {"limit": 1}, {"limit": "129"}, {"unknown": "x"}):
        with pytest.raises(EventRequestError):
            c.core.page(filters)
    malformed = []
    for raw in (b'{"service_id":"alpha","service_id":"beta"}', b'{"unexpected":NaN}', b"[]"):
        malformed.append(await c.request("POST", "/api/services", raw=raw))
    unknown = await c.request("GET", PATHS[0], headers={"X-Nexus-Events-Unknown": CANARY})
    # The old helper's dict.update cannot represent duplicate headers. This is
    # the same real aiohttp boundary, with a genuine multi-value header object.
    from aiohttp.test_utils import make_mocked_request
    duplicate_headers = CIMultiDict({
        "Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
        server.SESSION_HEADER: c.browser.session})
    duplicate_headers.add("X-Nexus-Events-Limit", "1")
    duplicate_headers.add("x-nexus-events-limit", "2")
    duplicate = await c.browser.app._handle(make_mocked_request(
        "GET", PATHS[1], headers=duplicate_headers, app=c.browser.app))
    huge = await c.request("POST", "/api/services", raw=b'{"raw":"' + b"x" * 17000 + b'"}')
    return dict(zip(o.CASES["E07"]["facts"], (
        all(len(p["events"]) == min(n, 2) for n, p in valid),
        all(r.status == 400 for r in bad),
        all(r.status == 400 for r in malformed) and unknown.status == duplicate.status == 400,
        huge.status == 413 and c.browser.app._client_max_size == 16 * 1024)))


async def E08(c):
    await c.seed()
    for _ in range(7):
        c.append()
    all_rows, cursor, pages = [], None, []
    for _ in range(5):
        f = {"Limit": "2"}
        if cursor:
            f["Cursor"] = cursor
        p = await c.page(filters=f)
        pages.append(p)
        all_rows += p["events"]
        cursor = p["cursor"]
        if not p["has_more"]:
            break
    invalid = [await c.request("GET", PATHS[0], headers={"X-Nexus-Events-Cursor": value})
               for value in ("bad", c.core.generation + ":999", c.core.generation + ":-1")]
    old = await c.page(filters={"Cursor": "0" * 32 + ":1", "Limit": "2"})
    return dict(zip(o.CASES["E08"]["facts"], (
        [r["sequence"] for r in all_rows] == list(range(1, 10)),
        all(r.status == 400 for r in invalid),
        all(len(p["events"]) <= 2 for p in pages),
        old["gap"] == "generation_changed" and len(old["events"]) == 2)))


async def E09(c):
    await c.seed()
    for outcome in ("allowed", "blocked", "failed"):
        c.append(outcome)
    rows = (await c.page())["events"]
    lo, hi = rows[-2]["timestamp"], rows[-1]["timestamp"]
    severity = await c.page(filters={"Severity": "error"})
    time_page = await c.page(filters={"Since": lo, "Until": hi})
    combined = await c.page(PATHS[1], {"Severity": "warning", "Since": lo, "Until": hi})
    bad = []
    for f in ({"Severity": "debug"}, {"Since": "NaN"}, {"Since": hi, "Until": lo},
              {"Until": "2026-02-31T00:00:00.000000Z"}):
        bad.append(await c.request("GET", PATHS[0], headers={"X-Nexus-Events-" + k: v for k, v in f.items()}))
    return dict(zip(o.CASES["E09"]["facts"], (
        [r["sequence"] for r in severity["events"]] == [5],
        [r["sequence"] for r in time_page["events"]] == [4, 5],
        [r["sequence"] for r in combined["events"]] == [4],
        all(r.status == 400 for r in bad))))


async def E10(c):
    await c.seed()
    c.append("allowed", "alpha")
    c.append("failed", "beta")
    c.append("blocked")
    alpha = await c.page(filters={"Service": "alpha"})
    beta = await c.page(PATHS[1], {"Service": "beta", "Severity": "error"})
    body = dict(service_id="raw-private-alias", action="start",
                expected_configuration_revision=c.manager.store.snapshot()["revision"], expected_control_revision=0)
    await c.request("POST", "/api/service-control/plan", body)
    latest = (await c.page())["events"][-1]
    return dict(zip(o.CASES["E10"]["facts"], (
        c.manager.event_service("alpha") == "alpha" and c.manager.event_service("raw-private-alias") is None,
        [r["sequence"] for r in alpha["events"]] == [1, 3]
            and [r["sequence"] for r in beta["events"]] == [4],
        (await c.page())["events"][-2]["service_id"] is None,
        latest["service_id"] is None and "raw-private-alias" not in json.dumps(latest))))


async def E11(c):
    await c.seed()
    body = dict(service_id=CANARY, action="start", expected_configuration_revision=CANARY, expected_control_revision=0)
    await c.request("POST", "/api/service-control/plan", body)
    with patch.object(c.manager.control, "plan", side_effect=RuntimeError(CANARY)):
        failure = await c.request("POST", "/api/service-control/plan", dict(body, service_id="alpha"))
    before = c.core.sequence
    c.core.record("plan", "failed", 500, private_body=CANARY)
    malformed = await c.request("GET", PATHS[0], headers={"X-Nexus-Events-Private": CANARY})
    page, export = await c.page(), await c.page(PATHS[1])
    encoded = json.dumps([page, export, list(c.core._rows)]).encode()
    fields = {"event_id", "sequence", "timestamp", "severity", "kind", "outcome", "message",
              "service_id", "action", "http_status", "scope", "runtime_applied"}
    return dict(zip(o.CASES["E11"]["facts"], (
        o.no_canaries(encoded, [CANARY.encode()]) and all(CANARY not in r.text for r in c.responses),
        c.core.sequence == before and c.core.delivery_failures == 1 and failure.status == 500,
        all(set(r) == fields and r["message"] == c.core.OUTCOMES[r["outcome"]][1] for r in page["events"]),
        malformed.status == 400 and CANARY not in failure.text
        and c.responses[-1].headers["Content-Disposition"] == 'attachment; filename="nexus-management-events.json"'))))


async def E12(c):
    await c.seed()
    await c.create("token-shaped-canonical", 19082)
    permitted = await c.page(filters={"Service": "token-shaped-canonical"})
    await c.request("POST", "/api/service-control/plan", dict(
        service_id="synthetic-private-alias", action="stop",
        expected_configuration_revision="", expected_control_revision=0))
    unknown = await c.request("GET", PATHS[1], headers={"X-Nexus-Events-Service": "synthetic-private-alias"})
    p = await c.page()
    return dict(zip(o.CASES["E12"]["facts"], (
        len(permitted["events"]) == 1 and permitted["events"][0]["service_id"] == "token-shaped-canonical",
        "synthetic-private-alias" not in json.dumps(p),
        unknown.status == 400 and "synthetic-private-alias" not in unknown.text,
        permitted["events"][0]["message"] == "Desired configuration saved; runtime not applied.")))


async def E13(c):
    await c.seed()
    before = await c.page()
    c.state.config_path.write_text("{")
    corrupted = c.state.config_path.read_bytes()
    with patch.object(c.manager.store, "snapshot", wraps=c.manager.store.snapshot) as snapshot:
        pages = [await c.page(p) for p in PATHS]
        unfiltered_calls = snapshot.call_count
    bad = await c.request("GET", PATHS[0], headers={"X-Nexus-Events-Service": "alpha"})
    malformed = await c.request("GET", PATHS[1], headers={"X-Nexus-Events-Service": CANARY})
    # Existing canonical lookup must not fall back to the requested private name.
    provenance = c.manager.event_service("unproven-private-alias")
    return dict(zip(o.CASES["E13"]["facts"], (
        pages == [before, before] and unfiltered_calls == 0,
        len(pages[0]["events"]) == 2 and pages[0]["coverage"].endswith("not_runtime_logs_or_health"),
        provenance is None and bad.status == 503 and malformed.status == 400,
        c.state.config_path.read_bytes() == corrupted)))


async def E14(c):
    await c.seed()
    cursor = (await c.page())["cursor"]
    for _ in range(515):
        c.append()
    p = await c.page(filters={"Limit": "128", "Cursor": cursor})
    export = await c.page(PATHS[1], {"Limit": "128", "Cursor": cursor})
    return dict(zip(o.CASES["E14"]["facts"], (
        len(c.core._rows) == c.core.CAPACITY == 512 and p["capacity"] == 512,
        len(p["events"]) == 128 and len(c.responses[-1].body) < 128 * 2048 and export == p,
        p["gap"] == "evicted" and p["evicted"] == 5 and p["oldest_sequence"] == 6,
        p["latest_sequence"] == 517 and p["has_more"] is True and p["retention"] == "process_memory_only")))


async def E15(c):
    await c.seed()
    old = await c.page()
    browser = protocol.Requests(prepare_state(c.state.directory))
    await browser.login(c.state)
    r = await browser.request("GET", PATHS[0], headers={"X-Nexus-Events-Cursor": old["cursor"]})
    current = json.loads(r.text)
    stale = await browser.request("GET", PATHS[1], headers={server.SESSION_HEADER: c.browser.session})
    return dict(zip(o.CASES["E15"]["facts"], (
        current["events"] == [] and current["latest_sequence"] == 0,
        current["gap"] == "generation_changed" and current["generation"] != old["generation"],
        stale.status == 401 and current["gap"] == "generation_changed",
        current["retention"] == "process_memory_only"
            and current["coverage"] == "management_operations_only_not_runtime_logs_or_health")))


async def E16(c):
    await c.seed()
    p = await c.page()
    original = c.protected()
    with patch.object(c.manager.control, "plan", wraps=c.manager.control.plan) as plan, \
         patch.object(c.manager.control, "act", wraps=c.manager.control.act) as act, \
         patch.object(c.manager.store, "create_service", wraps=c.manager.store.create_service) as create, \
         patch.object(c.manager.store, "edit_service", wraps=c.manager.store.edit_service) as edit:
        pages = [await c.page(path) for _ in range(3) for path in PATHS]
        no_calls = all(mock.call_count == 0 for mock in (plan, act, create, edit))
    return dict(zip(o.CASES["E16"]["facts"], (
        c.core.sequence == 2, pages == [p] * 6, no_calls, c.protected() == original)))


async def E17(c):
    await c.seed()
    # GET routes and page are synchronous (no awaited reader seam). Actual
    # completion followed by intentionally discarded response tests delivery loss,
    # not a fabricated cancel API or cancellation of any control operation.
    p = await c.page()
    count = c.core.sequence
    task = asyncio.create_task(c.request("GET", PATHS[1]))
    delivered = await task
    delivered = None
    again = await c.page()
    return dict(zip(o.CASES["E17"]["facts"], (
        task.done() and not task.cancelled() and delivered is None,
        c.core.sequence == count, again == p,
        not [t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()])))


async def E18(c):
    state = prepare_state(c.state.directory / "routing-only")
    b = protocol.Requests(state)  # ORIGINAL declared StubControl, routing only.
    await b.login(state)
    args = dict(service_id="test-service", action="start", expected_configuration_revision="revision",
                expected_control_revision=0)
    plan = await b.request("POST", "/api/service-control/plan", args)
    action = await b.request("POST", "/api/service-control/action", dict(args, impact_token="synthetic-impact"))
    exact = b.control.plan.call_args.kwargs == args and b.control.act.call_args.kwargs == dict(args, impact_token="synthetic-impact")
    csrf = await b.request("POST", "/api/history/preview", {}, headers={"X-Nexus-CSRF": ""})
    unread = b.payload.readany.call_count == 0
    malformed = await b.request("POST", "/api/history/preview", {})
    headers = action.headers
    with patch.object(b.control, "plan", side_effect=RuntimeError(CANARY)):
        error = await b.request("POST", "/api/service-control/plan", args)
    return dict(zip(o.CASES["E18"]["facts"], (
        exact and json.loads(plan.text) == {"stub_plan": True} and json.loads(action.text) == {"stub_action": True},
        csrf.status == 403 and unread and malformed.status == 400,
        headers["Cache-Control"] == "no-store" and headers["X-Content-Type-Options"] == "nosniff"
            and headers["X-Frame-Options"] == "DENY" and headers["Referrer-Policy"] == "no-referrer"
            and headers["Content-Security-Policy"] == "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
        error.status == 500 and json.loads(error.text) == {"error": "Management could not complete the operation."}
            and CANARY not in error.text)))


@pytest.mark.parametrize("case", list(o.CASES))
def test_frozen_semantic_case(case, tmp_path):
    async def scenario():
        c = Context(tmp_path)
        result = await globals()[case](c)
        out = ROOT / "output" / (case + ".json")
        assert not out.exists(), "never overwrite a case attempt"
        # Public facts/counts only; raw responses, generations and state local.
        out.write_text(json.dumps(dict(case=case, facts=result,
            request_count=len(c.responses), statuses=dict(Counter(str(r.status) for r in c.responses)),
            outcome="PASS" if o.assess(case, result) else "FAIL"), indent=2) + "\n")
        assert o.assess(case, result) is True, "frozen semantic critical fact failed"
    asyncio.run(scenario())
