"""V10 public /status HTML representation slice (backend, bounded).

In-process aiohttp mocked requests only: no listening socket, no DOM engine,
no browser, no network, no live VPN/SSH/Docker. The JSON representation keeps
its frozen oracle; the HTML representation is pure escaped server rendering of
the SAME closed public projection. Preview fixture content (demo selector,
fictional services A/B/C, waveform samples, static dates) is deliberately
absent; visual matching remains a separate held qualification.

Source requirements: DEPLOYMENT-SPECIFICATION.md Sec. 0.6 / ND-08 login-free
sanitized surface; design-system README canonical assets; the V10 preview DOM
semantics (ps10 classes, native details/summary disclosure) as a class
contract for the later styling packet, not as served demo data.
"""
import inspect
import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.server import (
    MAX_ACCEPT_CHARS, MAX_ACCEPT_RANGES, create_app, render_public_status_html,
)
from nexus.management.status_projection import empty_public_observation

from tests.test_management_status_route import (
    Browser, EXPECTED_STATUS, HOSTILE_CANARIES, PASSWORD, run,
)

ROOT = Path(__file__).resolve().parents[1]

HTML_ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"

# Frozen negotiation oracle: exact media-type matching, bounded and
# fail-closed. Missing Accept, wildcards, malformed/oversized headers, q=0,
# HTML outweighed by explicit JSON and xhtml-only all keep JSON. Equal q
# values choose HTML.
NEGOTIATION_CASES = [
    # (accept header value or None, expects_html)
    (None, False),
    ("", False),
    ("*/*", False),
    ("*/*;q=1.0", False),
    ("application/json", False),
    ("application/json;q=1.0", False),
    ("application/xhtml+xml", False),
    ("text/html", True),
    ("Text/HTML", True),  # media types are case-insensitive
    ("text/html;q=1.0", True),
    ("text/html;q=0.5", True),
    ("text/html;q=0.9, application/json;q=0.8", True),
    ("application/json;q=0, text/html;q=0.1", True),
    ("application/json, text/html", True),  # equal q: HTML explicitly wins
    ("text/html, application/json", True),
    ("text/html ;q = 0.5, application/json;q=0.4", True),  # whitespace legal
    ("text/html;q=0", False),
    ("text/html;q=0.0", False),
    ("text/html;q=0.5, application/json", False),  # JSON default q=1 outweighs
    ("text/html;q=0.999999, application/json;q=1", False),
    # Substring traps: never HTML by mere substring
    ("text/htmlx", False),
    ("xtext/html", False),
    ("text/htmlish", False),
    ("application/xhtml+xml, text/htmlish", False),
    # Malformed segments fall closed to JSON
    ("text/html;q=abc", False),
    ("text/html;q=", False),
    ("text/html;q=1.5", False),
    ("text/html;q=-0.5", False),
    ("text/html;q=nan", False),
    ("text/html;q=inf", False),
    ("text/html;q=0.5;q=0.5", False),
    ("text/html;;q=0.5", False),
    ("text/html,", False),
    (",text/html", False),
    ("text/html;charset=utf-8", False),  # unknown parameter: strict fallback
    # Strict q grammar: ("0"|"1") ["." 0*3DIGIT] only, value range [0,1].
    ("text/html;q=1e0", False),
    ("text/html;q=+1", False),
    ("text/html;q=.5", False),
    ("text/html;q=0.1234", False),
    ("text/html;q=1.001", False),
    ("text/html;q=00.5", False),
    # Duplicate explicit ranges: identical q tolerated, conflict malformed.
    ("text/html;q=0.5, text/html;q=0.5", True),
    ("text/html;q=0.5, text/html;q=0.9", False),
    ("text/html;q=0.9, application/json;q=0.9, text/html;q=0.5", False),
    # Media token grammar (RFC token characters incl. "*").
    ("text/", False),
    ("/html", False),
    ("text html", False),
]


def setup(tmp_path):
    state = prepare_state(tmp_path)
    AdminAuthentication(state.directory).set_password(PASSWORD)
    app = create_app(state)
    app.freeze()
    manager = inspect.getclosurevars(app.middlewares[0]).nonlocals["manager"]
    return state, app, manager


def seeded_observation(previous="request_issue_observed", stamp=0):
    """A projection-valid observation stub (closed v2 vocabulary)."""
    return {
        "state": "unknown", "evidence_kind": "passive_runtime_request",
        "last_observed_minute": stamp, "freshness": "unverified",
        "binding": "unknown",
        "incidents": {"current": "unknown", "previous": previous},
    }


