"""Independent requirements-grounded native/default observations, existing CDP only."""
import base64
import hashlib
import json
from scripts.workspace_economy_browser import key


async def observe(mode, cdp, fixture, output, original):
    report = dict(mode=mode, status="RUNNING", checks=[], trace=[], accessibility=[],
                  setup="routine synthetic login already completed; all capture starts before task",
                  zoom200="NOT_RUN")
    config_before = fixture.state.config_path.read_bytes()

    def flush():
        (output / "independent-supplement.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    async def frame(label):
        s = json.loads(await cdp.evaluate(original.STATE))
        report["trace"].append(dict(action=label, state=s))
        flush()
        return s

    async def check(label, ok):
        report["checks"].append(dict(name=label, passed=ok is True))
        flush()
        if ok is not True:
            raise original.CriticalCounterexample(mode + ":" + label)

    async def assets():
        result = json.loads(await cdp.evaluate("""(async()=>JSON.stringify(Object.fromEntries(await Promise.all(
          ['/','/app.js','/style.css','/components.css','/tokens.css','/icons.svg','/nexus-mark.svg'].map(async p=>{
          const r=await fetch(p);if(!r.ok)throw Error('asset');const h=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());
          return [p,[...new Uint8Array(h)].map(b=>b.toString(16).padStart(2,'0')).join('')]})))))()"""))
        expected = {"/" if p.name == "index.html" else "/" + p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (original.ARGS.installed / "nexus/management/static").iterdir() if p.is_file()}
        assert len(result) == 7 and result == expected
        return result

    async def focus(selector, select=False):
        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('setup target unavailable');
          e.scrollIntoView({{block:'center'}});e.focus();{"e.select();" if select else ""}}})()""")
        return await frame("setup_focus_scroll:" + selector)

    async def native(selector, stimulus="Enter"):
        await frame("before_helper_setup:" + selector + ":" + stimulus)
        if stimulus == "pointer":
            await focus(selector)
            point = await cdp.evaluate(f"""(()=>{{const r=document.querySelector({json.dumps(selector)}).getBoundingClientRect();
              return {{x:r.left+r.width/2,y:r.top+r.height/2}}}})()""")
            await cdp.call("Input.dispatchMouseEvent", type="mousePressed", button="left", clickCount=1, **point)
            await cdp.call("Input.dispatchMouseEvent", type="mouseReleased", button="left", clickCount=1, **point)
            await cdp.settle("!busy")
        else:
            await key(cdp, selector, checkbox=stimulus == "Space")
        return await frame("native_" + stimulus + "_after_helper_setup:" + selector)

    async def text(selector, value):
        await focus(selector, select=True)
        await cdp.call("Input.insertText", text=value)
        await cdp.settle("!busy")
        return await frame("native_text:" + selector)

    async def intent_same():
        return await cdp.evaluate("""draft===window.__irDraft&&draft.base===window.__irBase
          &&JSON.stringify({values:draft.values,selected:[...draft.selected].sort(),
            revision:draft.revision,dirty:draft.dirty})===window.__irIntent""") is True

    async def zero_write_submit():
        return await cdp.evaluate("window.__a02Calls.every(r=>['GET','HEAD'].includes(r.method))&&window.__a02Submits.length===0") is True

    def internal_offsets(state):
        # Filtering legitimately changes content/scrollHeight; preserve offsets,
        # not the inventory dimensions. Raw dimensions remain in every frame.
        return {x["id"] or x["tag"]: x["top"] for x in state["internal"]}

    async def ax(label):
        raw = await cdp.call("Accessibility.getFullAXTree")
        nodes = [dict(role=n.get("role", {}).get("value"), name=n.get("name", {}).get("value", ""),
            description=n.get("description", {}).get("value", ""),
            properties=[p for p in n.get("properties", []) if p["name"] in {"focusable", "focused", "disabled", "expanded"}])
            for n in raw["nodes"] if n.get("ignored") is False]
        report["accessibility"].append(dict(label=label, nodes=nodes))
        flush()

    async def shot(label):
        raw = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
        (output / (label + ".png")).write_bytes(base64.b64decode(raw["data"]))

    await cdp.evaluate("""window.__economyKeys=[];window.__a02Calls=[];window.__a02Submits=[];window.__irKeys=[];
      document.addEventListener('submit',e=>window.__a02Submits.push({form:e.target.id,submitter:e.submitter?.id||null,trusted:e.isTrusted}),true);
      document.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key))window.__irKeys.push({
        target:e.target.id||e.target.tagName,key:e.key,prevented:e.defaultPrevented,trusted:e.isTrusted})});
      const actual=window.fetch;window.fetch=async(path,options={})=>{
        const row={path:String(path),method:options.method||'GET'};
        if(String(path)==='/api/services'&&typeof options.body==='string')row.body=JSON.parse(options.body);
        window.__a02Calls.push(row);const r=await actual(path,options);row.status=r.status;
        if(String(path)==='/api/services'&&row.method!=='GET')row.desired_only=(await r.clone().json()).runtime_applied===false;
        return r;};""")
    try:
        report["served7_before"] = await assets()
        await cdp.call("Accessibility.enable")
        await cdp.call("Emulation.setDeviceMetricsOverride", width=320, height=800, deviceScaleFactor=1, mobile=False)
        await native('button[data-service-id="browser-service"]')
        await text("#port", "18081")
        await cdp.evaluate("""window.__irDraft=draft;window.__irBase=draft.base;
          window.__irIntent=JSON.stringify({values:draft.values,selected:[...draft.selected].sort(),
            revision:draft.revision,dirty:draft.dirty});window.__irIncarnation=draft.base.incarnation;""")
        initial = await frame("initial-dirty-draft")
        m0 = sorted(original.fixture_sets(72)[0])
        await check("frozen-initial-M0-and-base", initial["draft"]["selected"] == m0 and initial["draft"]["baseFrozen"])
        if mode == "native-defaults":
            for identity in ["service-id", "endpoint-search", "port"]:
                await native("#" + identity)
                event = await cdp.evaluate("window.__irKeys.at(-1)")
                await check(identity + ":Enter-prevented-zero-write-submit",
                    event["target"] == identity and event["key"] == "Enter" and event["trusted"] is True
                    and event["prevented"] is True and await intent_same() and await zero_write_submit())
            for identity in ["selection-help", "selection-review"]:
                selector = f"#service-form details:has(#{identity}) > summary"
                await check(identity + ":initial-closed", await cdp.evaluate(
                    f"!document.getElementById('{identity}').parentElement.open") is True)
                for stimulus in ["Enter", "Space", "pointer"]:
                    for expected in [True, False]:
                        await native(selector, stimulus)
                        opened = await cdp.evaluate(f"document.getElementById('{identity}').parentElement.open")
                        await check(f"{identity}:{stimulus}:{'open' if expected else 'close'}-native-zero-mutation",
                            opened is expected and await intent_same() and await zero_write_submit())
                        if expected:
                            await ax(identity + ":" + stimulus + ":open")
                            if stimulus == "Enter":
                                await shot(identity + "-native-Enter-open")
            state = await native("#editor-review-open")
            await check("Review-native-Enter-readonly-exact-draft",
                state["focus"] == "editor-review" and state["focusVisible"] and state["focusUnoccluded"]
                and await intent_same() and await zero_write_submit())
            await native("#save")
            await cdp.settle("draft===null&&!busy")
            final = await frame("one-explicit-Save")
            writes = [r for r in final["calls"] if r["method"] not in {"GET", "HEAD"}]
            saved = json.loads(fixture.state.config_path.read_bytes())
            target = saved.get("services", {}).get("18081", {})
            report["persisted"] = saved
            report["native_keys"] = await cdp.evaluate("window.__irKeys")
            await check("only-explicit-Save-one-current-exact-desired-intent",
                len(writes) == 1 and writes[0]["path"] == "/api/services" and writes[0]["method"] == "PUT"
                and writes[0].get("status") == 200 and writes[0].get("desired_only") is True
                and writes[0].get("body", {}).get("endpoint_ids") == m0
                and writes[0]["body"].get("expected_revision") == initial["draft"]["revision"]
                and await cdp.evaluate("window.__a02Calls.find(r=>r.path==='/api/services'&&r.method==='PUT').body.expected_incarnation===window.__irIncarnation") is True
                and writes[0]["body"].get("port") == 18081 and writes[0]["body"].get("service_id") == "browser-service"
                and final["submits"] == [{"form": "service-form", "submitter": "save", "trusted": True}]
                and target.get("service_id") == "browser-service" and target.get("desired_revision") == 2
                and sorted(target.get("endpoint_ids", [])) == m0 and "18080" not in saved.get("services", {})
                and saved.get("a02_unrelated") == "SYNTHETIC-PRESERVE")
        else:
            await focus("#endpoint-search")
            old = await frame("before-native-search")
            await cdp.call("Input.insertText", text="R-A")
            await cdp.settle("!busy")
            new = await frame("after-native-search")
            await check("ordinary-native-search-preserves-focus-window-internal-and-intent",
                new["focus"] == old["focus"] == "endpoint-search" and new["window"] == old["window"]
                and internal_offsets(new) == internal_offsets(old) and await intent_same())
            await focus('input[data-selection-key="region:R-A"]')
            # Explicit setup/probe, NOT native traversal or human scrolling effort.
            await cdp.evaluate("document.getElementById('endpoints').scrollTop=80")
            old = await frame("setup-nonzero-internal-before-actual-renderEndpoints")
            await check("nonzero-internal-setup-realized", any(x["id"] == "endpoints" and x["top"] == 80 for x in old["internal"]))
            await cdp.evaluate("renderEndpoints()")
            await cdp.settle("!busy")
            new = await frame("after-actual-renderEndpoints-default-caller")
            await check("ordinary-render-default-preserves-focus-window-internal-and-intent",
                new["focus"] == old["focus"] == "region:R-A" and new["window"] == old["window"]
                and internal_offsets(new) == internal_offsets(old) and await intent_same())
            for name, target in [("existing", "region:R-A"), ("missing", "missing-context-origin"),
                                 ("disabled", "expand:R-A")]:
                if name == "disabled":
                    await check("disabled-origin-is-natural-search-disabled", await cdp.evaluate(
                        "document.querySelector('button[data-selection-key=\"expand:R-A\"]').disabled") is True)
                old = await focus("#port")
                await cdp.evaluate(f"restoreEndpointFocus({json.dumps(target)})")
                await cdp.settle("!busy")
                new = await frame(name + ":direct-default-helper-probe-NOT-user-traversal")
                await check(name + ":default-keeps-window-internal-intent",
                    new["focus"] == (target if name == "existing" else "endpoint-search")
                    and new["window"] == old["window"] and internal_offsets(new) == internal_offsets(old) and await intent_same())
                if name != "existing":
                    await focus("#port")
                    await cdp.evaluate(f"restoreEndpointFocus({json.dumps(target)},true)")
                    await cdp.settle("!busy")
                    new = await frame(name + ":explicit-fallback-helper-probe-NOT-user-traversal")
                    await check(name + ":explicit-fallback-safe-visible-exact-intent",
                        new["focus"] == "endpoint-search" and new["focusVisible"] and new["focusUnoccluded"]
                        and await intent_same() and await cdp.evaluate("""(()=>{
                          const s=getComputedStyle(document.activeElement);
                          return s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>0})()""") is True)
                    await shot(name + "-explicit-fallback")
            await check("zero-write-submit-and-persisted-bytes-unchanged",
                await zero_write_submit() and fixture.state.config_path.read_bytes() == config_before)
        state = await frame("completed")
        await check("zero-runtime-or-event-intent", not fixture.requests and not fixture.adapter.calls
            and not any(r["path"].startswith(("/api/events", "/api/service-control/")) for r in state["calls"]))
        report["served7_after"] = await assets()
        await check("served7-BEFORE-AFTER-exact", report["served7_before"] == report["served7_after"])
        report["status"] = "PASS_SCOPED"
        flush()
        return {c["name"]: c["passed"] for c in report["checks"]}, []
    except Exception as exc:
        report["status"] = "CRITICAL_COUNTEREXAMPLE" if isinstance(exc, original.CriticalCounterexample) else "EXECUTION_ERROR"
        report["exception_type"] = type(exc).__name__
        report["exception"] = str(exc)
        flush()
        raise
