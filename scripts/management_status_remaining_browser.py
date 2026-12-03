"""Remaining bounded Stage07 cleanup/context/capability branches on candidate2.

Original installed guards/fixtures and canonical HTTP/crypto/control are reused.
Only owned fixture clocks/failed-read delivery and setup state are instrumented.
No application policy, token value, credential or private payload is logged.
"""
import argparse
import asyncio
import json
from pathlib import Path
import sys


async def main(args):
    sys.path.insert(0, str(args.source.resolve()))
    from scripts import management_composition_browser as composition
    from scripts.management_control_browser import click, capture
    from scripts.management_diagnostics_browser import run
    from scripts.management_history_recovery_browser import upload
    from scripts.management_status_workspace_browser import StatusFixture
    from scripts.management_ux_oracles import qualify_cases

    class ClockedRecoveryFixture(StatusFixture):
        def factory(self, store, profiles):
            control = super().factory(store, profiles)
            from nexus.management import server
            original = server.HistoryRecovery
            owner = self
            self.review_tick = 100.0

            class CapturedRecovery(original):
                def __init__(self, *values, **options):
                    super().__init__(*values, **options, monotonic=lambda: owner.review_tick)
                    owner.recovery = self

            server.HistoryRecovery = CapturedRecovery
            return control

    async def exercise(cdp, fixture, output):
        results, captures = {}, []

        async def check(name, expression):
            results[name] = await cdp.evaluate(expression) is True

        async def activate(selector):
            facts = await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
              return {{exists:!!e,disabled:!!e?.disabled,visible:!!e?.checkVisibility(),busy,
                historyTask,historyResult:document.getElementById('history-result').textContent}};}})()""")
            if not facts["exists"] or facts["disabled"] or not facts["visible"]:
                (output / "remaining-boundary-failure.json").write_text(json.dumps({
                    "case": args.case, "control": selector, "facts": facts, "results_before_failure": results,
                    "calls": json.loads(await cdp.evaluate("JSON.stringify(window.__boundaryCalls)")),
                }, indent=2) + "\n", encoding="utf-8", newline="\n")
            await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
              if(!e||e.disabled||!e.checkVisibility())throw Error('Visible boundary control unavailable');
              e.scrollIntoView({{block:'center'}});e.focus();}})()""")
            await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                           windowsVirtualKeyCode=13, text="\r")
            await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                           windowsVirtualKeyCode=13)

        async def settled():
            await cdp.settle("!busy")

        async def refresh():
            await activate("#refresh")
            await settled()

        async def revoke():
            assert await cdp.evaluate("""(async()=>{
              const r=await window.__boundaryFetch('/api/logout',{method:'POST',
                headers:{'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},body:'{}'});
              return r.status===200;})()""")

        await cdp.evaluate("""window.__boundaryCalls=[];window.__boundaryFetch=fetch;
          window.fetch=async(url,options)=>{
            const row={path:url,method:options?.method||'GET',explicit_probe:!!window.__explicitBoundaryProbe};
            window.__boundaryCalls.push(row);
            if(options?.body){
              const b=JSON.parse(options.body);row.fields=Object.keys(b).sort();
              if(url.startsWith('/api/service-control/')){
                row.service_id=b.service_id;row.action=b.action;
                row.control_revision_matches=b.expected_control_revision===controlProjection.control_revision;
                row.configuration_revision_matches=b.expected_configuration_revision===(controlProjection.configuration_revision??'');
              }
              if(url==='/api/history/archives/preview')row.saved_copy_confirmed=b.saved_copy_confirmed;
            }
            const response=await window.__boundaryFetch(url,options);row.status=response.status;
            if(window.__jointReadFailure&&['/api/configuration','/api/inventory','/api/status'].includes(url)){
              row.delivered_status=500;return new Response('Synthetic joint read failure',{status:500});}
            if(url.startsWith('/api/history/')){
              try{const value=await response.clone().json();row.error=value.error||null;}catch(_){}
            }
            return response;};""")
        protected = {p: p.read_bytes() for p in (fixture.state.identity_path, fixture.state.key_path)}
        service_id = "service-01" if args.case.startswith("cleanup") else "browser-service"
        await activate(f'button[data-service-id="{service_id}"]')
        await cdp.evaluate("""document.getElementById('port').value='19091';
          document.getElementById('port').dispatchEvent(new Event('input',{bubbles:true}));
          window.__boundaryDraft=draft;window.__boundaryBase=draft.base;
          window.__boundaryBefore=JSON.stringify([draft.values,[...draft.selected],draft.revision,draft.dirty]);""")
        same = """draft===window.__boundaryDraft&&draft.base===window.__boundaryBase
          &&JSON.stringify([draft.values,[...draft.selected],draft.revision,draft.dirty])===window.__boundaryBefore"""
        await activate("#status-tab")
        if args.case.startswith("cleanup"):
            # Explicit trusted synthetic setup, not an operator HTTP action.
            await fixture.action("service-01", "start")
            await fixture.action("service-02", "start")
            fixture.control._records[service_id].phase = "cleanup_failed"
            expected_bad = b'{"synthetic-corrupt":'
            if args.case == "cleanup-corrupt":
                fixture.state.config_path.write_bytes(expected_bad)
            else:
                fixture.state.config_path.unlink()
            fixture.fail_configuration = True
            await cdp.evaluate("window.__jointReadFailure=true")
            await refresh()
            await check("joint_failed_reads_status_unknown_retains_exact_dirty_B_D",
                same + "&&snapshot.unavailable&&statusProjection===null"
                "&&document.getElementById('status-summary').textContent.includes('unavailable')")
            await activate(f'button[data-status-controls="{service_id}"]')
            stop = f'button[data-control-service-id="{service_id}"][data-control-action="stop"]'
            await check("contextual_status_handoff_reaches_fresh_retained_Stop_not_hidden_by_failed_reads",
                "mode==='control'&&controlFresh&&document.activeElement===" +
                f"document.querySelector({json.dumps(stop)})" +
                "&&!document.activeElement.disabled&&!document.activeElement.closest('details')")
            before = len(fixture.actions())
            peers = fixture.adapter.active - {service_id}
            await activate(stop)
            await cdp.settle("document.getElementById('control-dialog').open")
            await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape",
                           windowsVirtualKeyCode=27)
            await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape",
                           windowsVirtualKeyCode=27)
            await settled()
            results["Stop_cancel_sends_zero_action_and_restores_exact_focus"] = (
                len(fixture.actions()) == before and await cdp.evaluate(
                    "document.activeElement===" + f"document.querySelector({json.dumps(stop)})"))
            await activate(stop)
            await cdp.settle("document.getElementById('control-dialog').open")
            if args.case == "cleanup-auth":
                await revoke()
            await activate("#control-confirm")
            await settled()
            if args.case == "cleanup-auth":
                await check("revoked_Stop_confirm401_clears_draft_preview_and_protected_UI",
                    "!session&&!csrf&&draft===null&&controlProjection===null"
                    "&&document.getElementById('login').checkVisibility()"
                    "&&!document.getElementById('control-review').textContent"
                    "&&!document.getElementById('status-services').textContent")
                results["revoked_Stop_never_executes_or_replays"] = (
                    fixture.adapter.active == peers | {service_id}
                    and len(fixture.actions()) == before + 1
                    and fixture.actions()[-1]["status"] == 401
                    and len(fixture.adapter.calls) == 2)
            else:
                results["explicit_Stop_exactly_once_preserves_peer_runtime_membership"] = (
                    len(fixture.actions()) == before + 1
                    and fixture.actions()[-1]["status"] == 200
                    and fixture.actions()[-1]["service_id"] == service_id
                    and fixture.adapter.active == peers)
                await check("Stop_under_failed_reads_preserves_exact_dirty_B_D", same)
                captures += await capture(cdp, output, args.case)
            results["bad_or_missing_configuration_never_reset_or_recreated"] = (
                fixture.state.config_path.read_bytes() == expected_bad if args.case == "cleanup-corrupt"
                else not fixture.state.config_path.exists())
        else:
            initial_config = fixture.state.config_path.read_bytes()
            await fixture.observe(503)
            await refresh()
            origin = 'button[data-status-key=\'["browser-service",19080,"recovery"]\']'
            await activate(origin)
            await check("service_context_opens_installation_wide_history_not_service_scoped_restore",
                same + "&&document.getElementById('history-context').innerText.includes('Installation-wide')"
                "&&document.getElementById('history-context').innerText.includes('browser-service')")
            await activate("#history-repair-open")
            downloads = output / "owned-downloads"
            downloads.mkdir()
            await cdp.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads))
            await activate("#history-export")
            await settled()
            backup = downloads / "nexus-history.nxbak"
            for _ in range(100):
                if backup.is_file():
                    break
                await asyncio.sleep(.05)
            assert set(json.loads(backup.read_bytes())) == {"format", "content"}
            store = fixture.adapter.diagnostics._store
            before_history = store.path.read_bytes()
            await upload(cdp, backup)
            if args.case == "repair-fences":
                # A valid, canonically encrypted foreign-installation backup,
                # not malformed bytes presented as the foreign-backup test.
                from nexus.management.bootstrap import prepare_state
                from nexus.management.server import Management
                from nexus.management.history_recovery import HistoryRecovery
                foreign_state = prepare_state(output / "foreign-state")
                foreign_manager = Management(foreign_state, 8765)  # No listener.
                foreign = HistoryRecovery(foreign_state, foreign_manager.diagnostics, foreign_manager.store)
                foreign_file = output / "foreign-valid.nxbak"
                foreign_file.write_text(json.dumps(foreign.backup()), encoding="utf-8")
                await upload(cdp, foreign_file)
                await activate("#history-preview")
                await settled()
                await check("actual_foreign_encrypted_backup_rejected400_no_preview_or_confirmation",
                    "!document.getElementById('history-dialog').open"
                    "&&document.getElementById('history-result').innerText.includes('another installation')")
                results["foreign_backup_preserves_exact_history_and_archive_population"] = (
                    store.path.read_bytes() == before_history and not list(store.directory.glob("recovery-*.nxbak")))
                await upload(cdp, backup)
                await activate("#history-preview")
                await cdp.settle("document.getElementById('history-dialog').open")
                await cdp.evaluate("window.__boundaryToken=historyPreview")
                fixture.review_tick += 61  # Canonical server clock seam, not a UI expiry simulation.
                await activate("#history-confirm")
                await settled()
                await check("actual_expired_preview409_consumed_no_repair_and_native_focus_return",
                    "historyPreview===null&&!document.getElementById('history-dialog').open"
                    "&&document.activeElement.id==='history-preview'"
                    "&&document.getElementById('history-result').innerText.includes('expired')")
                results["expired_preview_preserves_exact_history_and_no_archive_created"] = (
                    store.path.read_bytes() == before_history and not list(store.directory.glob("recovery-*.nxbak")))
                await check("explicit_reuse_of_consumed_preview409_required",
                    """(async()=>{window.__explicitBoundaryProbe=true;
                      try{const r=await fetch('/api/history/confirm',{method:'POST',headers:{
                        'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},
                        body:JSON.stringify({preview_token:window.__boundaryToken})});
                        const b=await r.json();return r.status===409&&b.error==='history_preview_required';
                      }finally{window.__explicitBoundaryProbe=false;delete window.__boundaryToken;}})()""")
                await check("repair_expiry_and_explicit_probe_preserve_same_dirty_B_D", same)
                await activate("#history-preview")
                await cdp.settle("document.getElementById('history-dialog').open")
                await revoke()
                await activate("#history-confirm")
                await settled()
                await check("actual_revoked_repair_confirm401_clears_all_context_inputs_previews_and_B_D",
                    "!session&&!csrf&&draft===null&&historyPreview===null&&archivePreview===null&&archiveExport===null"
                    "&&historyContext===null&&historyReturnFocus===null"
                    "&&!document.getElementById('history-file').files.length"
                    "&&!document.getElementById('history-review').textContent"
                    "&&document.getElementById('login').checkVisibility()")
                results["auth_stop_preserves_target_history_and_no_runtime_action"] = (
                    store.path.read_bytes() == before_history and not list(store.directory.glob("recovery-*.nxbak"))
                    and not fixture.runtime._started)
            else:
                # Three explicit canonical setup restores create real encrypted
                # archives. Operator tracing starts before the capacity-blocked UI.
                envelope = json.loads(backup.read_bytes())
                for _ in range(3):
                    preview = fixture.recovery.preview(envelope, "synthetic-setup")
                    fixture.recovery.confirm(preview["preview_token"], "synthetic-setup")
                assert len(list(store.directory.glob("recovery-*.nxbak"))) == 3
                before_history = store.path.read_bytes()
                await refresh()
                file_observation = json.loads(await cdp.evaluate("""(async()=>{
                  const f=document.getElementById('history-file').files[0];
                  const result={selected:!!f,name:f?.name,size:f?.size};
                  if(f){try{const value=JSON.parse(await f.text());
                    result.readable_json=true;result.exact_envelope_fields=JSON.stringify(Object.keys(value).sort())==='["content","format"]';
                  }catch(error){result.readable_json=false;result.error_type=error.name;}}
                  return JSON.stringify(result);})()"""))
                (output / "capacity-setup-file-observation.json").write_text(json.dumps(
                    file_observation, indent=2) + "\n", encoding="utf-8", newline="\n")
                # Establish the operator's actual upload AFTER all canonical
                # fixture setup restores/refreshes, as in original archive15.
                # Retention assertions start here and cover the entire detour.
                await upload(cdp, backup)
                await activate("#history-preview")
                await settled()
                await check("canonical_capacity_block_shows_contextual_archive_detour_keeps_upload_and_dirty_B_D",
                    same + "&&document.getElementById('history-capacity-action').checkVisibility()"
                    "&&document.getElementById('history-file').files[0].name==='nexus-history.nxbak'")
                await activate("#history-capacity-action")
                await activate("#archive-list")
                await settled()
                selected = await cdp.evaluate("document.querySelector('#archive-items button').dataset.archiveId")
                original_archives = {p: p.read_bytes() for p in store.directory.glob("recovery-*.nxbak")}
                await activate("#archive-items button")
                await settled()
                download = downloads / f"nexus-evidence-{selected}.nxevidence"
                for _ in range(100):
                    if download.is_file():
                        break
                    await asyncio.sleep(.05)
                selected_path = store.directory / f"recovery-{selected}.nxbak"
                results["actual_selected_encrypted_export_exact_bytes_never_asserts_saved_copy"] = (
                    json.loads(download.read_bytes())["content"].encode() == selected_path.read_bytes()
                    and len(list(store.directory.glob("recovery-*.nxbak"))) == 3)
                await activate("#archive-preview")  # Native required-ack validation must stop HTTP.
                await check("saved_copy_acknowledgement_required_before_actual_preview",
                    "!document.getElementById('archive-dialog').open&&!document.getElementById('archive-saved').checked"
                    "&&!window.__boundaryCalls.some(r=>r.path==='/api/history/archives/preview')")
                await click(cdp, "#archive-saved")
                await activate("#archive-preview")
                await cdp.settle("document.getElementById('archive-dialog').open")
                await check("exact_selected_archive_review_and_safe_cancel_focus",
                    f"document.getElementById('archive-review').textContent.includes({json.dumps(selected)})"
                    "&&document.activeElement.id==='archive-cancel'"
                    "&&document.getElementById('archive-review').textContent.includes('SHA-256:')")
                await activate("#archive-confirm")
                await settled()
                results["only_selected_local_archive_removed_history_and_peers_unchanged"] = (
                    not selected_path.exists() and store.path.read_bytes() == before_history
                    and all(p.read_bytes() == raw for p, raw in original_archives.items() if p != selected_path))
                await activate("#history-return-repair")
                await check("contextual_return_preserves_exact_upload_B_D_and_never_automatically_retries",
                    same + "&&document.activeElement.id==='history-preview'"
                    "&&document.getElementById('history-file').files[0].name==='nexus-history.nxbak'"
                    "&&window.__boundaryCalls.filter(r=>r.path==='/api/history/preview').length===1"
                    "&&!window.__boundaryCalls.some(r=>r.path==='/api/history/confirm')")
                await activate("#history-preview")
                await cdp.settle("document.getElementById('history-dialog').open")
                await activate("#history-cancel")
                await settled()
                await activate("#history-task-back")
                await activate("#history-close")
                await check("contextual_capacity_detour_close_returns_exact_service_history_origin_and_dirty_B_D",
                    same + f"&&document.activeElement===document.querySelector({json.dumps(origin)})")
                captures += await capture(cdp, output, "contextual-capacity-return")
            results["canonical_configuration_not_restored_or_modified_by_history_tasks"] = (
                fixture.state.config_path.read_bytes() == initial_config)
        results["installation_identity_and_key_bytes_unchanged"] = all(p.read_bytes() == raw for p, raw in protected.items())
        calls = json.loads(await cdp.evaluate("JSON.stringify(window.__boundaryCalls)"))
        if args.case.startswith("cleanup"):
            mutations = [row for row in calls if row["method"] != "GET"]
            results["only_exact_server_plan_Stop_bodies_revision_proofs_and_target_sent"] = (
                len(mutations) == 3
                and [r["path"] for r in mutations] == ["/api/service-control/plan", "/api/service-control/plan", "/api/service-control/action"]
                and all(r["service_id"] == service_id and r["action"] == "stop"
                        and r["control_revision_matches"] and r["configuration_revision_matches"] for r in mutations)
                and all(r["fields"] == ["action", "expected_configuration_revision", "expected_control_revision", "service_id"] for r in mutations[:2])
                and mutations[-1]["fields"] == ["action", "expected_configuration_revision", "expected_control_revision", "impact_token", "service_id"])
        else:
            results["history_task_never_writes_services_or_requests_runtime_probe_plan_or_action"] = (
                not any(r["method"] != "GET" and r["path"].startswith(("/api/services", "/api/service-control/", "/api/accounts")) for r in calls)
                and not fixture.runtime._started)
        (output / "remaining-boundary-task.json").write_text(json.dumps({
            "case": args.case, "results": results, "calls": calls,
            "setup": "Explicit trusted synthetic admission/cleanup phase or three canonical encrypted setup restores; separate from operator HTTP trace",
            "clock_scope": "Server recovery monotonic clock injected only in owned fixture; no production change",
        }, indent=2) + "\n", encoding="utf-8", newline="\n")
        qualify_cases(results)
        return results, captures

    composition.COUNT = 2
    fixture = composition.CompositionFixture if args.case.startswith("cleanup") else ClockedRecoveryFixture
    return await run(args, fixture_class=fixture, exercise_case=exercise)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--case", required=True,
                        choices=("cleanup-corrupt", "cleanup-missing", "cleanup-auth", "repair-fences", "context-capacity"))
    print(asyncio.run(main(parser.parse_args())))
