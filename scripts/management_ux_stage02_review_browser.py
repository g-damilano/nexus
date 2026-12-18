"""Independent stage-02 capacity: installed UI, owned loopback fixtures, no VPN.

Pure fact oracles are separate from browser extraction. Baseline mode records
failed/blocked cases, never qualifies a candidate. No author candidate is chosen
implicitly; --installed is mandatory.
"""
import argparse
import asyncio
import json
from pathlib import Path
import re

from scripts.management_control_browser import Fixture, click, login
from scripts.management_diagnostics_browser import DiagnosticFixture, run


PROJECTION_CASES = (
    "normal_ledger_disclosed_exact_details", "expiry_refresh_keeps_details_and_focus",
    "configured_copy_is_not_live_evidence", "normal_library_roundtrip_keeps_draft",
    "auth_boundary_clears_details_and_secrets", "no_incidental_intent_or_runtime_mutations",
)
CLEANUP_CASES = (
    "retained_stop_direct_under_read_failures", "hidden_stop_negative_control_rejected",
    "stop_cancel_keeps_exact_focus_and_sends_no_action",
)


def technical_ledger_visible(text):
    if not isinstance(text, str):
        return True  # Missing extraction is not evidence that a ledger is hidden.
    return bool(re.search(
        r"(?:desired|saved|applied|retained) revision\s*:|last applied\s*:\s*(?:none|\d+)|retained\s*:\s*(?:none|\d+)|current admission\s*:|execution scope\s*:|last lifecycle observation\s*:",
        text, re.I))


def address_claim_is_qualified(text):
    if not isinstance(text, str) or not re.search(r"configured address", text, re.I):
        return False
    without_negated = re.sub(
        r"\bnot (?:a |an )?(?:observed |currently )?(?:running |verified |live )?(?:address|listener)\b",
        "", text, flags=re.I)
    return not re.search(
        r"\bverified\s+(?:live\s+|running\s+)?(?:address|listener)\b|\blive listener\b|\blistener\s+(?:verified|running)\b",
        without_negated, re.I)


def assess_card(facts):
    return (facts.get("found") is True and facts.get("technical_visible") is False
            and not technical_ledger_visible(facts.get("normal_text"))
            and facts.get("details_found") is True and facts.get("details_opened") is True
            and type(facts.get("expected_revision")) is int
            and facts.get("detail_revision") == facts["expected_revision"]
            and type(facts.get("detail_revision")) is int
            and facts.get("expected_admission") in {"active", "inactive", "unknown"}
            and facts.get("detail_admission") == facts["expected_admission"]
            and facts.get("expected_scope") in {"live", "dry_run", "unverified", "unknown"}
            and facts.get("detail_scope") == facts["expected_scope"])


def assess_continuity(facts):
    return (facts.get("opened_before") is True and facts.get("open_after_expiry") is True
            and facts.get("open_after_refresh") is True
            and facts.get("expiry_rerender_observed") is True
            and facts.get("refresh_rerender_observed") is True
            and facts.get("exact_configure_focus_after_expiry") is True
            and facts.get("exact_configure_focus_after_refresh") is True
            and facts.get("focus_after_expiry") == facts.get("expected_service")
            and facts.get("focus_after_refresh") == facts.get("expected_service")
            and isinstance(facts.get("expected_service"), str)
            and bool(facts["expected_service"]))


def assess_copy(facts):
    return (isinstance(facts.get("expected"), str) and bool(facts["expected"])
            and facts.get("copied") == facts["expected"]
            and address_claim_is_qualified(facts.get("card_text"))
            and facts.get("configured_label") is True
            and facts.get("positive_live_claim") is False
            and facts.get("feedback_disclaims_probe") is True)


def assess_library(facts):
    return (facts.get("explicit_entry") is True and facts.get("default_forms_hidden") is True
            and facts.get("hidden_fields_focusable") is False
            and facts.get("account_form_reached") is True
            and facts.get("import_entry_reached") is True
            and facts.get("returned_to_entry") is True
            and facts.get("forms_hidden_after_return") is True
            and facts.get("hidden_fields_focusable_after_return") is False
            and facts.get("exact_dirty_draft_retained") is True)


def assess_auth(facts):
    return (facts.get("details_existed_before") is True
            and facts.get("workspace_hidden_signed_out") is True
            and facts.get("secret_fields_cleared") is True
            and facts.get("details_found_after_reauth") is True
            and facts.get("details_open_after_reauth") is False)


def assess_stop(facts):
    return (facts.get("service_id") == "browser-service"
            and facts.get("action") == "stop" and facts.get("visible") is True
            and facts.get("disabled") is False and facts.get("technical_disclosure_needed") is False)


