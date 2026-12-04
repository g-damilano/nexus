"""A02 task adapter over the existing guarded server/CDP harness; no new browser framework."""
import argparse
import asyncio
import base64
from contextlib import asynccontextmanager
import hashlib
import json
import os
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
SOURCE = Path("G:/NexusQualification/workspace-economy-runtime-v2/candidate2-source")
sys.path.insert(0, str(SOURCE))
from scripts.management_control_browser import Fixture, LAYOUT
from scripts.management_diagnostics_browser import run

PROFILE = "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC\n</ca>\n"
ARGS = None


def canonical(alias):
    letter, number = alias.split("-")
    stem = alias
    if alias in {"a-002", "b-002"}:
        stem = "SharedLabel"
    if alias == "c-001":
        stem = "L" * 160
    if alias == "a-004":
        stem = "MiXeD-a-004"
    return f"R-{letter.upper()}:{stem}"


def fixture_sets(n):
    k = n // 3
    m0 = {canonical("a-001"), canonical("b-002")}
    ma = {canonical(f"a-{i:03}") for i in range(1, k + 1)}
    m1 = (ma - {canonical("a-002")}) | {canonical("b-003"), canonical("c-001")}
    m2 = m1 - {canonical("a-003"), canonical("b-003")}
    return m0, ma, m1, m2


class ReviewFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        (self.state.profiles_path / "east/alpha.ovpn").unlink()
        self.n = ARGS.population
        self.ids = [canonical(f"{letter}-{i:03}") for letter in "abc" for i in range(1, self.n // 3 + 1)]
        assert len(set(self.ids)) == self.n
        for identity in self.ids:
            self.profile(identity).parent.mkdir(exist_ok=True)
            text = PROFILE
            if ARGS.case == "accounts" and identity == canonical(f"c-{self.n // 3:03}"):
                text += "auth-user-pass\n"
            self.profile(identity).write_text(text, encoding="utf-8")
        self.document = {"host": "127.0.0.1", "port_map": {"18080": "*"},
            "services": {"18080": {"service_id": "browser-service", "desired_revision": 1,
                                 "endpoint_ids": sorted(fixture_sets(self.n)[0])}},
            "a02_unrelated": "SYNTHETIC-PRESERVE"}
        self.write_configuration()

    def profile(self, identity):
        region, stem = identity.split(":", 1)
        return self.state.profiles_path / region / (stem + ".ovpn")


STATE = """JSON.stringify((()=>{
 const e=document.activeElement,r=e.getBoundingClientRect();
 const sc=[...document.querySelectorAll('*')].filter(x=>x.clientHeight>0&&x.scrollHeight>x.clientHeight+1
   &&/auto|scroll/.test(getComputedStyle(x).overflowY)).map(x=>({id:x.id,tag:x.tagName,
   top:x.scrollTop,height:x.clientHeight,total:x.scrollHeight}));
 const rect=x=>{if(!x)return null;const q=x.getBoundingClientRect();
   return {left:q.left,right:q.right,top:q.top,bottom:q.bottom,width:q.width,height:q.height};};
 const hit=r.width&&r.height?document.elementFromPoint(r.left+r.width/2,r.top+r.height/2):null;
 return {view:controlView,libraryTask,viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio},
   window:{x:scrollX,y:scrollY},internal:sc,focus:e.id||e.dataset.selectionKey||e.dataset.serviceId||e.tagName,
   focusRect:rect(e),focusVisible:!!e.checkVisibility()&&r.top>=0&&r.left>=0&&r.bottom<=innerHeight&&r.right<=innerWidth,
   focusUnoccluded:hit===e||e.contains(hit),focusOutline:getComputedStyle(e).outlineStyle,
   count:document.getElementById('selected-count').textContent,
   countRect:rect(document.getElementById('selected-count')),saveRect:rect(document.getElementById('save')),
   reviewRect:rect(document.getElementById('editor-review-open')),
   draft:draft?{selected:[...draft.selected].sort(),values:{...draft.values},revision:draft.revision,
     baseFrozen:Object.isFrozen(draft.base)}:null,
   submits:[...window.__a02Submits],calls:[...window.__a02Calls]};})())"""


class CriticalCounterexample(RuntimeError):
    pass


async def exercise(cdp, fixture, output):
    report = dict(arm=ARGS.arm, population=ARGS.population, case=ARGS.case, viewer="HOLD",
                  checks=[], trace=[], captures=[], zoom200="NOT_RUN", fixture_map={})
    m0, ma, m1, m2 = fixture_sets(fixture.n)
    report["fixture_map"] = {f"{c}-{i:03}": canonical(f"{c}-{i:03}") for c in "abc" for i in range(1, fixture.n // 3 + 1)}
    installed = ARGS.installed
    phase = "initial"

    def flush():
        (output / "independent-facts.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    async def check(name, passed, facts=None):
        report["checks"].append(dict(name=name, passed=passed is True, facts=facts))
        flush()
        if passed is not True and ARGS.arm == "candidate":
            raise CriticalCounterexample(name)

    async def sample(label):
        state = json.loads(await cdp.evaluate(STATE))
        report["trace"].append(dict(action=label, state=state))
        flush()
        return state

    async def assets():
        result = json.loads(await cdp.evaluate("""(async()=>JSON.stringify(Object.fromEntries(await Promise.all(
          ['/','/app.js','/style.css','/components.css','/tokens.css','/icons.svg','/nexus-mark.svg'].map(async p=>{
          const r=await fetch(p);if(!r.ok)throw Error('asset');const h=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());
          return [p,[...new Uint8Array(h)].map(b=>b.toString(16).padStart(2,'0')).join('')]})))))()"""))
        expected = {"/" if p.name == "index.html" else "/" + p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (installed / "nexus/management/static").iterdir() if p.is_file()}
        assert len(result) == 7 and result == expected
        return result

    async def keycode(key, code, number, text=None, modifiers=0):
        data = dict(type="keyDown", key=key, code=code, windowsVirtualKeyCode=number, modifiers=modifiers)
        if text is not None:
            data["text"] = text
        await cdp.call("Input.dispatchKeyEvent", **data)
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key=key, code=code, windowsVirtualKeyCode=number, modifiers=modifiers)
        await cdp.settle("!busy")

    async def focus(selector, select=False):
        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('unavailable adapter target');
          e.scrollIntoView({{block:'center'}});e.focus();{"e.select();" if select else ""}}})()""")
        await sample("setup_focus_scroll:" + selector)

    async def native(selector, kind="enter"):
        await focus(selector)
        if kind == "pointer":
            point = json.loads(await cdp.evaluate(f"""JSON.stringify((()=>{{const r=document.querySelector({json.dumps(selector)}).getBoundingClientRect();return {{x:r.left+r.width/2,y:r.top+r.height/2}}}})())"""))
            await cdp.call("Input.dispatchMouseEvent", type="mousePressed", button="left", clickCount=1, **point)
            await cdp.call("Input.dispatchMouseEvent", type="mouseReleased", button="left", clickCount=1, **point)
            await cdp.settle("!busy")
        else:
            await keycode(" " if kind == "space" else "Enter", "Space" if kind == "space" else "Enter",
                          32 if kind == "space" else 13, " " if kind == "space" else "\r")
        return await sample("native_" + kind + ":" + selector)

    async def fill(selector, value):
        await focus(selector, select=True)
        await cdp.call("Input.insertText", text=value)
        await cdp.settle("!busy")
        return await sample("native_text:" + selector)

    def endpoint(identity, prefix="endpoint", tag="input"):
        return f'{tag}[data-selection-key={json.dumps(prefix + ":" + identity)}]'

    async def membership(name, expected):
        s = await sample(name)
        actual = s["draft"]["selected"]
        await check(name, actual == sorted(expected) and len(actual) == len(expected), actual)

    async def no_write_submit(name, old=0, submits=0):
        s = await sample(name)
        writes = [r for r in s["calls"] if r["method"] not in {"GET", "HEAD"}]
        await check(name, len(writes) == old and len(s["submits"]) == submits, dict(writes=writes, submits=s["submits"]))

    async def render(label, screenshot=True):
        s = await sample(label)
        layout = json.loads(await cdp.evaluate(LAYOUT))
        report["captures"].append(dict(label=label, layout=layout, state_index=len(report["trace"]) - 1))
        await check(label + ":names44overflow", not layout["pageOverflow"] and all(
            bool(c["name"]) and c["target44"] for c in layout["controls"]), layout)
        if screenshot:
            image = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (output / (label + ".png")).write_bytes(base64.b64decode(image["data"]))
        flush()
        return s

    async def responsive(label):
        for w, h in [(360, 800), (768, 1024), (1440, 900), (320, 800), (1920, 900)]:
            await cdp.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
            await render(f"{label}-{w}", screenshot=w in {360, 1440})
        await cdp.call("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)

    async def save(expected_id, port, members, previous_writes):
        before = await sample("pre-explicit-save")
        expected_revision = before["draft"]["revision"]
        await native("#save")
        await cdp.settle("draft===null&&!busy")
        s = await sample("post-explicit-save")
        writes = [r for r in s["calls"] if r["method"] not in {"GET", "HEAD"}]
        saved = json.loads(fixture.state.config_path.read_bytes())
        report.setdefault("persisted", []).append(saved)
        body = writes[-1].get("body", {}) if writes else {}
        target = saved.get("services", {}).get(str(port), {})
        await check("explicit-save-exact-body-readback-" + expected_id + "-" + str(previous_writes),
            len(writes) == previous_writes + 1 and writes[-1].get("status") == 200
            and body.get("endpoint_ids") == sorted(members) and body.get("expected_revision") == expected_revision
            and target.get("service_id") == expected_id and sorted(target.get("endpoint_ids", [])) == sorted(members)
            and len(target.get("endpoint_ids", [])) == len(members)
            and saved.get("a02_unrelated") == "SYNTHETIC-PRESERVE"
            and writes[-1].get("desired_only") is True, dict(writes=writes, saved=saved))
        await check("save-origin-focus-" + str(previous_writes),
            s["focusVisible"] and s["focusUnoccluded"] and expected_id in s["focus"], s["focus"])

    report["served7_before"] = await assets()
    await cdp.evaluate("""window.__a02Calls=[];window.__a02Submits=[];window.__a02Fetch=window.fetch;
      document.addEventListener('submit',e=>window.__a02Submits.push({form:e.target.id,submitter:e.submitter?.id||null,trusted:e.isTrusted}),true);
      window.fetch=async(path,options={})=>{const row={path:String(path),method:options.method||'GET'};
        if(options.body&&typeof options.body==='string')try{row.body=JSON.parse(options.body)}catch{}
        window.__a02Calls.push(row);const r=await window.__a02Fetch(path,options);row.status=r.status;
        if(String(path)==='/api/services'&&row.method!=='GET')row.desired_only=(await r.clone().json()).runtime_applied===false;
        return r;};""")
    report["http_capture"] = "all page fetch intent after routine login, before first task; canonical app uses fetch; submits captured separately"
    await cdp.call("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
    try:
        phase = "T1"
        await native('button[data-service-id="browser-service"]')
        await membership("initial-M0", m0)
        await fill("#port", "18081")
        await cdp.evaluate("window.__a02Draft=draft;window.__a02Base=draft.base")
        if ARGS.case == "accounts":
            phase = "T4"
            target = canonical(f"c-{fixture.n // 3:03}")
            await fill("#endpoint-search", target)
            origin = endpoint(target, "endpoint-account", "button")
            initial = await sample("account-original-draft")
            for mode in ["Back", "Close"]:
                await native(origin)
                await check("account-context-exact-" + mode,
                    await cdp.evaluate(f"accountContext.endpoint_id==={json.dumps(target)}&&!accountContext.reviewed") is True)
                await responsive("account-" + mode)
                if mode == "Back":
                    await native("#library-overview")
                    await check("Back-stays-library-overview",
                        await cdp.evaluate("controlView==='library'&&libraryTask==='overview'&&!document.getElementById('editor').checkVisibility()") is True)
                    await native("#library-close")
                else:
                    await native("#library-close")
                returned = await render("account-return-" + mode)
                await check("account-exact-draft-" + mode,
                    returned["draft"] == initial["draft"]
                    and await cdp.evaluate("draft===window.__a02Draft&&draft.base===window.__a02Base") is True)
                await check("account-exact-origin-visible-" + mode,
                    returned["view"] == "editor" and returned["focus"] == "endpoint-account:" + target
                    and returned["focusVisible"] and returned["focusUnoccluded"], returned)
                await no_write_submit("account-zero-write-submit-" + mode)
            await responsive("account-final-editor")
        else:
            await responsive("port-edited")
            await focus("#port")
            await keycode("Enter", "Enter", 13, "\r")
            await no_write_submit("port-native-Enter-does-not-submit")
            if await cdp.evaluate("!!document.getElementById('editor-review-open')"):
                await native("#editor-review-open", "pointer")
                await no_write_submit("Review-pointer-no-submit")
                await native("#editor-review-open")
                reviewed = await sample("Review-native-Enter")
                await check("Review-native-focus-unchanged-draft",
                    reviewed["focus"] == "editor-review" and reviewed["focusVisible"] and reviewed["focusUnoccluded"]
                    and await cdp.evaluate("draft===window.__a02Draft&&draft.base===window.__a02Base") is True)
                await no_write_submit("Review-Enter-no-submit")
            else:
                report["baseline_review_shortcut"] = "ABSENT; existing final review remains"
            await membership("T1-final-M0", m0)
            await save("browser-service", 18081, m0, 0)
            phase = "T2"
            await native("#add-service")
            await fill("#endpoint-search", canonical("a-001"))
            await native(endpoint("R-A", "region"), "space")
            await membership("whole-region-hidden-search-MA", ma)
            await fill("#endpoint-search", "")
            if await cdp.evaluate("document.querySelector('button[data-selection-key=\"expand:R-A\"]').getAttribute('aria-expanded')==='false'"):
                await native(endpoint("R-A", "expand", "button"))
            await native(endpoint(canonical("a-002")), "space")
            await check("native-indeterminate", await cdp.evaluate("document.querySelector('input[data-selection-key=\"region:R-A\"]').indeterminate") is True)
            for alias in ["b-003", "c-001"]:
                await fill("#endpoint-search", canonical(alias))
                await native(endpoint(canonical(alias)), "space")
            await fill("#endpoint-search", "")
            await membership("T2-exact-M1", m1)
            await no_write_submit("T2-selection-no-submit", old=1, submits=1)
            await fill("#service-id", "a02-mixed")
            await fill("#port", "18082")
            await responsive("mixed-completed")
            review_ids = json.loads(await cdp.evaluate("JSON.stringify([...document.querySelectorAll('#selection-review li')].map(e=>e.querySelector('span')?.textContent))"))
            await check("review-exact-stable-identities", sorted(review_ids) == sorted(m1), review_ids)
            await check("scope-and-unverified-qualification-retained", await cdp.evaluate("""(()=>{
              const help=document.getElementById('selection-help').textContent;
              const words=document.getElementById('editor').textContent;
              return /location/i.test(help)&&/search/i.test(help)&&/hidden/i.test(help)
                && /not verified|unverified/i.test(words)
                && ![...document.querySelectorAll('#editor .nx-state')].some(e=>/^Ready$|^Verified$/.test(e.textContent));
            })()""") is True)
            # Tab is native traversal; focus/scroll setup above is separately labelled.
            await focus("#endpoint-search")
            for i in range(6):
                await keycode("Tab", "Tab", 9)
                s = await sample("native_Tab_" + str(i))
                await check("Tab-focus-visible-" + str(i), s["focusVisible"] and s["focusUnoccluded"], s["focus"])
            await save("a02-mixed", 18082, m1, 1)
            phase = "T3"
            await native('button[data-service-id="a02-mixed"]')
            fixture.profile(canonical("a-003")).unlink()
            fixture.profile(canonical("b-003")).write_text(PROFILE + "up /synthetic/never-run\n", encoding="utf-8")
            fixture.profile(canonical(f"a-{fixture.n // 3 + 1:03}")).write_text(PROFILE, encoding="utf-8")
            await native("#refresh")
            await membership("T3-invalid-and-new-member-no-widening", m1)
            await fill("#endpoint-search", canonical("c-001"))
            await check("T3-problems-outside-search-save-blocked", await cdp.evaluate("""!document.getElementById('selection-problems').hidden
              &&document.getElementById('save').disabled&&document.getElementById('selection-problem-list').children.length===2""") is True)
            await responsive("invalid-retained")
            for alias in ["a-003", "b-003"]:
                await native(endpoint(canonical(alias), "remove", "button"))
            await membership("T3-explicit-removal-exact-M2", m2)
            await save("a02-mixed", 18082, m2, 2)
        s = await sample("completed")
        await check("no-runtime-intent", not fixture.requests and not fixture.adapter.calls
            and not any(r["path"].startswith("/api/service-control/") for r in s["calls"]))
        await check("no-event-reader", not any(r["path"].startswith("/api/events") for r in s["calls"]))
        report["served7_after"] = await assets()
        await check("served7-unchanged", report["served7_before"] == report["served7_after"])
        report["status"] = "PASS_SCOPED" if all(r["passed"] for r in report["checks"]) else "FAIL"
        flush()
        return {r["name"]: r["passed"] for r in report["checks"]}, []
    except Exception as exc:
        report["status"] = "CRITICAL_COUNTEREXAMPLE" if isinstance(exc, CriticalCounterexample) else "EXECUTION_ERROR"
        report["stopped_phase"] = phase
        report["exception_type"] = type(exc).__name__
        report["exception"] = str(exc)
        flush()
        raise


async def main():
    global ARGS
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=["NO_CHANGE", "candidate"], required=True)
    parser.add_argument("--population", type=int, choices=[72, 216], required=True)
    parser.add_argument("--case", choices=["tasks", "accounts"], required=True)
    ARGS = parser.parse_args()
    ARGS.installed = Path("G:/NexusQualification/management-events-ui-runtime/candidate5-installed"
        if ARGS.arm == "NO_CHANGE" else "G:/NexusQualification/workspace-economy-runtime-v2/candidate2-installed-retry1")
    ARGS.browser = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
    print(await run(ARGS, fixture_class=ReviewFixture, exercise_case=exercise))


if __name__ == "__main__":
    asyncio.run(main())
