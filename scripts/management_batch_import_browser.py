"""Bounded installed batch UI tasks; existing owned-Chrome/CDP/loopback guard.

Synthetic profile bytes and controlled fault fixtures only. DataTransfer is not
native OS-picker qualification. No private draft writes or live runtime actions.
"""
import argparse
import asyncio
import hashlib
import json
import tempfile
from pathlib import Path
from contextlib import asynccontextmanager
from unittest.mock import patch

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, click, capture
from scripts.management_diagnostics_browser import run

PLAIN = "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC\n</ca>\n"
MANAGED = PLAIN + "auth-user-pass\n"
BASELINE = False
CASE = "core"
SHORT_LAYOUT = False


class BatchFixture(Fixture):
    def __init__(self, directory):
        if CASE == "layout" and SHORT_LAYOUT:
            # Keep the exact long-label task; only shorten this owned synthetic
            # state prefix so legacy Win32 path limits do not preclude its file.
            directory = Path(tempfile.mkdtemp(prefix="bpiui-lay-", dir="G:/NexusQualification"))
        super().__init__(directory)
        self.document["batch_unrelated"] = "SYNTHETIC-PRESERVE"
        self.write_configuration()

    @asynccontextmanager
    async def server(self, guard):
        from nexus.management.profile_library import ProfileLibrary
        original = ProfileLibrary.import_profile
        def synthetic_afterwrite(library, region, filename, content, **kwargs):
            result = original(library, region, filename, content, **kwargs)
            if CASE == "uncertain" and filename == "unconfirmed.ovpn":
                raise OSError("SYNTHETIC postpublication fault, not wire loss")
            return result
        with patch.object(ProfileLibrary, "import_profile", synthetic_afterwrite):
            async with super().server(guard):
                yield self


def qualify(results):
    if not results or any(value is not True for value in results.values()):
        raise AssertionError("Actual batch UI case failed; task.json retains booleans")


async def served_assets(fixture):
    import aiohttp
    import nexus.management
    static = Path(nexus.management.__file__).parent / "static"
    result = {}
    async with aiohttp.ClientSession(trust_env=False) as http:
        for path in sorted(static.iterdir()):
            if not path.is_file():
                continue
            async with http.get(fixture.base + ("/" if path.name == "index.html" else "/" + path.name)) as response:
                data = await response.read()
                assert response.status == 200 and data == path.read_bytes()
                result[path.name] = hashlib.sha256(data).hexdigest()
    assert len(result) == 7
    return result


