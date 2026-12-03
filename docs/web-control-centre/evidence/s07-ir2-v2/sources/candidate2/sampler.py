"""Bounded canonical2 independent D tasks; original runner/guards, actual HTTP/UI."""
import argparse
import asyncio
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("baseline_sampler", ROOT.parent / "sampler.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
from scripts.management_history_recovery_browser import RecoveryFixture, upload
from scripts.management_ux_stage03_review_browser import HELPERS


class Fixture(RecoveryFixture):
    def __init__(self, directory):
        super().__init__(directory)
        folder = self.state.profiles_path / "west"
        folder.mkdir()
        (folder / "beta.ovpn").write_text("client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC CA\n</ca>\n")
        self.document["port_map"]["19081"] = "west"
        self.document["services"]["19081"] = dict(service_id="unobserved-peer", desired_revision=1, endpoint_ids=["west:beta"])
        self.write_configuration()
        # Real canonical manager with only its supported review clocks injected.
        from nexus.management import server
        from nexus.management.history_recovery import HistoryRecovery
        from nexus.management.archive_custody import ArchiveCustody
        self.lease_tick = 100.0
        fixture = self
        class CapturedRecovery(HistoryRecovery):
            def __init__(owner, state, diagnostics, configuration):
                super().__init__(state, diagnostics, configuration, monotonic=lambda: fixture.lease_tick)
                owner.archive_custody = ArchiveCustody(owner)
                fixture.recovery = owner
        server.HistoryRecovery = CapturedRecovery


class ControlFixture(b.control.Fixture):
    pass


def protected(fixture, *, history=False):
    paths = [fixture.state.config_path, fixture.state.key_path, fixture.state.identity_path]
    if history:
        paths.append(fixture.adapter.diagnostics._store.path)
    return {p: p.read_bytes() for p in paths}


def unchanged(snapshot):
    return all(p.read_bytes() == raw for p, raw in snapshot.items())


async def trace(cdp):
    return await cdp.evaluate("window.__s03Trace.filter(e=>e.path.startsWith('/api/'))")


async def seams(cdp):
    # Before original tracer: actual server responses first, then narrowly
    # delivered500; no manufactured status/inventory/configuration projections.
    await cdp.evaluate("""(()=>{
      const original=window.fetch;window.__failReads=false;
      window.fetch=async(url,options={})=>{
        const r=await original(url,options);
        if(window.__failReads&&['/api/status','/api/configuration','/api/inventory'].includes(url)){
          await r.text();return new Response('Synthetic unavailable projection',{status:500});
        }return r;
      };
    })()""")
    await cdp.evaluate(HELPERS)


async def dirty(cdp):
    await b.native(cdp, 'button[data-service-id="browser-service"]')
    base = await cdp.evaluate("JSON.parse(JSON.stringify(draft.base))")
    await cdp.evaluate("""(()=>{const e=document.getElementById('port');e.focus();e.value='19123';
      e.dispatchEvent(new Event('input',{bubbles:true}));})()""")
    value = await cdp.evaluate("window.__s03.value()")
    assert value["id"] == "browser-service" and value["dirty"] is True and value["members"] == ["east:alpha"]
    return value, base


async def same(cdp, value, base):
    return (await cdp.evaluate("window.__s03.value()") == value
            and await cdp.evaluate("JSON.parse(JSON.stringify(draft.base))") == base)


async def action(cdp, selector):
    await b.native(cdp, selector)
    await cdp.settle("!busy")

async def downloaded_json(path):
    for _ in range(100):
        try:
            return json.loads(path.read_bytes())
        except (FileNotFoundError, PermissionError, json.JSONDecodeError):
            await asyncio.sleep(.05)
    raise RuntimeError("owned_download_not_complete_within_original_budget")


def fact(report, key, value):
    assert type(value) is bool
    observations = report.setdefault("fact_observations", {})
    observations.setdefault(key, []).append(value)
    b.record(report["facts"], key, all(observations[key]))


async def summary(cdp, successes, incidents, unknown):
    return await cdp.evaluate("""(()=>{
      const t=document.getElementById('status-summary').textContent;
      return t.includes(""" + json.dumps(str(successes) + " last request successful") + """)
        &&t.includes(""" + json.dumps(str(incidents) + " request incident") + """)
        &&t.includes(""" + json.dumps(str(unknown) + " unknown") + """)
        &&/not continuous monitoring/.test(t);})()""")


async def status(cdp, fixture, output, report):
    p = protected(fixture)
    value, base = await dirty(cdp)
    await b.native(cdp, "#status-tab")
    fact(report, "unobserved_services_in_denominator", await summary(cdp, 0, 0, 2))
    for code in (503, 200, 503, 200):
        await fixture.observe(code)
    await b.refresh(cdp)
    fact(report, "four_actual_samples_bound_success_and_unknown_peer", await summary(cdp, 1, 0, 1)
        and await cdp.evaluate("statusProjection.services.some(s=>s.service_id==='browser-service'&&s.history.length===4)"))
    fact(report, "compact_three_discrete_full_four_on_demand", await cdp.evaluate("""(()=>{
      const card=document.querySelector('#status-services article');
      return card.querySelector('ol[aria-label="Recent request observations"]').children.length===3
        &&[...card.querySelectorAll('details')].some(d=>/Full retained observations \\(4\\)/.test(
          d.querySelector('summary').textContent)&&!d.open&&d.querySelectorAll('ol li').length===4)
        &&!/saved revision|Lifecycle:|Desired revision:/.test(card.innerText);
    })()"""))
    await b.native(cdp, 'summary[data-status-key*="history"]')
    fact(report, "full_retained_native_disclosure_reaches_revision_evidence", await cdp.evaluate("""(()=>{
      const d=document.querySelector('summary[data-status-key*="history"]').parentElement;
      return d.open&&d.querySelectorAll('ol li').length===4&&/saved revision/.test(d.innerText);})()"""))
    await b.native(cdp, 'summary[data-status-key*="evidence"]')
    fact(report, "technical_ledger_disclosed_not_removed", await cdp.evaluate(
        "/Lifecycle:/.test(document.querySelector('summary[data-status-key*=\"evidence\"]').parentElement.innerText)"))
    await b.native(cdp, "#advanced")
    fact(report, "honest_log_unavailability_not_delivery", await cdp.evaluate(
        "window.__s03.visible(document.getElementById('advanced-panel'))"
        "&&/Logs unavailable in this installation/.test(document.getElementById('advanced-panel').innerText)"
        "&&/not delivered/.test(document.getElementById('advanced-panel').innerText)"))
    await b.native(cdp, "#advanced")
    n = len(await trace(cdp))
    await b.native(cdp, 'button[data-status-controls="browser-service"]')
    fact(report, "exact_status_Control_target_and_preserved_B_D_no_request",
        await same(cdp, value, base) and await cdp.evaluate("""(()=>{
          const e=document.activeElement;return window.__s03.visible(e)
            &&(e.dataset.serviceId==='browser-service'||e.dataset.controlServiceId==='browser-service');})()""")
        and len(await trace(cdp)) == n)
    await b.native(cdp, "#status-tab")
    fixture.runtime.dry_run = True
    await b.refresh(cdp)
    fact(report, "dry_run_cannot_reuse_available_badge", await summary(cdp, 0, 0, 2))
    fixture.runtime.dry_run = False
    await fixture.observe(200)
    await b.refresh(cdp)
    fact(report, "new_admitted_request_reestablishes_bound_sample", await summary(cdp, 1, 0, 1))
    store = fixture.control.store
    store.edit_service(expected_revision=store.snapshot()["revision"], service_id="browser-service",
                       port=19080, endpoint_ids=["east:alpha"])
    await b.refresh(cdp)
    fact(report, "known_generation_change_no_adoption_or_reset_outage",
        await summary(cdp, 0, 0, 2) and await cdp.evaluate(
            "/historical|prior configuration/.test(document.getElementById('status-services').innerText)"
            "&&/not confirmed VPN outages/.test(document.getElementById('status-services').innerText)"))
    fact(report, "navigation_no_UI_mutation_no_extra_request_or_payload",
        fixture.proxy.proxy_executor.execute_transaction.await_count == 5
        and not fixture.runtime._started and not fixture.requests
        and await cdp.evaluate("window.__s03Trace.every(e=>e.method==='GET')"
                              "&&!document.body.textContent.includes('SYNTHETIC PRIVATE BODY')")
        and all(path.read_bytes() == raw for path, raw in p.items() if path != fixture.state.config_path)
        and await same(cdp, value, base))
    report["fixture_intentional_changes"] = dict(supplied_request_observations=5, canonical_generation_transaction=1)
    report["NOT_RUN"] = ["OS-process restart; historical unchanged backend6-process evidence is not newly executed"]


async def expiry(cdp, fixture, output, report):
    p = protected(fixture)
    value, base = await dirty(cdp)
    await b.native(cdp, "#status-tab")
    await fixture.observe(200)
    await b.refresh(cdp)
    fact(report, "fresh_bound_summary_before_timer", await summary(cdp, 1, 0, 1))
    await b.native(cdp, 'summary[data-status-key*="evidence"]')
    saved = await cdp.evaluate("""(()=>{
      const e=document.activeElement;e.scrollIntoView({block:'center'});
      return {focus:e.dataset.statusKey,details:e.parentElement.dataset.statusDetailsKey,
        scroll:scrollY,history:JSON.stringify(statusProjection.services.map(s=>s.history)),
        calls:window.__s03Trace.length};})()""")
    await cdp.call("Emulation.setVirtualTimePolicy", policy="advance", budget=61000)
    # Runtime reads need no animation frame after a virtual-time budget ends.
    for _ in range(20):
        if await summary(cdp, 0, 0, 2):
            break
    after = await cdp.evaluate("""({
      focus:document.activeElement.dataset.statusKey,scroll:scrollY,
      visible:window.__s03.visible(document.activeElement),
      open:[...document.querySelectorAll('#status-services details[open]')].map(d=>d.dataset.statusDetailsKey),
      history:JSON.stringify(statusProjection.services.map(s=>s.history)),calls:window.__s03Trace.length})""")
    fact(report, "timer_only_expiry_summary_and_badges_unknown", await summary(cdp, 0, 0, 2)
        and await cdp.evaluate("[...document.querySelectorAll('#status-services [data-health-port]')].every(e=>/Availability unknown/.test(e.textContent))"))
    fact(report, "timer_retains_visible_focus_key_open_detail_scroll", after["focus"] == saved["focus"]
        and after["visible"] is True and saved["details"] in after["open"]
        and abs(after["scroll"] - saved["scroll"]) <= 1)
    fact(report, "timer_no_API_probe_history_mutation_or_B_D_loss", after["calls"] == saved["calls"]
        and after["history"] == saved["history"] and await same(cdp, value, base)
        and unchanged(p) and fixture.proxy.proxy_executor.execute_transaction.await_count == 1)
    await cdp.call("Emulation.setVirtualTimePolicy", policy="pause")


async def cleanup(cdp, fixture, output, report):
    await action(cdp, 'button[data-control-service-id="browser-service"][data-control-action="start"]')
    setup_actions = len(fixture.actions())
    value, base = await dirty(cdp)
    fixture.control._records["browser-service"].phase = "cleanup_failed"
    p = protected(fixture)
    await b.native(cdp, "#status-tab")
    await cdp.evaluate("window.__failReads=true")
    await b.refresh(cdp)
    fact(report, "simultaneous_status_config_inventory500_unknown", await cdp.evaluate(
        "statusProjection===null&&snapshot.unavailable&&!accountInventoryFresh"
        "&&/unavailable/.test(document.getElementById('status-summary').textContent)"
        "&&window.__s03Trace.filter(e=>['/api/status','/api/configuration','/api/inventory'].includes(e.path)&&e.status===500).length===3"))
    await b.native(cdp, 'button[data-status-controls="browser-service"]')
    fact(report, "exact_retained_Stop_focus_despite_failed_reads", await cdp.evaluate("window.__s03.stopFocus()")
        and await same(cdp, value, base))
    await b.native(cdp, 'button[data-control-service-id="browser-service"][data-control-action="stop"]')
    await cdp.settle("document.getElementById('control-dialog').open")
    await b.native(cdp, "#control-cancel")
    await cdp.settle("!busy&&!document.getElementById('control-dialog').open")
    fact(report, "actual_Stop_plan_cancel_no_added_action_or_write", len(fixture.actions()) == setup_actions == 1
        and unchanged(p) and await cdp.evaluate("window.__s03.stopFocus()"))
    await cdp.evaluate("window.__failReads=false")
    await b.refresh(cdp)
    await b.native(cdp, "#resume-edit")
    fact(report, "explicit_fresh_recovery_and_exact_draft_resume", await same(cdp, value, base)
        and await cdp.evaluate("window.__s03.editorFocus()"))


async def begin_repair(cdp, fixture, output, report):
    await fixture.observe(503)
    await b.refresh(cdp)
    await b.native(cdp, "#status-tab")
    # Actual contextual origin, rather than silently navigating an old hidden form.
    await b.native(cdp, 'button[data-status-key*="recovery"]')
    fact(report, "installation_wide_context_overview_neither_form_visible", await cdp.evaluate(
        "/Installation-wide diagnostic history.*opened from browser-service/.test(document.getElementById('history-context').textContent)"
        "&&/not only the originating service/.test(document.getElementById('history-context').textContent)"
        "&&!window.__s03.visible(document.getElementById('history-form'))"
        "&&!window.__s03.visible(document.getElementById('archive-list'))"))
    downloads = output / "owned-downloads"
    downloads.mkdir()
    await cdp.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads))
    await action(cdp, "#history-export")
    backup = downloads / "nexus-history.nxbak"
    envelope = await downloaded_json(backup)
    fact(report, "encrypted_download_no_plain_service_or_key_export", set(envelope) == {"format", "content"}
        and "browser-service" not in backup.read_text())
    await b.native(cdp, "#history-repair-open")
    fact(report, "chosen_repair_only_and_visible_preview_focus", await cdp.evaluate(
        "window.__s03.visible(document.getElementById('history-form'))"
        "&&!window.__s03.visible(document.getElementById('archive-list'))"
        "&&document.activeElement.id==='history-preview'"))
    await upload(cdp, backup)
    return backup, downloads


