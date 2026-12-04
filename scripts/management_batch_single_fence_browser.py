"""One ordinary cross-route witness / unchanged witness replay after repair.

Existing installed guarded Chrome/server only; synthetic postpublication fault.
observe records a policy counterexample, never labels it an application PASS.
"""
import argparse
import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import patch

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, capture
from scripts.management_diagnostics_browser import run
from scripts.management_batch_import_browser import served_assets

ROOT=None
EXPECT="observe"
PROFILE="client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC CROSS-ROUTE\n</ca>\n"


class FenceFixture(Fixture):
    def __init__(self,directory):
        state=ROOT/"s-single-fence"
        assert not state.exists()
        super().__init__(state)
        self.http=[]
        self.faulted=False

    @asynccontextmanager
    async def server(self,guard):
        from aiohttp import web
        from nexus.management import server,profile_library
        self.guard=guard
        original_app,original_import=server.create_app,profile_library.ProfileLibrary.import_profile
        def imported(library,region,filename,content,expected_sha256=None):
            result=original_import(library,region,filename,content,expected_sha256)
            if not self.faulted and filename=="unconfirmed.ovpn" and result["outcome"]=="imported":
                self.faulted=True
                raise OSError("SYNTHETIC once after canonical publication; not wire loss")
            return result
        def observed(*args,**kwargs):
            app=original_app(*args,**kwargs)
            @web.middleware
            async def observer(request,handler):
                row={"method":request.method,"path":request.path}
                if request.path!="/api/login":self.http.append(row)
                response=await handler(request)
                row["status"]=response.status
                if request.path in ("/api/profiles","/api/profiles/batch"):
                    body=json.loads(response.text)
                    row["outcome"]=body.get("outcome")
                    row["reasons"]=body.get("reasons")
                    if "results" in body:row["ledger"]=body
                return response
            app.middlewares.insert(0,observer)
            return app
        with patch.object(server,"create_app",observed),patch.object(
                profile_library.ProfileLibrary,"import_profile",imported):
            async with super().server(guard):yield self


