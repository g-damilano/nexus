"""Stage06 single-file/contextual library tasks on an actual installed app.

Unchanged numeric-loopback/owned-Chrome guard. Synthetic credentials never enter
the request trace; DOM File/DataTransfer is not OS file-picker qualification.
"""
import argparse
import asyncio
import json
from pathlib import Path

from scripts.management_control_browser import Fixture, click, capture
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases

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
        self.write_configuration()

    def factory(self, store, profiles):
        self.store = store
        return super().factory(store, profiles)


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
            row.expected_revision=b.expected_revision;row.original_proof_matches=b.expected_incarnation===draft.base.incarnation;
          }
          if(url==='/api/profiles'){row.region=b.region;row.filename=b.filename;row.managed=b.credential_mode==='managed';}
        }
        try{
          const response=await window.__libraryFetch(url,options);row.status=response.status;
          if(url==='/api/profiles'&&window.__loseImport){window.__loseImport=false;row.transportRejected=true;throw Error('Synthetic lost import response');}
          if(url==='/api/inventory'&&window.__failInventory)return new Response('Synthetic inventory failure',{status:500});
          return response;
        }catch(error){row.rejected=true;throw error;}
      };""")
    await activate('button[data-service-id="browser-service"]')
    await fill("port", "19091")
    await cdp.evaluate("""window.__libraryDraft=draft;window.__libraryBase=draft.base;
      window.__libraryBefore=JSON.stringify({id:draft.values.service_id,port:document.getElementById('port').value,
        members:[...draft.selected],revision:draft.revision,dirty:draft.dirty});""")
    same = """draft===window.__libraryDraft&&draft.base===window.__libraryBase
      &&JSON.stringify({id:draft.values.service_id,port:document.getElementById('port').value,
        members:[...draft.selected],revision:draft.revision,dirty:draft.dirty})===window.__libraryBefore"""
    await activate("#editor-library")
    await check("library_overview_offers_tasks_without_unrelated_forms", """(()=>{
      const a=document.getElementById('library-accounts'),i=document.getElementById('library-import');
      return !!a&&a.checkVisibility()&&!!i&&i.checkVisibility()
        &&!document.getElementById('account-form').checkVisibility()
        &&!document.getElementById('import-form').checkVisibility();})()""")
    await accounts()
    await click(cdp, '#account-endpoints input[data-endpoint-id="east:alpha"]')
    if CASE == "cancel":
        await fill("account-username", "synthetic-library-user")
        await fill("account-password", "synthetic-library-password")
        await activate("#library-close")
        await check("cancel_retains_exact_B_D", same)
        await check("cancel_secret_inputs_are_cleared",
            "!document.getElementById('account-username').value&&!document.getElementById('account-password').value")
        await check("cancel_clears_new_secrets_keeps_same_service_draft",
            same + "&&!document.getElementById('account-username').value"
            "&&!document.getElementById('account-password').value")
        await check("cancel_navigation_sends_no_mutation",
            "window.__libraryCalls.every(r=>r.method==='GET')")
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
            same + "&&accountSelected.size===1&&accountSelected.has('east:alpha')")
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
            await check("all_import_outcomes_keep_exact_B_D", same)
        else:
            contextual = await cdp.evaluate("!!document.getElementById('import-account-action')")
            results["import_has_actionable_exact_account_handoff"] = contextual
            if contextual:
                await activate("#import-account-action")
                await check("requested_target_review_does_not_assign_or_widen", """accountSelected.size===1
                  &&accountSelected.has('east:alpha')&&document.getElementById('account-save').disabled
                  &&document.getElementById('account-context').checkVisibility()
                  &&document.getElementById('account-context').textContent.includes('north:managed')""")
                await activate("#account-use-context")
            else:
                await click(cdp, '#account-endpoints input[data-endpoint-id="east:alpha"]')
                await click(cdp, '#account-endpoints input[data-endpoint-id="north:managed"]')
            await fill("account-username", "synthetic-library-user")
            await fill("account-password", "synthetic-library-password")
            account_revision = await cdp.evaluate("accountProjection.configuration_revision")
            await activate("#account-save")
            saved = json.loads(fixture.state.config_path.read_text())
            results["account_persists_only_exact_reviewed_encrypted_target"] = (
                [e["endpoint"] for e in saved["credentials"]["entries"]] == ["north:managed"]
                and saved["services"]["19080"]["endpoint_ids"] == ["east:alpha"]
                and saved["library_unrelated"] == "SYNTHETIC-PRESERVE"
                and "synthetic-library-user" not in fixture.state.config_path.read_text()
                and "synthetic-library-password" not in fixture.state.config_path.read_text())
            await check("account_success_clears_secrets_preserves_stale_B_D_original_proof",
                same + "&&draft.stale&&!document.getElementById('account-username').value"
                "&&!document.getElementById('account-password').value"
                "&&snapshot.services.find(s=>s.service_id==='browser-service').incarnation===draft.base.incarnation")
            await activate("#library-close")
            await check("return_same_editor_exact_original_focus",
                same + "&&document.getElementById('editor').checkVisibility()"
                "&&document.activeElement===document.getElementById('editor-import')")
            await activate("#review-updated")
            await activate("#conflict-accept")
            await check("account_revision_review_acceptance_does_not_save",
                "window.__libraryCalls.filter(r=>r.path==='/api/services').length===0")
            await activate("#save")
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
                and service_calls[0]["original_proof_matches"] is True
                and exact_targets(service_calls[0]["endpoint_ids"], ["east:alpha"]))
            captures += await capture(cdp, output, "library-completed")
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--case", choices=("core", "cancel", "outcomes", "refresh-failure", "uncertain"), default="core")
    args = parser.parse_args()
    BASELINE, CASE = args.baseline, args.case
    print(asyncio.run(run(args, fixture_class=LibraryFixture, exercise_case=exercise)))
