"""Installed stage02 A0/A1 tasks; real HTTP/UI, synthetic runtime, no VPN.

Clipboard is observed at the DOM API boundary, never the operator clipboard.
The original owned-process/loopback/CDP guards and case gate are reused.
"""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from unittest.mock import AsyncMock

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, click
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases

COUNT = 1
BASELINE = False


class CompositionFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        text = (self.state.profiles_path / "east/alpha.ovpn").read_text(encoding="utf-8")
        (self.state.profiles_path / "east/beta.ovpn").write_text(text, encoding="utf-8")
        west = self.state.profiles_path / "west"
        west.mkdir()
        (west / "gamma.ovpn").write_text(text, encoding="utf-8")
        (self.state.profiles_path / "east/managed.ovpn").write_text(
            text + "auth-user-pass\n", encoding="utf-8")
        self.ids = [f"service-{i + 1:02}" for i in range(COUNT)]
        if COUNT == 25:
            self.ids[-1] += "-long-identity-" + "endpoint-" * 5
        self.document["port_map"], self.document["services"] = {}, {}
        choices = [("east", ["east:alpha"]), ("east", ["east:beta"]),
                   ("*", ["east:alpha", "west:gamma"]), ("west", ["west:gamma"]),
                   ("east", ["east:managed"])]
        for i, service_id in enumerate(self.ids):
            region, members = choices[i % 5]
            port = str(19080 + i)
            self.document["port_map"][port] = region
            self.document["services"][port] = {
                "service_id": service_id, "desired_revision": 1, "endpoint_ids": members}
        self.write_configuration()

    def factory(self, store, profiles):
        from nexus.management.runtime_adapter import RuntimeServiceAdapter
        from nexus.runtime import NexusRuntime
        from nexus.runtime_config import ServiceConfig
        from nexus.utilities.vpn_registry import VPNRegistry
        control = super().factory(store, profiles)
        def executed_fingerprints(intent):
            from nexus.utilities.profile_inventory import ProfileInventory
            from nexus.utilities.vpn_registry import VPNRegistry
            records = {r.endpoint_id: r for r in ProfileInventory(
                VPNRegistry(regions_dir=profiles, dry_run=True),
                allow_managed_auth=True).snapshot()}
            return tuple(sorted((e, records[e].evidence_sha256) for e in intent.endpoint_ids))
        self.adapter.profile_fingerprints = executed_fingerprints
        self.runtime = NexusRuntime(
            port_map={int(p): r for p, r in self.document["port_map"].items()},
            services={int(p): ServiceConfig(s["service_id"], tuple(s["endpoint_ids"]))
                      for p, s in self.document["services"].items()},
            dry_run=False, vpn_registry=VPNRegistry(
                regions_dir=profiles, port_region_map={
                    int(p): r for p, r in self.document["port_map"].items()}),
            dns_state_path=self.state.directory / "dns-unused.json")
        # Both authorities observe the same synthetic active set. No runtime is
        # started: only the existing SimulatedAdapter acts and request execution
        # below is mocked, as in the original diagnostic fixture.
        self.runtime._managed_active_service_ids = self.adapter.active
        self.observer_adapter = RuntimeServiceAdapter(self.runtime, store.snapshot()["revision"])
        self.adapter.diagnostics = self.observer_adapter.diagnostics
        self.proxies = {}
        for p in self.document["services"]:
            proxy = self.runtime._create_proxy_controller(int(p))
            self.runtime._controllers[int(p)] = proxy
            self.proxies[int(p)] = proxy
        return control

    async def action(self, service_id, action):
        snap = self.control.snapshot()
        args = dict(service_id=service_id, action=action,
                    expected_configuration_revision=snap["configuration_revision"] or "",
                    expected_control_revision=snap["control_revision"])
        plan = await self.control.plan(**args)
        assert plan["allowed"]
        if plan["impact_token"] is not None:
            args["impact_token"] = plan["impact_token"]
        await self.control.act(**args)

    async def setup_states(self):
        for i in range(COUNT):
            if i % 5 not in {1, 2, 3}:
                continue
            await self.action(self.ids[i], "start")
            if i % 5 == 1:
                await self.action(self.ids[i], "stop")
                continue
            await self.observe(i, 200 if i % 5 == 2 else 503)

    async def observe(self, index, status):
        proxy = self.proxies[19080 + index]
        member = self.document["services"][str(19080 + index)]["endpoint_ids"][0]
        proxy.proxy_executor.execute_transaction = AsyncMock(return_value={
            "status": "success", "endpoint": member, "status_code": status,
            "execution_scope": "live", "body": b"SYNTHETIC"})
        transaction = await proxy.wrap_transaction({"protocol": "http", "path": "/"})
        await proxy.execute_transaction(transaction)


