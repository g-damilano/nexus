"""Stage04 paired installed endpoint tasks, real HTTP/DOM and synthetic profiles.

Unchanged owned-Chrome/numeric-loopback guard; no VPN or external traffic.
Inventory failure/unknown/duplicate response cases are explicit client-boundary
counterfactuals, not changes to server eligibility or a second picker.
"""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, click
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases
from scripts import management_workspace_browser as workspace


BASELINE = False
POPULATION = None
LONG_REGION = "Long-location-" + "label-" * 8


def exact_members(observed, expected):
    def valid(values):
        return (isinstance(values, list)
                and all(isinstance(v, str) and bool(v) for v in values)
                and len(set(values)) == len(values))
    return valid(observed) and valid(expected) and set(observed) == set(expected)


def save_proof(proof):
    return (isinstance(proof, dict)
            and all(proof.get(k) is True for k in (
                "exact_body", "current_revision", "persisted_members",
                "unrelated_preserved", "zero_runtime"))
            and type(proof.get("write_count")) is int and proof["write_count"] == 1
            and proof.get("status") == 200)


class EndpointFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        # Only the synthetic file just created by this fresh fixture is removed.
        (self.state.profiles_path / "east/alpha.ovpn").unlink()
        self.profile = (
            "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
            "<ca>\nSYNTHETIC CA\n</ca>\n")
        if POPULATION is None:
            for region, member in [("UK", "a"), ("UK", "b"), ("UK", "c"), ("DE", "d"), ("US", "e")]:
                self.add(region, member, blocked=region == "US")
        else:
            for i in range(POPULATION):
                self.add("UK" if POPULATION == 1 else LONG_REGION,
                         "a" if POPULATION == 1 else f"endpoint-{i:03}-" + "long-" * 8)
        self.document = {
            "host": "127.0.0.1", "port_map": {"19080": "UK"},
            "services": {"19080": {"service_id": "browser-service", "desired_revision": 1,
                                   "endpoint_ids": ["UK:a"]}},
            "endpoint_unrelated": "SYNTHETIC-PRESERVE",
        }
        if POPULATION == 72:
            self.document["port_map"]["19080"] = LONG_REGION
            self.document["services"]["19080"]["endpoint_ids"] = [
                f"{LONG_REGION}:endpoint-{i:03}-" + "long-" * 8 for i in range(POPULATION)]
        self.write_configuration()

    def add(self, region, member, *, blocked=False):
        folder = self.state.profiles_path / region
        folder.mkdir(exist_ok=True)
        (folder / (member + ".ovpn")).write_text(
            self.profile + ("up /synthetic/never-run\n" if blocked else ""),
            encoding="utf-8", newline="\n")


