"""Early installed management-event tasks; actual aiohttp/Chrome, no VPN.

Reuse the original numeric-loopback/exact-owned-Chrome/CDP guard. Only the
existing synthetic adapter/proof and explicit transport delays are fixtures.
"""
import argparse
import asyncio
from contextlib import asynccontextmanager
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, click, login
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases


class EventFixture(Fixture):
    @asynccontextmanager
    async def server(self, guard):
        from nexus.management.events import ManagementEvents
        from nexus.management.server import STATIC
        self.assets = {"/" if p.name == "index.html" else "/" + p.name:
                       sha256(p.read_bytes()).hexdigest() for p in STATIC.iterdir() if p.is_file()}
        self.ring = ManagementEvents()
        with patch("nexus.management.server.ManagementEvents", return_value=self.ring):
            async with super().server(guard):
                yield self


async def exercise(cdp, fixture, output):
    facts, captures = {}, []
    phase = "ordinary-navigation"
    async def served():
        value = await cdp.evaluate("""(async()=>JSON.stringify(Object.fromEntries(
          await Promise.all(['/','/app.js','/style.css','/components.css','/tokens.css','/icons.svg','/nexus-mark.svg'].map(async path=>{
            const r=await fetch(path,{credentials:'omit'});if(!r.ok)throw Error('Asset fetch failed');
            const digest=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());
            return [path,[...new Uint8Array(digest)].map(b=>b.toString(16).padStart(2,'0')).join('')];
          })))) )()""")
        hashes = json.loads(value)
        assert hashes == fixture.assets
        return hashes
    before_assets = await served()
    # Private trace allowlists event headers only, never body/session/CSRF/revisions.
    await cdp.evaluate("""window.__eventCalls=[];window.__eventFetch=window.fetch;
      window.__holdRead=false;window.__holdExport=false;window.__createdDownloads=0;
      window.__holdSession=false;
      window.fetch=async(path,options)=>{
        const headers={};for(const [key,value] of Object.entries(options?.headers||{}))
          if(key.startsWith('X-Nexus-Events-'))headers[key]=value;
        const entry={path,method:options?.method||'GET',headers};
        if(String(path).startsWith('/api/events'))window.__eventCalls.push(entry);
        const response=await window.__eventFetch(path,options);entry.status=response.status;
        if(path==='/api/events/export')entry.matchesReviewed=
          JSON.stringify(await response.clone().json())===JSON.stringify(managementEvents.page);
        if(path==='/api/events'&&window.__holdRead){window.__holdRead=false;
          await new Promise(resolve=>window.__releaseEventRead=resolve);}
        if(path==='/api/events/export'&&window.__holdExport){window.__holdExport=false;
          await new Promise(resolve=>window.__releaseEventExport=resolve);}
        if(path==='/api/session'&&window.__holdSession){window.__holdSession=false;
          await new Promise(resolve=>window.__releaseEventSession=resolve);}
        return response;
      };
      window.__eventURL=URL.createObjectURL;
      URL.createObjectURL=blob=>{window.__createdDownloads++;window.__eventBlob=blob;
        return window.__eventURL(blob);};""")
    async def settled():
        await cdp.settle("!managementEvents.pending && !busy")
    async def fill(id, value):
        await cdp.evaluate(f"""(()=>{{const e=document.getElementById({json.dumps(id)});
          e.value={json.dumps(value)};e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()""")
    async def count():
        return await cdp.evaluate("window.__eventCalls.length")
    async def seed(number):
        await cdp.evaluate(f"""(async()=>{{for(let i=0;i<{number};i++){{
          const r=await fetch('/api/services',{{method:'POST',headers:{{'Content-Type':'application/json',
            'X-Nexus-Session':session,'X-Nexus-CSRF':csrf}},
            body:JSON.stringify({{unexpected:'PRIVATE_PROFILE_PASSWORD_CANARY'}})}});
          if(r.status!==400)throw Error('Actual rejected-event setup failed');
        }}}})()""")
    async def apply():
        await click(cdp, "#event-apply")
        await settled()
    try:
        await click(cdp, "#status-tab")
        await click(cdp, "#control-tab")
        await click(cdp, 'button[data-service-id="browser-service"]')
        await fill("port", "19099")
        await click(cdp, "#editor-back")
        await asyncio.sleep(.15)
        facts["ordinary_navigation_no_event_reads_and_dirty_draft_retained"] = (
            await count() == 0 and await cdp.evaluate("draft.dirty&&draft.values.port==='19099'"))

        phase = "actual-results"
        await click(cdp, 'button[data-control-action="start"]')
        await cdp.settle("!busy && controlFresh")
        assert len(fixture.actions()) == 1
        await seed(130)
        before_control = list(fixture.adapter.calls)
        before_sequence = fixture.ring.sequence
        await click(cdp, "#advanced")
        await settled()
        facts["actual_management_results_128_bound_more_no_health_or_canary"] = await cdp.evaluate("""(()=>{
          const text=document.getElementById('management-events').textContent;
          return managementEvents.page.events.length===128&&managementEvents.metadata.has_more
            &&document.querySelectorAll('#event-rows>li').length===128
            &&text.includes('not VPN health')&&text.includes('lost on restart')
            &&!text.includes('PRIVATE_PROFILE_PASSWORD_CANARY')&& !busy;
        })()""")
        assert fixture.ring.sequence == before_sequence and fixture.adapter.calls == before_control

        phase = "page-search"
        await click(cdp, "#event-next")
        await settled()
        assert await cdp.evaluate("managementEvents.page.events.length===4")
        await fill("event-search", "not-present")
        assert await cdp.evaluate("!document.querySelector('#event-rows>li') && document.getElementById('event-export').disabled")
        await fill("event-search", "")
        facts["bounded_next_page_search_only_displayed_window_and_header_cursor"] = (
            await cdp.evaluate("managementEvents.page.events.length===4&&document.querySelectorAll('#event-rows>li').length===4")
            and await cdp.evaluate("window.__eventCalls.every(r=>!r.path.includes('?'))&&window.__eventCalls[1].headers['X-Nexus-Events-Cursor']!==undefined"))

        phase = "pause-export"
        await click(cdp, "#event-pause")
        await settled()
        paused_count = await count()
        await asyncio.sleep(5.25)
        assert await count() == paused_count
        downloads = output / "downloads"
        downloads.mkdir()
        await cdp.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads), eventsEnabled=True)
        await click(cdp, "#event-export")
        await settled()
        await cdp.settle("window.__createdDownloads===1")
        payload = await cdp.evaluate("window.__eventBlob.text()")
        expected = fixture.ring.page({"limit": "128",
            "cursor": f"{fixture.ring.generation}:128"})
        assert json.loads(payload) == expected
        for _ in range(50):
            if (downloads / "nexus-management-events.json").exists():
                break
            await asyncio.sleep(.05)
        assert (downloads / "nexus-management-events.json").read_bytes() == payload.encode()
        assert "PRIVATE_PROFILE_PASSWORD_CANARY" not in payload
        facts["pause_no_reads_exact_reviewed_bounded_export_bytes_and_no_feedback"] = (
            fixture.ring.sequence == before_sequence and fixture.adapter.calls == before_control
            and await cdp.evaluate("managementEvents.paused&&document.getElementById('event-state').textContent.includes('saved copy are not verified')"))

        phase = "UTC-service-filter"
        await fill("event-service", "browser-service")
        await fill("event-severity", "info")
        await fill("event-since", "2020-01-01T00:00:00.123")
        await apply()
        facts["canonical_service_severity_local_picker_to_actual_UTC_headers"] = await cdp.evaluate("""(()=>{
          const h=window.__eventCalls.at(-1).headers;
          return managementEvents.page.events.length===2&&managementEvents.page.events.every(r=>r.service_id==='browser-service')
            &&h['X-Nexus-Events-Service']==='browser-service'&&h['X-Nexus-Events-Severity']==='info'
            &&/^\\d{4}-\\d\\d-\\d\\dT\\d\\d:\\d\\d:\\d\\d\\.\\d{6}Z$/.test(h['X-Nexus-Events-Since']);
        })()""")
        config = fixture.state.config_path.read_bytes()
        fixture.state.config_path.write_bytes(b'{"PRIVATE_CONFIG_CANARY":')
        await click(cdp, "#event-refresh")
        await settled()
        last_count = await count()
        await asyncio.sleep(.2)
        assert await count() == last_count
        assert await cdp.evaluate("managementEvents.paused&&managementEvents.contextUnavailable&&!document.getElementById('event-clear-service').hidden")
        await click(cdp, "#event-clear-service")
        await settled()
        assert fixture.state.config_path.read_bytes() == b'{"PRIVATE_CONFIG_CANARY":'
        assert await cdp.evaluate("""!managementEvents.filters.Service
          &&managementEvents.filters.Severity==='info'&&managementEvents.filters.Since
          &&managementEvents.page.events.length===2
          &&managementEvents.page.events.every(r=>r.severity==='info')""")
        fixture.state.config_path.write_bytes(config)
        # Real HTTP negatives, not manufactured UI responses; do not use api() for
        # unauthorized probe, which would correctly sign out the working session.
        statuses = json.loads(await cdp.evaluate("""(async()=>JSON.stringify([
          (await fetch('/api/events',{credentials:'omit'})).status,
          (await fetch('/api/events',{headers:{'X-Nexus-Session':session,'X-Nexus-Events-Limit':'129'}})).status
        ]))()"""))
        header_guard = await cdp.evaluate("""(async()=>{
          const count=window.__eventCalls.length;
          for(const key of ['X-Nexus-Session','X-Nexus-CSRF','X-Nexus-Configuration-Protocol']){
            try{await api('/api/events','GET',undefined,{headers:{[key]:'PRIVATE_OVERRIDE'},current:()=>true});return false}
            catch(_){}
          }
          return window.__eventCalls.length===count;
        })()""")
        facts["503_fixed_context_no_auto_widen_explicit_all_services_and_actual_auth_malformed"] = statuses == [401, 400] and header_guard

        phase = "pending-read-mutation-fence"
        # Retain the dirty draft and actual valid Stop while one read is held.
        await cdp.evaluate("window.__holdRead=true")
        await click(cdp, "#event-refresh")
        await cdp.settle("!!window.__releaseEventRead && managementEvents.pending")
        assert await cdp.evaluate("!busy&&!document.querySelector('button[data-control-action=stop]').disabled&&draft.values.port==='19099'")
        await click(cdp, 'button[data-control-action="stop"]')
        await cdp.settle("document.getElementById('control-dialog').open")
        await cdp.evaluate("window.__releaseEventRead();window.__releaseEventRead=null")
        await cdp.settle("!managementEvents.pending")
        assert await cdp.evaluate("busy&&document.getElementById('control-dialog').open")
        await click(cdp, "#control-cancel")
        await cdp.settle("!busy")
        facts["pending_log_read_never_starves_Stop_or_clears_mutation_fence_or_draft"] = (
            len(fixture.actions()) == 1 and await cdp.evaluate("draft.dirty&&draft.values.port==='19099'"))

        phase = "gaps"
        await click(cdp, "#event-pause")
        await seed(520)
        await click(cdp, "#event-pause")
        await settled()
        assert await cdp.evaluate("managementEvents.metadata.gap==='evicted'&&document.getElementById('event-state').textContent.includes('History gap')")
        if not await cdp.evaluate("managementEvents.paused"):
            await click(cdp, "#event-pause")
        # Explicit fixture simulation of a new collector generation, not a claim
        # of actual process restart or runtime log coverage.
        fixture.ring.__init__()
        fixture.ring.delivery_failures = 1
        await click(cdp, "#event-pause")
        await settled()
        facts["eviction_new_generation_delivery_loss_empty_not_health"] = await cdp.evaluate("""managementEvents.metadata.gap==='generation_changed'
          &&managementEvents.page.events.length===0&&document.getElementById('event-state').textContent.includes('Event delivery failures: 1')
          &&document.getElementById('event-window').textContent.includes('does not mean healthy')""")

        phase = "late-export-context"
        await seed(1)
        # Explicitly review an unfiltered new page; the held export must genuinely
        # match that reviewed page so epoch fencing, not a scope mismatch, stops it.
        await fill("event-severity", "")
        await fill("event-since", "")
        await apply()
        await click(cdp, "#event-pause")
        await cdp.evaluate("window.__holdExport=true")
        await click(cdp, "#event-export")
        await cdp.settle("!!window.__releaseEventExport")
        assert await cdp.evaluate("window.__eventCalls.at(-1).matchesReviewed===true")
        await click(cdp, "#advanced")
        await cdp.evaluate("window.__releaseEventExport();window.__releaseEventExport=null")
        await cdp.settle("!managementEvents.pending")
        assert await cdp.evaluate("window.__createdDownloads===1")
        await click(cdp, "#advanced")
        await click(cdp, "#event-pause")
        await settled()
        await cdp.evaluate("window.__holdRead=true")
        await click(cdp, "#event-refresh")
        await cdp.settle("!!window.__releaseEventRead")
        await cdp.evaluate("""(async()=>{await fetch('/api/logout',{method:'POST',
          headers:{'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},body:'{}'});
          try{await api('/api/session')}catch(_){} })()""")
        assert await cdp.evaluate("session===''&&managementEvents.page===null&&document.getElementById('event-search').value===''&&document.getElementById('event-since').value===''")
        from nexus.management.bootstrap import prepare_state
        prepare_state(fixture.state.directory)
        fixture.ring.__init__()
        await login(cdp, fixture)
        await cdp.evaluate("window.__releaseEventRead();window.__releaseEventRead=null")
        await settled()
        facts["late_GET_export_discard_after_context_logout_reauth_no_storage_or_draft_replay"] = await cdp.evaluate("""managementEvents.page.generation!==null&&managementEvents.page.events.length===0
          &&draft===null&&window.__createdDownloads===1
          &&Object.keys(localStorage).every(k=>k==='nexus.management.advanced')
          &&Object.keys(sessionStorage).every(k=>k==='nexus.management.session')""")

        phase = "late-A401-after-real-B-login"
        # Expire actual A at the real backend, then hold the actual401 returned to
        # the shared api. No synthetic response, session-dict or verifier patch.
        await cdp.evaluate("""(async()=>{
          const r=await fetch('/api/logout',{method:'POST',headers:{
            'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},body:'{}'});
          if(r.status!==200)throw Error('Actual A expiry failed');
          window.__holdSession=true;window.__oldStatus=null;
          window.__oldRequest=api('/api/session').then(()=>window.__oldStatus=200)
            .catch(error=>window.__oldStatus=error.status);
        })()""")
        await cdp.settle("!!window.__releaseEventSession")
        # An independent current-A401 uses the existing signout UI authority.
        await click(cdp, "#logout")
        await cdp.settle("session===''&&!busy")
        prepare_state(fixture.state.directory)
        await login(cdp, fixture)
        await cdp.evaluate("window.__releaseEventSession();window.__releaseEventSession=null")
        await cdp.settle("window.__oldStatus===401&&!managementEvents.pending")
        facts["late_real_A401_never_revokes_B_actual_login_and_backend_session_proof"] = await cdp.evaluate("""(async()=>{
          if(!session||document.getElementById('workspace').hidden)return false;
          const proof=await api('/api/session');return proof.authenticated===true;
        })()""")

        phase = "current-B401-clears-even-after-view-context-change"
        await seed(1)
        await click(cdp, "#event-refresh")
        await settled()
        await click(cdp, 'button[data-service-id="browser-service"]')
        await fill("port", "19097")
        await click(cdp, "#editor-back")
        await cdp.settle("!managementEvents.pending")
        await cdp.evaluate("""(async()=>{
          const r=await fetch('/api/logout',{method:'POST',headers:{
            'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},body:'{}'});
          if(r.status!==200)throw Error('Actual B expiry failed');
          window.__holdRead=true;
        })()""")
        await click(cdp, "#event-refresh")
        await cdp.settle("!!window.__releaseEventRead")
        await fill("event-search", "PRIVATE_SEARCH_CANARY")
        await fill("event-since", "2020-01-01T00:00:00.123")
        await cdp.evaluate("""document.getElementById('account-username').value='PRIVATE_ACCOUNT_CANARY';
          document.getElementById('account-password').value='PRIVATE_PASSWORD_CANARY';
          window.__releaseEventRead();window.__releaseEventRead=null;""")
        await cdp.settle("session===''&&!managementEvents.pending")
        expired_count = await count()
        await asyncio.sleep(.15)
        facts["current_real_B401_clears_events_draft_inputs_secrets_and_stops_no_replay"] = (
            await count() == expired_count and await cdp.evaluate("""draft===null&&managementEvents.page===null
              &&managementEvents.metadata===null&&managementEvents.timer===null
              &&document.getElementById('workspace').hidden
              &&document.getElementById('event-rows').children.length===0
              &&['event-search','event-since','event-until','account-username','account-password'].every(id=>document.getElementById(id).value==='')
              &&!sessionStorage.getItem('nexus.management.session')"""))
        prepare_state(fixture.state.directory)
        await login(cdp, fixture)
        await settled()

        phase = "keyboard-reflow"
        await cdp.evaluate("document.getElementById('event-pause').focus()")
        await cdp.settle("document.activeElement.id==='event-pause'&&!managementEvents.pending")
        before_key = json.loads(await cdp.evaluate("""JSON.stringify({paused:managementEvents.paused,
          pending:managementEvents.pending,visible:eventVisible(),focused:document.activeElement.id})"""))
        (output / "keyboard-before.json").write_text(json.dumps(before_key), encoding="utf-8")
        assert before_key == {"paused": False, "pending": False, "visible": True, "focused": "event-pause"}
        # Use the same complete native Enter stimulus as the existing qualified
        # composition harness, not .click() or a synthetic DOM key event.
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", text="\r", code="Enter", windowsVirtualKeyCode=13)
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
        await cdp.settle("managementEvents.paused&&document.activeElement.id==='event-pause'")
        (output / "keyboard-after.json").write_text(json.dumps(
            {"native_enter_paused": True, "focus_retained": True}), encoding="utf-8")
        previous = controls.VIEWPORTS
        controls.VIEWPORTS = ((320, 800), (1440, 900), (1920, 1080))
        try:
            captures += await controls.capture(cdp, output, "management-events")
        finally:
            controls.VIEWPORTS = previous
        facts["keyboard_focus_44px_targets_and_320_1440_1920_reflow"] = all(
            not c["pageOverflow"] and not c["unnamedControls"] and not c["smallTargets"] for c in captures)
        assert len(fixture.actions()) == 1
        assert all(not "?" in entry["path"] for entry in json.loads(await cdp.evaluate("JSON.stringify(window.__eventCalls)")))
        qualify_cases(facts)
        after_assets = await served()
        (output / "served-raw-assets.json").write_text(json.dumps(
            {"before": before_assets, "after": after_assets, "installed": fixture.assets}, indent=2), encoding="utf-8")
        # Only safe paths/methods/event-filter headers/status, not bodies or auth.
        trace = json.loads(await cdp.evaluate("JSON.stringify(window.__eventCalls)"))
        (output / "event-request-trace-private.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
        return facts, captures
    except Exception:
        (output / "events-failure-phase.txt").write_text(phase, encoding="utf-8")
        (output / "events-partial-facts.json").write_text(json.dumps(facts, indent=2), encoding="utf-8")
        raise


async def main(args):
    output = await run(args, fixture_class=EventFixture, exercise_case=exercise)
    original = json.loads((output / "report.json").read_bytes())
    # Do not promote the generic runner's runtime-observer description: this
    # derivative labels the actual narrower event viewer fixture truthfully.
    safe = dict(scope="Actual installed aiohttp/Chrome management-event viewer; synthetic adapter and operation inputs only",
        source=str(args.source), installed=str(args.installed), scenarios=original["scenarios"],
        captures=original["captures"], browser=original["browser"], guard_events=original["guard_events"],
        blocked_page_requests=original["blocked_page_requests"], page_errors=original["page_errors"],
        limits="No actual VPN, process restart, runtime logs, real 200% zoom, full accessibility, ordinary installation or human acceptance")
    (output / "events-ui-report.json").write_text(json.dumps(safe, indent=2), encoding="utf-8")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    print(asyncio.run(main(parser.parse_args())))