def stub_diagnostics(manager, observation):
    manager.diagnostics = SimpleNamespace(
        clock=lambda: 1000, monotonic=lambda: 500,
        observation_view=lambda **kwargs: deepcopy(observation))


@pytest.mark.parametrize("accept,expects_html", NEGOTIATION_CASES)
def test_accept_negotiation_selection(tmp_path, accept, expects_html):
    _, app, _ = setup(tmp_path)
    browser = Browser(app)
    headers = {} if accept is None else {"Accept": accept}

    async def scenario():
        response = await browser.request("GET", "/status", origin=None, headers=headers)
        assert response.status == 200
        if expects_html:
            assert response.content_type == "text/html"
            assert response.text.startswith("<!doctype html>")
        else:
            assert response.content_type == "application/json"
            assert json.loads(response.text) == EXPECTED_STATUS

    run(scenario())


def test_oversized_and_too_many_ranges_fall_back_to_json(tmp_path):
    _, app, _ = setup(tmp_path)
    browser = Browser(app)
    # 30 valid ranges but over the character cap: each range is padded with
    # strippable whitespace, so only the size cap can refuse this header.
    oversized = "text/html" + "".join(",image/avif" + " " * 300 for _ in range(29))
    assert len(oversized) > MAX_ACCEPT_CHARS
    assert len(oversized.split(",")) <= MAX_ACCEPT_RANGES
    # 33 valid ranges, each short: only the range cap can refuse this header.
    many_ranges = ",".join(["text/html"] + ["image/avif;q=0.5"] * 32)
    assert len(many_ranges.split(",")) == MAX_ACCEPT_RANGES + 1
    assert len(many_ranges) < MAX_ACCEPT_CHARS
    # Exactly at the range cap stays selectable.
    at_cap = ",".join(["text/html"] + ["image/avif;q=0.5"] * 31)
    assert len(at_cap.split(",")) == MAX_ACCEPT_RANGES

    async def scenario():
        for header in (oversized, many_ranges):
            response = await browser.request("GET", "/status", origin=None,
                                             headers={"Accept": header})
            assert response.status == 200
            assert response.content_type == "application/json"
            assert json.loads(response.text) == EXPECTED_STATUS
        response = await browser.request("GET", "/status", origin=None,
                                         headers={"Accept": at_cap})
        assert response.content_type == "text/html"

    run(scenario())


def test_both_representations_carry_vary_and_unchanged_posture_headers(tmp_path):
    _, app, _ = setup(tmp_path)
    browser = Browser(app)

    async def scenario():
        json_response = await browser.request("GET", "/status", origin=None)
        html_response = await browser.request("GET", "/status", origin=None,
                                              headers={"Accept": HTML_ACCEPT})
        for response in (json_response, html_response):
            assert response.status == 200
            assert response.headers["Vary"] == "Accept"
            assert response.headers["Cache-Control"] == "no-store"
            assert response.headers["Content-Security-Policy"] == (
                "default-src 'none'; script-src 'self'; style-src 'self'; "
                "img-src 'self'; connect-src 'self'; form-action 'self'; "
                "frame-ancestors 'none'; base-uri 'none'")
            assert response.headers["X-Content-Type-Options"] == "nosniff"
            assert response.headers["X-Frame-Options"] == "DENY"
            assert response.headers["Referrer-Policy"] == "no-referrer"
            assert "Set-Cookie" not in response.headers

    run(scenario())


def test_head_matches_the_negotiated_content_type(tmp_path):
    _, app, _ = setup(tmp_path)
    browser = Browser(app)

    async def scenario():
        head = await browser.request("HEAD", "/status", origin=None)
        assert head.status == 200
        assert head.content_type == "application/json"
        html = await browser.request("HEAD", "/status", origin=None,
                                     headers={"Accept": HTML_ACCEPT})
        assert html.status == 200
        assert html.content_type == "text/html"
        refused = await browser.request("HEAD", "/status", origin=None,
                                        headers={"Accept": "text/html;q=0, application/json"})
        assert refused.status == 200
        assert refused.content_type == "application/json"

    run(scenario())