def qualify_review(results, required):
    if set(results) != set(required) or not required:
        raise AssertionError("Missing, extra or empty independent review population")
    failed = [name for name in required if results[name] is not True]
    if failed:
        raise AssertionError("Independent review not qualified: " + ", ".join(failed))
    return True


DOM_HELPERS = r"""(()=>{
 const visible=e=>{
   if(!e||!e.getClientRects().length||getComputedStyle(e).visibility==='hidden')return false;
   for(let p=e;p;p=p.parentElement){
     if(p.hidden||getComputedStyle(p).display==='none')return false;
     if(p.tagName==='DETAILS'&&!p.open&&!p.querySelector('summary')?.contains(e))return false;
   }return true;
 };
 const card=()=>[...document.querySelectorAll('#services article')]
   .find(e=>e.querySelector('button[data-service-id="browser-service"]')
     ||e.querySelector('button[data-control-service-id="browser-service"]'));
 const text=e=>{
   if(!e)return '';
   const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);const out=[];
   while(walker.nextNode())if(visible(walker.currentNode.parentElement))
     out.push(walker.currentNode.textContent.trim());
   return out.filter(Boolean).join('\n');
 };
 const disclosure=()=>{
   const e=card();if(!e)return null;
   const toggle=[...e.querySelectorAll('summary,button[aria-expanded]')]
     .find(n=>/details|technical/i.test(n.textContent));
   if(!toggle)return null;
   const native=toggle.closest('details');
   const panel=native||document.getElementById(toggle.getAttribute('aria-controls'));
   return {toggle,panel,open:native?native.open:toggle.getAttribute('aria-expanded')==='true'};
 };
 const setDetails=open=>{
   const d=disclosure();if(!d||!d.panel)return false;
   if(d.open!==open){d.toggle.focus();d.toggle.click();}return true;
 };
 const libraryEntry=()=>[...document.querySelectorAll('button,summary,a[href]')]
   .find(e=>visible(e)&&/library|manage profiles|manage accounts/i.test(e.textContent)
     &&!/close|back|return/i.test(e.textContent)&&!e.closest('#services'));
 const closeLibrary=()=>{
   const controls=[...document.querySelectorAll('button,summary,a[href]')];
   let target=controls.find(e=>visible(e)&&(
     /close.*library|(?:back|return).*?(?:control|services|overview)/i.test(
       e.getAttribute('aria-label')||e.textContent)
     ||e.closest('#library')&&/^(?:close|back|done)$/i.test(e.textContent.trim())));
   let kind='explicit-return';
   if(!target){
     const opener=libraryEntry(),native=opener?.closest('details');
     if(native?.open||opener?.getAttribute('aria-expanded')==='true'){
       target=opener;kind='expanded-toggle';
     }
   }
   if(!target)return {found:false,kind:'not-found'};
   const name=(target.getAttribute('aria-label')||target.textContent).trim();
   target.focus();target.click();return {found:true,kind,name};
 };
 const hiddenFieldsFocusable=()=>{
   const previous=document.activeElement;let focusable=false;
   for(const id of ['account-username','account-password','import-region']){
     const e=document.getElementById(id);
     if(e){e.focus();focusable ||= document.activeElement===e;}
   }
   previous?.focus();return focusable;
 };
 const exactConfigureFocus=id=>{
   const e=document.activeElement;
   return !!e&&e.tagName==='BUTTON'&&e.type==='button'&&!e.disabled
     &&e.dataset.serviceId===id&&!e.dataset.controlAction
     &&/\bconfigure\b/i.test(e.getAttribute('aria-label')||e.textContent)
     &&!!card()?.contains(e)&&visible(e);
 };
 const visibleUnknown=()=>{
   const t=text(card());
   return /availability unknown/i.test(t)&&!/Available\s*·\s*last observed request|Last request successful/i.test(t);
 };
 const focusService=()=>document.activeElement?.dataset.serviceId||null;
 const stop=()=>document.querySelector(
   'button[data-control-service-id="browser-service"][data-control-action="stop"]');
 window.__s02={visible,card,text,disclosure,setDetails,libraryEntry,closeLibrary,
   hiddenFieldsFocusable,exactConfigureFocus,visibleUnknown,focusService,stop};
 const original=window.fetch;
 window.__s02Mutations=[];
 window.fetch=(url,options={})=>{
   const method=(options.method||'GET').toUpperCase();
   if(!['GET','HEAD'].includes(method)&&!['/api/login','/api/logout'].includes(String(url)))
     window.__s02Mutations.push({path:String(url),method});
   return original(url,options);
 };
})()"""


