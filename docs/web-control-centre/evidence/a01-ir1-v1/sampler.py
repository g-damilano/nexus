"""A01 candidate1 composition; canonical installed HTTP/UI, synthetic adapter."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "qualified"))
sys.path.insert(0, str(ROOT))
from scripts import management_composition_browser as composition
from scripts import management_control_browser as controls
from scripts.management_diagnostics_browser import run
from evaluate import assess, explanations, retained_stop

COUNT = 1
MODE = "bound"


class Fixture(composition.CompositionFixture):
    def factory(self, store, profiles):
        control = super().factory(store, profiles)
        if MODE == "unbound":
            from nexus.management.service_control import ManagedServiceControl
            self.control = ManagedServiceControl(store, profiles)
            return self.control
        return control


TRACE = """(()=>{
 const original=window.fetch;window.__a01=[];
 window.fetch=async(url,options={})=>{
   const row={path:String(url),method:options.method||'GET'};
   if(row.method!=='GET'&&String(url).startsWith('/api/service-control/')){
     const b=JSON.parse(options.body);row.service_id=b.service_id;row.action=b.action;
     row.keys=Object.keys(b).sort();
     row.exact_generation=b.expected_configuration_revision===(controlProjection.configuration_revision||'')
       &&b.expected_control_revision===controlProjection.control_revision;
     row.impact_acknowledged=typeof b.impact_token==='string'&&b.impact_token.length>0;
   }
   window.__a01.push(row);const r=await original(url,options);row.status=r.status;
   if(String(url)==='/api/service-control/plan'&&r.ok){
     const p=await r.clone().json();row.allowed=p.allowed;
     row.target_id=p.target.service_id;row.members=p.target.endpoint_ids;
   }
   return r;
 };
})()"""

FACTS = """(()=>{
 const visible=e=>!!e&&e.checkVisibility({checkVisibilityCSS:true});
 const cards=[...document.querySelectorAll('#services > article')];
 const presentations=servicePresentations(),globalScope=!controlFresh
   ||controlProjection.runtime_binding!=='configured';
 const allP=[...document.querySelectorAll('#control p')].filter(visible);
 const rows=cards.map((c,i)=>{
   const p=presentations[i],id=p.service.service_id;
   const actions=[...c.querySelectorAll('button[data-control-action]')].map(b=>{
     const reason=p.blockers[b.dataset.controlAction]||'';
     const refs=(b.getAttribute('aria-describedby')||'').split(/\\s+/).filter(Boolean)
       .map(x=>document.getElementById(x));
     const description=refs.filter(visible).map(e=>e.innerText).join(' ');
     return {action:b.dataset.controlAction,service:b.dataset.controlServiceId,
       present:visible(b),blocked:!!reason,disabled:b.disabled,
       reason,description,explained:!reason||(refs.length>0&&refs.every(e=>
         visible(e)&&!e.closest('details:not([open])'))&&description.includes(reason)),
       width:b.getBoundingClientRect().width,height:b.getBoundingClientRect().height};
   });
   const reasons=[...new Set(actions.map(a=>a.reason).filter(Boolean))];
   const scopes=reasons.map(reason=>{
     // Classify the full observed canonical reason, not a collapsed prefix.
     // Config-read/conflict and probe-cleanup evidence are installation-wide;
     // no-retained-intent and pending-operation evidence belongs to the service.
     const global=globalScope
       ||((snapshot.unavailable||configurationConflict)&&reason===
         'Saved configuration is unavailable or changed during refresh. Refresh consistent evidence before starting or reconnecting. Retained Stop remains separate.')
       ||(controlProjection.qualification_acquisition==='resources_pending'&&reason===
         'Qualification probe resources require cleanup before activation.');
     return {reason,scope:global?'global':id,
       count:(global?allP:[...c.querySelectorAll('p')].filter(visible))
         .filter(e=>e.innerText.includes(reason)).length};
   });
   const text=c.innerText;
   return {id,actions,scopes,unknownPhrases:(text.match(/Availability unknown/gi)||[]).length,
     unknown:p.availability==='unknown',
     details:!!c.querySelector('details[data-service-details-key]'),
     ledgerHidden:!(/Lifecycle:|Desired revision:|current admission:/.test(text)),
     configure:!!c.querySelector('button[data-service-id]')};
 });
 return {cards:rows,overflow:document.documentElement.scrollWidth>innerWidth+1,
   scrollY,globalScope};
})()"""


async def native(cdp, selector, trace):
    info = await cdp.evaluate("""(()=>{const e=document.querySelector(%s);
      if(!e||e.disabled||!e.checkVisibility({checkVisibilityCSS:true}))
        throw Error('Unavailable native task control');
      e.scrollIntoView({block:'center'});e.focus();const r=e.getBoundingClientRect();
      return {exact_focus:document.activeElement===e,onscreen:r.top>=0&&r.bottom<=innerHeight,
        scrollY,selector:%s};})()""" % (json.dumps(selector), json.dumps(selector)))
    trace.append(info)
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                   text="\r", windowsVirtualKeyCode=13)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                   windowsVirtualKeyCode=13)


async def refresh(cdp, trace):
    await native(cdp, "#refresh", trace)
    await cdp.settle("!busy")


async def assets(fixture):
    import aiohttp
    folder = Path("G:/NexusQualification/a01-runtime/candidate1-installed/nexus/management/static")
    result = {}
    async with aiohttp.ClientSession(trust_env=False) as http:
        for path in sorted(folder.iterdir()):
            if not path.is_file():
                continue
            async with http.get(fixture.base + ("/" if path.name == "index.html" else "/" + path.name)) as r:
                raw = await r.read()
                assert r.status == 200 and raw == path.read_bytes()
                result[path.name] = hashlib.sha256(raw).hexdigest()
    assert len(result) == 7
    return result


async def exercise(cdp, fixture, output):
    critical, new, states, trace = {}, {}, {}, []
    report = dict(population=COUNT, mode=MODE, states=states, trace=trace,
                  critical=critical, composition=new,
                  scope="Paired candidate1 installed f182380e; actual server/coordinator/UI; synthetic trusted adapter only")
    def save():
        (output / "a01.json").write_text(json.dumps(report, indent=2) + "\n")
    async def sample(label):
        f = await cdp.evaluate(FACTS)
        states[label] = f
        flat = [a for c in f["cards"] for a in c["actions"]]
        critical[label + ".ids_actions"] = (
            [c["id"] for c in f["cards"]] == fixture.ids
            and all([a["action"] for a in c["actions"]] == ["start", "stop", "reconnect"]
                    and all(a["service"] == c["id"] and a["present"] for a in c["actions"])
                    for c in f["cards"]))
        critical[label + ".native_explanations"] = explanations(flat)
        critical[label + ".disabled_matches_canonical_blocker"] = all(a["blocked"] == a["disabled"] for a in flat)
        critical[label + ".details_ledger"] = all(c["details"] and c["ledgerHidden"] for c in f["cards"])
        critical[label + ".44px_overflow"] = not f["overflow"] and all(
            a["width"] >= 44 and a["height"] >= 44 for a in flat)
        new[label + ".equal_reason_once_per_scope"] = all(
            r["count"] == 1 for c in f["cards"] for r in c["scopes"])
        new[label + ".unknown_once_per_card"] = all(
            c["unknownPhrases"] <= 1 for c in f["cards"] if c["unknown"])
        save()
        return f
    try:
        protected = {p: p.read_bytes() for p in
                     (fixture.state.config_path, fixture.state.key_path, fixture.state.identity_path)}
        report["served_assets_before"] = await assets(fixture)
        await cdp.call("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                       deviceScaleFactor=1, mobile=False)
        if MODE == "bound":
            # Fixture preparation through the real coordinator; not a fabricated
            # stopped record, and not counted as a browser task/action.
            await fixture.action(fixture.ids[0], "start")
            await fixture.action(fixture.ids[0], "stop")
            critical["actual_stopped_setup"] = fixture.control.snapshot()["services"][0]["observed"]["lifecycle"] == "stopped"
        await cdp.evaluate(TRACE)
        await refresh(cdp, trace)
        await sample("unbound" if MODE == "unbound" else "stopped")
        # Native configure/Back/details navigation: neither a clipboard task nor save.
        target = fixture.ids[-1]
        configure = 'button[data-service-id=' + json.dumps(target) + ']'
        await native(cdp, configure, trace)
        critical["configure_exact_target"] = await cdp.evaluate("draft.service.service_id===" + json.dumps(target))
        await cdp.evaluate("""(()=>{const e=document.getElementById('port');e.focus();
          e.value='19123';e.dispatchEvent(new Event('input',{bubbles:true}));})()""")
        draft_before = await cdp.evaluate("JSON.stringify({base:draft.base,selected:[...draft.selected],dirty:draft.dirty,port:document.getElementById('port').value})")
        await native(cdp, "#editor-back", trace)
        await cdp.settle("!document.getElementById('control').hidden")
        details = '#services > article:last-child summary'
        await native(cdp, details, trace)
        critical["native_details_reached"] = await cdp.evaluate(
            "document.querySelector('#services > article:last-child details').open")
        await native(cdp, details, trace)
        # Real sequential keyboard movement from a stable exact Configure target.
        await cdp.evaluate("document.querySelector(" + json.dumps(configure) + ").focus()")
        expected = await cdp.evaluate("""(()=>{const e=document.activeElement,
          all=[...e.closest('article').querySelectorAll('button,summary')].filter(x=>!x.disabled);
          return all[all.indexOf(e)+1]?.dataset.presentationKey;})()""")
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Tab", code="Tab", windowsVirtualKeyCode=9)
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Tab", code="Tab", windowsVirtualKeyCode=9)
        critical["sequential_keyboard_exact_focus"] = (
            isinstance(expected, str) and await cdp.evaluate("document.activeElement.dataset.presentationKey") == expected)
        await cdp.call("Emulation.setDeviceMetricsOverride", width=320, height=800,
                       deviceScaleFactor=1, mobile=False)
        await sample("narrow_unbound" if MODE == "unbound" else "narrow_stopped")
        await cdp.call("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                       deviceScaleFactor=1, mobile=False)
        if MODE == "bound":
            entered, release = asyncio.Event(), asyncio.Event()
            original_start = fixture.adapter.start
            async def pending(intent):
                entered.set()
                await release.wait()
                await original_start(intent)
            fixture.adapter.start = pending
            task = asyncio.create_task(fixture.action(fixture.ids[0], "start"))
            try:
                await asyncio.wait_for(entered.wait(), 5)
                await refresh(cdp, trace)
                pending_f = await sample("pending")
                critical["pending_canonical_operation"] = (
                    fixture.control.snapshot()["services"][0]["operation_pending"] is True
                    and all(a["blocked"] for a in pending_f["cards"][0]["actions"]))
            finally:
                release.set()
                await task
                fixture.adapter.start = original_start
            await fixture.observe(0, 200 if COUNT > 1 else 503)
            if COUNT > 1:
                await fixture.action(fixture.ids[1], "start")
                await fixture.observe(1, 503)
            await refresh(cdp, trace)
            mixed = await sample("partial_mixed")
            critical["partial_actual_observer_not_runtime_started"] = (
                not fixture.runtime._started
                and await cdp.evaluate("servicePresentations().some(p=>p.availability==='degraded')"))
            critical["mixed_distinct_reasons_explained"] = explanations(
                [a for c in mixed["cards"] for a in c["actions"]])
            # Actual failed release produces cleanup_failed with retained intent.
            original_stop = fixture.adapter.stop
            async def failed_stop(intent):
                raise RuntimeError("Synthetic release failure; no real network resource")
            fixture.adapter.stop = failed_stop
            try:
                try:
                    await fixture.action(fixture.ids[0], "stop")
                except Exception:
                    pass
            finally:
                fixture.adapter.stop = original_stop
            critical["actual_cleanup_failure_retains_intent"] = (
                fixture.control.snapshot()["services"][0]["cleanup_required"] is True)
            fixture.fail_configuration = True
            await refresh(cdp, trace)
            retained = await sample("retained_config_failure")
            stop = f'button[data-control-service-id="{fixture.ids[0]}"][data-control-action="stop"]'
            direct = await cdp.evaluate("""(()=>{const e=document.querySelector(%s),r=e?.getBoundingClientRect();
              return {present:!!e,enabled:!e?.disabled,visible:!!e&&e.checkVisibility(),
                exact_target:e?.dataset.controlServiceId===%s&&e?.dataset.controlAction==='stop'};})()"""
                % (json.dumps(stop), json.dumps(fixture.ids[0])))
            snap = fixture.control.snapshot()
            plan = await fixture.control.plan(service_id=fixture.ids[0], action="stop",
                expected_configuration_revision=snap["configuration_revision"] or "",
                expected_control_revision=snap["control_revision"])
            direct["plan_allowed"] = plan["allowed"] is True
            critical["retained_stop_enabled_and_server_allowed"] = retained_stop(direct)
            peers = fixture.adapter.active - {fixture.ids[0]}
            peer_members = {r["service_id"]: r.get("retained_intent") for r in fixture.control.snapshot()["services"]
                            if r["service_id"] != fixture.ids[0]}
            requests_before = len(fixture.requests)
            await native(cdp, stop, trace)
            await cdp.settle("document.getElementById('control-dialog').open")
            critical["exact_plan_dialog_members_target"] = await cdp.evaluate(
                "document.getElementById('control-review').innerText.includes(" + json.dumps(fixture.ids[0])
                + ")&&document.getElementById('control-review').innerText.includes('east:alpha')")
            await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
            await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape", windowsVirtualKeyCode=27)
            await cdp.settle("!busy")
            critical["cancel_one_plan_no_action_exact_focus"] = (
                len(fixture.requests) == requests_before + 1
                and fixture.requests[-1]["path"].endswith("/plan")
                and await cdp.evaluate("document.activeElement===document.querySelector(" + json.dumps(stop) + ")"))
            await native(cdp, stop, trace)
            await cdp.settle("document.getElementById('control-dialog').open")
            await native(cdp, "#control-confirm", trace)
            await cdp.settle("!busy")
            ops = fixture.requests[requests_before:]
            critical["confirm_exactly_once_two_plans_one_action"] = (
                [r["path"] for r in ops] == ["/api/service-control/plan"] * 2 + ["/api/service-control/action"]
                and all(r["action"] == "stop" and r["service_id"] == fixture.ids[0] and r["status"] == 200 for r in ops))
            critical["stop_preserves_peers_and_releases_only_target"] = (
                fixture.adapter.active == peers and peer_members == {
                    r["service_id"]: r.get("retained_intent") for r in fixture.control.snapshot()["services"]
                    if r["service_id"] != fixture.ids[0]})
            critical["stop_confirm_focus_restored"] = await cdp.evaluate(
                "document.querySelector(" + json.dumps(stop) + ").disabled"
                "?document.activeElement===document.getElementById('refresh')"
                ":document.activeElement===document.querySelector(" + json.dumps(stop) + ")")
            report["control_requests"] = ops
        await native(cdp, "#resume-edit", trace)
        critical["exact_dirty_base_and_draft_preserved"] = (
            await cdp.evaluate("JSON.stringify({base:draft.base,selected:[...draft.selected],dirty:draft.dirty,port:document.getElementById('port').value})") == draft_before)
        await native(cdp, "#editor-back", trace)
        http_trace = await cdp.evaluate("window.__a01")
        report["http_trace"] = http_trace
        writes = [r for r in http_trace if r["method"] != "GET"]
        critical["no_unexpected_API_writes_exact_generation"] = (
            (not writes if MODE == "unbound" else
             [r["path"] for r in writes] == ["/api/service-control/plan"] * 2 + ["/api/service-control/action"]
             and all(r.get("exact_generation") is True and r.get("action") == "stop"
                     and r.get("service_id") == fixture.ids[0] for r in writes)))
        if MODE == "bound":
            plan_keys = ["action", "expected_configuration_revision", "expected_control_revision", "service_id"]
            critical["exact_HTTP_plan_target_members_and_permission"] = (
                len(writes) == 3
                and all(r.get("allowed") is True and r.get("target_id") == fixture.ids[0]
                        and r.get("members") == fixture.document["services"]["19080"]["endpoint_ids"]
                        and r.get("keys") == plan_keys for r in writes[:2]))
            critical["action_exact_shape_and_server_required_ack"] = (
                len(writes) == 3 and writes[2].get("keys") == sorted(plan_keys + ["impact_token"])
                and writes[2].get("impact_acknowledged") is True)
        critical["no_unexpected_API_paths"] = all(r["path"] in {
            "/api/configuration", "/api/inventory", "/api/accounts", "/api/status",
            "/api/service-control", "/api/service-control/plan", "/api/service-control/action"}
            for r in http_trace)
        critical["no_config_key_identity_mutation"] = all(p.read_bytes() == raw for p, raw in protected.items())
        critical["native_task_focus_onscreen"] = all(t["exact_focus"] and t["onscreen"] for t in trace)
        report["served_assets_after"] = await assets(fixture)
        critical["served_assets_unchanged"] = report["served_assets_before"] == report["served_assets_after"]
        report["assessment"] = assess(critical, new)
        report["outcome"] = "PAIRED_CANDIDATE_OBSERVATIONS_NOT_ACCEPTANCE"
        save()
        # Runner checks still enforce every original process/page guard.
        return critical, []
    finally:
        save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--count", required=True, type=int, choices=(1, 5, 25))
    parser.add_argument("--mode", required=True, choices=("unbound", "bound"))
    args = parser.parse_args()
    COUNT, MODE = args.count, args.mode
    composition.COUNT = COUNT
    print(asyncio.run(asyncio.wait_for(run(args, fixture_class=Fixture, exercise_case=exercise), 180)))
