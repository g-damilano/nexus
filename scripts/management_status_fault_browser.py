"""Candidate2-only affected timer/focus and failed-status-delivery proofs.

Use the frozen real HTTP/runtime-observer fixture and unchanged original guard.
No new production code, polling, active probe or permission model.
"""
import argparse
import asyncio
import json
from pathlib import Path
import sys


async def main(args):
    sys.path.insert(0, str(args.source.resolve()))
    from scripts.management_control_browser import capture, click
    from scripts.management_diagnostics_browser import run
    from scripts.management_status_workspace_browser import StatusFixture
    from scripts.management_ux_oracles import qualify_cases

    async def exercise(cdp, fixture, output):
        results, captures = {}, []

        async def check(name, expression):
            results[name] = await cdp.evaluate(expression) is True

        async def refresh():
            await click(cdp, "#refresh")
            await cdp.settle("!busy")

        protected = {p: p.read_bytes() for p in (
            fixture.state.config_path, fixture.state.identity_path, fixture.state.key_path)}
        await click(cdp, 'button[data-service-id="browser-service"]')
        await cdp.evaluate("""document.getElementById('port').value='19091';
          document.getElementById('port').dispatchEvent(new Event('input',{bubbles:true}));
          window.__faultDraft=draft;window.__faultBase=draft.base;
          window.__faultBefore=JSON.stringify([draft.values,[...draft.selected],draft.revision,draft.dirty]);
          window.__faultCalls=[];window.__faultFetch=fetch;
          window.fetch=async(url,options)=>{
            const row={path:url,method:options?.method||'GET'};window.__faultCalls.push(row);
            const response=await window.__faultFetch(url,options);row.status=response.status;
            if(url==='/api/status'&&window.__failStatusDelivery){
              row.delivered_status=500;return new Response('Synthetic status delivery failure',{status:500});}
            return response;};""")
        same = """draft===window.__faultDraft&&draft.base===window.__faultBase
          &&JSON.stringify([draft.values,[...draft.selected],draft.revision,draft.dirty])===window.__faultBefore"""
        await click(cdp, "#status-tab")
        await fixture.observe(200)
        await refresh()
        await check("fresh_bound_success_keeps_other_service_unknown",
            "document.getElementById('status-summary').textContent.includes('1 last request successful')"
            "&&document.getElementById('status-summary').textContent.includes('1 unknown')")
        if args.case == "expiry":
            captures += await capture(cdp, output, "before-timer-expiry")
            await cdp.evaluate("""(()=>{
              const details=document.querySelector('#status-services article details[data-status-details-key]');
              const summary=details.querySelector('summary');summary.click();summary.focus();
              summary.scrollIntoView({block:'center'});
              window.__timerKey=summary.dataset.statusKey;window.__timerDetails=details.dataset.statusDetailsKey;
              window.__timerScroll=scrollY;window.__timerCalls=window.__faultCalls.length;
              window.__timerHistory=JSON.stringify(statusProjection.services.map(s=>s.history));})()""")
            await cdp.call("Emulation.setVirtualTimePolicy", policy="advance", budget=61000)
            await cdp.settle("document.getElementById('status-summary').textContent.includes('2 unknown')")
            await check("timer_only_expiry_recomputes_aggregate_and_badges_without_network",
                "document.getElementById('status-summary').textContent.includes('0 last request successful')"
                "&&window.__faultCalls.length===window.__timerCalls"
                "&&[...document.querySelectorAll('#status-services [data-health-port]')].every(e=>e.textContent.includes('Availability unknown'))")
            await check("timer_preserves_exact_status_focus_and_open_disclosure",
                "document.activeElement.dataset.statusKey===window.__timerKey"
                "&&[...document.querySelectorAll('#status-services details[open]')].some(e=>e.dataset.statusDetailsKey===window.__timerDetails)")
            await check("timer_preserves_reading_position_and_discrete_history",
                "Math.abs(scrollY-window.__timerScroll)<=1"
                "&&JSON.stringify(statusProjection.services.map(s=>s.history))===window.__timerHistory")
        else:
            await cdp.evaluate("window.__failStatusDelivery=true")
            await refresh()
            await check("failed_status_delivery_never_reuses_prior_success",
                "statusProjection===null&&document.getElementById('status-summary').textContent.includes('unavailable')"
                "&&!document.getElementById('status-services').innerText.includes('Available · last observed request')"
                "&&document.getElementById('status-services').innerText.includes('Availability unknown')")
            await check("failed_status_delivery_preserves_exact_authorized_B_D", same)
            captures += await capture(cdp, output, "status-delivery-failed")
            await cdp.evaluate("window.__failStatusDelivery=false")
            await refresh()
            await check("explicit_fresh_status_recovery_uses_canonical_bound_projection",
                "document.getElementById('status-summary').textContent.includes('1 last request successful')"
                "&&document.getElementById('status-summary').textContent.includes('1 unknown')")
        await check("affected_task_preserves_same_service_B_D_base", same)
        calls = json.loads(await cdp.evaluate("JSON.stringify(window.__faultCalls)"))
        results["navigation_has_no_write_plan_action_or_additional_traffic"] = (
            all(row["method"] == "GET" for row in calls)
            and fixture.proxy.proxy_executor.execute_transaction.await_count == 1
            and not fixture.runtime._started)
        results["configuration_identity_key_bytes_unchanged"] = all(p.read_bytes() == raw for p, raw in protected.items())
        (output / "status-fault-task.json").write_text(json.dumps({
            "case": args.case, "results": results, "calls": calls,
            "scope": "Actual installed UI/HTTP/observer; synthetic trusted request result; no VPN",
        }, indent=2) + "\n", encoding="utf-8", newline="\n")
        qualify_cases(results)
        return results, captures

    return await run(args, fixture_class=StatusFixture, exercise_case=exercise)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--case", choices=("expiry", "partial"), required=True)
    print(asyncio.run(main(parser.parse_args())))