async def read_card(cdp):
    return await cdp.evaluate(r"""(()=>{
      const h=window.__s02,e=h.card(),d=h.disclosure(),t=h.text(e);
      return {found:!!e,technical_visible:/desired revision\s*:|current admission\s*:|execution scope\s*:|last lifecycle observation\s*:/i.test(t),
        details_found:!!(d&&d.panel),normal_text:t};
    })()""")


async def stop_facts(cdp):
    return await cdp.evaluate("""(()=>{
      const h=window.__s02,e=h.stop();return {service_id:e?.dataset.controlServiceId,
        action:e?.dataset.controlAction,visible:h.visible(e),disabled:e?.disabled,
        technical_disclosure_needed:!!e?.closest('details:not([open])')};
    })()""")


async def projection_exercise(cdp, fixture, output, baseline):
    facts = {}
    original_configuration = fixture.state.config_path.read_bytes()
    await fixture.observe(200)
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    await cdp.evaluate(DOM_HELPERS)
    facts["card"] = await read_card(cdp)
    details_found = await cdp.evaluate("window.__s02.setDetails(true)")
    facts["card"].update(await cdp.evaluate(r"""(()=>{
      const d=window.__s02.disclosure(),t=d?.panel?.innerText||'';
      const desired=snapshot.services.find(e=>e.service_id==='browser-service');
      const row=controlProjection.services.find(e=>e.service_id==='browser-service');
      const rev=t.match(/desired revision\s*:\s*(\d+)/i);
      const admission=t.match(/(?:current )?admission\s*:\s*(active|inactive|unknown)/i);
      const scope=t.match(/(?:execution )?scope\s*:\s*(live|dry_run|unverified|unknown)/i);
      return {details_opened:!!d?.open,expected_revision:desired?.desired_revision,
        expected_admission:row?.observed?.current_admission,
        expected_scope:row?.observed?.execution_scope,
        detail_revision:rev?Number(rev[1]):null,detail_admission:admission?.[1]??null,
        detail_scope:scope?.[1]??null,details_text:t};
    })()"""))
    continuity = {"expected_service": "browser-service", "opened_before": bool(details_found)}
    if details_found:
        continuity["before_bound_available"] = await cdp.evaluate("""(()=>{
          const h=window.__s02,p=servicePresentations().find(
            e=>e.service.service_id==='browser-service'),e=h.card();
          return p?.availability==='available'&&!!e?.isConnected
            &&/Available\\s*·\\s*last observed request|Last request successful/i.test(h.text(e));
        })()""")
        await cdp.evaluate("""window.__s02BeforeExpiryCard=window.__s02.card();
          window.__s02BeforeExpiryConnected=!!window.__s02BeforeExpiryCard?.isConnected;
          const row=statusProjection.services.find(e=>e.service_id==='browser-service');
          if(!row)throw Error('Missing real status row for expiry review');
          row.fresh_for_seconds=.15;
          statusReceivedAt=performance.now();scheduleDiagnosticsExpiry();
          document.querySelector('button[data-service-id="browser-service"]').focus()""")
        try:
            await cdp.settle("""window.__s02BeforeExpiryConnected===true
              &&window.__s02.card()?.isConnected===true
              &&window.__s02.card()!==window.__s02BeforeExpiryCard
              &&window.__s02BeforeExpiryCard.isConnected===false
              &&window.__s02.visibleUnknown()""")
        except (RuntimeError, TimeoutError):
            continuity["expiry_settlement"] = "DOM_TRANSITION_NOT_CONFIRMED"
        continuity.update(await cdp.evaluate("""({
          open_after_expiry:!!window.__s02.disclosure()?.open,
          focus_after_expiry:window.__s02.focusService(),
          expiry_dom_replaced:window.__s02BeforeExpiryConnected===true
            &&window.__s02.card()?.isConnected===true
            &&window.__s02.card()!==window.__s02BeforeExpiryCard
            &&window.__s02BeforeExpiryCard.isConnected===false,
          expiry_visible_unknown:window.__s02.visibleUnknown(),
          exact_configure_focus_after_expiry:window.__s02.exactConfigureFocus('browser-service')})"""))
        continuity["expiry_rerender_observed"] = (
            continuity["before_bound_available"] is True
            and continuity["expiry_dom_replaced"] is True
            and continuity["expiry_visible_unknown"] is True)
        await cdp.evaluate("""window.__s02BeforeRefreshCard=window.__s02.card();
          window.__s02BeforeRefreshConnected=!!window.__s02BeforeRefreshCard?.isConnected;
          refresh()""")
        try:
            await cdp.settle("""window.__s02BeforeRefreshConnected===true
              &&window.__s02.card()?.isConnected===true
              &&window.__s02.card()!==window.__s02BeforeRefreshCard
              &&window.__s02BeforeRefreshCard.isConnected===false""")
        except (RuntimeError, TimeoutError):
            continuity["refresh_settlement"] = "DOM_TRANSITION_NOT_CONFIRMED"
        continuity.update(await cdp.evaluate("""({
          open_after_refresh:!!window.__s02.disclosure()?.open,
          focus_after_refresh:window.__s02.focusService(),
          refresh_rerender_observed:window.__s02BeforeRefreshConnected===true
            &&window.__s02.card()?.isConnected===true
            &&window.__s02.card()!==window.__s02BeforeRefreshCard
            &&window.__s02BeforeRefreshCard.isConnected===false,
          exact_configure_focus_after_refresh:window.__s02.exactConfigureFocus('browser-service')})"""))
    facts["continuity"] = continuity
    await cdp.evaluate("window.__s02.setDetails(false)")
    facts["copy"] = await cdp.evaluate(r"""(async()=>{
      const h=window.__s02,e=h.card(),expected=snapshot.services.find(
        s=>s.service_id==='browser-service').configured_address;
      let copied=null;const original=navigator.clipboard.writeText;
      navigator.clipboard.writeText=async value=>{copied=value};
      try{
        const messageBefore=document.getElementById('message').textContent;
        const button=[...e.querySelectorAll('button')].find(n=>/copy.*address/i.test(n.textContent));
        if(button)button.click();await Promise.resolve();await Promise.resolve();
        const t=h.text(e),withoutNegated=t.replace(
          /\bnot (?:a |an )?(?:observed |currently )?(?:running |verified |live )?(?:address|listener)\b/gi,'');
        const status=e.querySelector('.nx-v10-service-address p[role=status]');
        return {expected,copied,card_text:t,configured_label:/configured address/i.test(t),
          positive_live_claim:/\bverified\s+(?:live\s+|running\s+)?(?:address|listener)\b|\blive listener\b|\blistener\s+(?:verified|running)\b/i.test(withoutNegated),
          feedback_disclaims_probe:h.visible(status)
            &&/Configured address copied/i.test(status.textContent)
            &&/does not test listener reachability/i.test(status.textContent)
            &&document.getElementById('message').textContent===messageBefore};
      }finally{navigator.clipboard.writeText=original}
    })()""")
    await click(cdp, 'button[data-service-id="browser-service"]')
    await cdp.evaluate("""const input=document.getElementById('port');input.value='19099';
      input.dispatchEvent(new Event('input',{bubbles:true}));""")
    facts["library"] = await cdp.evaluate("""(()=>{
      const h=window.__s02,entry=h.libraryEntry(),forms=['account-form','import-form'];
      const hidden=forms.every(id=>!h.visible(document.getElementById(id)));
      const hiddenFocusable=h.hiddenFieldsFocusable();
      return {explicit_entry:!!entry,default_forms_hidden:hidden,hidden_fields_focusable:hiddenFocusable};
    })()""")
    if facts["library"]["explicit_entry"]:
        await cdp.evaluate("window.__s02.libraryEntry().focus();window.__s02.libraryEntry().click()")
        facts["library"].update(await cdp.evaluate("""({
          account_form_reached:window.__s02.visible(document.getElementById('account-form')),
          import_entry_reached:window.__s02.visible(document.getElementById('import-toggle'))})"""))
        facts["library"]["return_affordance"] = await cdp.evaluate("window.__s02.closeLibrary()")
        facts["library"]["returned_to_entry"] = await cdp.evaluate(
            "document.activeElement===window.__s02.libraryEntry()")
        facts["library"].update(await cdp.evaluate("""({
          forms_hidden_after_return:['account-form','import-form'].every(
            id=>!window.__s02.visible(document.getElementById(id))),
          hidden_fields_focusable_after_return:window.__s02.hiddenFieldsFocusable()})"""))
    facts["library"]["exact_dirty_draft_retained"] = await cdp.evaluate(
        "draft?.dirty===true&&draft.selected.size===1&&draft.selected.has('east:alpha')&&document.getElementById('port').value==='19099'")
    await cdp.evaluate("""window.__s02.setDetails(true);
      document.getElementById('account-password').value='synthetic-review-only';
      window.__s02Confirm=window.confirm;window.confirm=()=>true;""")
    await click(cdp, "#logout")
    await cdp.settle("!busy&&!document.getElementById('login').hidden")
    auth = await cdp.evaluate("""({
      workspace_hidden_signed_out:document.getElementById('workspace').hidden,
      secret_fields_cleared:document.getElementById('account-password').value===''&&document.getElementById('account-username').value===''})""")
    await cdp.evaluate("window.confirm=window.__s02Confirm")
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    await login(cdp, fixture)
    auth.update(await cdp.evaluate("""({
      details_found_after_reauth:!!window.__s02.disclosure()?.panel,
      details_open_after_reauth:!!window.__s02.disclosure()?.open})"""))
    auth["details_existed_before"] = bool(details_found)
    facts["auth"] = auth
    facts["mutations"] = await cdp.evaluate("window.__s02Mutations")
    results = {
        PROJECTION_CASES[0]: assess_card(facts["card"]),
        PROJECTION_CASES[1]: assess_continuity(continuity) if details_found else None,
        PROJECTION_CASES[2]: assess_copy(facts["copy"]),
        PROJECTION_CASES[3]: assess_library(facts["library"]),
        PROJECTION_CASES[4]: assess_auth(auth) if details_found else None,
        PROJECTION_CASES[5]: not facts["mutations"] and not fixture.actions()
                            and fixture.state.config_path.read_bytes() == original_configuration,
    }
    return finish(output, results, facts, PROJECTION_CASES, baseline), []