def test_html_renders_the_seeded_public_projection_truthfully(tmp_path):
    _, app, manager = setup(tmp_path)
    stub_diagnostics(manager, seeded_observation())
    browser = Browser(app)

    async def scenario():
        response = await browser.request("GET", "/status", origin=None,
                                         headers={"Accept": HTML_ACCEPT})
        assert response.status == 200
        assert response.content_type == "text/html"
        text = response.text
        # Real UTC minute formatting of the projected observation minute.
        assert "1 January 1970 · 00:00 UTC" in text
        # Closed-vocabulary incident presentation, never an outage claim.
        assert "Passive request issue observed" in text
        assert "not a confirmed outage" in text
        # The overall state stays unknown per the current public contract;
        # VPN/routing availability is specifically unknown, and the
        # management operational row is the HTTP delivery fact only.
        assert "Service status unknown" in text
        assert "VPN and routing availability is unknown" in text
        assert "not a VPN or routing health claim" in text
        assert "answered this HTTP request" in text

    run(scenario())


def test_html_without_previous_issue_states_no_information(tmp_path):
    _, app, manager = setup(tmp_path)
    stub_diagnostics(manager, seeded_observation(previous="unknown"))
    browser = Browser(app)

    async def scenario():
        text = (await browser.request("GET", "/status", origin=None,
                                      headers={"Accept": HTML_ACCEPT})).text
        assert "No previous incident information is published" in text
        assert "Passive request issue observed" not in text

    run(scenario())


def test_html_missing_observation_explicitly_states_unavailable(tmp_path):
    _, app, _ = setup(tmp_path)
    browser = Browser(app)

    async def scenario():
        text = (await browser.request("GET", "/status", origin=None,
                                      headers={"Accept": HTML_ACCEPT})).text
        assert "Observation time unavailable" in text
        assert "No observations are available." in text

    run(scenario())


def test_html_diagnostics_failure_falls_back_without_echoing_private_errors(tmp_path):
    _, app, manager = setup(tmp_path)

    def boom(**kwargs):
        raise RuntimeError("PRIVATE CANARY db_password=fixture-secret")

    manager.diagnostics = SimpleNamespace(
        clock=lambda: 0, monotonic=lambda: 0, observation_view=boom)
    browser = Browser(app)

    async def scenario():
        for accept in (None, HTML_ACCEPT):
            headers = {} if accept is None else {"Accept": accept}
            response = await browser.request("GET", "/status", origin=None, headers=headers)
            assert response.status == 200
            if accept is None:
                payload = json.loads(response.text)
                assert payload["overall"] == "unknown"
                # The projection's own fail-closed empty observation; the slice
                # never substitutes or echoes private error text.
                assert payload["request_path"] == empty_public_observation(unknown=True)
            else:
                assert response.content_type == "text/html"
                assert "Observation time unavailable" in response.text
            assert "PRIVATE CANARY" not in response.text
            assert "db_password" not in response.text

    run(scenario())


def test_html_never_leaks_canaries_session_or_management_data(tmp_path):
    _, app, manager = setup(tmp_path)
    stub_diagnostics(manager, seeded_observation())
    browser = Browser(app)

    async def scenario():
        await browser.login()
        # Logged-out and logged-in postures are identical and leak nothing.
        for cookie in (True, False):
            response = await browser.request("GET", "/status",
                                             headers={"Accept": HTML_ACCEPT}, cookie=cookie)
            assert response.status == 200
            text = response.text
            for canary in HOSTILE_CANARIES:
                assert canary not in text, f"canary leaked: {canary!r}"
            assert PASSWORD not in text
            if cookie and browser.cookie:
                assert browser.cookie not in text
            assert "Local login required" not in text
        # No management API becomes reachable without a session cookie.
        for path in ("/api/inventory", "/api/configuration", "/api/session",
                     "/api/status", "/api/accounts"):
            assert (await browser.request("GET", path, cookie=False)).status == 401

    run(scenario())


def test_html_contains_no_demo_static_dates_services_waveforms_or_scripts(tmp_path):
    _, app, manager = setup(tmp_path)
    stub_diagnostics(manager, seeded_observation())
    browser = Browser(app)

    async def scenario():
        text = (await browser.request("GET", "/status", origin=None,
                                      headers={"Accept": HTML_ACCEPT})).text
        for forbidden in (
                "ps-demo", "ps-wave", "ps-trace", "ps-scenario", "Review state",
                "Design preview", "Proxy service", "service A", "service B",
                "service C", "14 December 2026", "10:02", "09:48", "10:30",
                "<script", "style=", "onclick", "<select", "heartbeat",
                "latency", "Illustrative snapshot"):
            assert forbidden not in text, f"preview fixture leaked: {forbidden!r}"

    run(scenario())