async def exercise(cdp, fixture, output):
    results, captures, evidence = {}, [], {}
    async def check(name, expression):
        results[name] = (await cdp.evaluate(expression)) is True

    async def key(value):
        keyname, code, number, text = (
            (" ", "Space", 32, " ") if value == "Space" else ("Enter", "Enter", 13, "\r"))
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key=keyname, code=code,
                       windowsVirtualKeyCode=number, text=text)
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key=keyname, code=code,
                       windowsVirtualKeyCode=number)

    async def activate(selector, *, checkbox=False):
        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('Task target unavailable');
          e.scrollIntoView({{block:'center'}});e.focus();}})()""")
        await key("Space" if checkbox else "Enter")

    def group(region):
        return f'input[data-selection-key="region:{region}"]'

    def member(endpoint):
        return f'input[data-selection-key="endpoint:{endpoint}"]'

    async def expand(region):
        selector = f'button[data-selection-key="expand:{region}"]'
        if await cdp.evaluate(f"!!document.querySelector({json.dumps(selector)})"):
            if await cdp.evaluate(
                    f"document.querySelector({json.dumps(selector)}).getAttribute('aria-expanded')==='false'"):
                await activate(selector)
        # A0 has no expansion affordance; its visible rows remain usable.

    async def selected():
        return json.loads(await cdp.evaluate("JSON.stringify(draft?[...draft.selected]:[])"))

    async def deselect_group(region):
        selector = group(region)
        # Native mixed -> checked -> unchecked. Do not mistake the first Space
        # (select the whole eligible set) for an explicit deselect operation.
        if not await cdp.evaluate(f"document.querySelector({json.dumps(selector)}).checked"):
            await activate(selector, checkbox=True)
        await activate(selector, checkbox=True)

    async def search(value):
        await cdp.evaluate(f"""(()=>{{const e=document.getElementById('endpoint-search');
          e.focus();e.value={json.dumps(value)};e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()""")

    async def refresh():
        await click(cdp, "#refresh")
        await cdp.settle("!busy")

    async def remove(endpoint):
        selector = f'button[data-selection-key="remove:{endpoint}"]'
        if await cdp.evaluate(f"!!document.querySelector({json.dumps(selector)})"):
            await activate(selector)
        else:
            # Preserve A0's actual existing removal capability, not a fake new button.
            await search("")
            await expand(endpoint.split(":", 1)[0])
            await activate(member(endpoint), checkbox=True)

    async def capture(name):
        previous = controls.VIEWPORTS
        controls.VIEWPORTS = ((320, 800), (360, 800), (768, 1024), (1440, 900))
        try:
            captures.extend(await controls.capture(cdp, output, name))
        finally:
            controls.VIEWPORTS = previous

    await cdp.evaluate("""window.__endpointCalls=[];window.__endpointFetch=window.fetch;
      window.fetch=async(url,options)=>{
        const row={path:url,method:options?.method||'GET'};
        if(url==='/api/services'&&row.method!=='GET')row.body=JSON.parse(options.body);
        window.__endpointCalls.push(row);
        const response=await window.__endpointFetch(url,options);row.status=response.status;return response;
      };""")
    before = fixture.state.config_path.read_bytes()
    await activate("#add-service")
    await cdp.evaluate("window.__endpointDraft=draft;window.__endpointBase=draft.base")
    await check("P05_empty_new_draft_has_no_automatic_selection", "draft.selected.size===0")
    if POPULATION is not None:
        await check("P05_population_empty_or_unselected_groups_collapsed", """(()=>{
          const n=document.querySelectorAll('#endpoints button[aria-expanded]');
          return """ + str(POPULATION == 0).lower() + """?n.length===0
            :n.length>0&&[...n].every(e=>e.getAttribute('aria-expanded')==='false');})()""")
        await check("P05_population_no_false_ready_or_verified", """![...document.querySelectorAll('#endpoints .nx-state')]
          .some(e=>/^Ready$|^Verified$/.test(e.textContent))""")
        if POPULATION:
            region = "UK" if POPULATION == 1 else LONG_REGION
            await activate(group(region), checkbox=True)
            results["P05_population_whole_location_exact_unique_count"] = (
                len(await selected()) == POPULATION and len(set(await selected())) == POPULATION)
            await expand(region)
            await check("P05_population_expansion_keeps_exact_members", "draft.selected.size===" + str(POPULATION))
        else:
            await check("P05_zero_inventory_save_blocked_and_import_reachable", """document.getElementById('save').disabled
              &&document.getElementById('editor-import').checkVisibility()
              &&document.getElementById('endpoints').textContent.includes('No VPN profiles')""")
        await capture(f"population-{POPULATION}")
        if POPULATION == 1:
            revision = await cdp.evaluate("draft.revision")
            await cdp.evaluate("""for(const [id,value] of [['service-id','endpoint-single'],['port','19128']]){
              const e=document.getElementById(id);e.value=value;e.dispatchEvent(new Event('input',{bubbles:true}));}""")
            await activate("#save")
            await cdp.settle("!busy")
            writes = json.loads(await cdp.evaluate(
                "JSON.stringify(window.__endpointCalls.filter(r=>r.method!=='GET'))"))
            saved = json.loads(fixture.state.config_path.read_text(encoding="utf-8"))
            results["P05_single_endpoint_actual_exact_save_without_activation"] = (
                len(writes) == 1 and writes[0] == {
                    "path": "/api/services", "method": "POST", "status": 200, "body": {
                        "service_id": "endpoint-single", "port": 19128, "region": "*",
                        "expected_revision": revision, "endpoint_ids": ["UK:a"]}}
                and saved["services"]["19128"]["endpoint_ids"] == ["UK:a"]
                and saved["services"]["19080"] == fixture.document["services"]["19080"])
        elif POPULATION == 72:
            await cdp.evaluate("window.confirm=()=>true")
            await activate("#cancel-edit")
            await activate('button[data-service-id="browser-service"]')
            await check("P05_saved_large_selected_group_defaults_collapsed_without_lost_IDs", """(()=>{
              const b=document.querySelector('#endpoints button[aria-expanded]');
              const g=document.querySelector('#endpoints input[data-selection-key^="region:"]');
              return !!b&&b.getAttribute('aria-expanded')==='false'&&!!g&&g.checked&&!g.indeterminate
                &&draft.selected.size===72&&Object.isFrozen(draft.base.endpoint_ids);})()""")
            await capture("population-72-saved-selection")
    else:
        await check("P01_unselected_groups_have_separate_collapsed_disclosures", """(()=>{
          const b=[...document.querySelectorAll('#endpoints button[aria-expanded]')];
          return b.length===3&&b.every(e=>e.getAttribute('aria-expanded')==='false'
            &&!e.closest('label')&&document.getElementById(e.getAttribute('aria-controls'))?.hidden);})()""")
        await search("UK:a")
        await activate(group("UK"), checkbox=True)
        results["P01_filtered_whole_location_selects_exact_abc"] = exact_members(
            await selected(), ["UK:a", "UK:b", "UK:c"])
        await check("P01_scope_and_match_counts_explicit", """(()=>{
          const e=document.querySelector('input[data-selection-key="region:UK"]').closest('section');
          return /entire location/i.test(e.textContent)&&e.textContent.includes('3')
            &&/1 search match/i.test(e.textContent);})()""")
        await search("")
        await expand("UK")
        await activate(member("UK:b"), checkbox=True)
        results["P01_deselect_b_exact_ac"] = exact_members(await selected(), ["UK:a", "UK:c"])
        await check("P01_group_native_indeterminate", """(()=>{
          const e=document.querySelector('input[data-selection-key="region:UK"]');
          return !e.checked&&e.indeterminate;})()""")
        tree = await cdp.call("DOM.getDocument")
        node = await cdp.call("DOM.querySelector", nodeId=tree["root"]["nodeId"], selector=group("UK"))
        dom = await cdp.call("DOM.describeNode", nodeId=node["nodeId"])
        ax = await cdp.call("Accessibility.getFullAXTree")
        axnode = next((n for n in ax["nodes"] if
                       n.get("backendDOMNodeId") == dom["node"]["backendNodeId"]), {})
        results["P01_actual_AX_announces_mixed_checkbox"] = any(
            p.get("name") == "checked" and p.get("value", {}).get("value") == "mixed"
            for p in axnode.get("properties", []))
        await expand("DE")
        await activate(member("DE:d"), checkbox=True)
        results["P01_add_d_exact_acd"] = exact_members(await selected(), ["UK:a", "UK:c", "DE:d"])
        fixture.add("UK", "f")
        await refresh()
        results["P02_new_f_refresh_does_not_widen"] = exact_members(
            await selected(), ["UK:a", "UK:c", "DE:d"])
        await check("P02_group_focus_and_expansion_survive_refresh", """document.activeElement.dataset.selectionKey===
          'endpoint:DE:d'&&document.querySelector('[data-selection-key="expand:UK"]')?.getAttribute('aria-expanded')==='true'""")
        (fixture.state.profiles_path / "UK/c.ovpn").unlink()
        await refresh()
        await search("US")
        results["P02_removed_c_retained_exactly"] = exact_members(
            await selected(), ["UK:a", "UK:c", "DE:d"])
        await check("P02_selected_problem_outside_search_and_disclosure", """(()=>{
          const e=document.getElementById('selection-problems')||[...document.querySelectorAll('#endpoints section')]
            .find(e=>e.textContent.includes('Missing saved members'));
          const b=document.querySelector('[data-selection-key="remove:UK:c"]')
            ||document.querySelector('[data-selection-key="endpoint:UK:c"]');
          return !!e&&e.checkVisibility()&&e.textContent.includes('UK:c')&&!!b&&b.checkVisibility()
            &&!b.closest('details');})()""")
        await capture("missing-selected")
        await search("")
        await deselect_group("UK")
        results["P02_group_deselect_removes_only_current_eligible"] = exact_members(
            await selected(), ["UK:c", "DE:d"])
        await expand("UK")
        await activate(member("UK:a"), checkbox=True)
        await search("US")
        await remove("UK:c")
        results["P04_explicit_remove_c_exact_ad"] = exact_members(await selected(), ["UK:a", "DE:d"])
        await check("P03_all_blocked_group_not_selectable", """(()=>{
          const e=document.querySelector('input[data-selection-key="region:US"]');
          return !!e&&e.disabled&&!e.checked&&!e.indeterminate;})()""")
        await check("P03_static_members_never_claim_live_ready", """!document.getElementById('editor').textContent.includes('Verified')
          &&document.getElementById('save-review').textContent.includes('no runtime apply or verification')""")
        await cdp.evaluate("""for(const [id,value] of [['service-id','endpoint-mixed'],['port','19091']]){
          const e=document.getElementById(id);e.value=value;e.dispatchEvent(new Event('input',{bubbles:true}));}""")
        await activate("details:has(#selection-review) > summary", checkbox=True)
        await check("P04_exact_hidden_search_selection_review_reachable", """(()=>{
          const e=document.getElementById('selection-review');return e.checkVisibility()
            &&e.children.length===2&&e.textContent.includes('UK:a')&&e.textContent.includes('DE:d')
            &&!e.textContent.includes('UK:c')&&!e.textContent.includes('UK:f');})()""")
        expected_revision = await cdp.evaluate("draft.revision")
        sent_members = await selected()
        calls_from = await cdp.evaluate("window.__endpointCalls.length")
        await activate("#save")
        await cdp.settle("!busy")
        writes = json.loads(await cdp.evaluate(
            f"JSON.stringify(window.__endpointCalls.slice({calls_from}).filter(r=>r.method!=='GET'))"))
        saved = json.loads(fixture.state.config_path.read_text(encoding="utf-8"))
        evidence["create_writes"] = writes
        proof = {
            "exact_body": len(writes) == 1 and writes[0].get("path") == "/api/services"
            and writes[0].get("method") == "POST" and writes[0].get("body") == {
                "service_id": "endpoint-mixed", "port": 19091, "endpoint_ids": sent_members,
                "expected_revision": expected_revision, "region": "*"},
            "current_revision": isinstance(expected_revision, str) and bool(expected_revision),
            "persisted_members": exact_members(saved["services"].get("19091", {}).get("endpoint_ids"),
                                               ["UK:a", "DE:d"]),
            "unrelated_preserved": (saved.get("endpoint_unrelated") == "SYNTHETIC-PRESERVE"
                                    and saved["services"]["19080"] == fixture.document["services"]["19080"]),
            "zero_runtime": not fixture.requests and not fixture.adapter.calls,
            "write_count": len(writes), "status": writes[0].get("status") if writes else None,
        }
        results["P04_actual_POST_exact_revision_members_and_persisted_bytes"] = save_proof(proof)
        evidence["save_proof"] = proof
        await activate('button[data-service-id="endpoint-mixed"]')
        await cdp.evaluate("""document.getElementById('port').value='19092';
          document.getElementById('port').dispatchEvent(new Event('input',{bubbles:true}));""")
        put_revision = await cdp.evaluate("draft.revision")
        put_members = await selected()
        put_from = await cdp.evaluate("window.__endpointCalls.length")
        await activate("#save")
        await cdp.settle("!busy")
        puts = json.loads(await cdp.evaluate(
            f"JSON.stringify(window.__endpointCalls.slice({put_from}).filter(r=>r.method!=='GET'))"))
        saved = json.loads(fixture.state.config_path.read_text(encoding="utf-8"))
        results["P04_actual_PUT_keeps_exact_ad_new_CAS"] = (
            len(puts) == 1 and puts[0].get("status") == 200 and puts[0].get("method") == "PUT"
            and puts[0].get("body") == {"service_id": "endpoint-mixed", "port": 19092,
                "endpoint_ids": put_members, "expected_revision": put_revision, "region": "*"}
            and exact_members(put_members, ["UK:a", "DE:d"])
            and put_revision != expected_revision
            and saved["services"]["19080"] == fixture.document["services"]["19080"]
            and exact_members(saved["services"].get("19092", {}).get("endpoint_ids"), ["UK:a", "DE:d"]))
        evidence["edit_writes"] = puts
        # Actual independent HTTP authority: forged blocked members and stale CAS.
        rejected_before = fixture.state.config_path.read_bytes()
        rejection = json.loads(await cdp.evaluate("""(async()=>{
          const c=await api('/api/configuration'),out=[];
          for(const [revision,members] of [[c.revision,['US:e']],['not-current',['UK:a']]]){
            const r=await fetch('/api/services',{method:'PUT',headers:{'Content-Type':'application/json',
              'X-Nexus-Session':session,'X-Nexus-CSRF':csrf},body:JSON.stringify({
                service_id:'endpoint-mixed',port:19092,region:'*',endpoint_ids:members,expected_revision:revision})});
            out.push(r.status);
          }return JSON.stringify(out);})()"""))
        results["P04_server_independently_rejects_blocked_and_stale"] = (
            rejection == [400, 409] and fixture.state.config_path.read_bytes() == rejected_before)
        # Existing/legacy blocked selection remains visible outside a filter.
        saved["services"]["19080"]["endpoint_ids"] = ["UK:a", "DE:d", "US:e"]
        saved["port_map"]["19080"] = "*"
        fixture.state.config_path.write_text(json.dumps(saved), encoding="utf-8")
        await refresh()
        await activate('button[data-service-id="browser-service"]')
        await search("UK:a")
        await check("P02_selected_blocked_always_visible_and_explicitly_removable", """(()=>{
          const e=document.querySelector('button[data-selection-key="remove:US:e"]');
          return !!e&&e.checkVisibility()&&document.getElementById('selection-problems').textContent.includes('US:e')
            &&document.getElementById('save').disabled;})()""")
        blocked_config = fixture.state.config_path.read_bytes()
        blocked_calls = await cdp.evaluate("window.__endpointCalls.length")
        await cdp.evaluate("window.__blockedBase=draft.base")
        await remove("US:e")
        results["P02_blocked_removal_changes_only_exact_draft"] = (
            exact_members(await selected(), ["UK:a", "DE:d"])
            and fixture.state.config_path.read_bytes() == blocked_config
            and await cdp.evaluate(
                f"window.__endpointCalls.length==={blocked_calls}"
                "&&draft.base===window.__blockedBase&&draft.service.service_id==='browser-service'"
                "&&document.getElementById('port').value==='19080'"))
        await check("P02_immutable_base_preserved_after_explicit_removal", """Object.isFrozen(draft.base)
          &&JSON.stringify(draft.base.endpoint_ids)==='["UK:a","DE:d","US:e"]'""")
        fixture.add("DE", "a")
        fixture.add("UK", "mIxEd")
        await refresh()
        await search("a")
        await check("P05_same_basename_different_locations_keep_distinct_IDs", """(()=>{
          const ids=[...document.querySelectorAll('#endpoints input[data-selection-key^="endpoint:"]')]
            .filter(e=>e.checkVisibility()).map(e=>e.dataset.selectionKey);
          return ids.includes('endpoint:UK:a')&&ids.includes('endpoint:DE:a');})()""")
        await activate(member("DE:a"), checkbox=True)
        results["P05_same_basename_selects_exact_second_ID_only"] = exact_members(
            await selected(), ["UK:a", "DE:d", "DE:a"])
        await activate(member("DE:a"), checkbox=True)
        await search("mixed")
        await activate(member("UK:mIxEd"), checkbox=True)
        await check("P05_search_case_does_not_rewrite_selected_ID", """draft.selected.has('UK:mIxEd')
          &&!draft.selected.has('UK:mixed')""")
        await activate(member("UK:mIxEd"), checkbox=True)
        results["P05_individual_toggles_deduplicate_without_widening"] = exact_members(
            await selected(), ["UK:a", "DE:d"])
        # Counterfactual unknown public status, not a server eligibility rewrite.
        await cdp.evaluate("""window.__endpointKnownFetch=window.fetch;
          window.fetch=async(url,options)=>{
            const response=await window.__endpointKnownFetch(url,options);
            if(url!=='/api/inventory')return response;
            const value=await response.json();
            for(const row of value.endpoints)if(row.endpoint_id==='US:e')row.status='unchecked';
            return new Response(JSON.stringify(value),{status:200,headers:{'Content-Type':'application/json'}});
          };""")
        await refresh()
        await search("US")
        await check("P03_unknown_eligibility_unselectable_not_ready", """(()=>{
          const e=document.querySelector('input[data-selection-key="endpoint:US:e"]');
          const g=document.querySelector('input[data-selection-key="region:US"]');
          return !!e&&e.disabled&&!e.checked&&!!g&&g.disabled
            &&!/\\bReady\\b|\\bVerified\\b/.test(e.closest('label').textContent);})()""")
        await cdp.evaluate("document.querySelector('input[data-selection-key=\"endpoint:US:e\"]').click()")
        results["P03_disabled_unknown_cannot_add_members"] = exact_members(
            await selected(), ["UK:a", "DE:d"])
        await cdp.evaluate("window.fetch=window.__endpointKnownFetch")
        await refresh()
        # Read failure is explicit and traced before rejection.
        await cdp.evaluate("""window.__endpointGoodFetch=window.fetch;
          window.fetch=(url,options)=>{
            if(url==='/api/inventory'){
              window.__endpointCalls.push({path:url,method:options?.method||'GET',synthetic_rejected:true});
              return Promise.reject(new TypeError('Synthetic inventory read failure'));
            }return window.__endpointGoodFetch(url,options);};""")
        await refresh()
        results["P06_stale_refresh_preserves_exact_draft"] = exact_members(await selected(), ["UK:a", "DE:d"])
        await check("P06_stale_selection_and_save_fenced", """!accountInventoryFresh
          &&document.getElementById('save').disabled
          &&[...document.querySelectorAll('#endpoints input')].every(e=>e.disabled)""")
        await check("P06_stale_profile_evidence_explicit_in_picker", """(()=>{
          const e=document.getElementById('selection-evidence')||document.getElementById('save-blocker');return !!e&&e.checkVisibility()
            &&/stale|unavailable/i.test(e.textContent);})()""")
        await cdp.evaluate("window.fetch=window.__endpointGoodFetch")
        await refresh()
        await check("P06_fresh_recovery_restores_exact_members_not_autoadded", """accountInventoryFresh
          &&draft.selected.size===2&&draft.selected.has('UK:a')&&draft.selected.has('DE:d')
          &&!document.getElementById('save').disabled""")
        await capture("recovered-picker")
    results["all_tasks_no_runtime_plans_or_actions"] = not fixture.requests and not fixture.adapter.calls
    results["P05_viewports_named44px_targets_no_overflow"] = all(
        not c["pageOverflow"] and not c["smallTargets"] and not c["unnamedControls"] for c in captures)
    if POPULATION is not None and POPULATION != 1:
        results["P05_population_selection_no_configuration_write"] = before == fixture.state.config_path.read_bytes()
    evidence.update(
        calls=json.loads(await cdp.evaluate("JSON.stringify(window.__endpointCalls)")),
        runtime_requests=fixture.requests, selected=await selected(),
        initial_config_sha256=hashlib.sha256(before).hexdigest(),
        final_services=json.loads(fixture.state.config_path.read_text(encoding="utf-8"))["services"])
    (output / "endpoint-workspace.json").write_text(json.dumps({
        "baseline": BASELINE, "population": POPULATION, "results": results, "evidence": evidence
    }, indent=2), encoding="utf-8", newline="\n")
    qualify_cases(results, baseline=BASELINE)
    return results, captures


async def cleanup_exercise(cdp, fixture, output):
    snap = fixture.control.snapshot()
    await fixture.control.act(service_id="browser-service", action="start",
        expected_configuration_revision=snap["configuration_revision"],
        expected_control_revision=snap["control_revision"])
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    await click(cdp, "#add-service")
    await click(cdp, 'input[data-selection-key="region:UK"]')
    await cdp.evaluate("""document.getElementById('port').value='19126';
      document.getElementById('port').dispatchEvent(new Event('input',{bubbles:true}));
      window.__cleanupDraft=draft;window.__cleanupBase=draft.base;
      window.__cleanupBefore=JSON.stringify({id:document.getElementById('service-id').value,
        port:document.getElementById('port').value,members:[...draft.selected],revision:draft.revision});
      window.__cleanupCalls=[];window.__cleanupFetch=window.fetch;
      window.fetch=async(url,options)=>{
        const row={path:url,method:options?.method||'GET'};window.__cleanupCalls.push(row);
        const response=['/api/inventory','/api/status'].includes(url)
          ?new Response('Synthetic independent read failure',{status:500})
          :await window.__cleanupFetch(url,options);
        row.status=response.status;return response;
      };""")
    before = fixture.state.config_path.read_bytes()
    fixture.fail_configuration = True
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    await click(cdp, "#editor-back")
    stop = '[data-control-service-id="browser-service"][data-control-action="stop"]'
    visible = await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(stop)});
      return !!e&&e.checkVisibility()&&!e.disabled&&!e.closest('details');}})()""")
    await click(cdp, stop)
    await cdp.settle("document.getElementById('control-dialog').open")
    await click(cdp, "#control-cancel")
    await cdp.settle("!busy")
    focus = await cdp.evaluate("document.activeElement===document.querySelector(" + json.dumps(stop) + ")")
    await click(cdp, "#resume-edit")
    retained = await cdp.evaluate("""draft===window.__cleanupDraft&&draft.base===window.__cleanupBase
      &&JSON.stringify({id:document.getElementById('service-id').value,
        port:document.getElementById('port').value,members:[...draft.selected],revision:draft.revision})
          ===window.__cleanupBefore&&document.getElementById('editor').checkVisibility()
      &&document.getElementById('save').disabled""")
    results = {
        "P06_fresh_retained_Stop_visible_under_independent_read_failures": visible,
        "P06_Stop_review_cancel_zero_action_exact_focus": (
            not fixture.actions() and focus and len(fixture.requests) == 1),
        "P06_resume_same_draft_base_fields_membership_with_save_fenced": retained,
        "P06_navigation_did_not_write_configuration": before == fixture.state.config_path.read_bytes(),
        "P06_no_adapter_action_beyond_explicit_synthetic_setup_start": fixture.adapter.calls == [
            {"action": "start", "service_id": "browser-service"}],
    }
    (output / "endpoint-cleanup.json").write_text(json.dumps({
        "baseline": BASELINE, "results": results, "runtime_requests": fixture.requests,
        "calls": json.loads(await cdp.evaluate("JSON.stringify(window.__cleanupCalls)")),
        "limits": "Start is explicit synthetic fixture setup; actual HTTP Stop plan cancelled, no VPN"
    }, indent=2), encoding="utf-8", newline="\n")
    qualify_cases(results, baseline=BASELINE)
    return results, []


class EndpointLayoutReplay(workspace.VisibleWorkspaceReplay):
    """Visible disclosure navigation only, following an actual old-layout failure."""
    async def evaluate(self, expression):
        if (getattr(self, "legacy_submit_navigation", True) is False
                and "service-form" in expression and ".requestSubmit()" in expression):
            # The stage03 task intentionally submits a hidden form as a negative.
            # Never turn that negative into a visible positive Save operation.
            return await self.cdp.evaluate(expression)
        return await super().evaluate(expression)

    async def prepare(self, selector):
        inside = await self.cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          return !!e&&!!e.closest('#endpoints')&&!e.checkVisibility();}})()""")
        if inside:
            await super().prepare("#editor-title")
            toggle = await self.cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
              return e?.closest('section')?.querySelector('button[aria-expanded="false"]')?.dataset.selectionKey;}})()""")
            if toggle:
                before = await self.cdp.evaluate("""window.__endpointReplayDraft=draft;
                  window.__endpointReplayBase=draft.base;
                  JSON.stringify({members:[...draft.selected],revision:draft.revision,dirty:draft.dirty,
                    id:document.getElementById('service-id').value,port:document.getElementById('port').value});""")
                await self.navigate(f'button[data-selection-key={json.dumps(toggle)}]')
                same = await self.cdp.evaluate("""draft===window.__endpointReplayDraft&&draft.base===window.__endpointReplayBase""")
                after = await self.cdp.evaluate("""JSON.stringify({members:[...draft.selected],
                  revision:draft.revision,dirty:draft.dirty,id:document.getElementById('service-id').value,
                  port:document.getElementById('port').value})""")
                await self.cdp.evaluate("delete window.__endpointReplayDraft;delete window.__endpointReplayBase")
                assert same and before == after, "Expanding a group changed the draft"
                self.adaptations.append({"expanded_actual_group": toggle, "same_draft_base_and_fields": True})
        await super().prepare(selector)


