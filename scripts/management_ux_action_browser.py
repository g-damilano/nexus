"""Stage-01 action counterexamples on the actual installed control application."""
import argparse
import asyncio
import json
from pathlib import Path

from scripts.management_control_browser import Fixture, capture, click, exercise as existing_controls
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases

BASELINE = False


async def exercise(cdp, fixture, output):
    results = await existing_controls(cdp, fixture)
    captures = []

    async def refresh():
        await click(cdp, "#refresh")
        await cdp.settle("!busy")

    def selector(action):
        return f'button[data-control-service-id="browser-service"][data-control-action="{action}"]'

    results["S01_confirmed_stopped_summary"] = await cdp.evaluate(
        "document.getElementById('services').textContent.includes('Stopped · availability unknown')")
    record = fixture.control._records["browser-service"]
    previous_phase = record.phase
    record.phase = "starting"  # Synthetic operation progress, not a started VPN.
    await refresh()
    results["S01_pending_comes_from_operation_evidence"] = await cdp.evaluate("""document
      .getElementById('services').textContent.includes('Operation pending — starting')
      &&[...document.querySelectorAll('button[data-control-action]')].every(e=>e.disabled)""")
    record.phase = previous_phase
    fixture.document["port_map"]["19081"] = "east"
    fixture.document["services"]["19081"] = {
        "service_id": "saved-only", "desired_revision": 1, "endpoint_ids": ["east:alpha"]}
    fixture.write_configuration()
    await refresh()
    results["S01_saved_only_not_applied_summary"] = await cdp.evaluate("""[...
      document.querySelectorAll('#services article')].some(e=>e.textContent.includes('saved-only')
      &&e.textContent.includes('Settings saved — not applied')
      &&e.textContent.includes('Availability unknown'))""")
    # Configured address must remain available even before the first request;
    # this independently guards against over-conservative capability removal.
    results["S01_saved_only_bound_configured_address_preserved"] = await cdp.evaluate("""[...
      document.querySelectorAll('#services article')].some(e=>e.textContent.includes('saved-only')
      &&e.textContent.includes('http://127.0.0.1:19081')
      &&e.textContent.includes('Configured address only'))""")
    captures += await capture(cdp, output, "ux-saved-only-stopped")
    del fixture.document["port_map"]["19081"]
    del fixture.document["services"]["19081"]
    fixture.write_configuration()
    await refresh()

    # Start is still planned by the actual server. A mismatching successful plan
    # response must not reach the action endpoint, including mismatched targets.
    fixture.document["services"]["19080"]["desired_revision"] = 3
    fixture.write_configuration()
    await refresh()
    for field in ("target", "service_id", "action", "control_revision"):
        before = len(fixture.actions())
        await cdp.evaluate("""window.__uxActionFetch=window.fetch;
          window.fetch=async(url,options)=>{
            const response=await window.__uxActionFetch(url,options);
            if(url!=='/api/service-control/plan')return response;
            const plan=await response.json();
            if(plan.allowed!==true)throw Error('Expected real allowed fixture plan');
            const field=""" + json.dumps(field) + """;
            if(field==='target')plan.target.service_id='wrong-service';
            else if(field==='control_revision')plan.control_revision+=1;
            else plan[field]='wrong-value';
            return new Response(JSON.stringify(plan),{status:200,
              headers:{'Content-Type':'application/json'}});
          };""")
        await click(cdp, selector("start"))
        await cdp.settle("!busy")
        assert len(fixture.actions()) == before
        assert "no action was sent" in (await cdp.evaluate(
            "document.getElementById('message').textContent")).lower()
        await cdp.evaluate("window.fetch=window.__uxActionFetch")
        await refresh()
        results["S03_mismatching_plan_" + field + "_no_action"] = True

    # Lose transport after a genuine successful server action, not merely an
    # HTTP error. Neither refresh nor reauthorization may replay that mutation.
    before = len(fixture.actions())
    await cdp.evaluate("""window.__uxActionFetch=window.fetch;
      window.fetch=async(url,options)=>{
        const response=await window.__uxActionFetch(url,options);
        if(url==='/api/service-control/action')throw new TypeError('Synthetic lost transport');
        return response;
      };""")
    await click(cdp, selector("start"))
    await cdp.settle("!busy")
    assert fixture.adapter.active == {"browser-service"}
    assert "uncertain" in await cdp.evaluate("document.getElementById('message').textContent")
    assert len(fixture.actions()) == before + 1
    await cdp.evaluate("window.fetch=window.__uxActionFetch")
    await refresh()
    assert len(fixture.actions()) == before + 1
    results["S05_transport_lost_after_real_mutation_no_replay"] = True

    # Impact authorization has context validity, not an invented wall-clock TTL.
    # Recompute the real server token against changed peers during review.
    await click(cdp, selector("stop"))
    await cdp.settle("document.getElementById('control-dialog').open")
    prior_dependents = fixture.adapter.routing_dependents
    fixture.adapter.routing_dependents = lambda service_id: ("synthetic-changed-peer",)
    calls = len(fixture.adapter.calls)
    await click(cdp, "#control-confirm")
    await cdp.settle("!busy")
    assert fixture.actions()[-1]["status"] == 409
    assert len(fixture.adapter.calls) == calls and fixture.adapter.active == {"browser-service"}
    fixture.adapter.routing_dependents = prior_dependents
    await refresh()
    results["S03_impact_token_context_invalidation_no_execution"] = True

    # Actual retained authority survives independent desired/inventory/status loss.
    record.phase = "cleanup_failed"
    fixture.fail_configuration = True
    await cdp.evaluate("""window.__uxActionFetch=window.fetch;
      window.fetch=(url,options)=>['/api/status','/api/inventory'].includes(url)
        ? Promise.resolve(new Response('Synthetic read failure',{status:500}))
        : window.__uxActionFetch(url,options);""")
    await refresh()
    before = len(fixture.actions())
    assert await cdp.evaluate(f"""!document.querySelector({json.dumps(selector('stop'))}).disabled
      &&document.querySelector({json.dumps(selector('start'))}).disabled
      &&document.querySelector({json.dumps(selector('reconnect'))}).disabled""")
    results["S01_cleanup_summary_explicit"] = await cdp.evaluate("""document
      .getElementById('services').textContent.includes('Cleanup required — review retained Stop')""")
    captures += await capture(cdp, output, "ux-retained-cleanup-read-failures")
    await click(cdp, selector("stop"))
    await cdp.settle("document.getElementById('control-dialog').open")
    await click(cdp, "#control-cancel")
    await cdp.settle("!busy")
    assert len(fixture.actions()) == before
    assert await cdp.evaluate("document.activeElement.dataset.controlAction==='stop'")
    await click(cdp, selector("stop"))
    await cdp.settle("document.getElementById('control-dialog').open")
    await click(cdp, "#control-confirm")
    await cdp.settle("!busy")
    assert len(fixture.actions()) == before + 1 and not fixture.adapter.active
    results["S04_S06_independent_read_failures_retained_stop"] = True
    results["S07_keyboard_cancel_retained_stop_focus"] = True
    fixture.fail_configuration = False
    await cdp.evaluate("window.fetch=window.__uxActionFetch")
    await refresh()
    (output / "action-counterexamples.json").write_text(json.dumps({
        "results": results, "requests": fixture.requests,
        "adapter_calls": fixture.adapter.calls,
        "synthetic_only": True}, indent=2), encoding="utf-8")
    qualify_cases(results, baseline=BASELINE)
    return results, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    BASELINE = args.baseline
    print(asyncio.run(run(args, fixture_class=Fixture, exercise_case=exercise)))