def test_html_dom_matches_the_preview_class_contract(tmp_path):
    _, app, manager = setup(tmp_path)
    stub_diagnostics(manager, seeded_observation())
    browser = Browser(app)

    async def scenario():
        text = (await browser.request("GET", "/status", origin=None,
                                      headers={"Accept": HTML_ACCEPT})).text
        assert text.startswith("<!doctype html>")
        assert '<html lang="en">' in text
        assert '<body class="ps10">' in text
        # Canonical assets only; no inline CSS, no JS, no new routes.
        for asset in ('href="/tokens.css"', 'href="/components.css"',
                      'href="/style.css"', 'src="/nexus-mark.svg"'):
            assert asset in text
        # Header: mark + product name + Status, plain Management link to "/".
        assert 'class="ps-brand"' in text and 'class="ps-brand-status"' in text
        assert '<a class="ps-admin" href="/">Management</a>' in text
        # Native disclosure: four component details, keyboard-operable summary.
        assert text.count('<details class="ps-component">') == 4
        assert text.count("<summary>") == 4
        for name in ("Management", "Routing ingress", "Routing egress", "DNS"):
            assert f"<strong>{name}</strong>" in text
        assert ('<span class="ps-state ok"><i class="ps-dot" aria-hidden="true">'
                '</i>Operational</span>') in text
        assert text.count('class="ps-state unknown"') >= 3
        assert 'class="ps-chevron"' in text
        # Landmarks, skip link, hero role and section labelling.
        assert '<main' in text and '<header' in text and '<footer' in text
        assert 'id="ps10Main"' in text and 'tabindex="-1"' in text
        assert 'class="ps-skip"' in text
        assert 'aria-labelledby="ps10Components"' in text
        assert 'aria-labelledby="ps10Incidents"' in text
        assert 'role="status"' in text
        assert 'class="ps-hero unknown"' in text
        assert 'class="ps-snapshot"' in text
        assert 'class="ps-overview"' in text or 'ps-count' not in text

    run(scenario())


def test_renderer_ignores_hostile_component_entries_without_echo():
    """Closed allowlist: a hostile component entry is IGNORED, not escaped
    and published. Escaping is never authorization to echo an unknown label.
    (Oracle correction 2026-12-14: the earlier revision of this test expected
    '&lt;script&gt;' to appear escaped; the settled contract ignores the
    entry entirely, so no escaped echo is asserted either.)"""
    hostile = '<script>alert(1)</script>" onmouseover="x'
    payload = {
        "contract": "nexus.status-projection/2", "overall": "unknown",
        "components": [{"component": hostile, "state": hostile, "evidence": hostile}],
        "request_path": {
            "state": "unknown", "evidence_kind": "unavailable",
            "last_observed_minute": hostile, "freshness": hostile,
            "binding": "unknown",
            "incidents": {"current": hostile, "previous": hostile},
        },
    }
    text = render_public_status_html(payload)
    assert hostile not in text
    assert "<script>" not in text
    assert "&lt;script&gt;" not in text  # ignored, never echoed escaped
    assert ' onmouseover="' not in text  # never becomes an attribute
    assert '<details class="ps-component">' not in text  # no row published
    assert "ps-empty" in text  # explicit empty-components statement


def test_renderer_ignores_nonstring_and_unhashable_component_entries():
    """Unhashable/non-string names and states must not raise (dict membership
    on list/dict keys), and never publish a row or a count."""
    entries = [
        {"component": {"a": 1}, "state": "operational", "evidence": "observed"},
        {"component": ["management"], "state": "operational", "evidence": "observed"},
        {"component": 42, "state": {"bad": 1}, "evidence": ["observed"]},
        {"component": None, "state": None, "evidence": None},
        "not-a-dict",
        {"state": "operational", "evidence": "observed"},  # no component key
    ]
    text = render_public_status_html({"components": entries, "request_path": {}})
    assert '<details class="ps-component">' not in text
    assert "ps-empty" in text
    assert "ps-count" not in text  # nothing counted


def test_renderer_maps_unknown_state_and_evidence_to_fixed_statements():
    """Valid allowlisted names with unknown/non-string state or evidence map
    to the fixed unknown/unavailable statements without raising."""
    entries = [
        {"component": "management", "state": {"x": 1}, "evidence": ["y"]},
        {"component": "dns", "state": 7, "evidence": None},
        {"component": "routing_ingress", "state": "not-a-state", "evidence": "observed"},
    ]
    text = render_public_status_html({"components": entries, "request_path": {}})
    assert text.count('<details class="ps-component">') == 3
    assert "Unknown — no observation" in text
    assert "No observation has been collected." in text
    assert "ps-count" not in text  # invalid states never counted