async def exercise(cdp, fixture, output):
    results, captures = {}, []
    before = fixture.state.config_path.read_bytes()
    protected = {path: path.read_bytes() for path in
                 (fixture.state.identity_path, fixture.state.key_path, fixture.state.profiles_path/"east/alpha.ovpn")}
    assets = await served_assets(fixture)
    evidence = {"baseline": BASELINE, "case": CASE, "served_pre": assets,
                "fixture_state": str(fixture.state.directory),
                "file_picker": "NOT_RUN: DOM File/DataTransfer"}

    async def check(name, expression):
        results[name] = await cdp.evaluate(expression) is True
        (output/"task-progress.json").write_text(json.dumps(results, indent=2)+"\n")
        (output/"task-calls-progress.json").write_text(json.dumps(
            await cdp.evaluate("window.__batchCalls||[]"), indent=2)+"\n")

    async def activate(selector):
        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('Visible batch task unavailable');
          e.scrollIntoView({{block:'center'}});e.focus();}})()""")
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13, text="\r")
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13)
        await cdp.settle("!busy")

    async def fill(identity, value):
        await cdp.evaluate(f"""(()=>{{const e=document.getElementById({json.dumps(identity)});
          e.value={json.dumps(value)};e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()""")

    await cdp.evaluate("""window.__batchCalls=[];window.__batchFetch=window.fetch;
      window.fetch=async(url,options)=>{
        const row={path:url,method:options?.method||'GET'};window.__batchCalls.push(row);
        if(options?.body&&['/api/profiles','/api/profiles/batch'].includes(url)){
          const b=JSON.parse(options.body);
          row.files=(b.files||[b]).map(f=>({fields:Object.keys(f).sort(),
            region:f.region,filename:f.filename,managed:f.credential_mode==='managed'}));
        }
        if(url==='/api/profiles/batch'&&window.__batchPrewriteFault){
          window.__batchPrewriteFault=false;row.synthetic_request_fault='invalid_base64';
          const b=JSON.parse(options.body);b.files.at(-1).content_base64='!';
          options={...options,body:JSON.stringify(b)};
        }
        const response=await window.__batchFetch(url,options);row.status=response.status;
        if(url==='/api/profiles/batch')row.actual_ledger=await response.clone().json();
        if(url==='/api/profiles/batch'&&window.__batchResponseFault){
          const fault=window.__batchResponseFault;window.__batchResponseFault='';
          row.synthetic_response_fault=fault;
          if(fault==='loss')throw Error('Synthetic delivery loss after actual handler completion');
          const b=await response.json();
          if(fault==='missing')b.results.pop();
          if(fault==='reordered')b.results.reverse();
          if(fault==='identity')b.results[0].profile.endpoint_id='different:identity';
          if(fault==='unknown')b.results[0].outcome='unknown_new_outcome';
          return new Response(JSON.stringify(b),{status:fault==='status'?500:200,headers:{'Content-Type':'application/json'}});
        }
        if(url==='/api/inventory'&&window.__batchFailRefresh)
          return new Response('Synthetic inventory failure',{status:500});
        return response;
      };""")
    await activate('button[data-service-id="browser-service"]')
    await fill("port", "19091")
    await cdp.evaluate("""window.__batchDraft=draft;window.__batchBase=draft.base;
      window.__batchBefore=JSON.stringify({id:draft.values.service_id,port:document.getElementById('port').value,
        members:[...draft.selected],revision:draft.revision,dirty:draft.dirty});""")
    same = """draft===window.__batchDraft&&draft.base===window.__batchBase
      &&JSON.stringify({id:draft.values.service_id,port:document.getElementById('port').value,
      members:[...draft.selected],revision:draft.revision,dirty:draft.dirty})===window.__batchBefore"""
    await activate("#editor-import")
    if BASELINE:
        for filename, region, content, managed in (
                ("managed.ovpn", "north", MANAGED, True), ("plain.ovpn", "south", PLAIN, False)):
            await fill("import-region", region)
            await cdp.evaluate("""(()=>{const t=new DataTransfer();
              t.items.add(new File(["""+json.dumps(content)+"],"+json.dumps(filename)+""",{type:'text/plain'}));
              document.getElementById('import-file').files=t.files;
              document.getElementById('import-managed-account').checked="""+json.dumps(managed)+""";})()""")
            await activate("#import-submit")
        results["NO_CHANGE_two_explicit_mixed_location_imports_exact_bytes"] = (
            (fixture.state.profiles_path/"north/managed.ovpn").read_bytes() == MANAGED.encode()
            and (fixture.state.profiles_path/"south/plain.ovpn").read_bytes() == PLAIN.encode())
        await check("NO_CHANGE_two_single_POSTs_no_batch_or_other_write",
            "window.__batchCalls.filter(r=>r.method!=='GET').length===2"
            "&&window.__batchCalls.filter(r=>r.path==='/api/profiles'&&r.status===201).length===2")
        await check("NO_CHANGE_same_draft_and_no_automatic_membership", same)
        await activate("#library-close")
        await check("NO_CHANGE_exact_import_origin_return", same +
                    "&&document.activeElement===document.getElementById('editor-import')")
    else:
        await activate("#import-batch-mode")
        await check("explicit_multiple_choice_no_directory_or_archive", """(()=>{
          const e=document.getElementById('batch-files');
          return e.multiple&&e.accept==='.ovpn'&&!e.hasAttribute('webkitdirectory')
            &&document.activeElement===e&&!document.getElementById('import-fields').checkVisibility();})()""")

        async def choose(files):
            # Tuples: original filename, explicit location, content, managed intent.
            payload = [{"name":n,"content":c} for n,_,c,_ in files]
            await cdp.evaluate("""(()=>{const t=new DataTransfer();
              for(const f of """+json.dumps(payload)+""")t.items.add(new File([f.content],f.name,{type:'text/plain'}));
              const e=document.getElementById('batch-files');e.files=t.files;
              e.dispatchEvent(new Event('change',{bubbles:true}));})()""")
            await check("no_inferred_locations_or_managed_defaults_"+str(len(results)),
                "[...document.querySelectorAll('#batch-review input[id^=batch-region]')].every(e=>e.value==='')"
                "&&[...document.querySelectorAll('#batch-review input[type=checkbox]')].every(e=>!e.checked)")
            for index, (_, region, _, managed) in enumerate(files):
                await fill(f"batch-region-{index}", region)
                if managed:
                    await click(cdp, f"#batch-managed-{index}")

        async def submit():
            await activate("#batch-submit")
            await cdp.settle("!busy&&document.querySelectorAll('#batch-results [data-outcome]').length>0")

        async def ledger(expected):
            await check("ordered_actual_ledger_"+str(len(results)),
                "JSON.stringify([...document.querySelectorAll('#batch-results [data-outcome]')].map(e=>e.dataset.outcome))==="
                +json.dumps(json.dumps(expected,separators=(",",":"))))

        if CASE == "limits":
            await check("empty_readable_no_submit", "document.getElementById('batch-submit').disabled"
                "&&document.getElementById('batch-notice').textContent.includes('No files')")
            for label, count, size, expected in (
                    ("count",33,1,"32"),("individual",1,1048577,"1 MiB"),
                    ("aggregate",3,1048576,"2 MiB")):
                await cdp.evaluate(f"""(()=>{{const t=new DataTransfer();
                  for(let i=0;i<{count};i++)t.items.add(new File([new Uint8Array({size})],'limit'+i+'.ovpn'));
                  const e=document.getElementById('batch-files');e.files=t.files;
                  e.dispatchEvent(new Event('change',{{bubbles:true}}));}})()""")
                await check("limit_"+label+"_no_POST",
                    "document.getElementById('batch-submit').disabled&&window.__batchCalls.every(r=>r.method==='GET')"
                    "&&document.getElementById('batch-notice').textContent.includes("+json.dumps(expected)+")")
        elif CASE == "malformed":
            for fault in ("missing","reordered","identity","unknown","status","loss"):
                rows = [(fault+"-a.ovpn","north",PLAIN,False),(fault+"-b.ovpn","south",PLAIN,False)]
                await choose(rows)
                await cdp.evaluate("window.__batchResponseFault="+json.dumps(fault))
                await submit()
                await check("malformed_"+fault+"_all_new_rows_unconfirmed_no_retry",
                    "[...document.querySelectorAll('#batch-results section:last-child [data-outcome]')].length===2"
                    "&&[...document.querySelectorAll('#batch-results section:last-child [data-outcome]')].every(e=>e.dataset.outcome==='unconfirmed')"
                    "&&!document.querySelector('#batch-results input[data-remaining]')")
                results["actual_handler_wrote_but_"+fault+"_delivery_fenced"] = all(
                    (fixture.state.profiles_path/(r+"/"+n)).read_bytes()==c.encode() for n,r,c,_ in rows)
            await check("malformed_no_automatic_replay_six_distinct_intents",
                "window.__batchCalls.filter(r=>r.method==='POST'&&r.path==='/api/profiles/batch').length===6")
        else:
            rows = [("managed.ovpn","north",MANAGED,True),("plain.ovpn","south",PLAIN,False)]
            if CASE == "outcomes":
                rows += [("alpha.ovpn","east",PLAIN+"# never overwrite\n",False),
                         ("blocked.ovpn","west",PLAIN+"up /synthetic/never-run\n",False),
                         ("unsupported.ovpn","west",PLAIN+"mystery-option yes\n",False)]
            if CASE == "uncertain":
                rows = [("prefix.ovpn","north",PLAIN,False),("unconfirmed.ovpn","south",PLAIN,False),
                        ("suffix.ovpn","west",PLAIN,False)]
            if CASE == "layout":
                rows = [("long-profile-"+"a"*90+".ovpn","North-"+"L"*70,MANAGED,True),
                        ("plain.ovpn","South",PLAIN,False)]
            await choose(rows)
            if CASE == "layout":
                await cdp.evaluate("document.getElementById('batch-region-0').focus()")
                await cdp.call("Input.dispatchKeyEvent",type="keyDown",key="Tab",code="Tab",windowsVirtualKeyCode=9)
                await cdp.call("Input.dispatchKeyEvent",type="keyUp",key="Tab",code="Tab",windowsVirtualKeyCode=9)
                await check("native_Tab_location_to_managed_with_focus",
                    "document.activeElement===document.getElementById('batch-managed-0')&&document.activeElement.matches(':focus-visible')")
                previous = controls.VIEWPORTS
                controls.VIEWPORTS = ((320,800),(1440,900))
                try:
                    captures.extend(await capture(cdp,output,"batch-review"))
                finally:
                    controls.VIEWPORTS = previous
            if CASE == "refresh-failure":
                await cdp.evaluate("window.__batchFailRefresh=true")
            if CASE == "prewrite":
                await cdp.evaluate("window.__batchPrewriteFault=true")
            await submit()
            expected = (["accepted","unconfirmed","not_attempted"] if CASE == "uncertain"
                        else ["rejected_prewrite","rejected_prewrite"] if CASE == "prewrite"
                        else ["accepted","accepted","duplicate_existing","blocked","unsupported"] if CASE == "outcomes"
                        else ["accepted","accepted"])
            await ledger(expected)
            if "accepted" in expected:
                results["actual_accepted_bytes"] = all(
                    (fixture.state.profiles_path/(r+"/"+n)).read_bytes()==c.encode()
                    for (n,r,c,_),outcome in zip(rows,expected) if outcome=="accepted")
            await check("one_ordered_exact_batch_request_no_single_fanout", """(()=>{
              const calls=window.__batchCalls.filter(r=>r.method!=='GET');
              return calls.length===1&&calls[0].path==='/api/profiles/batch'
                &&JSON.stringify(calls[0].files)==="""+json.dumps(json.dumps([
                    {"fields":sorted(["region","filename","content_base64"]+(["credential_mode"] if m else [])),
                     "region":r,"filename":n,"managed":m} for n,r,_,m in rows],separators=(",",":")))+""";})()""")
            await check("exact_original_B_D_no_automatic_selection",same)
            if CASE == "outcomes":
                results["duplicates_and_holds_do_not_overwrite_or_publish"] = (
                    (fixture.state.profiles_path/"east/alpha.ovpn").read_bytes()==protected[fixture.state.profiles_path/"east/alpha.ovpn"]
                    and not (fixture.state.profiles_path/"west/blocked.ovpn").exists()
                    and not (fixture.state.profiles_path/"west/unsupported.ovpn").exists())
            if CASE == "uncertain":
                results["synthetic_publication_prefix_and_no_suffix"] = (
                    (fixture.state.profiles_path/"south/unconfirmed.ovpn").read_bytes()==PLAIN.encode()
                    and not (fixture.state.profiles_path/"west/suffix.ovpn").exists())
                await check("only_not_attempted_available_unchecked", """(()=>{
                  const a=[...document.querySelectorAll('#batch-results input[data-remaining]')];
                  return a.length===1&&!a[0].checked&&a[0].closest('[data-outcome]').dataset.outcome==='not_attempted'
                    &&document.getElementById('batch-remaining').disabled;})()""")
                await click(cdp,'#batch-results input[data-remaining]')
                await activate("#batch-remaining")
                await check("remaining_requires_new_review_no_implicit_POST",
                    "window.__batchCalls.filter(r=>r.method==='POST').length===1"
                    "&&document.querySelectorAll('#batch-review input[id^=batch-region]').length===1")
                await submit()
                await ledger(["accepted","unconfirmed","not_attempted","accepted"])
                await check("explicit_second_intent_suffix_only_not_prefix_or_unconfirmed",
                    "JSON.stringify(window.__batchCalls.filter(r=>r.method==='POST')[1].files.map(f=>f.filename))==='[\"suffix.ovpn\"]'")
                results["explicit_suffix_published"] = (fixture.state.profiles_path/"west/suffix.ovpn").read_bytes()==PLAIN.encode()
            if CASE == "refresh-failure":
                await check("confirmed_rows_retained_despite_refresh_failure",
                    "document.getElementById('batch-notice').textContent.includes('refresh failed')"
                    "&&!document.querySelector('#batch-results input[data-remaining]')")
                await cdp.evaluate("window.__batchFailRefresh=false")
                await activate("#batch-refresh")
                await ledger(["accepted","accepted"])
                await check("explicit_refresh_does_not_reimport",
                    "window.__batchCalls.filter(r=>r.method==='POST').length===1")
            if CASE == "prewrite":
                results["actual_preflight_late_invalid_base64_zero_publication"] = all(
                    not (fixture.state.profiles_path/(r+"/"+n)).exists() for n,r,_,_ in rows)
                await check("verified_empty_rejection_only_explicit_retry_checkboxes",
                    "document.querySelectorAll('#batch-results input[data-remaining]').length===2"
                    "&&![...document.querySelectorAll('#batch-results input')].some(e=>e.checked)")
                await click(cdp,"#batch-results input[data-remaining]")
                await activate("#batch-remaining")
                await fill("batch-region-0","fixed-location")
                await submit()
                await ledger(["rejected_prewrite","rejected_prewrite","accepted"])
                results["explicit_fixed_prewrite_new_intent_published_only_chosen"] = (
                    (fixture.state.profiles_path/"fixed-location/managed.ovpn").read_bytes()==MANAGED.encode()
                    and not (fixture.state.profiles_path/"south/plain.ovpn").exists())
            if CASE == "layout":
                previous = controls.VIEWPORTS
                controls.VIEWPORTS = ((320,800),(1440,900))
                try:
                    captures.extend(await capture(cdp,output,"batch-results"))
                finally:
                    controls.VIEWPORTS = previous
            if CASE in ("core","layout"):
                if CASE == "core":
                    await check("actual_JS_ledger_validator_positive_and_strict_negative_controls", """(()=>{
                      const inputs=[{filename:'a.ovpn',region:'north',managed:false},
                        {filename:'b.ovpn',region:'south',managed:false}];
                      const good={outcome:'completed',reasons:[],runtime_applied:false,live_verification:'not_run',
                        results:inputs.map((f,index)=>({index,outcome:'accepted',reasons:[],profile:{
                          endpoint_id:f.region+':'+f.filename.slice(0,-5),region:f.region,
                          status:'static_valid',connectivity:'unverified'}}))};
                      if(!batchLedger(good,inputs))return false;
                      const mutate=[b=>b.results.pop(),b=>b.results.reverse(),b=>b.results[0].index=1,
                        b=>b.results[0].profile=null,b=>b.results[0].profile.endpoint_id='wrong:id',
                        b=>b.results[0].profile.secret='CANARY',b=>b.results[0].outcome='unknown',
                        b=>b.results[0].reasons=['unsafe_directive'],b=>b.results[0].profile.connectivity='verified',
                        b=>b.runtime_applied=true,b=>b.outcome='unconfirmed',
                        b=>{b.results[0]={index:0,outcome:'unconfirmed',reasons:['profile_write_failed'],profile:null};}];
                      return mutate.every(fn=>{const b=structuredClone(good);fn(b);return !batchLedger(b,inputs);})
                        &&!batchPrewrite(500,{outcome:'rejected',reasons:['invalid_base64'],results:[],
                          live_verification:'not_run',runtime_applied:false})
                        &&!batchPrewrite(400,{outcome:'rejected',reasons:['unknown'],results:[],
                          live_verification:'not_run',runtime_applied:false});})()""")
                    await choose(rows)
                    await check("explicit_reselection_same_accepted_targets_still_fenced_no_POST",
                        "document.getElementById('batch-submit').disabled"
                        "&&document.getElementById('batch-blocker').textContent.includes('fenced')"
                        "&&window.__batchCalls.filter(r=>r.method==='POST').length===1")
                await check("managed_action_exact_single_target_not_all_batch",
                    "document.querySelectorAll('[data-batch-account]').length===1")
                await activate('[data-batch-account="'+rows[0][1]+':'+rows[0][0][:-5]+'"]')
                await check("existing_target_review_no_implicit_assignment",same+
                    "&&accountSelected.size===0&&document.getElementById('account-save').disabled"
                    "&&document.getElementById('account-context').checkVisibility()")
                await activate("#account-use-context")
                await check("explicit_account_review_selects_only_one_target",
                    "JSON.stringify([...accountSelected])==="+json.dumps(json.dumps([rows[0][1]+":"+rows[0][0][:-5]],separators=(",",":"))))
                await fill("account-username","synthetic-batch-user")
                await fill("account-password","synthetic-batch-password")
                await check("new_credentials_present_before_ordinary_context_exit",
                    "document.getElementById('account-username').value==='synthetic-batch-user'"
                    "&&document.getElementById('account-password').value==='synthetic-batch-password'")
        await activate("#library-close")
        await check("return_exact_original_Import_focus_and_B_D",same+
            "&&document.activeElement===document.getElementById('editor-import')")
        await check("leaving_clears_file_selection_contents_results_and_new_credentials",
            "batchFiles.length===0&&batchAttempts.length===0&&!document.getElementById('batch-files').files.length"
            "&&!document.getElementById('account-username').value&&!document.getElementById('account-password').value")
    evidence["served_post"] = await served_assets(fixture)
    results["seven_served_assets_stable_prepost"] = assets == evidence["served_post"]
    results["configuration_unchanged_zero_runtime_actions"] = (
        fixture.state.config_path.read_bytes() == before and not fixture.requests and not fixture.adapter.calls)
    results["identity_key_and_preexisting_profile_exact_bytes_unchanged"] = all(
        path.read_bytes()==data for path,data in protected.items())
    evidence["calls"] = json.loads(await cdp.evaluate("JSON.stringify(window.__batchCalls)"))
    (output/"task.json").write_text(json.dumps({"results":results, "evidence":evidence}, indent=2)+"\n")
    qualify(results)
    return results, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--short-layout-root", action="store_true",
                        help="Fresh owned short G: synthetic state prefix; unchanged long labels/oracles")
    parser.add_argument("--case", choices=("core","outcomes","uncertain","refresh-failure","malformed","limits","layout","prewrite"), default="core")
    args = parser.parse_args()
    BASELINE, CASE, SHORT_LAYOUT = args.baseline, args.case, args.short_layout_root
    print(asyncio.run(run(args, fixture_class=BatchFixture, exercise_case=exercise)))
