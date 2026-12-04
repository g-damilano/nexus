"""Independent actual viewer tasks and ordered startup auth response probe.

Original owned Chrome/CDP/aiohttp guards and EventFixture only; no producer
exercise invocation, private auth/projection writes or generation injection.
"""
import argparse
import asyncio
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "qualified"), str(ROOT)]
from scripts import management_control_browser as controls
from scripts.management_diagnostics_browser import run
from scripts.management_events_ui_browser import EventFixture


class CriticalFailure(RuntimeError):
    pass


TRACE = """(()=>{
 const real=window.fetch;window.__irCalls=[];window.__irHoldNextRead=false;
 window.__irHoldFirstSession=true;window.__irFutureExport=false;
 window.fetch=async(path,options={})=>{
   const headers={};for(const [k,v] of Object.entries(options.headers||{}))
     if(k.startsWith('X-Nexus-Events-'))headers[k]=v;
   const entry={path:String(path),method:options.method||'GET',headers,
     bodyPresent:options.body!==undefined};
   window.__irCalls.push(entry);
   const r=await real(path,options);entry.status=r.status;
   if(path==='/api/session'&&r.status===200&&window.__irHoldFirstSession){
     window.__irHoldFirstSession=false;window.__irHeldSessionStatus=r.status;
     await new Promise(resolve=>window.__irReleaseSession=resolve);
   }
   if(path==='/api/events'&&window.__irHoldNextRead){
     window.__irHoldNextRead=false;window.__irHeldReadStatus=r.status;
     await new Promise(resolve=>window.__irReleaseRead=resolve);
   }
   if(path==='/api/events/export'&&window.__irFutureExport&&r.ok){
     window.__irFutureExport=false;const value=await r.clone().json();
     value.unrecognized_future_private='SYNTHETIC_PRIVATE_FUTURE_FIELD_CANARY';
     return new Response(JSON.stringify(value),{status:r.status,headers:r.headers});
   }
   return r;
 };
})()"""


async def native(cdp, selector, trace, key="Enter"):
    before = await cdp.evaluate("""(()=>{const e=document.querySelector(%s);
      if(!e||e.disabled||!e.checkVisibility({checkVisibilityCSS:true}))
        throw Error('Native control unavailable');
      e.scrollIntoView({block:'center'});e.focus();const r=e.getBoundingClientRect();
      return {selector:%s,focus:document.activeElement===e,
        onscreen:r.top>=0&&r.bottom<=innerHeight,scrollY,width:r.width,height:r.height};})()"""
        % (json.dumps(selector), json.dumps(selector)))
    trace.append(before)
    number = {"Enter": 13, " ": 32, "Home": 36, "ArrowDown": 40}[key]
    code = {" ": "Space"}.get(key, key)
    params = dict(type="keyDown", key=key, code=code, windowsVirtualKeyCode=number)
    if key in ("Enter", " "):
        params["text"] = "\r" if key == "Enter" else " "
    await cdp.call("Input.dispatchKeyEvent", **params)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key=key, code=code,
                   windowsVirtualKeyCode=number)


async def fill(cdp, selector, value):
    # Existing qualified fill seam: actual native DOM input + its input handler,
    # never private draft/filter/page assignment.
    await cdp.evaluate("""(()=>{const e=document.querySelector(%s);
      if(!e||e.disabled||!e.checkVisibility())throw Error('Input unavailable');
      e.scrollIntoView({block:'center'});e.focus();e.value=%s;
      e.dispatchEvent(new Event('input',{bubbles:true}));})()"""
      % (json.dumps(selector), json.dumps(value)))


async def choice(cdp, selector, index, trace):
    await native(cdp, selector, trace, "Home")
    for _ in range(index):
        await native(cdp, selector, trace, "ArrowDown")
    await native(cdp, selector, trace)


