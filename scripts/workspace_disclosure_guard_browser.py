"""Unchanged original T6 first; bounded native default/no-submit carry-forward."""
import argparse
import asyncio
import base64
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace


async def main(args):
    packet = args.packet.resolve()
    for name, expected in json.loads((packet / "packet-manifest.json").read_bytes()).items():
        assert sha256((packet / name).read_bytes()).hexdigest() == expected, name

    def load(name, filename, expected):
        path = packet / filename
        assert sha256(path.read_bytes()).hexdigest() == expected
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    original = load("original_a02_disclosure_replay", "replay_v2.py",
        "d159d3a0914ee425fd9f6f731f436a3079ab9ea2a96fa647a9182642097a7bb3")
    t6 = load("original_a02_t6", "t6.py",
        "ac942d7dd131d3abfe06b3a58b7b75ae8ecbacc1ecc495a3ca8b514e1fca5036")
    from scripts import management_diagnostics_browser
    from scripts.workspace_economy_browser import key
    state = args.state.resolve()
    assert state.drive.upper() == "G:" and state.is_dir()
    management_diagnostics_browser.TEMP = state
    original.ARGS = SimpleNamespace(arm="candidate", population=216 if args.mode == "original-t6" else 72,
        case="accounts" if args.mode == "original-accounts-t6" else "tasks",
        installed=args.installed.resolve(), browser=args.browser.resolve())

    async def exercise(cdp, fixture, output):
        try:
            if args.mode in {"original-t6", "original-accounts-t6"}:
                # Exact prior launcher sequence: original N216 saved M2 setup,
                # then original unchanged observe, including its native Enter gate.
                result = await original.exercise(cdp, fixture, output)
                await t6.observe(cdp, fixture, output, original)
                return result
            return await controls(cdp, fixture, output)
        except original.CriticalCounterexample:
            shot = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (output / "ACTUAL-FAILURE.png").write_bytes(base64.b64decode(shot["data"]))
            raise

    async def controls(cdp, fixture, output):
        facts = {}

        async def check(name, passed):
            facts[name] = passed is True
            (output / "native-guard-facts.json").write_text(json.dumps(
                {"mode":"guard-controls","facts":facts,"scope":"Actual native defaults; synthetic desired save only"},
                indent=2), encoding="utf-8")
            if passed is not True:
                raise original.CriticalCounterexample(name)

        async def assets():
            value = json.loads(await cdp.evaluate("""(async()=>JSON.stringify(Object.fromEntries(await Promise.all(
              ['/','/app.js','/style.css','/components.css','/tokens.css','/icons.svg','/nexus-mark.svg'].map(async p=>{
              const r=await fetch(p);if(!r.ok)throw Error('asset');const h=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());
              return [p,[...new Uint8Array(h)].map(b=>b.toString(16).padStart(2,'0')).join('')]})))))()"""))
            expected = {"/" if p.name == "index.html" else "/" + p.name:sha256(p.read_bytes()).hexdigest()
                for p in (args.installed / "nexus/management/static").iterdir() if p.is_file()}
            assert value == expected and len(value) == 7
            return value

        before = await assets()
        await cdp.evaluate("""window.__economyKeys=[];window.__guardCalls=[];window.__guardSubmits=[];
          window.__guardKeys=[];const oldFetch=window.fetch;
          document.addEventListener('submit',e=>window.__guardSubmits.push({id:e.submitter?.id,trusted:e.isTrusted}),true);
          document.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key))
            window.__guardKeys.push({target:e.target.id||e.target.tagName,key:e.key,prevented:e.defaultPrevented,trusted:e.isTrusted})});
          window.fetch=async(path,options={})=>{
            const row={path:String(path),method:options.method||'GET'};window.__guardCalls.push(row);
            if(path==='/api/services'&&row.method!=='GET'){
              const body=JSON.parse(options.body),e=window.__guardExpected;
              row.exact_members=JSON.stringify([...body.endpoint_ids].sort())===JSON.stringify(e.members);
              row.current_revision=body.expected_revision===e.revision;
            }
            const r=await oldFetch(path,options);row.status=r.status;
            if(path==='/api/services'&&row.method!=='GET')row.desired_only=(await r.clone().json()).runtime_applied===false;
            return r;};""")
        await cdp.call("Emulation.setDeviceMetricsOverride", width=320, height=800, deviceScaleFactor=1, mobile=False)
        await key(cdp, 'button[data-service-id="browser-service"]')
        await cdp.evaluate("document.getElementById('port').focus();document.getElementById('port').select()")
        await cdp.call("Input.insertText", text="18081")
        await cdp.evaluate("""window.__guardDraft=draft;window.__guardBase=draft.base;
          window.__guardExpected={members:[...draft.selected].sort(),revision:draft.revision};
          window.__guardIntent=JSON.stringify({values:draft.values,selected:[...draft.selected].sort(),revision:draft.revision});""")

        async def unchanged_no_submit():
            return await cdp.evaluate("""draft===window.__guardDraft&&draft.base===window.__guardBase
              &&JSON.stringify({values:draft.values,selected:[...draft.selected].sort(),revision:draft.revision})===window.__guardIntent
              &&window.__guardSubmits.length===0&&window.__guardCalls.every(r=>['GET','HEAD'].includes(r.method))""")

        for name in ("service-id", "endpoint-search", "port"):
            await key(cdp, "#" + name)
            await check(name + "-native-Enter-prevented-no-submit",
                await unchanged_no_submit() and await cdp.evaluate(
                    "window.__guardKeys.at(-1).prevented===true&&window.__guardKeys.at(-1).trusted===true"))

        for identity in ("selection-help", "selection-review"):
            selector = f"#service-form details:has(#{identity}) > summary"
            for stimulus in ("Enter", "Space", "pointer"):
                assert await cdp.evaluate(f"!document.getElementById('{identity}').parentElement.open")
                observed = []
                for expected in (True, False):
                    if stimulus == "pointer":
                        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
                          e.scrollIntoView({{block:'center'}});e.focus()}})()""")
                        point = await cdp.evaluate(f"""(()=>{{const r=document.querySelector({json.dumps(selector)}).getBoundingClientRect();
                          return {{x:r.left+r.width/2,y:r.top+r.height/2}}}})()""")
                        await cdp.call("Input.dispatchMouseEvent", type="mousePressed", button="left", clickCount=1, **point)
                        await cdp.call("Input.dispatchMouseEvent", type="mouseReleased", button="left", clickCount=1, **point)
                        await cdp.settle("!busy")
                    else:
                        await key(cdp, selector, checkbox=stimulus == "Space")
                    observed.append(await cdp.evaluate(
                        f"document.getElementById('{identity}').parentElement.open") is expected
                        and await unchanged_no_submit())
                await check(identity + "-" + stimulus + "-opens-closes-no-submit", all(observed))

        await key(cdp, "#editor-review-open")
        await check("native-Review-Enter-readonly", await unchanged_no_submit()
            and await cdp.evaluate("document.activeElement.id==='editor-review'"))
        await key(cdp, "#save")
        await cdp.settle("draft===null&&!busy")
        rows = await cdp.evaluate("window.__guardCalls.filter(r=>!['GET','HEAD'].includes(r.method))")
        submits = await cdp.evaluate("window.__guardSubmits")
        saved = json.loads(fixture.state.config_path.read_bytes())
        target = saved["services"].get("18081", {})
        await check("only-explicit-Save-one-current-exact-desired-write", len(rows) == len(submits) == 1
            and rows[0].get("status") == 200 and all(rows[0].get(k) is True
                for k in ("exact_members", "current_revision", "desired_only"))
            and submits == [{"id":"save","trusted":True}]
            and target.get("service_id") == "browser-service"
            and sorted(target.get("endpoint_ids", [])) == sorted(original.fixture_sets(72)[0])
            and saved["a02_unrelated"] == "SYNTHETIC-PRESERVE")
        await check("no-runtime-or-event-intent", not fixture.requests and not fixture.adapter.calls
            and await cdp.evaluate("window.__guardCalls.every(r=>!r.path.startsWith('/api/events'))"))
        after = await assets()
        await check("served7-prepost-exact", before == after)
        (output / "native-guard-trace.json").write_text(json.dumps({
            "native_keys":await cdp.evaluate("window.__guardKeys"),
            "HTTP_summary":await cdp.evaluate("window.__guardCalls"),
            "submits":submits,"served7_before":before,"served7_after":after},indent=2),encoding="utf-8")
        return facts, []

    return await original.run(original.ARGS, fixture_class=original.ReviewFixture, exercise_case=exercise)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("packet", "state", "installed", "browser"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--mode", choices=("original-t6","original-accounts-t6","guard-controls"), required=True)
    print(asyncio.run(main(parser.parse_args())))
