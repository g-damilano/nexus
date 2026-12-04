"""U07 producer affected tasks; unchanged guarded installed Chrome/server runner.

Capacity seeding is explicitly synthetic UI metadata, not observed imports.
No auth/session transition or independent-review claim.
"""
import argparse
import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import patch

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, click, capture
from scripts.management_diagnostics_browser import run

ROOT = None
CASE = "ordinary"
PROFILE = "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC RETENTION\n</ca>\n"


class RetentionFixture(Fixture):
    def __init__(self, directory):
        state = ROOT / ("s-" + CASE)
        assert not state.exists()
        super().__init__(state)
        self.http = []

    @asynccontextmanager
    async def server(self, guard):
        from aiohttp import web
        from nexus.management import server, profile_library
        self.guard = guard
        original_app = server.create_app
        original_import = profile_library.ProfileLibrary.import_profile
        def imported(library, region, filename, content, expected_sha256=None):
            result = original_import(library, region, filename, content, expected_sha256)
            if CASE == "uncertain" and filename == "unconfirmed.ovpn":
                raise OSError("SYNTHETIC after actual publication; not wire loss")
            return result
        def observed(*args, **kwargs):
            app = original_app(*args, **kwargs)
            @web.middleware
            async def observer(request, handler):
                entry = {"method": request.method, "path": request.path}
                if request.path != "/api/login":
                    self.http.append(entry)
                response = await handler(request)
                entry["status"] = response.status
                if request.path == "/api/profiles/batch" and response.status == 200:
                    entry["ledger"] = json.loads(response.text)
                return response
            app.middlewares.insert(0, observer)
            return app
        with patch.object(server, "create_app", observed), patch.object(
                profile_library.ProfileLibrary, "import_profile", imported):
            async with super().server(guard):
                yield self