async def preview(cdp):
    await b.native(cdp, "#history-preview")
    await cdp.settle("document.getElementById('history-dialog').open")


async def confirm(cdp):
    await b.native(cdp, "#history-confirm")
    await cdp.settle("!busy&&!document.getElementById('history-dialog').open")


async def boundaries(cdp, fixture, output, report):
    backup, downloads = await begin_repair(cdp, fixture, output, report)
    p = protected(fixture, history=True)
    await preview(cdp)
    fact(report, "preview_safe_Cancel_focus_readonly", await cdp.evaluate("document.activeElement.id==='history-cancel'")
        and unchanged(p))
    await action(cdp, "#history-cancel")
    fact(report, "Cancel_exact_return_and_no_confirm", await cdp.evaluate(
        "historyPreview===null&&document.activeElement.id==='history-preview'&&window.__s03.visible(document.activeElement)")
        and not any(r["path"].endswith("/confirm") for r in fixture.api_calls) and unchanged(p))
    await preview(cdp)
    fixture.lease_tick += 61
    await confirm(cdp)
    fact(report, "expired_preview_actual_rejection_no_mutation_focus", unchanged(p)
        and await cdp.evaluate("/Review expired/.test(document.getElementById('history-result').textContent)"
            "&&historyPreview===null&&document.activeElement.id==='history-preview'"))
    await preview(cdp)
    store = fixture.control.store
    store.edit_service(expected_revision=store.snapshot()["revision"], service_id="browser-service",
                       port=19080, endpoint_ids=["east:alpha"])
    after_edit = protected(fixture, history=True)
    await confirm(cdp)
    fact(report, "stale_configuration_preview_rejected_preserves_latest", unchanged(after_edit)
        and await cdp.evaluate("/changed.*no automatic retry/i.test(document.getElementById('history-result').textContent)"))
    await preview(cdp)
    await cdp.evaluate("""(async()=>{const r=await fetch('/api/logout',{method:'POST',headers:{
      'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},body:'{}'});
      if(!r.ok)throw Error('fixture_revoke_failed');})()""")
    await b.native(cdp, "#history-confirm")
    await cdp.settle("!busy&&!document.getElementById('login').hidden")
    fact(report, "actual_confirm401_clears_context_capability_and_upload",
        await cdp.evaluate("window.__s03Trace.some(e=>e.path==='/api/history/confirm'&&e.status===401)"
            "&&historyPreview===null&&archivePreview===null&&historyContext===null"
            "&&!document.getElementById('history-dialog').open&&!document.getElementById('history-file').value"
            "&&!document.getElementById('account-password').value&&document.getElementById('workspace').hidden"))
    count = sum(r["path"] == "/api/history/confirm" for r in fixture.api_calls)
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    await b.control.login(cdp, fixture)
    fact(report, "reauth_no_replay_and_protected_files_unchanged",
        sum(r["path"] == "/api/history/confirm" for r in fixture.api_calls) == count
        and unchanged(after_edit) and not list(fixture.adapter.diagnostics._store.directory.glob("recovery-*.nxbak")))
    report["fixture_intentional_changes"] = dict(canonical_config_transaction=1, review_monotonic_advance=61)


