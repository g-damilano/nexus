"""Stage05 installed HTTP/DOM recovery tasks; synthetic owned state, no VPN.

Uses the unchanged installed runner, numeric-loopback audit and owned Chrome.
Python proof checks are evidence evaluators, not a model of the JavaScript.
"""
import argparse
import asyncio
import json
from pathlib import Path

from scripts.management_control_browser import Fixture, click, capture
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases

BASELINE = False
CASE = "port"


def strict_proof(proof, required):
    return (isinstance(proof, dict) and bool(required)
            and all(proof.get(key) is True for key in required))


class ConflictFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        folder = self.state.profiles_path / "UK"
        folder.mkdir()
        profile = (self.state.profiles_path / "east/alpha.ovpn").read_bytes()
        for name in "abcd":
            (folder / f"{name}.ovpn").write_bytes(profile)
        self.document = {
            "host": "127.0.0.1", "port_map": {"8001": "UK"},
            "services": {"8001": {"service_id": "browser-service",
                "desired_revision": 1, "endpoint_ids": ["UK:a", "UK:b"]}},
            "conflict_unrelated": "SYNTHETIC-PRESERVE",
        }
        self.write_configuration()

    def factory(self, store, profiles):
        self.store = store
        return super().factory(store, profiles)

    def external_edit(self, **fields):
        return self.store.edit_service(expected_revision=self.store.snapshot()["revision"],
            service_id="browser-service", **fields)


