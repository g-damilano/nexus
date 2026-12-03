"""Stage 00/01 installed-app counterexamples; synthetic loopback, never a VPN.

Uses the existing reviewed CDP/owned-process guard. Transport faults retain actual
earlier authenticated responses, not a replacement page or static interface.
"""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import time

from scripts.management_control_browser import capture, click
from scripts.management_diagnostics_browser import DiagnosticFixture, run
from scripts.management_ux_oracles import qualify_cases

BASELINE = False


async def exercise(cdp, fixture, output):
    results, captures, evidence = {}, [], {}
    started = time.perf_counter()
    trace = []
    original_configuration = fixture.state.config_path.read_bytes()
    await cdp.evaluate("""window.__uxMutationRequests=[];window.__uxBaseFetch=window.fetch;
      window.fetch=(url,options)=>{
        const method=options?.method||'GET';
        if(method!=='GET')window.__uxMutationRequests.push({path:url,method});
        return window.__uxBaseFetch(url,options);
      };""")

    async def refresh():
        trace.append({"event": "activate", "control": "#refresh"})
        await click(cdp, "#refresh")
        await cdp.settle("!busy")

    async def read():
        return json.loads(await cdp.evaluate("""JSON.stringify({
          services:document.getElementById('services').innerText,
          status:document.getElementById('status-services').innerText,
          focus:document.activeElement.id,
          controls:[...document.querySelectorAll('#services button')].map(e=>({
            name:e.innerText,disabled:e.disabled,title:e.title,
            describedby:e.getAttribute('aria-describedby')})),
          saveDisabled:document.getElementById('save').disabled,
          selected: draft ? [...draft.selected] : null
        })"""))

    # Preserve a genuine successful old-service HTTP snapshot, then reuse its port.
    await fixture.observe(200)
    await refresh()
    evidence["fresh"] = await read()
    results["S07_blockers_have_visible_accessible_reasons"] = await cdp.evaluate("""[...
      document.querySelectorAll('#services button[data-control-action]')]
      .filter(e=>e.disabled).every(e=>{
        const id=e.getAttribute('aria-describedby'),reason=id&&document.getElementById(id);
        return reason&&reason.getClientRects().length&&reason.textContent.trim();
      })""")
    captures += await capture(cdp, output, "ux-before-fresh")
    await cdp.evaluate("""(async()=>{window.__uxFetch=window.fetch;
      window.__uxOldStatus=await (await window.__uxFetch('/api/status',{
        headers:{'X-Nexus-Session':session,'X-Nexus-CSRF':csrf}})).text();
      window.fetch=(url,options)=>url==='/api/status'
        ? Promise.resolve(new Response(window.__uxOldStatus,{
          status:200,headers:{'Content-Type':'application/json'}}))
        : window.__uxFetch(url,options);})()""")
    fixture.document["services"]["19080"]["service_id"] = "replacement-service"
    fixture.document["services"]["19080"]["desired_revision"] = 2
    fixture.document["host"] = "127.0.0.2"
    fixture.write_configuration()
    await refresh()
    evidence["reused_port"] = await read()
    text = evidence["reused_port"]["services"]
    results["S02_reused_port_no_other_service_success"] = (
        "replacement-service" in text and "Available · last observed request" not in text)
    results["S02_reused_port_no_old_address"] = "http://127.0.0.1:19080" not in text
    results["S02_current_desired_address_preserved"] = (
        "http://127.0.0.2:19080" in text and "Configured address only" in text)
    captures += await capture(cdp, output, "ux-reused-port")

    # Same stable ID is insufficient after desired revision / generation drift.
    fixture.document["services"]["19080"]["service_id"] = "browser-service"
    fixture.write_configuration()
    await refresh()
    evidence["revision_mismatch"] = await read()
    results["S02_same_id_revision_mismatch_unknown"] = (
        "Available · last observed request" not in evidence["revision_mismatch"]["services"])
    fixture.document["services"]["19080"]["desired_revision"] = 1
    fixture.document["host"] = "127.0.0.1"
    fixture.write_configuration()
    await cdp.evaluate("""window.__uxAltered=JSON.parse(window.__uxOldStatus);
      window.__uxAltered.services[0].current_generation='synthetic-other-generation';
      window.fetch=(url,options)=>url==='/api/status'
        ? Promise.resolve(new Response(JSON.stringify(window.__uxAltered),{
          status:200,headers:{'Content-Type':'application/json'}}))
        : window.__uxFetch(url,options);""")
    await refresh()
    evidence["generation_mismatch"] = await read()
    results["S02_generation_mismatch_unknown"] = (
        "Available · last observed request" not in evidence["generation_mismatch"]["services"])
    await cdp.evaluate("""window.__uxAltered=JSON.parse(window.__uxOldStatus);
      window.__uxAltered.services[0].last_observation.before_restart=true;""")
    await refresh()
    evidence["historical_event"] = await read()
    results["S02_historical_event_not_current_health"] = (
        "Available · last observed request" not in evidence["historical_event"]["services"])
    fixture.document["host"] = "127.0.0.2"
    fixture.write_configuration()
    await cdp.evaluate("window.__uxAltered=JSON.parse(window.__uxOldStatus)")
    await refresh()
    evidence["configuration_revision_mismatch"] = await read()
    results["S02_configuration_revision_mismatch_unknown"] = (
        "Available · last observed request" not in evidence["configuration_revision_mismatch"]["services"])
    fixture.document["host"] = "127.0.0.1"
    fixture.write_configuration()

    # Return to initial service, preserve a dirty nonsecret draft, lose inventory.
    await cdp.evaluate("window.fetch=window.__uxFetch")
    fixture.document["services"]["19080"]["desired_revision"] = 1
    fixture.write_configuration()
    await refresh()
    await click(cdp, 'button[data-service-id="browser-service"]')
    trace.append({"event": "activate", "control": 'button[data-service-id="browser-service"]'})
    await cdp.evaluate("""const p=document.getElementById('port');p.value='19099';
      p.dispatchEvent(new Event('input',{bubbles:true}));
      window.fetch=(url,options)=>url==='/api/inventory'
        ? Promise.resolve(new Response('Synthetic inventory outage',{status:500}))
        : window.__uxFetch(url,options);""")
    trace.append({"event": "field_entry", "control": "#port", "value": "19099"})
    await refresh()
    evidence["inventory_outage"] = await read()
    results["S06_stale_inventory_save_fenced"] = evidence["inventory_outage"]["saveDisabled"]
    results["S06_exact_draft_preserved"] = (
        evidence["inventory_outage"]["selected"] == ["east:alpha"]
        and await cdp.evaluate("document.getElementById('port').value==='19099'"))
    results["S06_stale_new_selection_fenced"] = await cdp.evaluate("""[...document.querySelectorAll(
      '#endpoints input[type=checkbox]')].every(e=>e.disabled)""")
    captures += await capture(cdp, output, "ux-inventory-outage")
    await cdp.evaluate("window.fetch=window.__uxFetch")
    await refresh()
    results["S06_inventory_recovery_exact_draft"] = (
        await cdp.evaluate("!document.getElementById('save').disabled && draft.selected.size===1"))
    # A shortened actual backend freshness budget expires without a new fetch.
    await cdp.evaluate("""window.__uxAltered=JSON.parse(window.__uxOldStatus);
      window.__uxAltered.services[0].fresh_for_seconds=1;
      window.fetch=(url,options)=>url==='/api/status'
        ? Promise.resolve(new Response(JSON.stringify(window.__uxAltered),{
          status:200,headers:{'Content-Type':'application/json'}}))
        : window.__uxFetch(url,options);""")
    await refresh()
    await cdp.evaluate("document.querySelector('button[data-service-id=\"browser-service\"]').focus()")
    await cdp.settle("""document.getElementById('services').textContent
      .includes('Availability unknown')""")
    results["S01_expiry_without_refresh_unknown"] = True
    results["S07_expiry_preserves_configure_focus"] = await cdp.evaluate(
        "document.activeElement.dataset.serviceId==='browser-service'")
    evidence["expired"] = await read()
    # No action can be generated by refresh/navigation. Real server fixture records it.
    results["projection_tasks_zero_runtime_mutations"] = not fixture.actions()
    results["projection_tasks_zero_http_mutations"] = await cdp.evaluate(
        "window.__uxMutationRequests.length===0")
    results["projection_tasks_configuration_bytes_preserved"] = (
        fixture.state.config_path.read_bytes() == original_configuration)
    evidence["runtime_requests"] = fixture.requests
    evidence["mutation_requests"] = json.loads(await cdp.evaluate(
        "JSON.stringify(window.__uxMutationRequests)"))
    evidence["configuration_sha256_before"] = hashlib.sha256(original_configuration).hexdigest()
    evidence["configuration_sha256_after"] = hashlib.sha256(
        fixture.state.config_path.read_bytes()).hexdigest()
    evidence["configuration"] = fixture.document
    evidence["task_trace"] = {
        "events": trace, "focus_at_snapshots": {name: value["focus"] for name, value in evidence.items()
                                               if isinstance(value, dict) and "focus" in value},
        "scripted_activations": sum(item["event"] == "activate" for item in trace),
        "field_entries": sum(item["event"] == "field_entry" for item in trace),
        "mode_switches": 0,
        "elapsed_automated_seconds_including_captures": time.perf_counter() - started,
        "scroll_distance": "Not measured; screenshot capture resets scroll, not an operator trial",
        "human_decisions_cognitive_effort_time": "NOT_MEASURED; no human acceptance inferred",
    }
    evidence["synthetic_only"] = True
    (output / "counterexamples.json").write_text(json.dumps(
        {"results": results, "evidence": evidence}, indent=2), encoding="utf-8")
    qualify_cases(results, baseline=BASELINE)
    return results, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true",
                        help="Retain expected negative observations without qualifying them")
    args = parser.parse_args()
    BASELINE = args.baseline
    print(asyncio.run(run(args, fixture_class=DiagnosticFixture,
                         exercise_case=exercise)))