async def capacity(cdp, fixture, output, report):
    backup, downloads = await begin_repair(cdp, fixture, output, report)
    main = fixture.adapter.diagnostics._store.path
    original_config = protected(fixture)
    # Three explicit native confirmations are fixture preparation for the actual
    # capacity boundary. No private archive fabrication or automatic action.
    for _ in range(3):
        await upload(cdp, backup)
        await preview(cdp)
        await confirm(cdp)
    archives = list(main.parent.glob("recovery-*.nxbak"))
    fact(report, "three_explicit_canonical_repairs_create_three_preserved_archives",
        len(archives) == 3 and unchanged(original_config)
        and sum(r["path"] == "/api/history/confirm" for r in fixture.api_calls) == 3)
    state = protected(fixture, history=True)
    peers = {p: p.read_bytes() for p in archives}
    await upload(cdp, backup)
    await action(cdp, "#history-preview")
    fact(report, "capacity_hold_no_rotation_or_history_mutation", unchanged(state)
        and all(p.read_bytes() == data for p, data in peers.items())
        and await cdp.evaluate("/capacity is full/.test(document.getElementById('history-result').textContent)"
                              "&&window.__s03.visible(document.getElementById('history-capacity-action'))"))
    await b.native(cdp, "#history-capacity-action")
    await action(cdp, "#archive-list")
    fact(report, "capacity_to_specific_archives_only_not_repair", await cdp.evaluate(
        "window.__s03.visible(document.getElementById('archive-list'))"
        "&&!window.__s03.visible(document.getElementById('history-form'))"
        "&&document.querySelectorAll('#archive-items button').length===3"))
    async def export_and_preview():
        await action(cdp, "#archive-items button")
        selected = await cdp.evaluate("document.getElementById('archive-selected').textContent")
        # The API's selected file remains private; derive its fixed synthetic ID
        # from the actual export button selection text, never a caller path.
        selected_id = next(p.stem.removeprefix("recovery-") for p in main.parent.glob("recovery-*.nxbak")
                           if p.stem.removeprefix("recovery-") in selected)
        path = main.parent / ("recovery-" + selected_id + ".nxbak")
        download = downloads / ("nexus-evidence-" + selected_id + ".nxevidence")
        # File existence can precede Chrome releasing its exclusive Windows
        # write handle. Keep the SAME5s observation budget, require readable
        # complete JSON; never repeat a server export to fix a local read race.
        envelope = await downloaded_json(download)
        fact(report, "encrypted_selected_export_not_durable_saved_claim",
            envelope["kind"] == "encrypted-preserved-evidence" and envelope["content"].encode() == path.read_bytes()
            and "export_token" not in envelope
            and await cdp.evaluate("/cannot verify.*saved|not verified/i.test(document.getElementById('archive-help')?.textContent||document.getElementById('history-archive-task').textContent)"))
        before = len(fixture.api_calls)
        await b.native(cdp, "#archive-preview")
        await cdp.settle("!busy")
        fact(report, "missing_saved_copy_ack_never_previews", len(fixture.api_calls) == before
            and await cdp.evaluate("!document.getElementById('archive-dialog').open"))
        await b.native(cdp, "#archive-saved")
        await b.native(cdp, "#archive-preview")
        await cdp.settle("document.getElementById('archive-dialog').open")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        fact(report, "actual_exact_selected_digest_safe_focus_and_disclosure",
            await cdp.evaluate("document.activeElement.id==='archive-cancel'"
                "&&document.getElementById('archive-review').textContent.includes(" + json.dumps(selected_id) + ")"
                "&&document.getElementById('archive-review').textContent.includes(" + json.dumps(digest) + ")"
                "&&!document.querySelector('#archive-review details').open"))
        return path
    selected = await export_and_preview()
    fixture.lease_tick += 61
    await action(cdp, "#archive-confirm")
    fact(report, "archive_preview_expiry_consumed_no_deletion", selected.exists()
        and unchanged(state) and all(p.read_bytes() == data for p, data in peers.items())
        and await cdp.evaluate("/expired/.test(document.getElementById('archive-result').textContent)&&archivePreview===null"))
    await action(cdp, "#archive-list")
    selected = await export_and_preview()
    other = {p: p.read_bytes() for p in main.parent.glob("recovery-*.nxbak") if p != selected}
    await action(cdp, "#archive-confirm")
    fact(report, "only_explicit_selected_archive_deleted_other_bytes_unchanged",
        not selected.exists() and all(p.read_bytes() == raw for p, raw in other.items())
        and len(list(main.parent.glob("recovery-*.nxbak"))) == 2 and unchanged(state))
    before_repair = sum(r["path"] == "/api/history/confirm" for r in fixture.api_calls)
    await b.native(cdp, "#history-return-repair")
    fact(report, "explicit_return_original_repair_focus_no_automatic_retry",
        await cdp.evaluate("window.__s03.visible(document.getElementById('history-form'))"
            "&&document.activeElement.id==='history-preview'&&!window.__s03.visible(document.getElementById('archive-list'))")
        and sum(r["path"] == "/api/history/confirm" for r in fixture.api_calls) == before_repair)
    await preview(cdp)
    fixture.lose_repair_response = True
    await confirm(cdp)
    fact(report, "actual_repair_commit_lost_delivery_uncertain_no_false_success",
        fixture.api_calls[-1].get("delivered_status") == 502
        and await cdp.evaluate("/not confirmed/.test(document.getElementById('history-result').textContent)&&historyPreview===null")
        and len(list(main.parent.glob("recovery-*.nxbak"))) == 3)
    attempts = sum(r["path"] == "/api/history/confirm" for r in fixture.api_calls)
    # Deliberate hidden-confirm negative, no helper auto-navigation/private state.
    await cdp.evaluate("document.getElementById('history-confirm').click()")
    await b.refresh(cdp)
    fact(report, "uncertain_no_blind_replay_after_hidden_negative_and_refresh",
        sum(r["path"] == "/api/history/confirm" for r in fixture.api_calls) == attempts
        and unchanged(original_config) and not fixture.runtime._started
        and not any(r["path"] == "/api/service-control/action" for r in fixture.api_calls))
    await b.native(cdp, "#history-close")
    fact(report, "recovery_Close_returns_visible_exact_status_origin", await cdp.evaluate(
        "window.__s03.visible(document.activeElement)&&document.activeElement.dataset.statusKey?.includes('recovery')"))
    report["fixture_native_seed_confirmations"] = 3
    report["actual_confirm_counts"] = dict(history=sum(r["path"] == "/api/history/confirm" for r in fixture.api_calls),
                                          archive=sum(r["path"] == "/api/history/archives/confirm" for r in fixture.api_calls))

