"""Bounded remaining T6 observations on the same existing guarded CDP harness."""
import base64
import hashlib
import json

from scripts.management_control_browser import LAYOUT
from scripts.workspace_economy_browser import key

VIEWPORTS = [(320, 800), (360, 800), (768, 1024), (1440, 900), (1920, 900)]


async def observe(cdp, fixture, output, original):
    report = dict(scope="T6 candidate3 extension only; original exercise already complete",
                  checks=[], trace=[], accessibility=[], zoom200="NOT_RUN", status="RUNNING")

    def flush():
        (output / "t6-facts.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    async def sample(label):
        state = json.loads(await cdp.evaluate(original.STATE))
        report["trace"].append(dict(action=label, state=state))
        flush()
        return state

    async def check(name, ok):
        report["checks"].append(dict(name=name, passed=ok is True))
        flush()
        if ok is not True:
            raise original.CriticalCounterexample("T6:" + name)

    async def native(selector):
        await sample("before_setup_focus_scroll:" + selector)
        await key(cdp, selector)
        return await sample("native_Enter_after_setup:" + selector)

    async def tab():
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Tab", code="Tab", windowsVirtualKeyCode=9)
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Tab", code="Tab", windowsVirtualKeyCode=9)
        await cdp.settle("!busy")
        return await sample("native_Tab")

    async def assets():
        result = json.loads(await cdp.evaluate("""(async()=>JSON.stringify(Object.fromEntries(await Promise.all(
          ['/','/app.js','/style.css','/components.css','/tokens.css','/icons.svg','/nexus-mark.svg'].map(async p=>{
          const r=await fetch(p);if(!r.ok)throw Error('asset');const h=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());
          return [p,[...new Uint8Array(h)].map(b=>b.toString(16).padStart(2,'0')).join('')]})))))()"""))
        expected = {"/" if p.name == "index.html" else "/" + p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (original.ARGS.installed / "nexus/management/static").iterdir() if p.is_file()}
        assert len(result) == 7 and result == expected
        return result

    async def render(label):
        state = await sample(label)
        layout = json.loads(await cdp.evaluate(LAYOUT))
        await check(label + ":names44pageOverflow", not layout["pageOverflow"] and all(
            c["name"] and c["target44"] for c in layout["controls"]))
        overflow = json.loads(await cdp.evaluate("""JSON.stringify(['editor','endpoints','library','selection-review'].map(id=>{
          const e=document.getElementById(id);return {id,visible:e.checkVisibility(),width:e.clientWidth,scrollWidth:e.scrollWidth}}))"""))
        report["trace"][-1]["horizontalContainers"] = overflow
        await check(label + ":noInternalHorizontalOverflow", all(
            not c["visible"] or c["scrollWidth"] <= c["width"] + 1 for c in overflow))
        tree = await cdp.call("Accessibility.getFullAXTree")
        nodes = [dict(role=n.get("role", {}).get("value"), name=n.get("name", {}).get("value", ""),
            properties=[p for p in n.get("properties", []) if p["name"] in {"focusable", "focused", "disabled", "expanded"}])
            for n in tree["nodes"] if n.get("ignored") is False]
        report["accessibility"].append(dict(label=label, nodes=nodes))
        flush()
        shot = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
        (output / (label + ".png")).write_bytes(base64.b64decode(shot["data"]))
        return state, nodes

    async def visible_focus(label, state):
        # Exactly original strict fullrect/centre predicate; no epsilon.
        await check(label, state["focusVisible"] and state["focusUnoccluded"])
        await check(label + ":visibleOutline", await cdp.evaluate("""(()=>{
          const s=getComputedStyle(document.activeElement);
          return s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>0;})()""") is True)

    try:
        report["served7_before"] = await assets()
        await cdp.call("Accessibility.enable")
        await cdp.evaluate("window.__economyKeys=[]")
        if await cdp.evaluate("draft===null"):
            await native('button[data-service-id="a02-mixed"]')
        await cdp.evaluate("window.__t6Draft=draft;window.__t6Base=draft.base")
        initial = await sample("T6-initial")
        initial_writes = [r for r in initial["calls"] if r["method"] not in {"GET", "HEAD"}]
        submits = len(initial["submits"])
        report["expected_selected"] = initial["draft"]["selected"]
        for width, height in VIEWPORTS:
            suffix = str(width)
            await cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
            if original.ARGS.case == "accounts":
                target = original.canonical(f"c-{fixture.n // 3:03}")
                selector = f'button[data-selection-key={json.dumps("endpoint-account:" + target)}]'
                await native(selector)
                state, nodes = await render("t6-account-" + suffix)
                names = {n["name"] for n in nodes}
                headings = {n["name"] for n in nodes if n["role"] == "heading"}
                await check("account-accessible-distinct-Back-Close-" + suffix,
                    "Back to library overview" in names and "Close library" in names
                    and "Configure service" not in headings)
                await native("#library-overview")
                await check("account-Back-stays-overview-" + suffix, await cdp.evaluate(
                    "controlView==='library'&&libraryTask==='overview'") is True)
                returned = await native("#library-close")
                await visible_focus("account-return-fullrect-" + suffix, returned)
                await check("account-exact-return-target-" + suffix, returned["focus"] == "endpoint-account:" + target)
            else:
                scope = "#service-form details:has(#selection-help) > summary"
                if not await cdp.evaluate("document.getElementById('selection-help').parentElement.open"):
                    await native(scope)
                scope_state, nodes = await render("t6-scope-" + suffix)
                words = " ".join(n["name"] for n in nodes)
                await check("scope-accessible-meaningful-" + suffix,
                    "search-hidden" in words and "explicit removal" in words
                    and "Connectivity is unverified" in words)
                headings = {n["name"] for n in nodes if n["role"] == "heading"}
                await check("hidden-unrelated-forms-not-in-AX-" + suffix,
                    "Manage endpoint accounts" not in headings and "Import one VPN profile" not in headings)
                # Native Tab sequence, no DOM-dispatched clicks or automatic submit.
                await cdp.evaluate("""(()=>{const e=document.getElementById('endpoint-search');
                  e.scrollIntoView({block:'center'});e.focus()})()""")
                await sample("setup_focus_scroll:search")
                reached_review = False
                for index in range(fixture.n * 3 + 40):
                    state = await tab()
                    await visible_focus("Tab-fullrect-" + suffix + "-" + str(index), state)
                    if state["focus"] == "editor-review-open":
                        reached_review = True
                        break
                await check("native-path-reaches-Review-" + suffix, reached_review)
                exact = "#service-form details:has(#selection-review) > summary"
                if not await cdp.evaluate("document.getElementById('selection-review').parentElement.open"):
                    await native(exact)
                else:
                    # Setup focus only, don't toggle an already open exact review.
                    await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(exact)});
                      e.scrollIntoView({{block:'center'}});e.focus()}})()""")
                state, nodes = await render("t6-exact-count-" + suffix)
                r = state["countRect"]
                await check("selected-count-reachable-fullrect-" + suffix,
                    r["top"] >= 0 and r["bottom"] <= height and r["left"] >= 0 and r["right"] <= width
                    and state["count"] == str(len(report["expected_selected"])) + " endpoints selected")
                ids = json.loads(await cdp.evaluate("JSON.stringify([...document.querySelectorAll('#selection-review li>span:first-child')].map(e=>e.textContent).sort())"))
                await check("review-exact-stable-IDs-" + suffix, ids == report["expected_selected"])
                # Close exact list before next viewport; native Review remains meaningful
                # at both the open-list and collapsed-list access paths.
                state = await native("#editor-review-open")
                await visible_focus("native-Review-fullrect-" + suffix, state)
                await check("native-Review-target-" + suffix, state["focus"] == "editor-review")
                state = await tab()
                await check("native-Tab-reaches-Save-" + suffix, state["focus"] == "save")
                await visible_focus("Save-access-fullrect-" + suffix, state)
                await render("t6-save-access-" + suffix)
                await native(exact)
            state = await sample("T6-end-width-" + suffix)
            await check("exact-draft-preserved-" + suffix,
                state["draft"] == initial["draft"] and await cdp.evaluate(
                    "draft===window.__t6Draft&&draft.base===window.__t6Base") is True)
            await check("no-added-writes-or-submit-" + suffix,
                [r for r in state["calls"] if r["method"] not in {"GET", "HEAD"}] == initial_writes
                and len(state["submits"]) == submits)
        report["served7_after"] = await assets()
        await check("served7-prepost-identical", report["served7_before"] == report["served7_after"])
        report["status"] = "PASS_SCOPED"
        flush()
    except Exception as exc:
        report["status"] = "CRITICAL_COUNTEREXAMPLE" if isinstance(exc, original.CriticalCounterexample) else "EXECUTION_ERROR"
        report["exception_type"] = type(exc).__name__
        report["exception"] = str(exc)
        flush()
        raise
