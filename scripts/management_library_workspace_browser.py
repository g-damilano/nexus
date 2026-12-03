"""Stage06 single-file/contextual library tasks on an actual installed app.

Unchanged numeric-loopback/owned-Chrome guard. Synthetic credentials never enter
the request trace; DOM File/DataTransfer is not OS file-picker qualification.
"""
import argparse
import asyncio
import json
from pathlib import Path

from scripts.management_control_browser import Fixture, click, capture
from scripts import management_control_browser as controls
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases
from scripts.management_endpoint_workspace_browser import EndpointLayoutReplay
from scripts import management_workspace_browser as workspace

BASELINE = False
CASE = "core"
PROFILE = "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC\n</ca>\nauth-user-pass\n"


def exact_targets(values, expected):
    return (isinstance(values, list) and isinstance(expected, list)
            and bool(values) and bool(expected)
            and all(isinstance(v, str) and v for v in values + expected)
            and len(set(values)) == len(values) and len(set(expected)) == len(expected)
            and set(values) == set(expected))


class LibraryFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        self.document["library_unrelated"] = "SYNTHETIC-PRESERVE"
        if CASE == "empty":
            (self.state.profiles_path / "east/alpha.ovpn").unlink()
            self.document["port_map"] = {}
            self.document["services"] = {}
        self.write_configuration()

    def factory(self, store, profiles):
        self.store = store
        return super().factory(store, profiles)