async def foreign_restart(cdp, fixture, output, report):
    backup, downloads = await begin_repair(cdp, fixture, output, report)
    from nexus.management.server import Management
    from nexus.management.history_recovery import HistoryRecovery
    other = b.control.Fixture(output / "private-foreign-instance")
    # Canonical independent instance/key/history; no second listener or actor
    # token, invented ciphertext or browser-origin exception.
    manager = Management(other.state, 25432, control_factory=other.factory)
    owner = HistoryRecovery(other.state, manager.diagnostics, manager.store)
    foreign = output / "private-foreign.nxbak"
    foreign.write_text(json.dumps(owner.backup()))
    p = protected(fixture, history=True)
    await upload(cdp, foreign)
    await action(cdp, "#history-preview")
    fact(report, "actual_foreign_instance_backup_rejected_no_preview_or_mutation",
        unchanged(p) and fixture.api_calls[-1]["status"] in (400, 409)
        and await cdp.evaluate("/belongs to another installation/.test(document.getElementById('history-result').textContent)"
            "&&!document.getElementById('history-dialog').open&&historyPreview===null"))
    fact(report, "foreign_rejection_no_confirmation_or_activation",
        not any(r["path"].endswith("/confirm") for r in fixture.api_calls) and not fixture.runtime._started)
    stable = protected(fixture)
    await fixture.restart()
    await b.refresh(cdp)
    await b.control.login(cdp, fixture)
    await b.native(cdp, "#status-tab")
    fact(report, "actual_fresh_server_runtime_objects_show_prior_history_unknown",
        await summary(cdp, 0, 0, 2) and await cdp.evaluate(
            "/before restart/.test(document.getElementById('status-services').innerText)"
            "&&/Coverage lost · recovery unknown/.test(document.getElementById('status-services').innerText)"
            "&&!/Resolved by a completed request/.test(document.getElementById('status-services').innerText)"))
    fact(report, "restart_does_not_restore_current_binding_or_change_identity_config",
        unchanged(stable) and not fixture.runtime._started
        and fixture.proxy.proxy_executor.execute_transaction.await_count == 0)
    report["restart_scope"] = "Fresh authenticated server/runtime-adapter objects and listener restart in one Python process; NOT a newly executed OS-process crash/reboot."