async def workspace_exercise(cdp, fixture, output):
    adapter = EndpointLayoutReplay(cdp, fixture)
    adapter.legacy_submit_navigation = False
    try:
        return await workspace.exercise(adapter, fixture, output)
    finally:
        (output / "endpoint-layout-adaptations.json").write_text(json.dumps({
            "adaptations": adapter.adaptations,
            "scope": "Original stage03 assertions untouched; visible Expand only; no configuration/runtime/draft change"
        }, indent=2), encoding="utf-8", newline="\n")


async def compatible(args):
    # In-memory runner composition; no prior source/assertion file is edited.
    workspace.VisibleWorkspaceReplay = EndpointLayoutReplay
    return await workspace.compatibility(args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--population", type=int, choices=(0, 1, 72))
    parser.add_argument("--cleanup", action="store_true")
    parser.add_argument("--workspace-compatibility", action="store_true")
    parser.add_argument("--compatibility", choices=("projection", "action", "empty", "stage01-review",
        "narrow", "diagnostics", "history", "history-repair", "archives", "control",
        "composition", "accounts", "onboarding"))
    parser.add_argument("--compatibility-auth-policy", action="store_true")
    parser.add_argument("--count", type=int, choices=(1, 5, 25), default=1)
    args = parser.parse_args()
    BASELINE, POPULATION = args.baseline, args.population
    print(asyncio.run(compatible(args) if args.compatibility else run(
        args, fixture_class=workspace.WorkspaceFixture if args.workspace_compatibility else EndpointFixture,
        exercise_case=workspace_exercise if args.workspace_compatibility else
        cleanup_exercise if args.cleanup else exercise)))