async def assets(cdp, fixture):
    result = json.loads(await cdp.evaluate("""(async()=>JSON.stringify(Object.fromEntries(
      await Promise.all(['/','/app.js','/style.css','/components.css','/tokens.css',
        '/icons.svg','/nexus-mark.svg'].map(async path=>{
        const r=await fetch(path,{credentials:'omit'});if(!r.ok)throw Error('asset read');
        const d=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());
        return [path,[...new Uint8Array(d)].map(b=>b.toString(16).padStart(2,'0')).join('')];
      })))))()"""))
    assert result == fixture.assets and len(result) == 7
    return result


async def exercise(cdp, fixture, output):
    spec = importlib.util.spec_from_file_location("frozen_viewer_oracles", ROOT / "oracles.py")
    o = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(o)
    facts = {family: {key: None for key in row["facts"]} for family, row in o.FAMILIES.items()}
    report = dict(facts=facts, native_trace=[], phase="initial",
                  scope="Actual installed aiohttp/Chrome; existing simulated adapter/proof only",
                  no_ring_capacity_clock_or_generation_injection=True,
                  genuine200="NOT_RUN; parent combined qualification pending",
                  document_visibility="NOT_RUN",
                  first_failure=None)
    def save():
        (output / "independent-observations.json").write_text(json.dumps(report, indent=2) + "\n")
    def fact(family, key, value):
        assert type(value) is bool
        facts[family][key] = value
        save()
        if not value:
            report["first_failure"] = dict(family=family, fact=key, phase=report["phase"])
            save()
            raise CriticalFailure("Frozen critical viewer fact failed")
    async def settle():
        await cdp.settle("!busy&&!managementEvents.pending")
    async def events_count():
        return await cdp.evaluate("window.__irCalls.filter(r=>r.path==='/api/events').length")
    async def page_ids():
        return await cdp.evaluate("managementEvents.page.events.map(r=>r.event_id)")
    async def backend_session(token):
        import aiohttp
        async with aiohttp.ClientSession(trust_env=False) as http:
            async with http.get(fixture.base + "/api/session",
                                headers={"X-Nexus-Session": token}) as r:
                body = await r.json()
                return r.status == 200 and body.get("authenticated") is True
    try:
        report["served_assets_before"] = await assets(cdp, fixture)
        await cdp.call("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                       deviceScaleFactor=1, mobile=False)
        await cdp.call("Emulation.setTimezoneOverride", timezoneId="Asia/Kolkata")
        await cdp.evaluate(TRACE)
        await cdp.call("Page.addScriptToEvaluateOnNewDocument", source=TRACE)
        report["phase"] = "ordinary-native-save-and-blocked-plan"
        await native(cdp, 'button[data-service-id="browser-service"]', report["native_trace"])
        await fill(cdp, "#port", "19123")
        await native(cdp, "#save", report["native_trace"])
        await cdp.settle("!busy&&draft===null")
        fixture.qualified = False  # Original trusted fixture proof absence.
        await native(cdp, 'button[data-control-action="start"]', report["native_trace"])
        await cdp.settle("!busy")
        fact("V01", "no_event_reads_before_explicit_Advanced_opt_in", await events_count() == 0)
        expected = fixture.ring.page({"limit": "128"})
        assert [r["outcome"] for r in expected["events"]] == ["saved", "blocked"]
        assert len(fixture.actions()) == 0
        await native(cdp, "#advanced", report["native_trace"], " ")
        await settle()
        fact("V01", "actual_HTTP_management_result_rows_rendered",
             await page_ids() == [r["event_id"] for r in expected["events"]]
             and await cdp.evaluate("document.querySelectorAll('#event-rows>li').length===2"
                 "&&document.getElementById('event-rows').innerText.includes('Desired configuration saved; runtime not applied.')"
                 "&&document.getElementById('event-rows').innerText.includes('Control plan blocked; no action executed.')"))
        fact("V01", "management_only_process_memory_512_page128_scope_truthful",
             await cdp.evaluate("""(()=>{const t=document.getElementById('management-events').innerText;
               return /512/.test(t)&&/128/.test(t)&&/Runtime and process logs unavailable/.test(t)
                 &&/not VPN health/.test(t)&&/lost on restart/.test(t);})()"""))
        fact("V01", "authenticated_GET_no_URL_query_or_runtime_probe",
             await cdp.evaluate("window.__irCalls.filter(r=>r.path.startsWith('/api/events')).every(r=>r.method==='GET'&&!r.bodyPresent&&!r.path.includes('?')&&r.status===200)")
             and fixture.adapter.calls == [])
        await native(cdp, "#advanced", report["native_trace"], " ")
        count = await events_count()
        await asyncio.sleep(.2)
        fact("V01", "native_readonly_history_and_explicit_exit",
             await events_count() == count and await cdp.evaluate("document.getElementById('advanced-panel').hidden")
             and fixture.adapter.calls == [])
        await native(cdp, "#advanced", report["native_trace"], " ")
        await settle()

        report["phase"] = "native-filters-nonzero-timezone"
        await choice(cdp, "#event-service", 1, report["native_trace"])
        await choice(cdp, "#event-severity", 1, report["native_trace"])
        await fill(cdp, "#event-since", "2020-01-01T00:00:00.123")
        await native(cdp, "#event-apply", report["native_trace"])
        await settle()
        headers = await cdp.evaluate("window.__irCalls.filter(r=>r.path==='/api/events').at(-1).headers")
        expected_filter = fixture.ring.page({"limit": "128", "service": "browser-service",
            "severity": "info", "since": "2019-12-31T18:30:00.123000Z"},
            services={r["service_id"] for r in fixture.control.store.snapshot()["services"]})
        fact("V02", "native_local_time_converts_to_exact_UTC6_headers",
             headers.get("X-Nexus-Events-Since") == "2019-12-31T18:30:00.123000Z")
        fact("V02", "service_severity_select_exact_actual_subset",
             await page_ids() == [r["event_id"] for r in expected_filter["events"]]
             and len(expected_filter["events"]) == 1
             and headers.get("X-Nexus-Events-Service") == "browser-service"
             and headers.get("X-Nexus-Events-Severity") == "info")
        fact("V02", "scope_change_resets_cursor_without_mixing_results",
             "X-Nexus-Events-Cursor" not in headers and await cdp.evaluate("document.querySelectorAll('#event-rows>li').length===1"))
        fact("V02", "filters_use_only_allowed_headers_not_URL_or_body",
             set(headers) == {"X-Nexus-Events-Limit", "X-Nexus-Events-Service",
                              "X-Nexus-Events-Severity", "X-Nexus-Events-Since"}
             and await cdp.evaluate("window.__irCalls.filter(r=>r.path.startsWith('/api/events')).every(r=>!r.path.includes('?')&&!r.bodyPresent)"))
        await choice(cdp, "#event-service", 0, report["native_trace"])
        await choice(cdp, "#event-severity", 0, report["native_trace"])
        await fill(cdp, "#event-since", "")
        await native(cdp, "#event-apply", report["native_trace"])
        await settle()
        report["phase"] = "bounded-local-search"
        count = await events_count()
        cursor = await cdp.evaluate("managementEvents.cursor")
        await fill(cdp, "#event-search", "Desired configuration saved")
        fact("V03", "search_declares_loaded_bounded_scope_not_global_history",
             await cdp.evaluate("document.querySelector('label[for=event-search]').textContent.includes('displayed page only')")
             and await cdp.evaluate("document.getElementById('event-window').textContent.includes('Search covers this displayed page only')"))
        fact("V03", "search_selects_exact_loaded_rows_without_network",
             await events_count() == count
             and await cdp.evaluate("document.querySelectorAll('#event-rows>li').length===1&&document.getElementById('event-rows').innerText.includes('Desired configuration saved')"))
        await fill(cdp, "#event-search", "<b>SYNTHETIC_LOCAL_SEARCH_CANARY</b>")
        fact("V03", "text_rendering_inert_no_HTML_or_secret_canary_echo",
             await cdp.evaluate("document.querySelectorAll('#event-rows>li').length===0&&!document.querySelector('#event-rows b')&&!document.getElementById('event-window').textContent.includes('SYNTHETIC_LOCAL_SEARCH_CANARY')"))
        await fill(cdp, "#event-search", "")
        fact("V03", "clear_search_preserves_server_filter_cursor_scope",
             await events_count() == count and await cdp.evaluate("managementEvents.cursor") == cursor
             and await cdp.evaluate("document.querySelectorAll('#event-rows>li').length===2"))

        report["phase"] = "pause-actual-pending-read"
        await cdp.evaluate("window.__irHoldNextRead=true")
        await native(cdp, "#event-refresh", report["native_trace"])
        await cdp.settle("!!window.__irReleaseRead&&managementEvents.pending")
        ids, cursor = await page_ids(), await cdp.evaluate("managementEvents.cursor")
        await native(cdp, "#event-pause", report["native_trace"])
        await cdp.evaluate("window.__irReleaseRead();window.__irReleaseRead=null")
        await settle()
        fact("V05", "pause_pending_freezes_visible_data_and_committed_cursor",
             await page_ids() == ids and await cdp.evaluate("managementEvents.cursor") == cursor
             and await cdp.evaluate("managementEvents.paused"))
        count = await events_count()
        await native(cdp, "#event-pause", report["native_trace"])
        await settle()
        fact("V05", "resume_refresh_read_counts_match_explicit_current_scope",
             await events_count() == count + 1)
        await native(cdp, "#event-pause", report["native_trace"])
        count = await events_count()
        await asyncio.sleep(5.2)
        report["paused_five_second_poll_boundary_no_reads"] = await events_count() == count
        assert report["paused_five_second_poll_boundary_no_reads"]

        report["phase"] = "actual-bounded-reviewed-export"
        downloads = output / "downloads"
        downloads.mkdir()
        await cdp.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads), eventsEnabled=True)
        await native(cdp, "#event-export", report["native_trace"])
        await settle()
        path = downloads / "nexus-management-events.json"
        payload, parsed = None, None
        for _ in range(100):
            try:
                payload = path.read_bytes()
                parsed = json.loads(payload)
                break
            except (FileNotFoundError, PermissionError, json.JSONDecodeError):
                await asyncio.sleep(.05)
        assert payload is not None and parsed
        expected = fixture.ring.page({"limit": "128"})
        fact("V06", "export_rows_equal_exact_declared_reviewed_scope",
             parsed == expected and [r["event_id"] for r in parsed["events"]] == await page_ids())
        fact("V06", "bounded_export_not_claimed_all_saved_or_whole_history",
             len(parsed["events"]) == 2 and await cdp.evaluate(
                 "document.getElementById('management-events').innerText.includes('not all history')"
                 "&&document.getElementById('event-export').textContent.includes('reviewed page')"))
        secrets = [await cdp.evaluate("session"), await cdp.evaluate("csrf"),
                   fixture.state.key_path.read_text().strip(), fixture.state.identity_path.read_text().strip(),
                   "SYNTHETIC_LOCAL_SEARCH_CANARY"]
        fact("V06", "no_search_error_headers_auth_caps_credentials_or_private_hash_output",
             all(s and s.encode() not in payload for s in secrets))
        fact("V06", "actual_authorized_export_delivery_and_scope_labels_readable",
             parsed["coverage"] == "management_operations_only_not_runtime_logs_or_health"
             and await cdp.evaluate("document.getElementById('event-state').textContent.includes('saved copy are not verified')"))
        # Explicit permitted negative boundary: real authorized core export plus
        # ONLY an unknown future field. Never a fabricated positive event page.
        await cdp.evaluate("window.__irFutureExport=true")
        await native(cdp, "#event-export", report["native_trace"])
        await settle()
        fact("V06", "only_explicit_known_safe_fields_no_unknown_future_dump",
             len(list(downloads.glob("*.json"))) == 1
             and b"SYNTHETIC_PRIVATE_FUTURE_FIELD_CANARY" not in path.read_bytes()
             and await cdp.evaluate("!document.getElementById('management-events').innerText.includes('SYNTHETIC_PRIVATE_FUTURE_FIELD_CANARY')&&managementEvents.paused"))
        fact("V03", "search_value_not_copied_to_export_records_headers_or_logs",
             b"SYNTHETIC_LOCAL_SEARCH_CANARY" not in payload
             and await cdp.evaluate("window.__irCalls.every(r=>!JSON.stringify(r.headers).includes('SYNTHETIC_LOCAL_SEARCH_CANARY'))")
             and fixture.ring.sequence == 2)

        report["phase"] = "late-startup-A200-after-real-B-login"
        # No dirty draft/unload confirmation, no private session/generation edit.
        # Page reload naturally uses its own legitimately stored A session.
        old_A_csrf = await cdp.evaluate("csrf")
        await cdp.call("Page.reload")
        await cdp.settle("document.readyState==='complete'&&!!window.__irReleaseSession")
        assert await cdp.evaluate("window.__irHeldSessionStatus===200&&document.getElementById('workspace').hidden")
        from nexus.management.bootstrap import prepare_state
        protected = {p: p.read_bytes() for p in
                     (fixture.state.config_path, fixture.state.key_path, fixture.state.identity_path)}
        prepare_state(fixture.state.directory)
        await controls.login(cdp, fixture)
        await settle()
        B_session, B_csrf = await cdp.evaluate("session"), await cdp.evaluate("csrf")
        B_valid_before = await backend_session(B_session)
        assert B_valid_before and B_csrf != old_A_csrf
        assert await cdp.evaluate("!document.getElementById('workspace').hidden")
        await cdp.evaluate("window.__irReleaseSession();window.__irReleaseSession=null")
        await asyncio.sleep(.15)
        await cdp.settle("controlFresh&&!busy&&!managementEvents.pending")
        # A has only supplied its ACTUAL successful session response, accepted by
        # the server before B. No response/body/auth token is manufactured.
        csrf_preserved = await cdp.evaluate("csrf") == B_csrf
        stale_csrf_now_installed = await cdp.evaluate("csrf") == old_A_csrf
        before_requests = len(fixture.requests)
        await native(cdp, 'button[data-control-action="start"]', report["native_trace"])
        await cdp.settle("!busy")
        requests = fixture.requests[before_requests:]
        B_valid_after = await backend_session(B_session)
        report["startup_race"] = dict(
            actual_A_session_response_200_held_before_B=True,
            real_B_login_same_server_before_A_delivery=True,
            B_backend_session_valid_before=B_valid_before,
            B_backend_session_valid_after=B_valid_after,
            B_CSRF_preserved_after_old_A200=csrf_preserved,
            old_A_CSRF_installed_after_B=stale_csrf_now_installed,
            next_native_plan_statuses=[r["status"] for r in requests],
            no_action_invocation=len(fixture.actions()) == 0,
            config_key_identity_equal_after_fixture_bootstrap=all(p.read_bytes() == raw for p, raw in protected.items()),
            no_auth_table_generation_or_draft_injection=True)
        fact("V08", "late_A200_cannot_repopulate_after_logout_or_B",
             csrf_preserved and B_valid_after
             and [r["status"] for r in requests] == [200])
        report["phase"] = "completed-selected-probe"
        return {}, []
    finally:
        report["served_assets_after"] = await assets(cdp, fixture)
        report["all7_served_before_after_equal"] = report.get("served_assets_before") == report["served_assets_after"]
        # Actual browser guard counters, no private traffic or capability values.
        report["page_guard_blocked_requests"] = cdp.blocked
        report["page_errors"] = await cdp.evaluate("window.__diagnosticErrors")
        save()
        if report["first_failure"]:
            image = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (output / "failure-screen-private.png").write_bytes(base64.b64decode(image["data"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    args = parser.parse_args()
    print(asyncio.run(asyncio.wait_for(run(args, fixture_class=EventFixture, exercise_case=exercise), 180)))
