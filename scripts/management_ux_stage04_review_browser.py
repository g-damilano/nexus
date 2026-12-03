"""Independent stage04 selector subset, actual installed HTTP/DOM; no VPN."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from scripts.management_control_browser import Fixture, click, login
from scripts.management_diagnostics_browser import run
from scripts.management_ux_stage03_review_browser import HELPERS as WORKSPACE_HELPERS
from scripts.management_ux_stage03_review_browser import refresh, start, transition

assert hashlib.sha256(WORKSPACE_HELPERS.encode()).hexdigest() == "e9e1921cf4e558bfc8ceafa0d7c6b48d934950db0d9051d70b9a9bcfaf84a6c0"
assert WORKSPACE_HELPERS.count("'stage03-secret-only',") == 1
# Extend only the qualified in-memory marker list; request-attempt tracing and
# existing disclosure/focus/auth helpers are unchanged.
HELPERS = WORKSPACE_HELPERS.replace(
    "'stage03-secret-only',", "'stage03-secret-only',...window.__s04Markers,")

CASES = {
    "selection": ("whole_location_native_exact", "refresh_missing_scope_exact",
                  "separate_disclosure_keyboard", "selected_blocked_problem_reachable",
                  "canonical_POST_PUT_persisted_exact"),
    "stale": ("stale_inventory_draft_and_retained_stop",),
    "identity": ("duplicate_basename_unknown_single_and_server_reject",),
    "boundaries": ("selector_detours_Enter_auth_no_persistence",),
}
RULES = {
    "whole_location_native_exact": ("search_only_a", "whole_ABC", "individual_AC",
        "native_indeterminate", "mixed_ACD", "static_not_live"),
    "refresh_missing_scope_exact": ("new_f_no_growth", "missing_c_retained",
        "missing_problem_visible_outside_filter", "group_deselect_keeps_invalid",
        "explicit_remove_D", "explicit_add_AD", "exact_draft_base_port", "no_mutation"),
    "separate_disclosure_keyboard": ("separate_native_controls", "actual_collapse",
        "hidden_member_unfocusable", "actual_reopen", "native_focus_retained",
        "membership_base_unchanged"),
    "selected_blocked_problem_reachable": ("blocked_stays_selected",
        "problem_visible_outside_filter", "exact_remove_affordance",
        "actual_blocked_remove_exact"),
    "canonical_POST_PUT_persisted_exact": ("actual_POST", "actual_PUT",
        "exact_bodies_CAS", "actual_saved_revision_1_2", "persisted_mixed_AD",
        "unrelated_services_unchanged", "no_activation"),
    "stale_inventory_draft_and_retained_stop": ("prior_stale_label", "new_selection_fenced",
        "save_fenced", "exact_draft_before_after", "back_observed", "direct_allowed_Stop",
        "hidden_Stop_rejected", "cancel_no_action", "exact_Stop_focus",
        "resume_observed", "exact_draft_resumed", "no_unreviewed_mutation"),
    "duplicate_basename_unknown_single_and_server_reject": ("stable_IDs_not_aliases",
        "unknown_unselectable", "no_false_ready", "actual_single_save",
        "persisted_single_exact", "forged_blocked_rejected", "forged_write_no_change",
        "no_activation"),
    "selector_detours_Enter_auth_no_persistence": ("status_exact", "resume_exact",
        "import_detour_exact", "back_resume_exact", "native_Enter_no_save",
        "actual_401", "secrets_and_selector_DOM_cleared", "truthful_loss_notice",
        "no_restore_or_replay", "no_storage_URL_string_console_leak"),
}


def exact_members(actual, expected):
    return (isinstance(actual, list) and isinstance(expected, list) and bool(expected)
            and all(isinstance(x, str) and x for x in actual + expected)
            and len(actual) == len(set(actual)) and sorted(actual) == sorted(expected))


def exact_draft(actual, expected, members):
    return (isinstance(actual, dict) and actual.get("id") == expected.get("id")
            and isinstance(expected.get("id"), str) and bool(expected["id"])
            and actual.get("port") == expected.get("port") == "19123"
            and actual.get("revision") == expected.get("revision")
            and isinstance(expected.get("revision"), str) and bool(expected["revision"])
            and actual.get("dirty") is True and exact_members(actual.get("members"), members))


def assess(name, facts):
    return all(facts.get(k) is True for k in RULES[name])


def qualify(results, required):
    if not required or set(results) != set(required) or any(results[k] is not True for k in required):
        raise AssertionError("Stage04 missing or failed critical actual proof")
    return True


class SelectorFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        # Remove only this fixture's own generated old profile, not operator data.
        (self.state.profiles_path / "east/alpha.ovpn").unlink()
        (self.state.profiles_path / "east").rmdir()
        for region, name in (("UK", "a"), ("UK", "b"), ("UK", "c"), ("DE", "d"), ("US", "e")):
            self.profile(region, name, blocked=region == "US")
        self.document = {
            "host": "127.0.0.1", "port_map": {"19080": "UK", "19081": "DE"},
            "services": {
                "19080": {"service_id": "browser-service", "desired_revision": 1, "endpoint_ids": ["UK:a"]},
                "19081": {"service_id": "peer-service", "desired_revision": 1, "endpoint_ids": ["DE:d"]}}}
        self.write_configuration()
        self.saves = []

    def profile(self, region, name, blocked=False):
        folder = self.state.profiles_path / region
        folder.mkdir(exist_ok=True)
        (folder / (name + ".ovpn")).write_text(
            "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
            "<ca>\nSYNTHETIC CA\n</ca>\n" + ("up /synthetic-blocked-script\n" if blocked else ""),
            encoding="utf-8")

    def factory(self, store, profiles):
        control = super().factory(store, profiles)
        for method in ("create_service", "edit_service"):
            original = getattr(store, method)

            def record(*args, _original=original, _method=method, **body):
                entry = {"method": "POST" if _method == "create_service" else "PUT", "body": body}
                self.saves.append(entry)
                result = _original(*args, **body)
                entry["completed"] = True
                return result
            setattr(store, method, record)
        return control


UI = r"""(()=>{
 const h=window.__s03;
 const text=e=>{
   const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT),out=[];
   while(walker.nextNode())if(h.visible(walker.currentNode.parentElement))
     out.push(walker.currentNode.textContent);
   return out.join(' ');
 };
 const input=key=>[...document.querySelectorAll('input[data-selection-key]')]
   .find(e=>e.dataset.selectionKey===key);
 const group=()=>input('region:UK')?.closest('section,fieldset');
 const expand=()=>{const root=group();return root?[...root.querySelectorAll('button[aria-expanded],summary')]
   .find(e=>h.visible(e)&&e!==input('region:UK')):null;};
 const problem=id=>[...document.querySelectorAll('label,li,section,article')]
   .filter(e=>h.visible(e)&&text(e).includes(id)&&/missing|blocked|invalid|remove/i.test(text(e)))
   .sort((a,b)=>a.textContent.length-b.textContent.length)[0]||null;
 const remove=id=>{
   const e=input('endpoint:'+id);
   if(e&&e.checked&&!e.disabled&&h.visible(e)){e.focus();e.click();return true;}
   const p=problem(id),b=p&&[...p.querySelectorAll('button')].find(
     n=>h.visible(n)&&!n.disabled&&/remove/i.test(n.getAttribute('aria-label')||n.textContent));
   if(!b)return false;b.focus();b.click();return true;
 };
 const notLive=()=>{
   const labels=[...document.querySelectorAll('#endpoints label')].filter(h.visible);
   return labels.length>0&&labels.every(e=>
     !/\bready\b|\bverified\b/i.test(text(e).replace(/\bunverified\b|\bnot verified\b/gi,'')));
 };
 window.__s04={input,group,expand,problem,remove,notLive};
})()"""


async def prepare(cdp, fixture):
    revision = fixture.control.store.snapshot()["revision"]
    await cdp.evaluate("window.__s04Markers=" + json.dumps(["UK:a", "UK:b", "UK:c", "DE:d", "US:e"]))
    await cdp.evaluate("window.__s03DraftIdentity=" + json.dumps({"id": "service-1", "revision": revision}))
    await cdp.evaluate(HELPERS)
    await cdp.evaluate(UI)
    return revision


async def search(cdp, text):
    await cdp.evaluate(f"""(()=>{{const e=document.getElementById('endpoint-search');
      e.focus();e.value={json.dumps(text)};e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()""")


async def select(cdp, key):
    await cdp.evaluate(f"""(()=>{{const e=window.__s04.input({json.dumps(key)});
      if(!e||e.disabled||!window.__s03.visible(e))throw Error('Selector locator unavailable');
      e.focus();e.click();}})()""")


async def value(cdp):
    return await cdp.evaluate("window.__s03.value()")


async def members(cdp):
    return (await value(cdp))["members"]


async def create(cdp):
    await click(cdp, "#add-service")
    await cdp.evaluate("""(()=>{const p=document.getElementById('port');p.value='19123';
      p.dispatchEvent(new Event('input',{bubbles:true}));})()""")
    return await value(cdp)


async def mixed(cdp):
    expected = await create(cdp)
    await search(cdp, "UK:a")
    await select(cdp, "endpoint:UK:a")
    await search(cdp, "DE:d")
    await select(cdp, "endpoint:DE:d")
    return expected


async def save(cdp):
    await click(cdp, "#save")
    await cdp.settle("!busy&&draft===null")


async def no_activation(cdp, fixture):
    return not fixture.requests and await cdp.evaluate("""!window.__s03Trace.some(e=>
      !['GET','HEAD'].includes(e.method)&&e.path.startsWith('/api/service-control/'))""")


async def selection(cdp, fixture):
    expected = await create(cdp)
    await search(cdp, "UK:a")
    first = {"search_only_a": await cdp.evaluate("""['UK:b','UK:c'].every(id=>
      !window.__s03.visible(window.__s04.input('endpoint:'+id)))&&window.__s03.visible(window.__s04.input('endpoint:UK:a'))""")}
    await select(cdp, "region:UK")
    first["whole_ABC"] = exact_members(await members(cdp), ["UK:a", "UK:b", "UK:c"])
    await search(cdp, "UK:b")
    await select(cdp, "endpoint:UK:b")
    first["individual_AC"] = exact_members(await members(cdp), ["UK:a", "UK:c"])
    first["native_indeterminate"] = await cdp.evaluate("""(()=>{
      const e=window.__s04.input('region:UK');return e.type==='checkbox'&&e.indeterminate===true&&e.checked===false;
    })()""")
    await search(cdp, "DE:d")
    await select(cdp, "endpoint:DE:d")
    first["mixed_ACD"] = exact_members(await members(cdp), ["UK:a", "UK:c", "DE:d"])
    first["static_not_live"] = await cdp.evaluate("window.__s04.notLive()")
    fixture.profile("UK", "f")
    await refresh(cdp)
    churn = {"new_f_no_growth": exact_members(await members(cdp), ["UK:a", "UK:c", "DE:d"])}
    # Record a genuinely selected blocked member under unrelated filtering.
    fixture.profile("UK", "c", blocked=True)
    await refresh(cdp)
    blocked_pre_disclosure = await value(cdp)
    blocked_pre_HTTP = await cdp.evaluate("window.__s03Trace.length")
    await search(cdp, "")
    # Search intentionally disables disclosure. Exercise the actual independent
    # UK control with search clear, then retain that collapsed choice under DE.
    if await cdp.evaluate("window.__s04.expand()?.getAttribute('aria-expanded')==='true'"):
        await cdp.evaluate("window.__s04.expand().focus();window.__s04.expand().click()")
    blocked_collapsed = await cdp.evaluate("""(()=>{
      const e=window.__s04.expand();return !!e&&!e.disabled
        &&e.getAttribute('aria-expanded')==='false'
        &&!window.__s03.visible(window.__s04.input('endpoint:UK:c'));
    })()""")
    await search(cdp, "DE:d")
    blocked = {
        "blocked_stays_selected": exact_members(await members(cdp), ["UK:a", "UK:c", "DE:d"]),
        "problem_visible_outside_filter": await cdp.evaluate("!!window.__s04.problem('UK:c')"),
        "exact_remove_affordance": await cdp.evaluate("""(()=>{
          const e=window.__s04.input('endpoint:UK:c'),p=window.__s04.problem('UK:c');
          return !!(e?.checked&&!e.disabled&&window.__s03.visible(e))
            ||!!p&&[...p.querySelectorAll('button')].some(e=>/remove/i.test(e.textContent)&&window.__s03.visible(e));
        })()""")}
    blocked["unrelated_filter_observed"] = await cdp.evaluate(
        "document.getElementById('endpoint-search').value==='DE:d'")
    blocked["actual_blocked_remove_exact"] = None
    if blocked["problem_visible_outside_filter"] and blocked["exact_remove_affordance"]:
        before_remove = await value(cdp)
        before_HTTP = await cdp.evaluate("window.__s03Trace.length")
        before_runtime = len(fixture.requests)
        invoked = await cdp.evaluate("window.__s04.remove('UK:c')")
        await cdp.settle("!busy")
        after_remove = await value(cdp)
        blocked["actual_blocked_remove_exact"] = (
            invoked is True
            and blocked["unrelated_filter_observed"] is True
            and blocked_collapsed is True
            and blocked_pre_disclosure == before_remove
            and blocked_pre_HTTP == before_HTTP
            and exact_draft(before_remove, expected, ["UK:a", "UK:c", "DE:d"])
            and exact_draft(after_remove, expected, ["UK:a", "DE:d"])
            and await cdp.evaluate("window.__s03Trace.length") == before_HTTP
            and len(fixture.requests) == before_runtime)
        blocked["before_actual_remove"] = before_remove
        blocked["after_actual_remove"] = after_remove
        blocked["native_UK_collapsed_before_unrelated_filter"] = blocked_collapsed
        # Preserve actual wrong-handler facts even if restoring the following
        # missing-member timeline cannot complete. Private owned runner output.
        (Path.cwd() / "independent-stage04-blocked-remove.json").write_text(
            json.dumps(blocked, indent=2), encoding="utf-8")
        # Restore c only through real synthetic-file refresh and native checkbox
        # selection; never assign the selected Set or invoke a private renderer.
        fixture.profile("UK", "c")
        await refresh(cdp)
        await search(cdp, "UK:c")
        if "UK:c" not in await members(cdp):
            await select(cdp, "endpoint:UK:c")
        await search(cdp, "DE:d")
        blocked["native_restoration_exact"] = exact_draft(
            await value(cdp), expected, ["UK:a", "UK:c", "DE:d"])
        if not blocked["native_restoration_exact"]:
            raise AssertionError("Blocked-removal follow-up could not restore exact draft through native controls")
    (fixture.state.profiles_path / "UK/c.ovpn").unlink()
    await refresh(cdp)
    churn["missing_c_retained"] = exact_members(await members(cdp), ["UK:a", "UK:c", "DE:d"])
    churn["missing_problem_visible_outside_filter"] = await cdp.evaluate("!!window.__s04.problem('UK:c')")
    await search(cdp, "UK:a")
    # Native mixed checkbox first selects all eligible; the next explicit click
    # deselects that documented eligible scope, never the invalid selected c.
    await select(cdp, "region:UK")
    await select(cdp, "region:UK")
    churn["group_deselect_keeps_invalid"] = exact_members(await members(cdp), ["UK:c", "DE:d"])
    await search(cdp, "DE:d")
    removed = await cdp.evaluate("window.__s04.remove('UK:c')")
    churn["explicit_remove_D"] = removed is True and exact_members(await members(cdp), ["DE:d"])
    await search(cdp, "UK:a")
    await select(cdp, "endpoint:UK:a")
    churn["explicit_add_AD"] = exact_members(await members(cdp), ["UK:a", "DE:d"])
    churn["exact_draft_base_port"] = exact_draft(await value(cdp), expected, ["UK:a", "DE:d"])
    churn["no_mutation"] = not fixture.saves and not fixture.actions()
    disclosure = {}
    disclosure_initial = await value(cdp)
    disclosure_HTTP = await cdp.evaluate("window.__s03Trace.length")
    await search(cdp, "")
    expand_found = await cdp.evaluate("!!window.__s04.expand()")
    if expand_found:
        if await cdp.evaluate("window.__s04.expand().getAttribute('aria-expanded')==='false'"):
            await cdp.evaluate("window.__s04.expand().focus();window.__s04.expand().click()")
        before = await value(cdp)
        await cdp.evaluate("window.__s04.expand().focus()")
        for event in ("keyDown", "keyUp"):
            await cdp.call("Input.dispatchKeyEvent", type=event, key="Enter", code="Enter",
                           windowsVirtualKeyCode=13, **({"text": "\r"} if event == "keyDown" else {}))
        disclosure.update(await cdp.evaluate("""(()=>{
          const h=window.__s03,e=window.__s04.expand(),box=window.__s04.input('region:UK');
          const member=window.__s04.input('endpoint:UK:a'),before=document.activeElement;
          const hidden=!h.visible(member);member?.focus();
          const unfocusable=document.activeElement!==member;before?.focus();
          return {separate_native_controls:!!e&&e!==box&&box.type==='checkbox',
            actual_collapse:hidden,hidden_member_unfocusable:hidden&&unfocusable,
            native_focus_retained:document.activeElement===e};
        })()"""))
        await cdp.evaluate("window.__s04.expand().focus();window.__s04.expand().click()")
        disclosure["actual_reopen"] = await cdp.evaluate(
            "window.__s03.visible(window.__s04.input('endpoint:UK:a'))")
        disclosure["membership_base_unchanged"] = (
            await value(cdp) == before == disclosure_initial
            and exact_draft(before, expected, ["UK:a", "DE:d"])
            and await cdp.evaluate("window.__s03Trace.length") == disclosure_HTTP)
    baseline_services = fixture.control.store.snapshot()["services"]
    await save(cdp)
    saved = next(s for s in fixture.control.store.snapshot()["services"] if s["service_id"] == expected["id"])
    await click(cdp, f'button[data-service-id="{expected["id"]}"]')
    revision2 = fixture.control.store.snapshot()["revision"]
    await cdp.evaluate("""(()=>{const p=document.getElementById('port');p.value='19124';
      p.dispatchEvent(new Event('input',{bubbles:true}));})()""")
    await save(cdp)
    state = fixture.control.store.snapshot()
    persisted = next(s for s in state["services"] if s["service_id"] == expected["id"])
    trace = await cdp.evaluate("window.__s03Trace.filter(e=>e.path==='/api/services'&&['POST','PUT'].includes(e.method))")
    expected_bodies = [
        dict(expected_revision=expected["revision"], service_id=expected["id"], port=19123,
             endpoint_ids=["DE:d", "UK:a"], region="*"),
        dict(expected_revision=revision2, service_id=expected["id"], port=19124,
             endpoint_ids=["DE:d", "UK:a"], region="*")]
    actual_bodies = [{**e["body"], "endpoint_ids": sorted(e["body"]["endpoint_ids"])} for e in fixture.saves]
    persistence = {
        "actual_POST": len(trace) == 2 and trace[0] == {"path": "/api/services", "method": "POST", "status": 200},
        "actual_PUT": len(trace) == 2 and trace[1] == {"path": "/api/services", "method": "PUT", "status": 200},
        "exact_bodies_CAS": actual_bodies == expected_bodies,
        "actual_saved_revision_1_2": saved["desired_revision"] == 1 and persisted["desired_revision"] == 2,
        "persisted_mixed_AD": persisted["port"] == 19124 and exact_members(persisted["endpoint_ids"], ["UK:a", "DE:d"]),
        "unrelated_services_unchanged": [s for s in state["services"] if s["service_id"] != expected["id"]] == baseline_services,
        "no_activation": await no_activation(cdp, fixture),
        "observed_HTTP": trace, "expected_bodies": expected_bodies, "observed_bodies": actual_bodies}
    facts = dict(zip(CASES["selection"], (first, churn, disclosure, blocked, persistence)))
    absent = set()
    if not expand_found:
        absent.add("separate_disclosure_keyboard")
    if not blocked["problem_visible_outside_filter"] or not blocked["exact_remove_affordance"]:
        absent.add("selected_blocked_problem_reachable")
    return facts, absent


async def stale(cdp, fixture):
    await start(cdp)
    expected = await mixed(cdp)
    count = len(fixture.actions())
    await cdp.evaluate("""(()=>{const original=window.fetch;
      window.fetch=(url,options)=>url==='/api/inventory'
        ?Promise.resolve(new Response('Synthetic inventory read failure',{status:500})):original(url,options);})()""")
    await refresh(cdp)
    f = await cdp.evaluate("""({
      prior_stale_label:['library-summary','save-blocker','message'].some(id=>{
        const e=document.getElementById(id);return window.__s03.visible(e)
          &&/stale|previous.*(?:unavailable|old)|inventory.*unavailable/i.test(e.textContent);}),
      new_selection_fenced:(()=>{const e=window.__s04.input('endpoint:UK:b');return !e||e.disabled===true;})(),
      save_fenced:document.getElementById('save').disabled===true})""")
    await search(cdp, "UK:b")
    f["new_selection_fenced"] = await cdp.evaluate("""(()=>{
      const e=window.__s04.input('endpoint:UK:b');return !!e&&(e.disabled===true||e.matches(':disabled'));
    })()""")
    await cdp.evaluate("window.__s04.input('endpoint:UK:b')?.click()")
    f["exact_draft_before_after"] = exact_draft(await value(cdp), expected, ["UK:a", "DE:d"])
    f["back_observed"] = await transition(cdp, "back")
    fixture.control._records["browser-service"].phase = "cleanup_failed"
    fixture.fail_configuration = True
    await cdp.evaluate("""(()=>{const original=window.fetch;
      window.fetch=(url,options)=>url==='/api/status'
        ?Promise.resolve(new Response('Synthetic status read failure',{status:500})):original(url,options);})()""")
    await refresh(cdp)
    f["direct_allowed_Stop"] = await cdp.evaluate("window.__s03.stopOkay()")
    await cdp.evaluate("window.__s04OldStopStyle=window.__s03.stop().style.display;window.__s03.stop().style.display='none'")
    f["hidden_Stop_rejected"] = not await cdp.evaluate("window.__s03.stopOkay()")
    await cdp.evaluate("window.__s03.stop().style.display=window.__s04OldStopStyle")
    await click(cdp, 'button[data-control-service-id="browser-service"][data-control-action="stop"]')
    await cdp.settle("document.getElementById('control-dialog').open")
    for event in ("keyDown", "keyUp"):
        await cdp.call("Input.dispatchKeyEvent", type=event, key="Escape", code="Escape", windowsVirtualKeyCode=27)
    await cdp.settle("!busy&&!document.getElementById('control-dialog').open")
    f["cancel_no_action"] = len(fixture.actions()) == count
    f["exact_Stop_focus"] = await cdp.evaluate("window.__s03.stopFocus()")
    f["resume_observed"] = await transition(cdp, "resume")
    f["exact_draft_resumed"] = exact_draft(await value(cdp), expected, ["UK:a", "DE:d"])
    f["no_unreviewed_mutation"] = (not fixture.saves and len(fixture.actions()) == count
        and await cdp.evaluate("""window.__s03Trace.filter(e=>!['GET','HEAD'].includes(e.method)).length===3
          &&window.__s03Trace.filter(e=>!['GET','HEAD'].includes(e.method)).every(
            e=>e.path.startsWith('/api/service-control/'))"""))
    return {CASES["stale"][0]: f}, set()


async def identity(cdp, fixture):
    fixture.profile("DE", "a")
    # Real browser response seam marks an already server-blocked record unknown.
    # Canonical server inventory/qualification and rejection policy are untouched.
    await cdp.evaluate("""(()=>{const original=window.fetch;
      window.fetch=async(url,options)=>{
        const response=await original(url,options);
        if(url!=='/api/inventory'||response.status!==200)return response;
        const data=await response.json();const e=data.endpoints.find(e=>e.endpoint_id==='US:e');
        e.status='unknown';return new Response(JSON.stringify(data),{
          status:200,headers:{'Content-Type':'application/json'}});
      };})()""")
    await refresh(cdp)
    expected = await create(cdp)
    await search(cdp, "DE:a")
    await select(cdp, "endpoint:DE:a")
    f = {"stable_IDs_not_aliases": exact_members(await members(cdp), ["DE:a"])}
    await search(cdp, "US:e")
    f.update(await cdp.evaluate("""({
      unknown_unselectable:window.__s04.input('endpoint:US:e')?.disabled===true,
      no_false_ready:window.__s04.notLive()})"""))
    await cdp.evaluate("window.__s04.input('endpoint:US:e')?.click()")
    f["stable_IDs_not_aliases"] &= exact_members(await members(cdp), ["DE:a"])
    await save(cdp)
    saved = next(s for s in fixture.control.store.snapshot()["services"] if s["service_id"] == expected["id"])
    trace = await cdp.evaluate("window.__s03Trace.filter(e=>e.path==='/api/services'&&e.method==='POST')")
    f["actual_single_save"] = (len(trace) == 1 and trace[0]["status"] == 200
        and len(fixture.saves) == 1 and fixture.saves[0]["body"] == dict(
            expected_revision=expected["revision"], service_id=expected["id"], port=19123,
            endpoint_ids=["DE:a"], region="*"))
    f["persisted_single_exact"] = (exact_members(saved["endpoint_ids"], ["DE:a"])
        and saved["desired_revision"] == 1 and saved["port"] == 19123)
    before = fixture.state.config_path.read_bytes()
    revision = fixture.control.store.snapshot()["revision"]
    response = await cdp.evaluate("""(async()=>{
      const response=await fetch('/api/services',{method:'PUT',credentials:'omit',
        headers:{'Content-Type':'application/json','X-Nexus-CSRF':csrf,'X-Nexus-Session':session},
        body:JSON.stringify({service_id:'service-1',port:19123,endpoint_ids:['US:e'],
          region:'*',expected_revision:""" + json.dumps(revision) + """})});
      return response.status;
    })()""")
    f["forged_blocked_rejected"] = response == 400
    f["forged_write_no_change"] = fixture.state.config_path.read_bytes() == before
    f["no_activation"] = await no_activation(cdp, fixture)
    return {CASES["identity"][0]: f}, set()


async def boundaries(cdp, fixture):
    expected = await mixed(cdp)
    f = {}
    await click(cdp, "#status-tab")
    f["status_exact"] = exact_draft(await value(cdp), expected, ["UK:a", "DE:d"])
    await click(cdp, "#control-tab")
    resumed = await transition(cdp, "resume")
    f["resume_exact"] = resumed and exact_draft(await value(cdp), expected, ["UK:a", "DE:d"])
    await click(cdp, "#editor-import")
    reached = await cdp.evaluate("window.__s03.visible(document.getElementById('import-region'))")
    await click(cdp, "#return-to-selection")
    f["import_detour_exact"] = reached and exact_draft(await value(cdp), expected, ["UK:a", "DE:d"])
    back = await transition(cdp, "back")
    resume = await transition(cdp, "resume")
    f["back_resume_exact"] = back and resume and exact_draft(await value(cdp), expected, ["UK:a", "DE:d"])
    await cdp.evaluate("document.getElementById('endpoint-search').focus()")
    for event in ("keyDown", "keyUp"):
        await cdp.call("Input.dispatchKeyEvent", type=event, key="Enter", code="Enter",
                       windowsVirtualKeyCode=13, **({"text": "\r"} if event == "keyDown" else {}))
    await cdp.settle("!busy")
    f["native_Enter_no_save"] = (not fixture.saves
        and exact_draft(await value(cdp), expected, ["UK:a", "DE:d"])
        and await cdp.evaluate("""!window.__s03Trace.some(e=>e.path==='/api/services'
          &&!['GET','HEAD'].includes(e.method))"""))
    await cdp.evaluate("""document.getElementById('account-password').value='stage03-secret-only';
      api('/api/logout','POST',{}).then(()=>api('/api/session')).catch(()=>{});""")
    await cdp.settle("!busy&&!document.getElementById('login').hidden")
    f.update(await cdp.evaluate("""({
      actual_401:window.__s03Trace.some(e=>e.path==='/api/session'&&e.status===401),
      secrets_and_selector_DOM_cleared:document.getElementById('account-password').value===''
        &&document.getElementById('port').value===''&&document.getElementById('service-id').value===''
        &&!['UK:a','DE:d'].some(id=>document.getElementById('workspace').textContent.includes(id)),
      truthful_loss_notice:window.__s03.visible(document.getElementById('message'))
        &&/draft|unsaved/i.test(document.getElementById('message').textContent)
        &&/discard|lost|cleared|not retained|not restored/i.test(document.getElementById('message').textContent),
      no_storage_URL_string_console_leak:!window.__s03.leakage()})"""))
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    await login(cdp, fixture)
    f["no_restore_or_replay"] = (await cdp.evaluate("""draft===null&&!window.__s03Trace.some(e=>
      !['GET','HEAD'].includes(e.method)&&!['/api/login','/api/logout'].includes(e.path))""")
        and not fixture.saves and not fixture.actions())
    return {CASES["boundaries"][0]: f}, set()


async def exercise(cdp, fixture, output, case, baseline):
    await prepare(cdp, fixture)
    facts, absent = await {"selection": selection, "stale": stale, "identity": identity,
                           "boundaries": boundaries}[case](cdp, fixture)
    results = {name: None if name in absent else assess(name, facts[name]) for name in CASES[case]}
    report = dict(scope="Independent actual installed synthetic selector subset, no VPN",
                  outcome="BASELINE_NOT_QUALIFIED" if baseline else "NOT_QUALIFIED",
                  case=case, results=results, facts=facts, absent_capabilities=sorted(absent))
    try:
        if not baseline:
            qualify(results, CASES[case])
            report["outcome"] = "PASS_SCOPED"
    finally:
        (output / "independent-stage04.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return results, []


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--case", required=True, choices=tuple(CASES))
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()

    async def selected(cdp, fixture, output):
        return await exercise(cdp, fixture, output, args.case, args.baseline)

    print(asyncio.run(asyncio.wait_for(run(
        args, fixture_class=SelectorFixture, exercise_case=selected), timeout=120)))