async def exercise(cdp,fixture,output):
    facts,captures={},[]
    before={p:p.read_bytes() for p in (fixture.state.config_path,fixture.state.identity_path,
        fixture.state.key_path,fixture.state.profiles_path/"east/alpha.ovpn")}
    pre=await served_assets(fixture)
    observations=[]
    async def require(name,expr):
        value=await cdp.evaluate(expr)
        facts[name]=value is True
        (output/"single-progress.json").write_text(json.dumps({
            "facts":facts,"http":fixture.http,"observations":observations,
            "guard_at_observation":fixture.guard.events},indent=2)+"\n")
        if value is not True:raise AssertionError(name)
    async def key(selector):
        await cdp.evaluate("""(()=>{const e=document.querySelector("""+json.dumps(selector)+""");
          if(!e||e.disabled||!e.checkVisibility())throw Error('Visible single task unavailable');
          e.scrollIntoView({block:'center'});e.focus();})()""")
        for kind in ("keyDown","keyUp"):
            await cdp.call("Input.dispatchKeyEvent",type=kind,key="Enter",code="Enter",windowsVirtualKeyCode=13,
                           **({"text":"\r"} if kind=="keyDown" else {}))
        await cdp.settle("!busy")
    async def fill(identity,value):
        await cdp.evaluate("""(()=>{const e=document.getElementById("""+json.dumps(identity)+""");
          e.value="""+json.dumps(value)+""";e.dispatchEvent(new Event('input',{bubbles:true}));})()""")
    async def frame(state):
        previous=controls.VIEWPORTS
        controls.VIEWPORTS=((320,800),(1440,900))
        try:captures.extend(await capture(cdp,output,state))
        finally:controls.VIEWPORTS=previous
    async def choose_single(region,filename):
        await fill("import-region",region)
        await cdp.evaluate("""(()=>{const t=new DataTransfer();
          t.items.add(new File(["""+json.dumps(PROFILE)+"],"+json.dumps(filename)+"""));
          document.getElementById('import-file').files=t.files;})()""")
    async def single_attempt(region,filename):
        await choose_single(region,filename)
        old_reads=await cdp.evaluate("window.__singleReads")
        old_posts=sum(r["method"]=="POST" and r["path"]=="/api/profiles" for r in fixture.http)
        await key("#import-submit")
        result={"region":region,"filename":filename,
            "file_reads":await cdp.evaluate("window.__singleReads")-old_reads,
            "single_posts":sum(r["method"]=="POST" and r["path"]=="/api/profiles" for r in fixture.http)-old_posts,
            "message":await cdp.evaluate("document.getElementById('import-result').textContent")}
        observations.append(result)
        return result
    await cdp.evaluate("""window.__singleCalls=[];const original=window.fetch;
      window.fetch=(url,o)=>{if(url==='/api/profiles'&&o?.body){const b=JSON.parse(o.body);
        window.__singleCalls.push({path:url,method:o.method,fields:Object.keys(b).sort(),region:b.region,filename:b.filename});}
        return original(url,o);};""")
    await key('button[data-service-id="browser-service"]')
    await fill("port","19091")
    await cdp.evaluate("""window.__fd=draft;window.__fb=draft.base;
      window.__fv=JSON.stringify({v:draft.values,m:[...draft.selected],r:draft.revision,d:draft.dirty});""")
    same="draft===window.__fd&&draft.base===window.__fb&&JSON.stringify({v:draft.values,m:[...draft.selected],r:draft.revision,d:draft.dirty})===window.__fv"
    await key("#editor-import")
    await key("#import-batch-mode")
    await cdp.evaluate("""(()=>{const t=new DataTransfer();
      t.items.add(new File(["""+json.dumps(PROFILE)+"""],'accepted.ovpn'));
      t.items.add(new File(["""+json.dumps(PROFILE)+"""],'unconfirmed.ovpn'));
      const e=document.getElementById('batch-files');e.files=t.files;e.dispatchEvent(new Event('change',{bubbles:true}));})()""")
    await fill("batch-region-0","North")
    await fill("batch-region-1","South")
    await key("#batch-submit")
    await require("actual_batch_accepted_unconfirmed",
        "JSON.stringify(batchAttempts[0].rows.map(r=>r.outcome))==='[\"accepted\",\"unconfirmed\"]'")
    await frame("before-batch-leave")
    await key("#library-close")
    await key("#editor-import")
    await key("#import-single-mode")
    await require("history_and_draft_retained_single_path",same+
        "&&batchResultCount()===2&&batchAttempts.every(a=>a.rows.every(r=>!r.file&&!r.retry))")
    await cdp.evaluate("""window.__singleReads=0;const read=File.prototype.arrayBuffer;
      File.prototype.arrayBuffer=function(...a){window.__singleReads++;return read.apply(this,a)};""")
    await choose_single("South","unconfirmed.ovpn")
    await frame("before-single-submit")
    witness=await single_attempt("South","unconfirmed.ovpn")
    guarded=witness["file_reads"]==0 and witness["single_posts"]==0
    if EXPECT=="observe":
        status="SOURCE_LEAD_REPRODUCED" if not guarded else "SOURCE_LEAD_NOT_REPRODUCED_STOP"
        await frame("single-witness")
    else:
        await require("original_unconfirmed_witness_now_guarded", "true" if guarded else "false")
        for region,filename in (("North","accepted.ovpn"),("sOUTH","UNCONFIRMED.ovpn"),("nORTH","ACCEPTED.ovpn")):
            value=await single_attempt(region,filename)
            await require("retained_target_guard_"+str(len(observations)),
                "true" if value["file_reads"]==0 and value["single_posts"]==0 else "false")
        await key("#import-batch-mode")
        await cdp.evaluate("""(()=>{const t=new DataTransfer();
          t.items.add(new File(["""+json.dumps(PROFILE)+"""],'UNCONFIRMED.ovpn'));
          const e=document.getElementById('batch-files');e.files=t.files;e.dispatchEvent(new Event('change',{bubbles:true}));})()""")
        await fill("batch-region-0","sOUTH")
        await require("batch_alias_same_shared_fence",
            "document.getElementById('batch-submit').disabled&&document.getElementById('batch-blocker').textContent.includes('fenced')")
        await key("#import-single-mode")
        fresh=await single_attempt("West","fresh.ovpn")
        await require("fresh_unfenced_legacy_single_not_blanket_disabled",
            "true" if fresh["file_reads"]==1 and fresh["single_posts"]==1 else "false")
        await require("fresh_exact_legacy_request_shape",
            "JSON.stringify(window.__singleCalls)==='[{\"path\":\"/api/profiles\",\"method\":\"POST\",\"fields\":[\"content_base64\",\"filename\",\"region\"],\"region\":\"West\",\"filename\":\"fresh.ovpn\"}]'")
        fresh_rows=[r for r in fixture.http if r["method"]=="POST" and r["path"]=="/api/profiles"]
        await require("fresh_single_actual201_exact_bytes",
            "true" if len(fresh_rows)==1 and fresh_rows[0]["status"]==201
            and (fixture.state.profiles_path/"West/fresh.ovpn").read_bytes()==PROFILE.encode() else "false")
        status="GUARDED_WITNESS_AND_FRESH_SINGLE_PASS_SCOPED"
        await frame("single-guarded-fresh")
    post=await served_assets(fixture)
    facts["served7_prepost_exact"]=pre==post
    facts["protected_config_identity_key_old_profile_exact"]=all(p.read_bytes()==data for p,data in before.items())
    facts["no_account_service_runtime_actions"]=not fixture.requests and not fixture.adapter.calls
    await require("exact_original_draft_after_actions",same)
    (output/"single-result.json").write_text(json.dumps({
        "status":status,"expectation":EXPECT,"facts":facts,"observations":observations,
        "http":fixture.http,"single_payloads":await cdp.evaluate("window.__singleCalls"),
        "served_pre":pre,"served_post":post,
        "scope":"Synthetic controlled afterwrite fixture; ordinary native Enter/File objects, not OS picker or wire loss"
    },indent=2)+"\n")
    return facts,captures


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed",required=True,type=Path)
    parser.add_argument("--browser",required=True,type=Path)
    parser.add_argument("--expect",choices=("observe","guarded"),required=True)
    args=parser.parse_args()
    ROOT=args.installed.resolve().parent
    EXPECT=args.expect
    print(asyncio.run(run(args,fixture_class=FenceFixture,exercise_case=exercise)))