async def age_gap(cdp, fixture, output, report):
    # Close the specific new-display age/gap oracle, not a full old history suite.
    await fixture.observe(503)
    await b.refresh(cdp)
    await b.native(cdp, "#status-tab")
    fact(report, "displayed_age_matches_actual_bound_HTTP_sample", await cdp.evaluate("""(()=>{
      const s=statusProjection.services.find(s=>s.service_id==='browser-service'),
        t=[...document.querySelectorAll('#status-services article:first-child p')]
          .find(p=>/^Last sample:/.test(p.textContent))?.textContent||'',
        m=t.match(/(\\d+) seconds ago/),age=Math.floor(Date.now()/1000-s.last_observation.observed_at);
      return !!m&&age>=0&&Math.abs(Number(m[1])-age)<=1&&/fresh bound request only/.test(t);})()"""))
    stable = protected(fixture)
    await fixture.restart()
    await b.refresh(cdp)
    await b.control.login(cdp, fixture)
    await b.native(cdp, "#status-tab")
    await b.native(cdp, 'summary[data-status-key*="gaps"]')
    fact(report, "actual_restart_gap_disclosure_no_continuity_or_recovery_inference", await cdp.evaluate(
        "/Restart · no continuity or recovery inferred/.test(document.querySelector('summary[data-status-key*=\"gaps\"]').parentElement.innerText)"
        "&&/before restart/.test(document.getElementById('status-services').innerText)"
        "&&/Coverage lost · recovery unknown/.test(document.getElementById('status-services').innerText)")
        and await summary(cdp, 0, 0, 2))
    fact(report, "gap_task_no_extra_observation_or_identity_config_mutation", unchanged(stable)
        and fixture.proxy.proxy_executor.execute_transaction.await_count == 0 and not fixture.runtime._started)
    report["restart_scope"] = "Same Python host, actual listener/authenticated manager/runtime-adapter reconstruction; no new OS-process crash proof."