async def exercise(cdp, fixture, output):
    results, captures, trace = {}, [], []
    await fixture.setup_states()

    async def refresh():
        await click(cdp, "#refresh")
        await cdp.settle("!busy")

    async def activate(selector):
        trace.append({"activate": selector})
        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.getClientRects().length)throw Error('Unavailable task control');
          e.scrollIntoView({{block:'center'}});e.focus();}})()""")
        await cdp.settle("document.activeElement===document.querySelector(" + json.dumps(selector) + ")")
        checkbox = await cdp.evaluate("document.activeElement.type==='checkbox'")
        key, code, number = (" ", "Space", 32) if checkbox else ("Enter", "Enter", 13)
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key=key,
                       text=" " if checkbox else "\r", code=code, windowsVirtualKeyCode=number)
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key=key,
                       code=code, windowsVirtualKeyCode=number)

    async def facts():
        return json.loads(await cdp.evaluate("""JSON.stringify((()=>{
          const visible=e=>!!e&&e.checkVisibility({checkVisibilityCSS:true});
          const cards=[...document.querySelectorAll('#services > article')];
          return {ids:cards.map(c=>{const n=c.querySelector('.nx-v10-service-identity .nx-v10-service-name');
            return n?n.textContent:null;}),
            exposedLedgers:cards.filter(c=>/Lifecycle:|Desired revision:|current admission:/.test(c.innerText)).length,
            stateBeforeAddress:cards.every(c=>{const s=c.querySelector('[data-health-port]'),a=c.querySelector('.nx-address');
              return !a||(s&&!!(s.compareDocumentPosition(a)&Node.DOCUMENT_POSITION_FOLLOWING));}),
            details:cards.filter(c=>c.querySelector('details[data-service-details-key]')).length,
            actionCount:document.querySelectorAll('#services button[data-control-action]').length,
            accountVisible:visible(document.getElementById('account-form')),
            reasons:[...document.querySelectorAll('#services button[data-control-action]')].filter(e=>e.disabled).map(e=>{
              const id=e.getAttribute('aria-describedby'),r=id&&document.getElementById(id);
              return {name:e.textContent,described:visible(r),outsideDetails:!!r&&!r.closest('details')};}),
            focus:document.activeElement.dataset.presentationKey||document.activeElement.id,
            overflow:document.documentElement.scrollWidth>innerWidth+1};
        })())"""))

    await refresh()
    original_config = fixture.state.config_path.read_bytes()
    await cdp.evaluate("""window.__compositionRequests=[];window.__compositionFetch=window.fetch;
      window.fetch=async(url,options)=>{
        const method=options?.method||'GET';let body;
        if(method!=='GET'){try{body=JSON.parse(options.body)}catch(_){}}
        const entry={path:url,method};
        if(body){for(const k of ['service_id','action','expected_configuration_revision','expected_control_revision'])
          if(body[k]!==undefined)entry[k]=body[k];}
        window.__compositionRequests.push(entry);
        const response=await window.__compositionFetch(url,options);entry.status=response.status;return response;
      };
      window.__copyArgs=[];window.__copyReject=false;
      Object.defineProperty(navigator,'clipboard',{configurable:true,value:{
        writeText:async(value)=>{if(window.__copyReject)throw Error('Synthetic clipboard denied');window.__copyArgs.push(value);}
      }});""")
    initial = await facts()
    results["all_expected_stable_cards_present"] = initial["ids"] == fixture.ids
    results["all_runtime_actions_remain_direct"] = initial["actionCount"] == COUNT * 3
    results["C01_normal_ledger_not_exposed"] = initial["exposedLedgers"] == 0
    results["C01_state_before_configured_address"] = initial["stateBeforeAddress"]
    results["C01_details_for_every_service"] = initial["details"] == COUNT
    results["C02_account_form_not_default"] = not initial["accountVisible"]
    results["blocked_reasons_visible_outside_details"] = (
        len(initial["reasons"]) >= 2
        and all(x["described"] and x["outsideDetails"] for x in initial["reasons"]))

    previous = controls.VIEWPORTS
    controls.VIEWPORTS = (((320, 800), (1440, 900)) if COUNT != 5 else
                         ((320, 800), (360, 800), (768, 1024), (1440, 900), (1920, 1080)))
    try:
        captures += await controls.capture(cdp, output, f"normal-{COUNT}")
    finally:
        controls.VIEWPORTS = previous
    results["normal_viewports_no_overflow_or_small_targets"] = all(
        not item["pageOverflow"] and not item["smallTargets"] and not item["unnamedControls"]
        for item in captures)
    target = fixture.ids[-1]
    configure = f'button[data-service-id="{target}"]'
    await activate(configure)
    await cdp.settle("draft!==null")
    results["C03_last_card_configure_exact_target"] = await cdp.evaluate(
        "draft.service.service_id===" + json.dumps(target))
    expected_members = fixture.document["services"][str(19080 + COUNT - 1)]["endpoint_ids"]
    results["configure_keeps_exact_members"] = json.loads(
        await cdp.evaluate("JSON.stringify([...draft.selected])")) == expected_members
    await activate("#cancel-edit")
    results["C03_configure_cancel_focus"] = await cdp.evaluate(
        "document.activeElement.dataset.serviceId===" + json.dumps(target))

    # Use the current configured address and actual Copy DOM handler; host
    # clipboard isolation is explicit, not falsely reported as OS integration.
    # The copy result is the card-scoped inline p[role=status] on the intended
    # card; the preexisting global #message is captured first and must remain
    # untouched by the copy outcome.
    copy = "#services > article:last-child .nx-v10-service-address button"
    await cdp.evaluate(
        "window.__copyMessageBefore=document.getElementById('message').textContent")
    await activate(copy)
    results["C03_exact_configured_copy_API_argument"] = json.loads(
        await cdp.evaluate("JSON.stringify(window.__copyArgs)")) == [f"http://127.0.0.1:{19080 + COUNT - 1}"]
    results["copy_does_not_claim_listener_verification"] = await cdp.evaluate(
        """(()=>{const s=document.querySelector('#services > article:last-child .nx-v10-service-address p[role=status]');
        return !!s&&s.checkVisibility({checkVisibilityCSS:true})
          &&!s.classList.contains('nx-note-error')
          &&s.textContent.includes('Configured address copied')
          &&s.textContent.includes('does not test listener reachability')
          &&document.getElementById('message').textContent===window.__copyMessageBefore;})()""")
    await cdp.evaluate("window.__copyReject=true")
    await activate(copy)
    results["copy_failure_preserves_truthful_fallback"] = await cdp.evaluate(
        """(()=>{const s=document.querySelector('#services > article:last-child .nx-v10-service-address p[role=status]');
        return !!s&&s.checkVisibility({checkVisibilityCSS:true})
          &&s.classList.contains('nx-note-error')
          &&s.textContent.includes('Copy unavailable')
          &&s.textContent.includes('Select and copy the displayed configured address')
          &&document.getElementById('message').textContent===window.__copyMessageBefore;})()""")

    if initial["details"]:
        summary = "#services > article:last-child details > summary"
        await activate(summary)
        results["details_reveal_bound_ledger_and_exact_members"] = await cdp.evaluate(
            """(()=>{const c=document.querySelector('#services > article:last-child');
            return c.innerText.includes('Desired revision:')&&""" +
            json.dumps(expected_members) + """.every(id=>c.innerText.includes(id));})()""")
        await refresh()
        results["details_open_survives_refresh"] = await cdp.evaluate(
            "document.querySelector(" + json.dumps(summary) + ").closest('details').open")
        await activate("#advanced")
        await activate("#status-tab")
        await activate("#control-tab")
        results["details_open_survives_modes_without_forcing_others"] = await cdp.evaluate(
            "document.querySelector(" + json.dumps(summary) + ").closest('details').open"
            " && document.querySelectorAll('#services details[open]').length===1")
        await activate("#advanced")
        await activate(summary)
    else:
        results["details_reveal_bound_ledger_and_exact_members"] = False
        results["details_open_survives_refresh"] = False
        results["details_open_survives_modes_without_forcing_others"] = False

    await activate(configure)
    await cdp.evaluate("""document.getElementById('port').value='19499';
      document.getElementById('port').dispatchEvent(new Event('input',{bubbles:true}));""")
    library_available = await cdp.evaluate("!!document.getElementById('library-open')")
    if library_available:
        await activate("#library-open")
        results["C02_library_opens_existing_form"] = (await facts())["accountVisible"]
        await activate("#library-close")
        results["C02_library_returns_to_entry"] = await cdp.evaluate(
            "document.activeElement.id==='library-open'")
    else:
        results["C02_library_opens_existing_form"] = initial["accountVisible"]
        results["C02_library_returns_to_entry"] = False
    await activate("#editor-import")
    results["editor_import_reaches_existing_field"] = await cdp.evaluate(
        "document.activeElement.id==='import-region' && document.activeElement.checkVisibility()")
    await activate("#return-to-selection")
    results["library_return_preserves_exact_dirty_draft"] = await cdp.evaluate(
        "document.activeElement.id==='endpoint-search' && draft.dirty"
        " && document.getElementById('port').value==='19499'"
        " && JSON.stringify([...draft.selected])===" + json.dumps(json.dumps(expected_members, separators=(",", ":"))))
    results["composition_tasks_zero_mutations"] = await cdp.evaluate(
        "window.__compositionRequests.every(r=>r.method==='GET')")
    results["composition_tasks_configuration_bytes_unchanged"] = (
        fixture.state.config_path.read_bytes() == original_config)
    normal_final = await facts()
    # Explicit setup boundary for an actual observer sample with a shortened
    # transport freshness budget. Do not freeze browser time or call renderers.
    if fixture.ids[0] not in fixture.adapter.active:
        await fixture.action(fixture.ids[0], "start")
    await fixture.observe(0, 200)
    await cdp.evaluate("""window.__compositionFullFetch=window.fetch;
      window.fetch=async(url,options)=>{
        const response=await window.__compositionFullFetch(url,options);
        if(url!=='/api/status')return response;
        const s=await response.json();for(const row of s.services)if(row.fresh_for_seconds>0)row.fresh_for_seconds=1;
        return new Response(JSON.stringify(s),{status:200,headers:{'Content-Type':'application/json'}});
      };""")
    await refresh()
    results["expiry_has_positive_available_DOM_before_timer"] = await cdp.evaluate(
        "document.getElementById('services').textContent.includes('Available · last observed request')")
    if initial["details"]:
        summary = "#services > article:last-child details > summary"
        await activate(summary)
        await cdp.evaluate("window.__oldSummary=document.querySelector(" + json.dumps(summary) + ")")
    await cdp.settle("!document.getElementById('services').textContent.includes('Available · last observed request')")
    results["expiry_without_refresh_removes_positive_availability"] = True
    if initial["details"]:
        results["details_open_and_summary_focus_survive_actual_expiry"] = await cdp.evaluate(
            "document.querySelector(" + json.dumps(summary) + ").closest('details').open"
            " && document.activeElement===document.querySelector(" + json.dumps(summary) + ")"
            " && window.__oldSummary!==document.activeElement")
    else:
        results["details_open_and_summary_focus_survive_actual_expiry"] = False
    await fixture.observe(0, 200)
    await refresh()
    await cdp.evaluate("window.__oldAction=document.querySelector(" + json.dumps(configure)
                       + ");window.__oldAction.focus()")
    positive_before_action_expiry = await cdp.evaluate(
        "document.getElementById('services').textContent.includes('Available · last observed request')")
    await cdp.settle("window.__oldAction!==document.querySelector(" + json.dumps(configure) + ")")
    results["exact_action_focus_survives_expiry_rerender"] = (
        positive_before_action_expiry and await cdp.evaluate(
            "document.activeElement===document.querySelector(" + json.dumps(configure) + ")"))
    await cdp.evaluate("window.fetch=window.__compositionFullFetch")

    # Last-card retained cleanup after all independent reads fail. Test setup
    # changes intent explicitly; the traced operator cancel/confirm does not.
    if target not in fixture.adapter.active:
        await fixture.action(target, "start")
    fixture.control._records[target].phase = "cleanup_failed"
    del fixture.document["port_map"][str(19080 + COUNT - 1)]
    del fixture.document["services"][str(19080 + COUNT - 1)]
    fixture.write_configuration()
    fixture.fail_configuration = True
    await cdp.evaluate("""window.__compositionCleanupFetch=window.fetch;
      window.fetch=(url,options)=>['/api/inventory','/api/status'].includes(url)
        ?Promise.resolve(new Response('Synthetic independent read failure',{status:500}))
        :window.__compositionCleanupFetch(url,options);""")
    await refresh()
    stop = f'button[data-control-service-id="{target}"][data-control-action="stop"]'
    results["C03_retained_stop_direct_under_read_failures"] = await cdp.evaluate(
        "(()=>{const e=document.querySelector(" + json.dumps(stop) + ");"
        "return !!e&&!e.disabled&&e.checkVisibility()&&!e.closest('details')})()")
    results["retained_cleanup_warning_outside_details"] = await cdp.evaluate(
        """[...document.querySelectorAll('#services > article')].some(c=>{
          const n=c.querySelector('.nx-v10-service-identity .nx-v10-service-name');
          const st=c.querySelector('.nx-v10-service-status');
          const w=[...(st?st.querySelectorAll('*'):[])].find(e=>e.textContent.includes('Cleanup required'));
          return !!n&&n.textContent===""" + json.dumps(target) + """
            &&c.checkVisibility({checkVisibilityCSS:true})
            &&!!w&&w.checkVisibility({checkVisibilityCSS:true})&&!w.closest('details');})""")
    before = len(fixture.actions())
    peers = fixture.adapter.active - {target}
    await activate(stop)
    await cdp.settle("document.getElementById('control-dialog').open")
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape",
                   windowsVirtualKeyCode=27)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape",
                   windowsVirtualKeyCode=27)
    await cdp.settle("!busy")
    results["retained_stop_cancel_zero_action_exact_focus"] = (
        len(fixture.actions()) == before and await cdp.evaluate(
            "document.activeElement===document.querySelector(" + json.dumps(stop) + ")"))
    await activate(stop)
    await cdp.settle("document.getElementById('control-dialog').open")
    await activate("#control-confirm")
    await cdp.settle("!busy")
    results["retained_stop_confirm_exactly_once_no_peer_scope_change"] = (
        len(fixture.actions()) == before + 1
        and fixture.actions()[-1]["service_id"] == target
        and fixture.adapter.active == peers)
    await cdp.evaluate("draft.dirty=false")
    await activate("#logout")
    await cdp.settle("document.getElementById('workspace').hidden")
    results["logout_clears_disclosure_and_library_state"] = await cdp.evaluate(
        "!document.querySelector('#services details')"
        " && !document.getElementById('library-tasks')?.open"
        " && !document.getElementById('profile-import').open")
    evidence = {"initial": initial, "normal_final": normal_final,
                "requests": json.loads(await cdp.evaluate("JSON.stringify(window.__compositionRequests)")),
                "trace": trace, "expected_ids": fixture.ids,
                "setup_and_task_adapter_calls": fixture.adapter.calls,
                "runtime_http_requests": fixture.requests,
                "configuration_sha256": hashlib.sha256(original_config).hexdigest(),
                "clipboard_scope": "Actual DOM handler/API-argument boundary; host clipboard never read/written"}
    (output / "composition.json").write_text(json.dumps({
        "results": results, "evidence": evidence, "count": COUNT, "baseline": BASELINE
    }, indent=2), encoding="utf-8")
    qualify_cases(results, baseline=BASELINE)
    return results, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    parser.add_argument("--count", type=int, choices=(1, 5, 25), default=1)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    COUNT, BASELINE = args.count, args.baseline
    print(asyncio.run(run(args, fixture_class=CompositionFixture, exercise_case=exercise)))
