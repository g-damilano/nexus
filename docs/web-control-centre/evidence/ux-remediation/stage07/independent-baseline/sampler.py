"""Two Stage07 baseline tasks; real installed HTTP/UI, exact qualified fixtures."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "qualified"))
from scripts import management_control_browser as control
from scripts import management_diagnostics_browser as runner
from scripts.management_history_recovery_browser import RecoveryFixture, upload
from scripts.management_ux_stage03_review_browser import HELPERS

sha = lambda b: hashlib.sha256(b).hexdigest()
assert sha(HELPERS.encode()) == "e9e1921cf4e558bfc8ceafa0d7c6b48d934950db0d9051d70b9a9bcfaf84a6c0"


async def native(cdp, selector):
    assert await cdp.evaluate("""(()=>{const e=document.querySelector(""" + json.dumps(selector) + """);
      return window.__s03.visible(e)&&!e.disabled&&!e.closest('fieldset:disabled');})()"""), "control_not_actionable"
    await cdp.evaluate("document.querySelector(" + json.dumps(selector) + ").focus()")
    await control.click(cdp, selector)


async def refresh(cdp):
    await native(cdp, "#refresh")
    await cdp.settle("!busy")


async def assets(cdp):
    facts = await cdp.evaluate("""(async()=>{
      const out={};for(const path of ['/','/app.js','/style.css','/components.css','/tokens.css','/nexus-mark.svg','/icons.svg']){
        const r=await fetch(path);if(!r.ok)throw Error('asset_read_failed');
        out[path]=[...new Uint8Array(await crypto.subtle.digest('SHA-256',await r.arrayBuffer()))]
          .map(x=>x.toString(16).padStart(2,'0')).join('');
      }return out;})()""")
    custody = json.loads((ROOT / "custody-before.json").read_text())
    for path, digest in facts.items():
        name = "index.html" if path == "/" else path[1:]
        assert digest == custody["package_sha256"]["nexus/management/static/" + name]
    return facts


def record(facts, name, value):
    assert type(value) is bool
    facts[name] = dict(expected=True, observed=value, status="PASS" if value else "FAIL")


async def workflow(cdp):
    # Allowlisted counts/order and public UI vocabulary only, not raw diagnostic
    # bodies, generation hashes, profile paths or private process details.
    return await cdp.evaluate("""(()=>{
      const visible=window.__s03.visible,root=document.getElementById('status-services'),
        card=root.querySelector('article'),incident=card&&[...card.querySelectorAll('h3')]
        .find(e=>/Request incidents/i.test(e.textContent)),
        technical=card?[...card.querySelectorAll('p')].filter(e=>visible(e)
          &&/execution scope|Desired revision|history storage|Private retained history/i.test(e.textContent)):[];
      return {
        visible_service_cards:[...root.querySelectorAll('article')].filter(visible).length,
        visible_technical_paragraphs:technical.length,
        technical_paragraphs_before_incident:incident?technical.filter(e=>
          !!(e.compareDocumentPosition(incident)&Node.DOCUMENT_POSITION_FOLLOWING)).length:0,
        visible_sample_rows:[...root.querySelectorAll('ol[aria-label="Recent request observations"] li')].filter(visible).length,
        visible_incident_rows:incident?[...incident.nextElementSibling.children].filter(visible).length:0,
        native_actions_in_incident_card:card?[...card.querySelectorAll('button,a[href]')].filter(visible).length:0,
        generic_Control_next_action:[...document.querySelectorAll('#status p')].some(e=>
          visible(e)&&/Next action: review saved membership in Control/i.test(e.textContent)),
        advanced_panel_visible:visible(document.getElementById('advanced-panel')),
        history_disclosure_open:document.getElementById('history-tools').open,
        default_visible_history_forms:[...document.querySelectorAll('#history-tools form')].filter(visible).length
      };
    })()""")


async def status_task(cdp, fixture, output, report):
    f = report["facts"]
    canonical = {p: p.read_bytes() for p in (fixture.state.config_path, fixture.state.key_path, fixture.state.identity_path)}
    await native(cdp, "#status-tab")
    record(f, "empty_observations_truthfully_unknown", await cdp.evaluate(
        "/Availability unknown/.test(document.getElementById('status-services').textContent)"
        "&&/no observed interval/i.test(document.getElementById('status-services').textContent)"))
    await fixture.observe(503)
    await refresh(cdp)
    record(f, "actual_observer503_HTTP_UI_scoped_incident", await cdp.evaluate(
        "document.querySelector('#status-services article h2').textContent==='browser-service'"
        "&&/Degraded · request incident/.test(document.getElementById('status-services').textContent)"
        "&&/Open at last observation/.test(document.getElementById('status-services').textContent)"
        "&&statusProjection.services.some(s=>s.service_id==='browser-service'&&s.availability==='degraded'"
        "&&s.history.length===1&&s.incidents.length===1)"))
    report["workflow_at_incident"] = await workflow(cdp)
    requests_before = fixture.proxy.proxy_executor.execute_transaction.await_count
    await native(cdp, "#advanced")
    record(f, "explicit_Advanced_reaches_ledger_and_honest_logs_unavailable", await cdp.evaluate(
        "window.__s03.visible(document.getElementById('advanced-panel'))"
        "&&/Desired:/.test(document.getElementById('advanced-services').textContent)"
        "&&/Runtime logs, traces and diagnostic export are not available here/i.test(document.getElementById('advanced-panel').textContent)"))
    await native(cdp, "#advanced")
    await native(cdp, "#control-tab")
    await native(cdp, 'button[data-service-id="browser-service"]')
    record(f, "generic_Control_followup_opens_exact_saved_service", await cdp.evaluate(
        "window.__s03.editorFocus()&&document.getElementById('service-id').value==='browser-service'"
        "&&document.getElementById('port').value==='19080'&&[...draft.selected].join(',')==='east:alpha'"))
    await native(cdp, "#editor-back")
    await native(cdp, "#status-tab")
    record(f, "navigation_no_probe_activation_or_write",
        fixture.proxy.proxy_executor.execute_transaction.await_count == requests_before
        and not fixture.requests and all(p.read_bytes() == raw for p, raw in canonical.items())
        and await cdp.evaluate("window.__s03Trace.every(e=>['GET','HEAD'].includes(e.method))"))
    await fixture.observe(200)
    await refresh(cdp)
    record(f, "same_generation_actual_request_recovery_not_uptime", await cdp.evaluate(
        "/Available · last observed request/.test(document.getElementById('status-services').textContent)"
        "&&/Resolved by a completed request/.test(document.getElementById('status-services').textContent)"
        "&&statusProjection.services.some(s=>s.service_id==='browser-service'&&s.history.length===2)"
        "&&/not continuous monitoring/.test(document.getElementById('status-summary').textContent)"
        "&&/no uptime percentage is inferred/.test(document.getElementById('history-summary').textContent)"))
    fixture.clock.tick += 61
    fixture.clock.wall += 61
    await refresh(cdp)
    record(f, "canonical_clock_stale_unknown_keeps_discrete_history", await cdp.evaluate(
        "/Availability unknown/.test(document.getElementById('status-services').textContent)"
        "&&document.querySelectorAll('#status-services ol[aria-label=\"Recent request observations\"] li').length===2"
        "&&/Gaps are unknown, not healthy intervals/.test(document.getElementById('status-services').textContent)"))
    # Actual canonical configuration transaction, deliberately separate from UI
    # actions: same member/port but a new desired revision invalidates binding.
    store = fixture.control.store
    store.edit_service(expected_revision=store.snapshot()["revision"], service_id="browser-service",
                       port=19080, endpoint_ids=["east:alpha"])
    await refresh(cdp)
    record(f, "known_configuration_generation_change_no_current_adoption", await cdp.evaluate(
        "/Availability unknown/.test(document.getElementById('status-services').textContent)"
        "&&statusProjection.services.every(s=>s.availability==='unknown')"))
    fixture.runtime._managed_active_service_ids.clear()
    await refresh(cdp)
    record(f, "missing_active_runtime_not_reported_as_current_health", await cdp.evaluate(
        "/Availability unknown/.test(document.getElementById('status-services').textContent)"
        "&&/not confirmed VPN outages/.test(document.getElementById('status-services').textContent)"))
    record(f, "no_extra_traffic_or_private_payload",
        fixture.proxy.proxy_executor.execute_transaction.await_count == 2
        and not fixture.runtime._started and not fixture.requests
        and await cdp.evaluate("!document.body.textContent.includes('SYNTHETIC PRIVATE BODY')&&!window.__s03.leakage()"))
    record(f, "identity_key_unchanged",
        all(p.read_bytes() == raw for p, raw in canonical.items() if p != fixture.state.config_path))
    report["intentional_fixture_mutations"] = dict(canonical_configuration_transactions=1,
                                                  supplied_request_observations=2,
                                                  canonical_clock_advanced_seconds=61,
                                                  explicit_active_binding_removal=True)
    report["NOT_RUN"] = ["real process restart", "dry-run", "browser timer-only expiry", "retained Stop under simultaneous failed reads",
                         "status GET failure", "full log backend/filter/export"]


async def repair_task(cdp, fixture, output, report):
    f = report["facts"]
    await fixture.observe(503)
    await refresh(cdp)
    await native(cdp, "#status-tab")
    report["workflow_before_repair"] = await workflow(cdp)
    record(f, "default_history_task_hidden_until_disclosure", await cdp.evaluate(
        "!document.getElementById('history-tools').open&&!window.__s03.visible(document.getElementById('history-form'))"))
    await native(cdp, "#history-tools > summary")
    report["workflow_disclosed_repair"] = await workflow(cdp)
    downloads = output / "owned-downloads"
    downloads.mkdir()
    await cdp.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads))
    await native(cdp, "#history-export")
    await cdp.settle("!busy")
    backup = downloads / "nexus-history.nxbak"
    for _ in range(100):
        if backup.is_file():
            break
        await asyncio.sleep(.05)
    envelope = json.loads(backup.read_bytes())
    record(f, "actual_encrypted_backup_no_key_or_clear_service_export",
        set(envelope) == {"format", "content"} and "browser-service" not in backup.read_text()
        and not any(k in envelope for k in ("key", "token", "preview_token")))
    history = fixture.adapter.diagnostics._store.path
    corrupt = b'{"schema":999,"synthetic-private":"owned evidence must survive"}'
    history.write_bytes(corrupt)
    await fixture.observe(503)  # Same original fixture: detects own writer change.
    await refresh(cdp)
    record(f, "corrupt_history_preserved_honest_storage_hold", history.read_bytes() == corrupt
        and await cdp.evaluate("/History storage unavailable/.test(document.getElementById('status-services').textContent)"))
    protected = {p: p.read_bytes() for p in (fixture.state.config_path, fixture.state.key_path,
                                            fixture.state.identity_path, history)}
    inventory = {p.name: sha(p.read_bytes()) for p in history.parent.iterdir() if p.is_file()}
    before_calls = len(fixture.api_calls)
    await upload(cdp, backup)
    await native(cdp, "#history-preview")
    await cdp.settle("document.getElementById('history-dialog').open&&!document.getElementById('history-confirm').disabled")
    record(f, "real_preview200_readonly_exact_impact_and_safe_focus",
        fixture.api_calls[-1] == {"path": "/api/history/preview", "status": 200}
        and await cdp.evaluate(
        "document.getElementById('history-dialog').open&&document.activeElement.id==='history-cancel'"
        "&&/1 service.*1 retained sample.*1 incident/.test(document.getElementById('history-review').textContent)"
        "&&document.getElementById('history-review').textContent.includes('browser-service')"
        "&&/expires after 60 seconds/.test(document.getElementById('history-review-help').textContent)"
        "&&!document.getElementById('history-review').textContent.includes('synthetic-private')"))
    record(f, "preview_does_not_mutate_protected_files_or_archive_inventory",
        all(p.read_bytes() == raw for p, raw in protected.items())
        and inventory == {p.name: sha(p.read_bytes()) for p in history.parent.iterdir() if p.is_file()})
    await native(cdp, "#history-cancel")
    await cdp.settle("!busy&&!document.getElementById('history-dialog').open")
    record(f, "native_Cancel200_no_confirm_and_exact_return_focus",
        fixture.api_calls[-1] == {"path": "/api/history/cancel", "status": 200}
        and len(fixture.api_calls) == before_calls + 2
        and not any(r["path"].endswith("/confirm") for r in fixture.api_calls)
        and await cdp.evaluate(
            "historyPreview===null&&document.activeElement.id==='history-preview'"
            "&&window.__s03.visible(document.activeElement)"
            "&&/Repair cancelled.*No replacement was requested/.test(document.getElementById('history-result').textContent)"))
    record(f, "cancel_preserves_exact_bytes_no_archives_or_runtime_action",
        all(p.read_bytes() == raw for p, raw in protected.items())
        and inventory == {p.name: sha(p.read_bytes()) for p in history.parent.iterdir() if p.is_file()}
        and not list(history.parent.glob("recovery-*.nxbak"))
        and not fixture.runtime._started and not any(r["path"] == "/api/service-control/action" for r in fixture.api_calls))
    report["protected_file_count"] = len(protected)
    report["protected_sha256_before_after"] = {label: sha(p.read_bytes()) for label, p in
        (("configuration", fixture.state.config_path), ("key", fixture.state.key_path),
         ("instance", fixture.state.identity_path), ("history", history))}
    report["archive_count_before_after"] = [0, len(list(history.parent.glob("recovery-*.nxbak")))]
    report["protected_directory_file_count_before_after"] = [len(inventory), len(inventory)]
    report["actual_history_HTTP_counts"] = {path: sum(r["path"] == path for r in fixture.api_calls)
        for path in ("/api/history/backup", "/api/history/preview", "/api/history/cancel", "/api/history/confirm")}
    report["NOT_RUN"] = ["archive export/acknowledgement/removal/capacity/uncertainty", "preview expiry/stale confirmation",
                         "foreign backup", "auth/session loss", "destructive confirmation", "contextual capacity return"]


async def exercise(cdp, fixture, output):
    report = dict(case=CASE, baseline="4681c5fb/candidate1 installed", facts={}, status="INCOMPLETE")
    try:
        report["served_before"] = await assets(cdp)
        await cdp.evaluate(HELPERS)
        if CASE == "status":
            await status_task(cdp, fixture, output, report)
        else:
            await repair_task(cdp, fixture, output, report)
        report["served_after"] = await assets(cdp)
        report["status"] = "BASELINE_OBSERVED" if all(v["status"] == "PASS" for v in report["facts"].values()) else "BASELINE_FALSE_FACTS"
        return {"baseline_task_completed_not_stage_acceptance": True}, []
    except Exception as error:
        import traceback
        report["exception_type"] = type(error).__name__
        report["frames"] = [dict(file=Path(t.filename).name, line=t.lineno)
                            for t in traceback.extract_tb(error.__traceback__)]
        raise
    finally:
        (output / "observations.json").write_text(json.dumps(report, indent=2) + "\n")


def main():
    global CASE
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True, choices=["status", "repair"])
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    args = parser.parse_args()
    CASE = args.case
    index = ROOT / (CASE + "-output.txt")
    assert not index.exists(), "fresh_output_required"
    temp = ROOT / "runs" / CASE
    temp.mkdir(parents=True)
    runner.TEMP = control.TEMP = temp
    try:
        output = asyncio.run(runner.run(args, fixture_class=(
            runner.DiagnosticFixture if CASE == "status" else RecoveryFixture), exercise_case=exercise))
    except Exception as error:
        print("INCOMPLETE:" + type(error).__name__)
        raise SystemExit(2)
    index.write_text(str(output))
    print(CASE + ":" + json.loads((output / "observations.json").read_text())["status"] + ":" + str(output))


if __name__ == "__main__":
    main()