async def exercise(cdp, fixture, output):
    report = dict(case=CASE, application="c340b54c", artifact="canonical2", facts={}, status="INCOMPLETE")
    try:
        # Baseline assets helper is bound to baseline hashes: candidate response
        # hashing reuses its exact algorithm, changing only expected manifest.
        raw_assets = await cdp.evaluate("""(async()=>{const out={};
          for(const p of ['/','/app.js','/style.css','/components.css','/tokens.css','/nexus-mark.svg','/icons.svg']){
            const r=await fetch(p);if(!r.ok)throw Error('asset_missing');out[p]=[...new Uint8Array(
              await crypto.subtle.digest('SHA-256',await r.arrayBuffer()))].map(x=>x.toString(16).padStart(2,'0')).join('');
          }return out;})()""")
        expected_assets = json.loads((ROOT / "custody-before.json").read_text())["package_sha256"]
        def verify_assets(values):
            for path, digest in values.items():
                name = "index.html" if path == "/" else path[1:]
                assert digest == expected_assets["nexus/management/static/" + name]
        verify_assets(raw_assets)
        report["served_before"] = raw_assets
        await seams(cdp)
        await {"status": status, "expiry": expiry, "cleanup": cleanup,
               "boundaries": boundaries, "capacity": capacity, "foreign-restart": foreign_restart,
               "age-gap": age_gap}[CASE](cdp, fixture, output, report)
        fact(report, "no_storage_URL_console_disclosure", await cdp.evaluate("!window.__s03.leakage()"))
        # Actual response bodies hashed again; no protected-state fingerprints.
        after = await cdp.evaluate("""(async()=>{const out={};
          for(const p of ['/','/app.js','/style.css','/components.css','/tokens.css','/nexus-mark.svg','/icons.svg']){
            const r=await fetch(p);out[p]=[...new Uint8Array(await crypto.subtle.digest('SHA-256',await r.arrayBuffer()))]
              .map(x=>x.toString(16).padStart(2,'0')).join('');}return out;})()""")
        verify_assets(after)
        report["served_after"] = after
        report["status"] = "PASS" if all(v["status"] == "PASS" for v in report["facts"].values()) else "FAIL"
        return {"independent_" + CASE: report["status"] == "PASS"}, []
    except Exception as error:
        import traceback
        report["exception_type"] = type(error).__name__
        report["frames"] = [dict(file=Path(t.filename).name, line=t.lineno) for t in traceback.extract_tb(error.__traceback__)]
        report["HTTP_status_only"] = getattr(fixture, "api_calls", [])
        report["public_feedback_categories"] = await cdp.evaluate("""(()=>{
          const t=document.getElementById('history-result').textContent;
          return {invalid:/invalid/.test(t),expired:/expired/.test(t),changed:/changed/.test(t),
            unavailable:/unavailable/.test(t),capacity:/capacity/.test(t),unconfirmed:/not confirmed/.test(t),
            file_selected:document.getElementById('history-file').files.length===1,
            dialog_open:document.getElementById('history-dialog').open};})()""")
        raise
    finally:
        (output / "observations.json").write_text(json.dumps(report, indent=2) + "\n")