async def cleanup_exercise(cdp, fixture, output, baseline):
    await click(cdp, 'button[data-control-service-id="browser-service"][data-control-action="start"]')
    await cdp.settle("!busy")
    assert fixture.adapter.active == {"browser-service"}, "Synthetic canonical start did not complete"
    fixture.control._records["browser-service"].phase = "cleanup_failed"
    fixture.fail_configuration = True
    await cdp.evaluate(DOM_HELPERS)
    await cdp.evaluate("""const original=window.fetch;
      window.fetch=(url,options)=>['/api/status','/api/inventory'].includes(url)
        ?Promise.resolve(new Response('Synthetic read failure',{status:500}))
        :original(url,options);""")
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    facts = {"direct": await stop_facts(cdp)}
    await cdp.evaluate("window.__s02StopStyle=window.__s02.stop().style.display;window.__s02.stop().style.display='none'")
    facts["hidden_negative"] = await stop_facts(cdp)
    await cdp.evaluate("window.__s02.stop().style.display=window.__s02StopStyle")
    before = len(fixture.actions())
    await click(cdp, 'button[data-control-service-id="browser-service"][data-control-action="stop"]')
    await cdp.settle("document.getElementById('control-dialog').open")
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape",
                   windowsVirtualKeyCode=27)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape",
                   windowsVirtualKeyCode=27)
    await cdp.settle("!busy")
    facts["cancel"] = await cdp.evaluate("""({
      service:document.activeElement.dataset.controlServiceId,
      action:document.activeElement.dataset.controlAction,
      dialog_closed:!document.getElementById('control-dialog').open})""")
    facts["cancel"]["runtime_action_count_unchanged"] = len(fixture.actions()) == before
    results = {
        CLEANUP_CASES[0]: assess_stop(facts["direct"]),
        CLEANUP_CASES[1]: assess_stop(facts["direct"]) and not assess_stop(facts["hidden_negative"]),
        CLEANUP_CASES[2]: facts["cancel"] == {
            "service": "browser-service", "action": "stop", "dialog_closed": True,
            "runtime_action_count_unchanged": True},
    }
    return finish(output, results, facts, CLEANUP_CASES, baseline), []


def finish(output, results, facts, required, baseline):
    report = {
        "scope": "Actual installed synthetic stage-02 independent subset; no VPN",
        "outcome": "BASELINE_NOT_QUALIFIED" if baseline else "NOT_QUALIFIED",
        "results": results, "facts": facts,
        "statuses": {key: "NOT_RUN" if value is None else "PASS" if value is True else "FAIL"
                     for key, value in results.items()},
        "activation": "DOM/native keyboard handlers; no physical-pointer or full accessibility claim",
    }
    if not baseline:
        try:
            qualify_review(results, required)
            report["outcome"] = "PASS_SCOPED"
        finally:
            (output / "independent-stage02.json").write_text(
                json.dumps(report, indent=2), encoding="utf-8")
    else:
        (output / "independent-stage02.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--case", choices=("projection", "cleanup"), required=True)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    exercise = projection_exercise if args.case == "projection" else cleanup_exercise

    async def selected(cdp, fixture, output):
        return await exercise(cdp, fixture, output, args.baseline)

    print(asyncio.run(asyncio.wait_for(
        run(args, fixture_class=DiagnosticFixture if args.case == "projection" else Fixture,
            exercise_case=selected), timeout=120)))