class LibraryLayoutReplay(EndpointLayoutReplay):
    """Only evidenced native task navigation; never rescue hidden-submit negatives."""
    OLD_LIBRARY = """document.getElementById('account-form').checkVisibility()
      &&!document.getElementById('editor').checkVisibility()&&!document.getElementById('services').checkVisibility()"""
    OLD_RETURN = """document.activeElement.id==='endpoint-search'
      &&document.activeElement.checkVisibility()"""

    async def prepare(self, selector):
        facts = await self.cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          return e?{{visible:e.checkVisibility(),accounts:!!e.closest('#account-form'),
            importer:!!e.closest('#profile-import')}}:null;}})()""")
        if facts and not facts["visible"] and (facts["accounts"] or facts["importer"]):
            await super().prepare("#library-task-title")
            task = "#library-accounts" if facts["accounts"] else "#library-import"
            if not await self.cdp.evaluate(f"document.querySelector({json.dumps(task)}).checkVisibility()"):
                await self.navigate("#library-overview")
            before = await self.cdp.evaluate("""window.__libraryReplayDraft=draft;
              window.__libraryReplayBase=draft?.base;
              JSON.stringify(draft&&{id:draft.values.service_id,port:document.getElementById('port').value,
                members:[...draft.selected],revision:draft.revision,dirty:draft.dirty});""")
            await self.navigate(task)
            same = await self.cdp.evaluate("draft===window.__libraryReplayDraft&&draft?.base===window.__libraryReplayBase")
            after = await self.cdp.evaluate("""JSON.stringify(draft&&{id:draft.values.service_id,
              port:document.getElementById('port').value,members:[...draft.selected],
              revision:draft.revision,dirty:draft.dirty})""")
            await self.cdp.evaluate("delete window.__libraryReplayDraft;delete window.__libraryReplayBase")
            assert same and before == after, "Native task navigation changed B/D"
            self.adaptations.append({"native_library_task": task, "same_B_D": True})
        await super().prepare(selector)

    async def evaluate(self, expression):
        normalized = " ".join(expression.split())
        if normalized == " ".join(self.OLD_LIBRARY.split()):
            await self.prepare("#account-form")
        if normalized == " ".join(self.OLD_RETURN.split()):
            actual = await self.cdp.evaluate("""document.activeElement===document.getElementById('editor-import')
              &&document.activeElement.checkVisibility()&&controlView==='editor'
              &&!!draft&&Object.isFrozen(draft.base)
              &&window.__workspaceCalls.every(r=>r.method==='GET')""")
            self.adaptations.append({"superseded_generic_search_focus_oracle": expression,
                                     "stronger_exact_import_origin_visible_B_no_mutation": actual})
            return actual
        if "draft.dirty=false" in expression:
            # Frozen legacy cleanup setup used a private flag write to avoid a
            # confirmation. Use an explicit native discard/sign-out decision instead.
            expression = expression.replace("draft.dirty=false", "window.confirm=()=>true")
            self.adaptations.append({"legacy_private_dirty_write_replaced_by": "explicit native confirmation decision"})
        if "getElementById('account-form').requestSubmit()" in expression:
            await self.prepare("#account-form")
        if "getElementById('import-form').requestSubmit()" in expression:
            await self.prepare("#import-file")
        if "getElementById('account-form').scrollIntoView" in expression:
            await self.prepare("#account-form")
        return await super().evaluate(expression)


async def workspace_replay(cdp, fixture, output):
    adapter = LibraryLayoutReplay(cdp, fixture)
    adapter.legacy_submit_navigation = False
    try:
        results, captures = await workspace.exercise(adapter, fixture, output)
        results["E04_import_return_focus_exact_origin_stage06"] = results.pop("E04_import_return_focus_visible_search")
        return results, captures
    finally:
        (output / "library-layout-adaptations.json").write_text(json.dumps({
            "scope": "Actual native task navigation; original fields/CAS/proof/auth and hidden-service-submit oracle unchanged. One generic-focus oracle explicitly superseded by exact Import origin.",
            "adaptations": adapter.adaptations,
        }, indent=2), encoding="utf-8", newline="\n")


async def compatible(args):
    workspace.VisibleWorkspaceReplay = LibraryLayoutReplay
    return await workspace.compatibility(args)


async def exercise(cdp, fixture, output):
    results, captures, evidence = {}, [], {}

    async def check(name, expression):
        results[name] = await cdp.evaluate(expression) is True

    async def activate(selector):
        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('Visible library task unavailable');
          e.scrollIntoView({{block:'center'}});e.focus();}})()""")
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13, text="\r")
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13)
        await cdp.settle("!busy")

    async def fill(identity, value):
        await cdp.evaluate(f"""(()=>{{const e=document.getElementById({json.dumps(identity)});
          e.value={json.dumps(value)};e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()""")

    async def accounts():
        if await cdp.evaluate("!!document.getElementById('library-accounts')"):
            await activate("#library-accounts")

    async def upload(content=PROFILE, filename="managed.ovpn"):
        await fill("import-region", "north")
        await cdp.evaluate("""(()=>{const t=new DataTransfer();
          t.items.add(new File([""" + json.dumps(content) + "]," + json.dumps(filename) + """,{type:'text/plain'}));
          document.getElementById('import-file').files=t.files;
          document.getElementById('import-managed-account').checked=true;})()""")
        await activate("#import-submit")

    async def refresh():
        await click(cdp, "#refresh")
        await cdp.settle("!busy")

    async def capture_task(name):
        previous = controls.VIEWPORTS
        controls.VIEWPORTS = ((320, 800), (360, 800), (768, 1024), (1440, 900))
        try:
            return await capture(cdp, output, name)
        finally:
            controls.VIEWPORTS = previous

    async def finish():
        await check("no_credentials_in_storage_URL_or_visible_text", """(()=>{
          const marker=/synthetic-library-(?:user|password)/;
          return !marker.test(location.href+document.body.textContent)
            &&![localStorage,sessionStorage].some(s=>Object.keys(s).some(k=>marker.test(k+s.getItem(k))));})()""")
        results["no_runtime_plan_or_action"] = not fixture.requests and not fixture.adapter.calls
        evidence["calls"] = json.loads(await cdp.evaluate("JSON.stringify(window.__libraryCalls)"))
        (output / "library-task.json").write_text(json.dumps({
            "case": CASE, "baseline": BASELINE, "results": results, "evidence": evidence,
        }, indent=2), encoding="utf-8", newline="\n")
        qualify_cases(results, baseline=BASELINE)
        return results, captures

    await cdp.evaluate("""window.__libraryCalls=[];window.__libraryFetch=window.fetch;
      window.fetch=async(url,options)=>{
        const row={path:url,method:options?.method||'GET'};window.__libraryCalls.push(row);
        if(options?.body&&['/api/accounts','/api/services','/api/profiles'].includes(url)){
          const b=JSON.parse(options.body);row.fields=Object.keys(b).sort();
          if(url==='/api/accounts'){
            row.endpoint_ids=b.endpoint_ids;row.expected_revision=b.expected_revision;
            row.credentials_match=b.username==='synthetic-library-user'&&b.password==='synthetic-library-password';
          }
          if(url==='/api/services'){
            row.service_id=b.service_id;row.port=b.port;row.endpoint_ids=b.endpoint_ids;
            row.region=b.region;row.protocol=options.headers?.['X-Nexus-Configuration-Protocol'];
            row.expected_revision=b.expected_revision;row.original_proof_matches=b.expected_incarnation===draft.base.incarnation;
          }
          if(url==='/api/profiles'){row.region=b.region;row.filename=b.filename;row.managed=b.credential_mode==='managed';}
        }
        try{
          const response=await window.__libraryFetch(url,options);row.status=response.status;
          if(url==='/api/profiles'&&window.__loseImport){window.__loseImport=false;row.transportRejected=true;throw Error('Synthetic lost import response');}
          if(url==='/api/accounts'&&options?.method==='PUT'&&window.__loseAccount){window.__loseAccount=false;row.transportRejected=true;throw Error('Synthetic lost account response after actual commit');}
          if(url==='/api/inventory'&&window.__failInventory){row.deliveredStatus=500;return new Response('Synthetic inventory failure',{status:500});}
          return response;
        }catch(error){row.rejected=true;throw error;}
      };""")
    await activate("#add-service" if CASE == "empty" else 'button[data-service-id="browser-service"]')
    await fill("port", "19091")
    await cdp.evaluate("""window.__libraryDraft=draft;window.__libraryBase=draft.base;
      window.__libraryBefore=JSON.stringify({id:draft.values.service_id,port:document.getElementById('port').value,
        members:[...draft.selected],revision:draft.revision,dirty:draft.dirty});""")
    same = """draft===window.__libraryDraft&&draft.base===window.__libraryBase
      &&JSON.stringify({id:draft.values.service_id,port:document.getElementById('port').value,
        members:[...draft.selected],revision:draft.revision,dirty:draft.dirty})===window.__libraryBefore"""
    if CASE == "control":
        await activate("#editor-back")
        await activate("#library-open")
    else:
        await activate("#editor-library")
    await check("library_overview_offers_tasks_without_unrelated_forms", """(()=>{
      const a=document.getElementById('library-accounts'),i=document.getElementById('library-import');
      return !!a&&a.checkVisibility()&&!!i&&i.checkVisibility()
        &&!document.getElementById('account-form').checkVisibility()
        &&!document.getElementById('import-form').checkVisibility();})()""")
    if CASE == "narrow":
        captures.extend(await capture_task("library-overview"))
    await accounts()
    if CASE != "empty":
        await click(cdp, '#account-endpoints input[data-endpoint-id="east:alpha"]')
    if CASE in ("cancel", "status-cancel", "control"):
        await fill("account-username", "synthetic-library-user")
        await fill("account-password", "synthetic-library-password")
        if CASE == "status-cancel":
            await activate("#status-tab")
            await activate("#resume-edit")
        else:
            await activate("#library-close")
        await check("cancel_retains_exact_B_D", same)
        await check("cancel_secret_inputs_are_cleared",
            "!document.getElementById('account-username').value&&!document.getElementById('account-password').value")
        await check("cancel_clears_new_secrets_keeps_same_service_draft",
            same + "&&!document.getElementById('account-username').value"
            "&&!document.getElementById('account-password').value")
        await check("cancel_navigation_sends_no_mutation",
            "window.__libraryCalls.every(r=>r.method==='GET')")
        if CASE == "control":
            await check("Control_library_close_returns_exact_control_origin_with_retained_draft",
                same + "&&document.getElementById('control-overview').checkVisibility()"
                "&&document.activeElement===document.getElementById('library-open')")
            await activate("#resume-edit")
            await check("Control_library_detour_resume_preserves_same_B_D", same)
    elif CASE == "hidden":
        before = fixture.state.config_path.read_bytes()
        await activate("#library-overview")
        await fill("account-username", "synthetic-library-user")
        await fill("account-password", "synthetic-library-password")
        await cdp.evaluate("document.getElementById('account-form').requestSubmit()")
        await cdp.settle("!busy")
        await accounts()
        await fill("import-region", "north")
        await cdp.evaluate("""(()=>{const t=new DataTransfer();t.items.add(new File([""" +
            json.dumps(PROFILE) + """],'hidden.ovpn',{type:'text/plain'}));
          document.getElementById('import-file').files=t.files;
          document.getElementById('import-managed-account').checked=true;
          document.getElementById('import-form').requestSubmit();})()""")
        await cdp.settle("!busy")
        await check("hidden_native_forms_cannot_write_even_with_valid_inputs",
            "window.__libraryCalls.every(r=>r.method==='GET')")
        results["hidden_requests_preserve_config_and_profile_population"] = (
            before == fixture.state.config_path.read_bytes()
            and not (fixture.state.profiles_path / "north/hidden.ovpn").exists())
        await activate("#library-close")
        await check("hidden_form_probe_then_close_preserves_B_D_and_clears_secrets", same +
            "&&!document.getElementById('account-password').value&&!document.getElementById('account-username').value")
    else:
        await activate("#library-close")
        await activate("#editor-import")
        if CASE == "refresh-failure":
            await cdp.evaluate("window.__failInventory=true")
        if CASE == "uncertain":
            await cdp.evaluate("window.__loseImport=true")
        await upload()
        imported = fixture.state.profiles_path / "north/managed.ovpn"
        results["actual_single_file_import_persists_exact_synthetic_bytes"] = imported.read_bytes() == PROFILE.encode()
        await check("import_keeps_original_B_D_and_prior_account_scope",
            same + ("&&accountSelected.size===0" if CASE == "empty" else
                    "&&accountSelected.size===1&&accountSelected.has('east:alpha')"))
        await check("import_no_live_ready_or_service_mutation",
            "window.__libraryCalls.filter(r=>r.path==='/api/profiles').length===1"
            "&&!window.__libraryCalls.some(r=>r.path==='/api/services')"
            "&&!/verified live|VPN connected/i.test(document.getElementById('import-result').textContent)")
        if CASE in ("refresh-failure", "uncertain"):
            await check("import_failure_truthful_no_hidden_repeat",
                ("document.getElementById('import-result').textContent.includes('Profile imported')"
                 "&&document.getElementById('save').disabled" if CASE == "refresh-failure" else
                 "/could not be confirmed/i.test(document.getElementById('import-result').textContent)")
                + "&&window.__libraryCalls.filter(r=>r.path==='/api/profiles').length===1")
            await cdp.evaluate("window.__failInventory=false")
            await refresh()
            await check("safe_refresh_never_reimports_or_selects_profile",
                same + "&&window.__libraryCalls.filter(r=>r.path==='/api/profiles').length===1")
        elif CASE == "outcomes":
            original = imported.read_bytes()
            await upload(PROFILE + "# different\n")
            results["duplicate_conflict_does_not_overwrite"] = imported.read_bytes() == original
            await upload(PROFILE + "up /synthetic/never-run\n", "blocked.ovpn")
            results["blocked_profile_not_retained"] = not (fixture.state.profiles_path / "north/blocked.ovpn").exists()
            await upload(PROFILE, "invalid.OVPN")
            results["invalid_filename_not_retained_or_replaced"] = (
                not (fixture.state.profiles_path / "north/invalid.OVPN").exists()
                and imported.read_bytes() == original)
            await check("actual_import_outcome_HTTP_statuses_and_exact_single_file_fields", """(()=>{
              const rows=window.__libraryCalls.filter(r=>r.path==='/api/profiles');
              return JSON.stringify(rows.map(r=>r.status))==='[201,409,422,400]'
                &&rows.every(r=>r.method==='POST'&&r.managed
                  &&JSON.stringify(r.fields)==='["content_base64","credential_mode","filename","region"]');})()""")
            await check("all_import_outcomes_keep_exact_B_D", same)
        else:
            contextual = await cdp.evaluate("!!document.getElementById('import-account-action')")
            results["import_has_actionable_exact_account_handoff"] = contextual
            if contextual:
                if CASE == "blocked-route":
                    await activate("#library-close")
                    await fill("endpoint-search", "north:managed")
                    await activate('button[data-selection-key="endpoint-account:north:managed"]')
                else:
                    await activate("#import-account-action")
                old_scope = "accountSelected.size===0" if CASE == "empty" else "accountSelected.size===1&&accountSelected.has('east:alpha')"
                await check("requested_target_review_does_not_assign_or_widen", old_scope + """
                  &&document.getElementById('account-save').disabled
                  &&document.getElementById('account-context').checkVisibility()
                  &&document.getElementById('account-context').textContent.includes('north:managed')""")
                captures.extend(await capture_task("exact-account-target-review"))
                await activate("#account-use-context")
                await check("reviewed_scope_returns_focus_to_visible_new_username",
                    "document.activeElement===document.getElementById('account-username')&&document.activeElement.checkVisibility()")
                await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Tab", code="Tab", windowsVirtualKeyCode=9)
                await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Tab", code="Tab", windowsVirtualKeyCode=9)
                await check("native_account_keyboard_order_after_context_review",
                    "document.activeElement===document.getElementById('account-password')")
            else:
                await click(cdp, '#account-endpoints input[data-endpoint-id="east:alpha"]')
                await click(cdp, '#account-endpoints input[data-endpoint-id="north:managed"]')
            await fill("account-username", "synthetic-library-user")
            await fill("account-password", "synthetic-library-password")
            if CASE == "auth":
                await cdp.evaluate("""window.__libraryFetch('/api/logout',{method:'POST',
                  headers:{'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},body:'{}'})""")
                await refresh()
                await check("auth_loss_clears_context_B_D_secrets_and_protected_DOM",
                    "draft===null&&snapshot===null&&!session&&!csrf&&accountContext===null"
                    "&&libraryReturnFocus===null&&importedAccountTarget===null"
                    "&&!document.getElementById('account-password').value"
                    "&&!document.getElementById('account-username').value"
                    "&&!document.getElementById('workspace').textContent.includes('north:managed')"
                    "&&document.getElementById('login').checkVisibility()")
                await check("auth_loss_never_replays_account_or_service_save",
                    "!window.__libraryCalls.some(r=>r.path==='/api/services'||r.path==='/api/accounts'&&r.method==='PUT')")
                return await finish()
            if CASE == "account-uncertain":
                await cdp.evaluate("window.__loseAccount=true")
            account_revision = await cdp.evaluate("accountProjection.configuration_revision")
            await activate("#account-save")
            saved = json.loads(fixture.state.config_path.read_text())
            results["account_persists_only_exact_reviewed_encrypted_target"] = (
                [e["endpoint"] for e in saved["credentials"]["entries"]] == ["north:managed"]
                and (not saved["services"] if CASE == "empty" else
                     saved["services"]["19080"]["endpoint_ids"] == ["east:alpha"])
                and saved["library_unrelated"] == "SYNTHETIC-PRESERVE"
                and "synthetic-library-user" not in fixture.state.config_path.read_text()
                and "synthetic-library-password" not in fixture.state.config_path.read_text())
            if CASE == "account-uncertain":
                await check("actual_account_commit_lost_response_is_fenced_and_not_replayed",
                    same + "&&!document.getElementById('account-password').value"
                    "&&document.getElementById('account-save').disabled"
                    "&&/could not be confirmed/i.test(document.getElementById('account-result').textContent)"
                    "&&window.__libraryCalls.filter(r=>r.path==='/api/accounts'&&r.method==='PUT').length===1")
                await refresh()
            await check("account_success_clears_secrets_preserves_stale_B_D_original_proof",
                same + "&&draft.stale&&!document.getElementById('account-username').value"
                "&&!document.getElementById('account-password').value"
                + ("" if CASE == "empty" else "&&snapshot.services.find(s=>s.service_id==='browser-service').incarnation===draft.base.incarnation"))
            await activate("#library-close")
            await check("return_same_editor_exact_original_focus",
                same + "&&document.getElementById('editor').checkVisibility()"
                + ("&&document.activeElement.dataset.selectionKey==='endpoint-account:north:managed'"
                   if CASE == "blocked-route" else "&&document.activeElement===document.getElementById('editor-import')"))
            if CASE == "empty":
                await check("empty_original_selection_still_empty_after_import_and_account",
                    "draft.selected.size===0&&document.getElementById('save').disabled")
                await fill("endpoint-search", "north:managed")
                await click(cdp, 'input[data-selection-key="endpoint:north:managed"]')
            await activate("#review-updated")
            await activate("#conflict-accept")
            await check("account_revision_review_acceptance_does_not_save",
                "window.__libraryCalls.filter(r=>r.path==='/api/services').length===0")
            reviewed_revision = await cdp.evaluate("draft.revision")
            await activate("#save")
            persisted = json.loads(fixture.state.config_path.read_text())
            calls = json.loads(await cdp.evaluate("JSON.stringify(window.__libraryCalls)"))
            account_calls = [r for r in calls if r["path"] == "/api/accounts" and r["method"] == "PUT"]
            service_calls = [r for r in calls if r["path"] == "/api/services"]
            results["actual_account_body_scope_revision_and_single_service_save"] = (
                len(account_calls) == 1 and account_calls[0]["status"] == 200
                and account_calls[0]["fields"] == ["endpoint_ids", "expected_revision", "password", "username"]
                and account_calls[0]["credentials_match"] is True
                and account_calls[0]["expected_revision"] == account_revision
                and exact_targets(account_calls[0]["endpoint_ids"], ["north:managed"])
                and len(service_calls) == 1 and service_calls[0]["status"] == 200
                and service_calls[0]["fields"] == ["endpoint_ids", "expected_incarnation", "expected_revision", "port", "region", "service_id"]
                and service_calls[0]["protocol"] == "incarnation-v1"
                and service_calls[0]["expected_revision"] == reviewed_revision
                and service_calls[0]["port"] == 19091
                and service_calls[0]["region"] == ("*" if CASE == "empty" else "east")
                and service_calls[0]["original_proof_matches"] is True
                and exact_targets(service_calls[0]["endpoint_ids"],
                                  ["north:managed"] if CASE == "empty" else ["east:alpha"]))
            results["final_service_and_account_envelopes_persist_exactly"] = (
                persisted["services"]["19091"]["service_id"] == service_calls[0]["service_id"]
                and exact_targets(persisted["services"]["19091"]["endpoint_ids"],
                                  ["north:managed"] if CASE == "empty" else ["east:alpha"])
                and persisted["credentials"] == saved["credentials"]
                and persisted["library_unrelated"] == "SYNTHETIC-PRESERVE"
                and "19080" not in persisted["services"])
            captures.extend(await capture_task("library-completed"))
    return await finish()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--workspace-compatibility", action="store_true")
    parser.add_argument("--compatibility", choices=("accounts", "onboarding", "control", "action", "composition"))
    parser.add_argument("--compatibility-auth-policy", action="store_true")
    parser.add_argument("--count", type=int, choices=(1, 5, 25), default=1)
    parser.add_argument("--case", choices=("core", "cancel", "outcomes", "refresh-failure", "uncertain",
        "blocked-route", "empty", "auth", "hidden", "status-cancel", "account-uncertain", "narrow", "control"), default="core")
    args = parser.parse_args()
    BASELINE, CASE = args.baseline, args.case
    print(asyncio.run(compatible(args) if args.compatibility else run(
        args, fixture_class=workspace.WorkspaceFixture if args.workspace_compatibility else LibraryFixture,
        exercise_case=workspace_replay if args.workspace_compatibility else exercise)))