async def exercise(cdp, fixture, output):
    results, evidence, captures = {}, {}, []

    async def check(name, expression):
        results[name] = await cdp.evaluate(expression) is True

    async def activate(selector):
        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('Unavailable visible recovery control');
          e.scrollIntoView({{block:'center'}});e.focus();}})()""")
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13, text="\r")
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13)
        await cdp.settle("!busy")

    async def value(identity, value):
        await cdp.evaluate(f"""(()=>{{const e=document.getElementById({json.dumps(identity)});
          e.value={json.dumps(value)};e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()""")

    async def refresh():
        await click(cdp, "#refresh")
        await cdp.settle("!busy")

    await cdp.evaluate("""window.__conflictCalls=[];window.__conflictFetch=window.fetch;
      window.fetch=async(url,options)=>{
        const row={path:url,method:options?.method||'GET'};window.__conflictCalls.push(row);
        if(url==='/api/services')row.body=JSON.parse(options.body);
        try {
          const response=await window.__conflictFetch(url,options);row.status=response.status;
          if(url==='/api/services'&&window.__loseSave){
            window.__loseSave=false;row.transportRejected=true;throw Error('Synthetic response lost after commit');
          }
          if(url==='/api/services'&&window.__save5xx){
            window.__save5xx=false;row.deliveredStatus=502;return new Response('Synthetic lost success',{status:502});
          }
          if(url==='/api/configuration'&&window.__failRead)return new Response('Synthetic read failure',{status:500});
          if(url==='/api/configuration'&&window.__inconsistent){
            const value=await response.json();value.revision='synthetic-unbound-revision';
            return new Response(JSON.stringify(value),{status:200,headers:{'Content-Type':'application/json'}});
          }
          return response;
        } catch(error){row.rejected=true;throw error;}
      };""")
    if CASE == "cleanup":
        control = fixture.control.snapshot()
        await fixture.control.act(service_id="browser-service", action="start",
            expected_configuration_revision=control["configuration_revision"],
            expected_control_revision=control["control_revision"])
        await refresh()
    await activate('button[data-service-id="browser-service"]')
    await value("port", "8002")
    await cdp.evaluate("window.__conflictBase=draft.base;window.__conflictDraft=draft")
    if CASE == "helpers":
        expressions = {
            "actual_JS_latest_only_proposal": "compareIntent(b,b,l).find(r=>r.field==='port').proposal===8003",
            "actual_JS_draft_only_proposal": "compareIntent(b,d,b).find(r=>r.field==='port').proposal===8002",
            "actual_JS_threeway_port_conflict_not_auto_chosen": "compareIntent(b,d,l).find(r=>r.field==='port').conflict===true",
            "actual_JS_equal_changes_agree": "!compareIntent(b,d,d).find(r=>r.field==='port').conflict",
            "actual_JS_membership_conflict_no_union": "(()=>{const r=compareIntent(b,{...b,endpoint_ids:['a','c']},{...b,endpoint_ids:['a','d']}).find(r=>r.field==='endpoint_ids');return r.conflict&&JSON.stringify(r.proposal)==='[\"a\",\"c\"]';})()",
            "actual_JS_member_identity_case_sensitive": "!sameIntentField('endpoint_ids',['UK:A'],['UK:a'])",
            "actual_JS_duplicate_members_not_equal": "!sameIntentField('endpoint_ids',['a','a'],['a','b'])",
            "actual_JS_allowlist_excludes_secrets_and_envelopes": "JSON.stringify(Object.keys(serviceIntent({...b,password:'never-copy',credentials:{raw:'never-copy'}})).sort())==='[\"endpoint_ids\",\"port\",\"region\",\"service_id\"]'",
            "actual_JS_helpers_do_not_mutate_B_D_L": "(()=>{const before=JSON.stringify([b,d,l]);compareIntent(b,d,l);return before===JSON.stringify([b,d,l]);})()",
        }
        for name, expression in expressions.items():
            await check(name, "(()=>{const b=Object.freeze({service_id:'s',port:8001,region:'UK',endpoint_ids:Object.freeze(['a','b'])});"
                "const d={...b,port:8002},l={...b,port:8003};return " + expression + ";})()")
    elif CASE in ("port", "members", "members-latest", "unrelated", "second-race"):
        if CASE.startswith("members"):
            await click(cdp, 'input[data-selection-key="endpoint:UK:b"]')
            await click(cdp, 'input[data-selection-key="endpoint:UK:c"]')
            fixture.external_edit(endpoint_ids=["UK:a", "UK:d"])
        elif CASE == "unrelated":
            fixture.document = json.loads(fixture.state.config_path.read_text())
            fixture.document["conflict_unrelated"] = "EXTERNAL-PRESERVE"
            fixture.write_configuration()
            from nexus.management.accounts import AccountStore
            AccountStore(fixture.store, fixture.state.key_path).save(
                expected_revision=fixture.store.snapshot()["revision"], endpoint_ids=["UK:d"],
                username="synthetic-conflict-user", password="synthetic-conflict-password")
            encrypted_before = json.loads(fixture.state.config_path.read_text())["credentials"]
        else:
            fixture.external_edit(port=8003)
        before = fixture.state.config_path.read_bytes()
        await activate("#save")
        await check("definite409_preserves_original_base_draft_and_port",
            "draft===window.__conflictDraft&&draft.base===window.__conflictBase"
            "&&Object.isFrozen(draft.base)&&document.getElementById('port').value==='8002'&&draft.stale")
        results["definite409_does_not_write"] = before == fixture.state.config_path.read_bytes()
        await refresh()
        await check("stale_save_fenced_no_hidden_retry",
            "document.getElementById('save').disabled"
            "&&window.__conflictCalls.filter(r=>r.path==='/api/services').length===1")
        available = await cdp.evaluate("!!document.getElementById('review-updated')")
        results["explicit_in_editor_comparison_available"] = available
        if available:
            # Actual candidate1 409 opens its comparison after fresh read.
            # Never click the disabled opener when that same review is visible.
            if not await cdp.evaluate("document.getElementById('conflict-review').checkVisibility()"):
                await activate("#review-updated")
            await check("comparison_has_B_D_L_and_exact_sets",
                "document.getElementById('conflict-review').checkVisibility()"
                "&&document.getElementById('conflict-fields').textContent.includes('Original base')"
                "&&document.getElementById('conflict-fields').textContent.includes('Your draft')"
                "&&document.getElementById('conflict-fields').textContent.includes('Latest saved')")
            await activate("#conflict-cancel")
            await check("comparison_cancel_preserves_B_D_no_revision_capture",
                "draft.base===window.__conflictBase&&draft.revision===draft.base.revision"
                "&&document.getElementById('port').value==='8002'&&draft.stale")
            await activate("#review-updated")
            if CASE in ("port", "second-race"):
                await check("conflicting_port_requires_explicit_choice", "document.getElementById('conflict-accept').disabled")
                await click(cdp, 'input[data-conflict-field="port"][value="draft"]')
            elif CASE.startswith("members"):
                await check("membership_conflict_requires_explicit_choice_no_implicit_union",
                    "document.getElementById('conflict-accept').disabled"
                    "&&draft.selected.size===2&&draft.selected.has('UK:a')&&draft.selected.has('UK:c')")
                await click(cdp, 'input[data-conflict-field="endpoint_ids"][value="' +
                    ("latest" if CASE == "members-latest" else "draft") + '"]')
            if CASE == "unrelated":
                await check("comparison_never_contains_credentials_or_envelopes",
                    "document.getElementById('conflict-review').checkVisibility()"
                    "&&!/synthetic-conflict-user|synthetic-conflict-password|password_encrypted|username_encrypted/"
                    ".test(document.getElementById('conflict-fields').textContent)")
            captures += await capture(cdp, output, "comparison-" + CASE)
            await activate("#conflict-accept")
            await check("acceptance_captures_reviewed_CAS_but_does_not_save",
                "!draft.stale&&draft.base===window.__conflictBase&&draft.revision===snapshot.revision"
                "&&window.__conflictCalls.filter(r=>r.path==='/api/services').length===1")
            revision = await cdp.evaluate("draft.revision")
            if CASE == "second-race":
                fixture.external_edit(port=8004)
                race_bytes = fixture.state.config_path.read_bytes()
            await activate("#save")
            if CASE == "second-race":
                results["second_race409_cannot_write"] = fixture.state.config_path.read_bytes() == race_bytes
                await check("second_race_reopens_review_with_original_B_current_D",
                    "draft===window.__conflictDraft&&draft.base===window.__conflictBase"
                    "&&document.getElementById('port').value==='8002'&&draft.stale"
                    "&&document.getElementById('conflict-review').checkVisibility()"
                    "&&document.getElementById('conflict-accept').disabled")
                await click(cdp, 'input[data-conflict-field="port"][value="latest"]')
                await activate("#conflict-accept")
                await check("second_review_acceptance_still_not_save",
                    "document.getElementById('port').value==='8004'"
                    "&&window.__conflictCalls.filter(r=>r.path==='/api/services').length===2")
                revision = await cdp.evaluate("draft.revision")
                await activate("#save")
            saved = json.loads(fixture.state.config_path.read_text())
            writes = json.loads(await cdp.evaluate("JSON.stringify(window.__conflictCalls.filter(r=>r.path==='/api/services'))"))
            results["explicit_save_uses_latest_reviewed_revision"] = (
                len(writes) == (3 if CASE == "second-race" else 2) and writes[-1]["status"] == 200
                and writes[-1]["method"] == "PUT" and writes[0]["status"] == 409
                and writes[-1]["body"] == {
                    "service_id": "browser-service", "expected_revision": revision,
                    "port": 8004 if CASE == "second-race" else 8002, "region": "UK",
                    "endpoint_ids": ["UK:a", "UK:d"] if CASE == "members-latest" else
                        ["UK:a", "UK:c"] if CASE == "members" else ["UK:a", "UK:b"]}
                and saved["services"]["8004" if CASE == "second-race" else "8002"]["endpoint_ids"] == (
                    ["UK:a", "UK:d"] if CASE == "members-latest" else
                    ["UK:a", "UK:c"] if CASE == "members" else ["UK:a", "UK:b"]))
            results["unrelated_fields_preserved"] = saved["conflict_unrelated"] == (
                "EXTERNAL-PRESERVE" if CASE == "unrelated" else "SYNTHETIC-PRESERVE")
            if CASE == "unrelated":
                results["actual_encrypted_account_bytes_preserved"] = (
                    saved["credentials"] == encrypted_before
                    and all(saved["credentials"]["entries"][0][key].encode()
                        == encrypted_before["entries"][0][key].encode()
                        for key in ("username_encrypted", "password_encrypted")))
            evidence["writes"] = writes
    elif CASE in ("uncertain", "confirmed", "uncertain-different", "uncertain-unknown", "uncertain-5xx"):
        await cdp.evaluate("window.__failRead=true" if CASE == "confirmed" else
            "window.__save5xx=true" if CASE == "uncertain-5xx" else "window.__loseSave=true")
        await activate("#save")
        saved = json.loads(fixture.state.config_path.read_text())
        results["actual_store_save_completed"] = "8002" in saved["services"]
        if CASE.startswith("uncertain"):
            await check("ambiguous_save_preserves_draft_and_blocks_duplicate",
                "draft===window.__conflictDraft&&draft.saveUncertain&&document.getElementById('save').disabled")
            await check("ambiguous_save_requires_post_attempt_read_before_review",
                "document.getElementById('review-updated')?.disabled===true"
                "&&/unknown/i.test(document.getElementById('save-observation').textContent)")
            if CASE == "uncertain-different":
                fixture.external_edit(port=8003)
            if CASE == "uncertain-unknown":
                fixture.fail_configuration = True
            await refresh()
            expected = "unknown" if CASE == "uncertain-unknown" else "different" if CASE == "uncertain-different" else "matching"
            await check("fresh_read_reports_observation_without_causal_claim",
                "document.getElementById('save-observation')?.checkVisibility()"
                f"&&/{expected}/i.test(document.getElementById('save-observation').textContent)"
                "&&/does not prove/i.test(document.getElementById('save-observation').textContent)")
            if CASE == "uncertain-unknown":
                await check("unreadable_after_ambiguity_stays_locked",
                    "document.getElementById('review-updated').disabled&&document.getElementById('save').disabled")
                fixture.fail_configuration = False
                await refresh()
            await activate("#review-updated")
            await activate("#conflict-cancel")
            await check("uncertain_comparison_cancel_does_not_unfence_mutation",
                "draft.saveUncertain&&document.getElementById('save').disabled"
                "&&draft.base===window.__conflictBase")
            await activate("#review-updated")
            if CASE == "uncertain-different":
                await click(cdp, 'input[data-conflict-field="port"][value="latest"]')
            await activate("#conflict-accept")
            await check("uncertain_reconciliation_explicit_acceptance_not_replay",
                "!draft.saveUncertain&&draft.revision===snapshot.revision"
                "&&window.__conflictCalls.filter(r=>r.path==='/api/services').length===1"
                "&&draft.base===window.__conflictBase")
        else:
            await check("confirmed_save_read_failure_truthful_saved_refresh_required",
                "/saved/i.test(document.getElementById('message').textContent)"
                "&&/refresh/i.test(document.getElementById('message').textContent)&&draft===null")
        await check("no_second_save_after_outcome",
            "window.__conflictCalls.filter(r=>r.path==='/api/services').length===1")
    elif CASE in ("deleted", "reused", "port-collision", "create-collision", "missing", "latest-failure", "latest-inconsistent", "auth", "cleanup"):
        if CASE in ("deleted", "reused"):
            fixture.store.remove_service(expected_revision=fixture.store.snapshot()["revision"], service_id="browser-service")
            await refresh()
            if CASE == "reused":
                fixture.store.create_service(expected_revision=fixture.store.snapshot()["revision"],
                    service_id="browser-service", port=8003, endpoint_ids=["UK:a", "UK:d"], region="UK")
                await refresh()
            await check("observed_deleted_or_reused_target_locked_never_recreated",
                "draft.base===window.__conflictBase&&document.getElementById('port').value==='8002'"
                "&&document.getElementById('save').disabled&&document.getElementById('review-updated').disabled"
                "&&/deleted|continuity/i.test(document.getElementById('save-blocker').textContent)")
        elif CASE in ("port-collision", "create-collision"):
            if CASE == "create-collision":
                await cdp.evaluate("window.confirm=()=>true")
                await activate("#cancel-edit")
                await activate("#add-service")
                await value("service-id", "collision-service")
                await value("port", "8002")
                await click(cdp, 'input[data-selection-key="region:UK"]')
            fixture.store.create_service(expected_revision=fixture.store.snapshot()["revision"],
                service_id="collision-service", port=8002 if CASE == "port-collision" else 8004,
                endpoint_ids=["UK:d"], region="UK")
            await refresh()
            await activate("#review-updated")
            await check("collision_requires_explicit_new_value_no_target_adoption",
                "document.getElementById('conflict-accept').disabled"
                "&&/already configured/.test(document.getElementById('conflict-blocker').textContent)")
            await activate("#conflict-cancel")
            await value("service-id" if CASE == "create-collision" else "port",
                        "chosen-new-service" if CASE == "create-collision" else "8005")
            await activate("#review-updated")
            await activate("#conflict-accept")
            await check("collision_resolution_review_does_not_save",
                "window.__conflictCalls.every(r=>r.path!=='/api/services')")
            await activate("#save")
            current = fixture.store.snapshot()
            results["explicit_collision_resolution_preserves_other_target"] = (
                any(r["service_id"] == "collision-service" and r["endpoint_ids"] == ["UK:d"] for r in current["services"])
                and any(r["service_id"] == ("chosen-new-service" if CASE == "create-collision" else "browser-service")
                    and r["port"] == (8002 if CASE == "create-collision" else 8005) for r in current["services"]))
        else:
            fixture.external_edit(port=8003)
            await refresh()
            await activate("#review-updated")
            await click(cdp, 'input[data-conflict-field="port"][value="draft"]')
            if CASE == "missing":
                (fixture.state.profiles_path / "UK/b.ovpn").unlink()
                await activate("#conflict-accept")
                before = fixture.state.config_path.read_bytes()
                await activate("#save")  # Real server freshly revalidates, despite old browser inventory.
                results["missing_member_fresh_server_rejection_no_write"] = before == fixture.state.config_path.read_bytes()
                await check("missing_member_never_replaced_in_retained_draft",
                    "draft.selected.size===2&&draft.selected.has('UK:b')"
                    "&&window.__conflictCalls.filter(r=>r.path==='/api/services').length===1"
                    "&&window.__conflictCalls.find(r=>r.path==='/api/services').status===400")
                await refresh()
                await check("missing_member_current_inventory_blocks_acceptance",
                    "document.getElementById('save').disabled&&document.getElementById('selection-problems').checkVisibility()")
            elif CASE in ("latest-failure", "latest-inconsistent", "cleanup"):
                if CASE == "latest-inconsistent":
                    await cdp.evaluate("window.__inconsistent=true")
                else:
                    fixture.fail_configuration = True
                await refresh()
                await check("latest_failure_locks_readable_draft_preserves_base",
                    "draft.base===window.__conflictBase&&document.getElementById('save').disabled"
                    "&&document.getElementById('review-updated').disabled"
                    "&&document.getElementById('port').value==='8002'")
                await activate("#editor-back")
                if CASE == "cleanup":
                    stop = '[data-control-service-id="browser-service"][data-control-action="stop"]'
                    await check("conflict_failed_latest_retained_Stop_independent_visible_enabled",
                        "(()=>{const e=document.querySelector(" + json.dumps(stop) +
                        ");return !!e&&e.checkVisibility()&&!e.disabled&&!e.closest('details');})()")
                    # Control intentionally remains busy while its review is open.
                    # The normal task helper's !busy wait is not a dialog oracle.
                    await click(cdp, stop)
                    await cdp.settle("document.getElementById('control-dialog').open")
                    await activate("#control-cancel")
                    await check("Stop_review_cancel_restores_exact_focus_no_action",
                        "document.activeElement===document.querySelector(" + json.dumps(stop) + ")")
                    results["no_cleanup_action_after_cancel"] = not fixture.actions()
                await check("failed_latest_back_and_resume_remain_available",
                    "document.getElementById('resume-edit').checkVisibility()")
                await activate("#resume-edit")
                await check("resume_after_failed_latest_exact_B_D_target_and_focus",
                    "draft===window.__conflictDraft&&draft.base===window.__conflictBase"
                    "&&document.getElementById('port').value==='8002'&&draft.selected.has('UK:a')"
                    "&&draft.selected.has('UK:b')&&draft.selected.size===2"
                    "&&document.activeElement===document.getElementById('editor-title')")
            else:
                # Real protected API revocation, no mock401 or private signedOut call.
                await cdp.evaluate("window.__conflictFetch('/api/logout',{method:'POST',headers:{'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},body:'{}'})")
                await refresh()
                await check("auth_loss_clears_B_D_comparison_new_inputs_no_replay",
                    "draft===null&&snapshot===null&&!session&&!csrf"
                    "&&document.getElementById('service-id').value===''"
                    "&&document.getElementById('port').value===''"
                    "&&document.getElementById('conflict-fields').children.length===0"
                    "&&document.getElementById('account-password').value===''"
                    "&&document.getElementById('control-review').children.length===0"
                    "&&document.getElementById('login').checkVisibility()")
        if CASE not in ("port-collision", "create-collision", "missing"):
            await check("recovery_navigation_no_mutation",
                "window.__conflictCalls.every(r=>r.path!=='/api/services')")
    if CASE == "cleanup":
        results["only_explicit_synthetic_setup_start_and_cancelled_Stop_plan"] = (
            fixture.adapter.calls == [{"action": "start", "service_id": "browser-service"}]
            and len(fixture.requests) == 1 and fixture.requests[0]["path"].endswith("/plan")
            and not fixture.actions())
    else:
        results["no_runtime_plan_or_action"] = not fixture.requests and not fixture.adapter.calls
    evidence["calls"] = json.loads(await cdp.evaluate("JSON.stringify(window.__conflictCalls)"))
    (output / "conflict-task.json").write_text(json.dumps({
        "case": CASE, "baseline": BASELINE, "results": results, "evidence": evidence,
    }, indent=2), encoding="utf-8", newline="\n")
    qualify_cases(results, baseline=BASELINE)
    return results, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--case", choices=("port", "members", "members-latest", "unrelated", "uncertain", "confirmed",
        "second-race", "deleted", "reused", "port-collision", "create-collision", "missing",
        "latest-failure", "latest-inconsistent", "auth", "cleanup", "uncertain-different", "uncertain-unknown", "uncertain-5xx", "helpers"), default="port")
    args = parser.parse_args()
    BASELINE, CASE = args.baseline, args.case
    print(asyncio.run(run(args, fixture_class=ConflictFixture, exercise_case=exercise)))