def test_renderer_never_counts_duplicate_components_twice():
    """Deterministic rule: first valid occurrence wins, later duplicates of
    the same allowlisted name are ignored, so counts never inflate."""
    entries = [
        {"component": "management", "state": "operational", "evidence": "observed"},
        {"component": "management", "state": "operational", "evidence": "observed"},
        {"component": "management", "state": "outage", "evidence": "observed"},
    ]
    text = render_public_status_html({"components": entries, "request_path": {}})
    assert text.count('<details class="ps-component">') == 1
    assert "1 operational" in text
    assert "2 operational" not in text
    assert "Outage" not in text  # the duplicate later row is ignored entirely


def test_renderer_minute_guardrails_fail_closed():
    def render_with(**request_path):
        return render_public_status_html({
            "components": [],
            "request_path": {"state": "unknown", "evidence_kind": "unavailable",
                             "last_observed_minute": None, "freshness": "unavailable",
                             "binding": "unknown",
                             "incidents": {"current": "unknown", "previous": "unknown"},
                             **request_path}})

    # Only a valid in-range minute formats; everything else stays unavailable.
    assert "1 January 1970 · 00:00 UTC" not in render_with()
    for stamp in ("0", 10**12, -60, 61, 0.5, True, False, None,
                  {"a": 1}, ["60"]):
        assert "1 January 1970" not in render_with(last_observed_minute=stamp)
    assert "1 January 1970 · 00:01 UTC" in render_with(last_observed_minute=60)


def test_json_representations_stay_byte_identical_across_negotiation(tmp_path):
    _, app, _ = setup(tmp_path)
    browser = Browser(app)

    async def scenario():
        baseline = None
        for accept in (None, "*/*", "application/json", "application/json;q=1.0",
                       "text/html;q=0", "text/html;q=0.4, application/json;q=0.8",
                       "application/xhtml+xml", "text/html;q=abc", "text/html,"):
            headers = {} if accept is None else {"Accept": accept}
            response = await browser.request("GET", "/status", origin=None, headers=headers)
            assert response.status == 200
            assert response.content_type == "application/json"
            assert json.loads(response.text) == EXPECTED_STATUS
            if baseline is None:
                baseline = response.text
            else:
                assert response.text == baseline  # same JSON body bytes

    run(scenario())


def test_server_slice_files_are_mirror_parity():
    server_src = ROOT / "src/nexus/management/server.py"
    server_mirror = ROOT / "nexus/management/server.py"
    assert server_src.read_bytes() == server_mirror.read_bytes()
    source = server_src.read_text(encoding="utf-8")
    # No new route, no new asset, no query format: registration is unchanged.
    assert 'app.router.add_get("/status", status)' in source
    assert source.count('add_get("/status"') == 1
    assert "render_public_status_html" in source
    assert "_accept_prefers_html" in source


# ---------------------------------------------------------------------------
# Chrome compatibility packet (2026-12-16): real browser Accept headers.
# Additive only; every frozen negotiation case above is untouched. The real
# Chrome capture below is the EXACT header value observed by the coordinator's
# browser (Chrome 158, GET /status): the signed-exchange range carries the
# standard v=b3 parameter before its own q value. The old strict parser
# rejected ANY parameter other than q on every range, so this real header fell
# closed to JSON and the /status page did not match the reference.
# ---------------------------------------------------------------------------

CHROME_EXACT_ACCEPT = (
    "text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,"
    "image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;"
    "v=b3;q=0.7")
EDGE_ACCEPT = ("text/html,application/xhtml+xml,application/xml;q=0.9,"
               "image/avif,image/webp,*/*;q=0.8")
FIREFOX_ACCEPT = ("text/html,application/xhtml+xml,application/xml;q=0.9,"
                  "image/avif,image/webp,*/*;q=0.8")