async def exercise(cdp, fixture, output):
    from scripts.management_batch_import_browser import served_assets
    facts, captures = {}, []
    before = {p: p.read_bytes() for p in (
        fixture.state.config_path, fixture.state.identity_path, fixture.state.key_path,
        fixture.state.profiles_path / "east/alpha.ovpn")}
    assets_pre = await served_assets(fixture)
    async def check(name, value):
        facts[name] = value is True
        (output/"retention-progress.json").write_text(json.dumps({
            "case":CASE,"facts":facts,"http":fixture.http,
            "guard_at_observation":fixture.guard.events,"blocked_at_observation":cdp.blocked,
            "served_pre":assets_pre},indent=2)+"\n")
        if value is not True:
            raise AssertionError(name)
    async def require(name, expression):
        await check(name, await cdp.evaluate(expression))
    async def key(selector):
        await cdp.evaluate("""(()=>{const e=document.querySelector("""+json.dumps(selector)+""");
          if(!e||e.disabled||!e.checkVisibility())throw Error('Visible retained task unavailable');
          e.scrollIntoView({block:'center'});e.focus();})()""")
        for kind in ("keyDown","keyUp"):
            await cdp.call("Input.dispatchKeyEvent",type=kind,key="Enter",code="Enter",
                windowsVirtualKeyCode=13,**({"text":"\r"} if kind=="keyDown" else {}))
        await cdp.settle("!busy")
    async def fill(identity, value):
        await cdp.evaluate("""(()=>{const e=document.getElementById("""+json.dumps(identity)+""");
          e.value="""+json.dumps(value)+""";e.dispatchEvent(new Event('input',{bubbles:true}));})()""")
    async def choose(rows):
        await cdp.evaluate("""(()=>{const t=new DataTransfer();for(const f of """+
            json.dumps([{"name":n,"content":c} for n,r,c in rows])+""")
          t.items.add(new File([f.content],f.name,{type:'text/plain'}));
          const e=document.getElementById('batch-files');e.files=t.files;
          e.dispatchEvent(new Event('change',{bubbles:true}));})()""")
        for i,(_,region,_) in enumerate(rows):
            await fill("batch-region-"+str(i),region)
    async def outcomes(expected):
        await require("retained_order_"+str(len(facts)),
            "JSON.stringify([...document.querySelectorAll('#batch-results [data-outcome]')].map(e=>e.dataset.outcome))==="+
            json.dumps(json.dumps(expected,separators=(",",":"))))
    async def reopen():
        await key("#library-close")
        await require("raw_disposal_draft_focus_"+str(len(facts)),same+"""
          &&document.activeElement===document.getElementById('editor-import')
          &&batchFiles.length===0&&batchAttempts.every(a=>a.rows.every(r=>r.file===null&&!r.retry))
          &&!document.getElementById('batch-files').files.length""")
        await key("#editor-import")
        await key("#import-batch-mode")
    async def frames():
        previous=controls.VIEWPORTS
        controls.VIEWPORTS=((320,800),(1440,900))
        try:
            captures.extend(await capture(cdp,output,"retained-"+CASE))
        finally:
            controls.VIEWPORTS=previous
    def posts():
        return [r for r in fixture.http if r["method"]!="GET"]

    # Observer precedes task. Health anchor proves it can observe actual HTTP.
    await cdp.evaluate("fetch('/api/inventory',{headers:{'X-Nexus-Session':session}}).then(r=>r.status)")
    await check("observer_health",any(r.get("path")=="/api/inventory" and r.get("status")==200 for r in fixture.http))
    await cdp.evaluate("""window.__retentionStorage=JSON.stringify({local:{...localStorage},
      session:{...sessionStorage},url:location.href});""")
    await key('button[data-service-id="browser-service"]')
    await fill("port","19091")
    await cdp.evaluate("""window.__rd=draft;window.__rb=draft.base;
      window.__rv=JSON.stringify({v:draft.values,m:[...draft.selected],r:draft.revision,
        d:draft.dirty,s:document.getElementById('endpoint-search').value});""")
    same="""draft===window.__rd&&draft.base===window.__rb&&JSON.stringify({
      v:draft.values,m:[...draft.selected],r:draft.revision,d:draft.dirty,
      s:document.getElementById('endpoint-search').value})===window.__rv"""
    await key("#editor-import")
    await key("#import-batch-mode")

    if CASE in ("ordinary","uncertain"):
        rows = ([("kept.ovpn","North",PROFILE),("fix.ovpn","West",PROFILE+"up synthetic-never-run\n")]
                if CASE=="ordinary" else [("prefix.ovpn","North",PROFILE),
                    ("unconfirmed.ovpn","South",PROFILE),("suffix.ovpn","West",PROFILE)])
        expected=["accepted","blocked"] if CASE=="ordinary" else ["accepted","unconfirmed","not_attempted"]
        await choose(rows)
        await key("#batch-submit")
        await outcomes(expected)
        await check("actual_backend_ledger",len(posts())==1 and posts()[0].get("ledger",{}).get("results") is not None
                    and [r["outcome"] for r in posts()[0]["ledger"]["results"]]==expected)
        await click(cdp,"#batch-results input[data-remaining]")
        await choose([("pending.ovpn","Pending",PROFILE)])
        await require("both_current_and_retry_refs_present_before_leave",
            "batchFiles.length===1&&batchAttempts.some(a=>a.rows.some(r=>r.file&&r.retry))")
        if CASE=="ordinary":
            await key("#import-single-mode")
            await require("mode_change_disposes_refs_not_feedback",
                "batchFiles.length===0&&batchAttempts.every(a=>a.rows.every(r=>!r.file&&!r.retry))")
            await key("#import-batch-mode")
            await outcomes(expected)
            await key("#library-overview")
            await key("#library-import")
            await key("#import-batch-mode")
            await outcomes(expected)
        await reopen()
        await outcomes(expected)
        await require("retained_not_empty_no_retry_refs_reselection_guidance",
            "document.getElementById('batch-empty').hidden"
            "&&!document.querySelector('#batch-results input[data-remaining]')"
            "&&document.getElementById('batch-results').textContent.includes('Reselect the file')")
        await frames()
        fence_rows=rows[:1] if CASE=="ordinary" else rows[:2]
        await choose(fence_rows)
        await require("accepted_unconfirmed_still_fenced_after_leave",
            "document.getElementById('batch-submit').disabled&&document.getElementById('batch-blocker').textContent.includes('fenced')")
        await cdp.evaluate("document.getElementById('batch-submit').click()")
        await check("no_navigation_or_fence_POST",len(posts())==1)
        if CASE=="uncertain":
            await key("#batch-refresh")
            await outcomes(expected)
            await check("refresh_does_not_reconcile_or_replay",len(posts())==1)
            await check("postpublication_fixture_no_suffix_before_explicit_intent",
                (fixture.state.profiles_path/"South/unconfirmed.ovpn").read_bytes()==PROFILE.encode()
                and not (fixture.state.profiles_path/"West/suffix.ovpn").exists())
        name="fix.ovpn" if CASE=="ordinary" else "suffix.ovpn"
        await choose([(name,"West",PROFILE)])
        await require("new_reselection_is_reviewed_not_implicit_POST",
            "!document.getElementById('batch-submit').disabled")
        await check("still_one_POST_until_explicit_submit",len(posts())==1)
        await key("#batch-submit")
        await outcomes(expected+["accepted"])
        await check("only_explicit_remaining_intent_writes",len(posts())==2 and
                    all(r["path"]=="/api/profiles/batch" for r in posts()) and
                    (fixture.state.profiles_path/("West/"+name)).read_bytes()==PROFILE.encode())
    else:
        # Exactly511 labelled synthetic metadata rows, zero fabricated imports.
        await cdp.evaluate("""(()=>{
          for(let n=0;n<511;){const rows=[];
            for(let j=0;j<32&&n<511;j++,n++)rows.push({filename:'capacity-'+n+'.ovpn',
              region:'Synthetic capacity metadata',managed:false,file:null,retry:false,
              outcome:'unconfirmed',reasons:['profile_import_unconfirmed'],profile:null});
            batchAttempts.push({rows});}
          window.__capacityBefore=JSON.stringify(batchAttempts);
          window.__reads=0;const read=File.prototype.arrayBuffer;
          File.prototype.arrayBuffer=function(...a){window.__reads++;return read.apply(this,a)};
          renderBatchResults();
        })()""")
        await choose([("over-a.ovpn","North",PROFILE),("over-b.ovpn","South",PROFILE)])
        await require("511_plus2_refused_before_reads_preserves_history", """batchResultCount()===511
          &&!batchHasCapacity(2)&&batchHasCapacity(1)&&document.getElementById('batch-submit').disabled
          &&document.getElementById('batch-blocker').textContent.includes('512')
          &&window.__reads===0&&JSON.stringify(batchAttempts)===window.__capacityBefore""")
        await cdp.evaluate("""(()=>{const e=document.getElementById('batch-submit');
          e.disabled=false;e.click();updateBatchControls();})()""")
        await require("explicit_guard_refuses_513_even_with_disabled_flag_fixture_override",
            "window.__reads===0&&JSON.stringify(batchAttempts)===window.__capacityBefore&&document.getElementById('batch-submit').disabled")
        await check("capacity_refusal_zero_HTTP_mutations",not posts())
        await choose([("at-limit.ovpn","North",PROFILE)])
        await key("#batch-submit")
        await require("exact512_real_last_row_no_eviction",
            "batchResultCount()===512&&window.__reads===1"
            "&&JSON.stringify(batchAttempts.slice(0,-1))===window.__capacityBefore"
            "&&batchAttempts.at(-1).rows[0].outcome==='accepted'")
        await check("one_actual_import_at_boundary",len(posts())==1 and
            (fixture.state.profiles_path/"North/at-limit.ovpn").read_bytes()==PROFILE.encode())
        await choose([("after-limit.ovpn","South",PROFILE)])
        await cdp.evaluate("document.getElementById('batch-submit').click()")
        await require("full_capacity_refused_before_reads_keeps_old_fences",
            "window.__reads===1&&batchResultCount()===512&&document.getElementById('batch-submit').disabled"
            "&&batchAttempts[0].rows[0].outcome==='unconfirmed'&&!document.getElementById('batch-empty').hidden")
        await check("no_extra_boundary_POST",len(posts())==1)
        await reopen()
        await require("full_capacity_history_survives_ordinary_leave_no_raw_refs",
            "batchResultCount()===512&&batchAttempts.every(a=>a.rows.every(r=>!r.file&&!r.retry))"
            "&&!document.getElementById('batch-empty').hidden&&document.getElementById('batch-blocker').textContent.includes('512')")
    await require("exact_draft_members_no_persistent_storage_changes",same+"""
      &&window.__retentionStorage===JSON.stringify({local:{...localStorage},
        session:{...sessionStorage},url:location.href})""")
    await check("configuration_key_identity_original_profile_bytes_unchanged",
        all(p.read_bytes()==data for p,data in before.items()) and not fixture.requests and not fixture.adapter.calls)
    assets_post=await served_assets(fixture)
    await check("served7_post_equal",assets_post==assets_pre)
    (output/"retention-result.json").write_text(json.dumps({
        "case":CASE,"facts":facts,"http":fixture.http,"served_pre":assets_pre,"served_post":assets_post,
        "capacity_seed":"511 explicitly synthetic UI metadata rows, no HTTP imports" if CASE=="capacity" else None
    },indent=2)+"\n")
    return facts,captures


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed",required=True,type=Path)
    parser.add_argument("--browser",required=True,type=Path)
    parser.add_argument("--case",choices=("ordinary","uncertain","capacity"),required=True)
    args=parser.parse_args()
    ROOT=args.installed.resolve().parent
    CASE=args.case
    print(asyncio.run(run(args,fixture_class=RetentionFixture,exercise_case=exercise)))