def main():
    global CASE
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True, choices=["status", "expiry", "cleanup", "boundaries", "capacity", "foreign-restart", "age-gap"])
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--run-id", default="first")
    args = parser.parse_args()
    CASE = args.case
    index = ROOT / (CASE + "-" + args.run_id + "-output.txt")
    assert not index.exists()
    temp = ROOT / "runs" / CASE
    temp.mkdir(parents=True, exist_ok=True)
    b.runner.TEMP = b.control.TEMP = temp
    try:
        output = asyncio.run(b.runner.run(args, fixture_class=ControlFixture if CASE == "cleanup" else Fixture,
                                         exercise_case=exercise))
    except Exception as error:
        import traceback
        info = dict(exception_type=type(error).__name__,
                    frames=[dict(file=Path(t.filename).name, line=t.lineno)
                            for t in traceback.extract_tb(error.__traceback__)])
        (ROOT / (CASE + "-" + args.run_id + "-error.json")).write_text(json.dumps(info, indent=2) + "\n")
        print("INCOMPLETE:" + type(error).__name__)
        raise SystemExit(2)
    index.write_text(str(output))
    result = json.loads((output / "observations.json").read_text())
    print(CASE + ":" + result["status"] + ":" + str(output))
    raise SystemExit(0 if result["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