# Parameters on UNRELATED media ranges only. The negotiation-relevant ranges
# (text/html, application/json) keep rejecting every non-q parameter, so the
# frozen "text/html;charset=utf-8" strict-fallback case stays intact.
BROWSER_COMPAT_CASES = [
    # (accept header value, expects_html)
    (CHROME_EXACT_ACCEPT, True),
    (EDGE_ACCEPT, True),
    (FIREFOX_ACCEPT, True),
    # The captured q is 0.7, not 0.07: signed-exchange q is irrelevant to
    # HTML selection, and the strict qvalue grammar still applies to it.
    ("text/html;q=0.7,application/signed-exchange;v=b3;q=0.07", True),
    ("text/html,application/signed-exchange;v=b3;q=0.0700", False),  # >3 digits
    # Parameter order on an unrelated range: value before q and q before value.
    ("text/html,application/signed-exchange;v=b3;q=0.9", True),
    ("text/html,application/signed-exchange;q=0.9;v=b3", True),
    # Media types stay case-insensitive; parameter names/values keep case.
    ("Text/HTML,application/Signed-Exchange;V=B3;q=0.9", True),
    # Wildcard with a parameter is still only a default: never HTML alone.
    ("*/*;v=b3", False),
    ("application/signed-exchange;v=b3", False),
    # html/json ranges keep the unknown-parameter strict fallback.
    ("text/html;v=b3", False),
    ("application/json;v=b3, text/html", False),
    ("text/html;charset=utf-8,application/signed-exchange;v=b3", False),
    # Malformed irrelevant parameters fail closed to JSON.
    ("text/html,application/signed-exchange;v", False),        # no "="
    ("text/html,application/signed-exchange;v=", False),       # empty value
    ("text/html,application/signed-exchange;=b3", False),      # empty name
    ("text/html,application/signed-exchange;;v=b3", False),    # empty part
    ("text/html,application/signed-exchange;v=b3;q=abc", False),
    ("text/html,application/signed-exchange;v=b3;q=0.5;q=0.5", False),
    ("text/html,application/signed-exchange;v=b3\x00", False),  # NUL control
    ("text/html,application/signed-exchange;v=b3\x7f", False),  # DEL control
    ("text/html,application/signed-exchange;\x0bv=b3", False),  # VT control
    # Quoted-string values are validated, not ignored: proper RFC 9110
    # quoted-pairs and internal separators parse; malformed quotes fail closed.
    ('text/html,application/signed-exchange;v="b3";q=0.9', True),
    ('text/html,application/signed-exchange;note="a;b";q=0.9', True),
    ('text/html,application/signed-exchange;note="a\\"b";q=0.9', True),
    ('text/html,application/signed-exchange;v="b3', False),    # unterminated
    ('text/html,application/signed-exchange;v="b3\\"', False),  # escaped close, unterminated
    ('text/html,application/signed-exchange;v="b3"\x00', False),  # control in quotes
]


def test_real_browser_accept_headers_select_html(tmp_path):
    """The exact captured Chrome 158 header and normal Edge/Firefox headers
    select the HTML representation over the real shipped server code."""
    _, app, _ = setup(tmp_path)
    browser = Browser(app)

    async def scenario():
        for accept in (CHROME_EXACT_ACCEPT, EDGE_ACCEPT, FIREFOX_ACCEPT):
            response = await browser.request("GET", "/status", origin=None,
                                             headers={"Accept": accept})
            assert response.status == 200
            assert response.content_type == "text/html"
            assert response.text.startswith("<!doctype html>")
            assert response.headers["Vary"] == "Accept"

    run(scenario())


@pytest.mark.parametrize("accept,expects_html", BROWSER_COMPAT_CASES)
def test_browser_parameter_negotiation_cases(tmp_path, accept, expects_html):
    _, app, _ = setup(tmp_path)
    browser = Browser(app)

    async def scenario():
        response = await browser.request("GET", "/status", origin=None,
                                         headers={"Accept": accept})
        assert response.status == 200
        if expects_html:
            assert response.content_type == "text/html"
        else:
            assert response.content_type == "application/json"
            assert json.loads(response.text) == EXPECTED_STATUS

    run(scenario())


def test_head_with_browser_header_returns_html_without_auth(tmp_path):
    """HEAD carries the same negotiated representation, posture headers and
    login-free sanitized access as GET."""
    _, app, _ = setup(tmp_path)
    browser = Browser(app)

    async def scenario():
        head = await browser.request("HEAD", "/status", origin=None,
                                     headers={"Accept": CHROME_EXACT_ACCEPT})
        assert head.status == 200
        assert head.content_type == "text/html"
        assert head.headers["Vary"] == "Accept"
        assert head.headers["Cache-Control"] == "no-store"
        assert head.headers["X-Content-Type-Options"] == "nosniff"
        assert "Set-Cookie" not in head.headers

    run(scenario())