"""Stage07 actual installed status/recovery tasks; synthetic traffic, no VPN.

Reuse unchanged owned-Chrome/numeric-loopback guards and canonical observers.
Baseline records missing presentation capabilities, not backend failures.
"""
import argparse
import asyncio
import json
from pathlib import Path

from scripts.management_control_browser import capture, click
from scripts.management_diagnostics_browser import run
from scripts.management_history_recovery_browser import RecoveryFixture, upload
from scripts.management_ux_oracles import qualify_cases

BASELINE = False
CASE = "status"


class StatusFixture(RecoveryFixture):
    def __init__(self, directory):
        super().__init__(directory)
        self.document["port_map"]["19081"] = "east"
        self.document["services"]["19081"] = {
            "service_id": "unobserved-service", "desired_revision": 1,
            "endpoint_ids": ["east:alpha"],
        }
        self.document["stage07_unrelated"] = "SYNTHETIC-PRESERVE"
        self.write_configuration()


async def exercise(cdp, fixture, output):
    results, captures = {}, []

    async def check(name, expression):
        results[name] = await cdp.evaluate(expression) is True

    async def activate(selector):
        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('Visible status task unavailable');
          e.scrollIntoView({{block:'center'}});e.focus();}})()""")
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13, text="\r")
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13)
        await cdp.settle("!busy||document.getElementById('history-dialog').open||document.getElementById('archive-dialog').open")

    async def refresh():
        await activate("#refresh")

    await cdp.evaluate("""window.__statusCalls=[];window.__statusFetch=fetch;
      window.fetch=async(url,options)=>{
        const row={path:url,method:options?.method||'GET'};window.__statusCalls.push(row);
        const response=await window.__statusFetch(url,options);row.status=response.status;return response;};""")
    protected = {p: p.read_bytes() for p in (
        fixture.state.config_path, fixture.state.key_path, fixture.state.identity_path)}
    await activate('button[data-service-id="browser-service"]')
    await cdp.evaluate("""document.getElementById('port').value='19091';
      document.getElementById('port').dispatchEvent(new Event('input',{bubbles:true}));
      window.__statusDraft=draft;window.__statusBase=draft.base;
      window.__statusBefore=JSON.stringify([draft.values,[...draft.selected],draft.revision,draft.dirty]);""")
    same = """draft===window.__statusDraft&&draft.base===window.__statusBase
      &&JSON.stringify([draft.values,[...draft.selected],draft.revision,draft.dirty])===window.__statusBefore"""
    await activate("#status-tab")
    await check("no_observations_means_unknown_not_stopped_or_healthy",
        "document.getElementById('status-services').textContent.includes('Availability unknown')"
        "&&document.getElementById('status-services').textContent.includes('History unavailable')")
    await fixture.observe(503)
    await refresh()
    await check("actual_passive_request_incident_not_confirmed_VPN_outage",
        "document.getElementById('status-services').textContent.includes('Degraded · request incident')"
        "&&document.getElementById('status-services').textContent.includes('Open at last observation')"
        "&&!/VPN down|100% uptime/.test(document.getElementById('status-services').textContent)")
    if CASE == "status":
        await check("aggregate_includes_incident_and_unobserved_service",
            "document.getElementById('status-summary').textContent.includes('1 request incident')"
            "&&document.getElementById('status-summary').textContent.includes('1 unknown')")
        await check("raw_control_revision_ledger_not_default_status",
            "!document.getElementById('status-services').innerText.includes('Desired revision:')")
        contextual = await cdp.evaluate("!!document.querySelector('[data-status-controls=\"browser-service\"]')")
        results["incident_has_exact_service_control_handoff"] = contextual
        captures += await capture(cdp, output, "incident-status")
        if contextual:
            await activate('[data-status-controls="browser-service"]')
            await check("contextual_control_handoff_same_B_D_no_runtime_request", same +
                "&&mode==='control'&&controlView==='overview'"
                "&&document.activeElement.dataset.serviceId==='browser-service'")
            await activate("#status-tab")
        await fixture.observe(200)
        await refresh()
        await check("aggregate_success_never_hides_unobserved_service",
            "document.getElementById('status-summary').textContent.includes('1 last request successful')"
            "&&document.getElementById('status-summary').textContent.includes('1 unknown')")
        await check("actual_recovery_is_completed_request_not_continuous_health",
            "document.getElementById('status-services').textContent.includes('Resolved by a completed request')"
            "&&!/\\d+(?:\\.\\d+)?%/.test(document.getElementById('status-services').textContent)")
        fixture.clock.tick += 61
        await refresh()
        await check("expired_request_remains_history_and_unknown",
            "document.getElementById('status-services').textContent.includes('Availability unknown')"
            "&&document.getElementById('status-services').textContent.includes('Recent request observations')")
        await check("aggregate_recomputes_unknown_coverage",
            "document.getElementById('status-summary').textContent.includes('2 unknown')")
        await click(cdp, "#advanced")
        await check("advanced_has_actual_unavailable_logs_statement_not_fake_controls",
            "document.getElementById('advanced-panel').innerText.includes('Logs unavailable in this installation')")
        captures += await capture(cdp, output, "stale-status-advanced")
    else:
        await activate("#history-tools > summary")
        await check("recovery_overview_does_not_expose_unrelated_long_forms",
            "!document.getElementById('history-form').checkVisibility()"
            "&&!!document.getElementById('history-repair-open')"
            "&&document.getElementById('history-repair-open').checkVisibility()")
        focused = await cdp.evaluate("!!document.getElementById('history-repair-open')")
        if focused:
            await activate("#history-repair-open")
        downloads = output / "owned-downloads"
        downloads.mkdir()
        await cdp.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads))
        await activate("#history-export")
        backup = downloads / "nexus-history.nxbak"
        for _ in range(100):
            if backup.is_file():
                break
            await asyncio.sleep(.05)
        envelope = json.loads(backup.read_bytes())
        results["actual_encrypted_history_download_not_asserted_durably_saved"] = (
            set(envelope) == {"format", "content"} and "browser-service" not in backup.read_text())
        path = fixture.adapter.diagnostics._store.path
        original = path.read_bytes()
        await upload(cdp, backup)
        await activate("#history-preview")
        await check("canonical_repair_preview_cancels_without_write_or_replay",
            "document.getElementById('history-dialog').open&&document.activeElement.id==='history-cancel'")
        captures += await capture(cdp, output, "repair-preview")
        await activate("#history-cancel")
        results["cancel_preserves_exact_history_bytes"] = path.read_bytes() == original
        await check("cancel_restores_native_repair_focus",
            "document.activeElement.id==='history-preview'&&!busy&&historyPreview===null")
        if focused:
            await activate("#history-task-back")
            await activate("#history-close")
            await check("recovery_exit_returns_to_status_without_losing_service_draft",
                same + "&&document.activeElement.id==='status-title'"
                "&&!document.getElementById('history-tools').open")
    await check("authorized_status_detour_retains_exact_original_B_D", same)
    results["configuration_identity_key_exactly_unchanged"] = all(p.read_bytes() == b for p, b in protected.items())
    calls = json.loads(await cdp.evaluate("JSON.stringify(window.__statusCalls)"))
    results["no_service_write_plan_activation_or_active_probe_from_navigation"] = (
        not any(r["path"].startswith(("/api/service-control/", "/api/services", "/api/accounts"))
                and r["method"] != "GET" for r in calls)
        and not fixture.runtime._started)
    (output / "status-task.json").write_text(json.dumps({
        "baseline": BASELINE, "case": CASE, "results": results,
        "calls": calls, "history_server_calls": fixture.api_calls,
    }, indent=2), encoding="utf-8", newline="\n")
    qualify_cases(results, baseline=BASELINE)
    return results, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--case", choices=("status", "recovery"), default="status")
    args = parser.parse_args()
    BASELINE, CASE = args.baseline, args.case
    print(asyncio.run(run(args, fixture_class=StatusFixture, exercise_case=exercise)))
