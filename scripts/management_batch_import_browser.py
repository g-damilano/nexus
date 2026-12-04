"""Bounded installed batch UI tasks; existing owned-Chrome/CDP/loopback guard.

Synthetic profile bytes and controlled fault fixtures only. DataTransfer is not
native OS-picker qualification. No private draft writes or live runtime actions.
"""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, click, capture
from scripts.management_diagnostics_browser import run

PLAIN = "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC\n</ca>\n"
MANAGED = PLAIN + "auth-user-pass\n"
BASELINE = False
CASE = "core"


class BatchFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        self.document["batch_unrelated"] = "SYNTHETIC-PRESERVE"
        self.write_configuration()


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
    assets = await served_assets(fixture)
    evidence = {"baseline": BASELINE, "case": CASE, "served_pre": assets,
                "file_picker": "NOT_RUN: DOM File/DataTransfer"}

    async def check(name, expression):
        results[name] = await cdp.evaluate(expression) is True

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
        const response=await window.__batchFetch(url,options);row.status=response.status;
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
        raise NotImplementedError("Candidate tasks are added after NO_CHANGE baseline freeze")
    evidence["served_post"] = await served_assets(fixture)
    results["seven_served_assets_stable_prepost"] = assets == evidence["served_post"]
    results["configuration_unchanged_zero_runtime_actions"] = (
        fixture.state.config_path.read_bytes() == before and not fixture.requests and not fixture.adapter.calls)
    evidence["calls"] = json.loads(await cdp.evaluate("JSON.stringify(window.__batchCalls)"))
    (output/"task.json").write_text(json.dumps({"results":results, "evidence":evidence}, indent=2)+"\n")
    qualify(results)
    return results, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--case", choices=("core",), default="core")
    args = parser.parse_args()
    BASELINE, CASE = args.baseline, args.case
    print(asyncio.run(run(args, fixture_class=BatchFixture, exercise_case=exercise)))
