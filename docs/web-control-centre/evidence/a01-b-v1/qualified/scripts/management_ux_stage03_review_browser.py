"""Independent focused-workspace review: real installed HTTP/DOM, synthetic only.

No implicit candidate selection. Baseline mode retains FAIL/NOT_RUN, never
qualifies a stage. Existing installed runner, SafetyGuard and CDP Fetch unchanged.
"""
import argparse
import ast
import asyncio
import hashlib
import json
from pathlib import Path

from scripts.management_control_browser import Fixture, click, login
from scripts.management_diagnostics_browser import run


CASES = {
    "navigation": (
        "focused_single_editor", "status_library_back_resume_exact_draft",
        "rejected_incompatible_and_cancel_keep_draft", "explicit_discard_exact_origin",
        "search_enter_never_saves", "navigation_has_no_mutation"),
    "failed-save": ("failed_save_refresh_preserves_without_retry",),
    "conflict": ("real_409_preserved_and_fenced_without_retry",),
    "auth": ("expiry_clears_protected_draft_secrets_preview_with_notice",),
    "cleanup": ("direct_retained_stop_during_failed_reads",
                "back_stop_resume_preserves_exact_draft"),
}


def exact_draft(actual, expected):
    return (isinstance(actual, dict) and isinstance(expected, dict)
            and set(expected) == {"id", "port", "members", "revision", "dirty"}
            and expected["id"] == "browser-service" and expected["port"] == "19123"
            and expected["members"] == ["east:alpha", "west:beta"]
            and isinstance(expected["revision"], str) and bool(expected["revision"])
            and expected["dirty"] is True and actual.get("dirty") is True
            and actual == expected)


def assess(facts, *, required, drafts=(), expected=None):
    """Missing/wrong proof is not a pass, even if all remaining facts look good."""
    return (bool(required) and all(facts.get(key) is True for key in required)
            and all(exact_draft(facts.get(key), expected) for key in drafts))


RULES = {
    "focused_single_editor": ("one_form", "one_submit_handler", "editor_visible",
                             "overview_hidden", "unrelated_forms_hidden_unfocusable"),
    "status_library_back_resume_exact_draft": (
        "status_observed", "library_observed", "back_observed", "resume_observed",
        "resume_exact_editor_focus"),
    "rejected_incompatible_and_cancel_keep_draft": (
        "incompatible_decision_observed", "cancel_decision_observed"),
    "explicit_discard_exact_origin": (
        "discard_decision_observed", "draft_cleared", "editor_hidden",
        "exact_origin_focus", "saved_bytes_unchanged"),
    "search_enter_never_saves": (
        "native_enter_dispatched", "no_service_mutation", "saved_bytes_unchanged"),
    "navigation_has_no_mutation": ("no_non_auth_mutation", "no_runtime_action",
                                  "no_storage_url_console_leak"),
    "failed_save_refresh_preserves_without_retry": (
        "real_server_500", "one_exact_save", "refresh_observed",
        "no_retry", "saved_bytes_unchanged", "no_false_saved_message", "no_runtime_action"),
    "real_409_preserved_and_fenced_without_retry": (
        "real_server_409", "one_exact_save", "refresh_observed",
        "no_retry", "save_fenced", "truthful_hold", "latest_bytes_unchanged", "no_runtime_action"),
    "expiry_clears_protected_draft_secrets_preview_with_notice": (
        "actual_401", "preview_existed", "preview_cleared", "secrets_cleared",
        "signedout_protected_values_cleared", "loss_notice", "no_draft_after_reauth",
        "no_replay", "no_storage_url_console_leak"),
    "direct_retained_stop_during_failed_reads": (
        "stop_visible_enabled_exact", "hidden_stop_rejected", "cancel_no_action",
        "cancel_exact_stop_focus"),
    "back_stop_resume_preserves_exact_draft": (
        "back_observed", "stop_visible_enabled_exact", "cancel_no_action",
        "cancel_exact_stop_focus", "resume_observed", "resume_exact_editor_focus"),
}
DRAFTS = {
    "status_library_back_resume_exact_draft": ("after_status", "after_library", "after_back", "after_resume"),
    "rejected_incompatible_and_cancel_keep_draft": ("after_incompatible", "after_cancel"),
    "search_enter_never_saves": ("after_enter",),
    "failed_save_refresh_preserves_without_retry": ("after_failure", "after_refresh"),
    "real_409_preserved_and_fenced_without_retry": ("after_failure", "after_refresh"),
    "back_stop_resume_preserves_exact_draft": ("after_back", "after_resume"),
}


def evaluate_case(name, facts, expected):
    return assess(facts, required=RULES[name], drafts=DRAFTS.get(name, ()), expected=expected)


def qualify(results, required):
    if not required or set(results) != set(required) or any(results[n] is not True for n in required):
        raise AssertionError("Incomplete or failed independent stage03 critical population")
    return True


class ReviewFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        folder = self.state.profiles_path / "west"
        folder.mkdir()
        (folder / "beta.ovpn").write_text(
            "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
            "<ca>\nSYNTHETIC CA\n</ca>\n", encoding="utf-8")
        self.document["port_map"]["19081"] = "west"
        self.document["services"]["19081"] = {
            "service_id": "other-service", "desired_revision": 1,
            "endpoint_ids": ["west:beta"]}
        self.write_configuration()
        self.fail_save = False
        self.save_calls = []

    def factory(self, store, profiles):
        control = super().factory(store, profiles)
        for name in ("create_service", "edit_service"):
            original = getattr(store, name)

            def save(*args, _original=original, **kwargs):
                self.save_calls.append(kwargs)
                if self.fail_save:
                    raise OSError("Synthetic definite save failure")
                return _original(*args, **kwargs)
            setattr(store, name, save)
        return control


HELPERS = r"""(()=>{
 const visible=e=>{
   if(!e||!e.isConnected||!e.getClientRects().length)return false;
   for(let p=e;p;p=p.parentElement){
     if(p.hidden||p.inert||getComputedStyle(p).display==='none'||getComputedStyle(p).visibility==='hidden')return false;
     if(p.tagName==='DETAILS'&&!p.open&&!p.querySelector('summary')?.contains(e))return false;
   }return true;
 };
 const find=pattern=>[...document.querySelectorAll('button,a[href],summary')]
   .find(e=>visible(e)&&!e.disabled&&pattern.test(e.getAttribute('aria-label')||e.textContent));
 const value=()=>draft?{id:document.getElementById('service-id').value,
   port:document.getElementById('port').value,members:[...draft.selected].sort(),
   revision:draft.revision,dirty:draft.dirty===true}:null;
 const back=()=>find(/^(?:back(?: to (?:services|overview|control))?|(?:return to (?:overview|services|control)))$/i);
 const resume=()=>find(/\bresume (?:editing|configuration|draft)\b/i);
 const editorFocus=()=>{
   const e=document.activeElement,root=document.getElementById('editor');
   return visible(root)&&!!e&&root.contains(e)&&visible(e)
     &&(e.id==='editor-title'||['INPUT','BUTTON','SUMMARY'].includes(e.tagName));
 };
 const hiddenForms=()=>{
   const previous=document.activeElement;let okay=true;
   for(const id of ['account-form','import-form'])okay&&=!visible(document.getElementById(id));
   for(const id of ['account-username','account-password','import-region']){
     const e=document.getElementById(id);if(e){e.focus();if(document.activeElement===e)okay=false;}
   }previous?.focus();return okay;
 };
 const stop=()=>document.querySelector('button[data-control-service-id="browser-service"][data-control-action="stop"]');
 const stopOkay=()=>{const e=stop();return visible(e)&&e.disabled===false
   &&e.dataset.controlServiceId==='browser-service'&&e.dataset.controlAction==='stop'
   &&!e.closest('details:not([open])');};
 const stopFocus=()=>document.activeElement===stop()&&stopOkay();
 const markers=['19123','east:alpha','west:beta','stage03-secret-only',
   window.__s03DraftIdentity?.id,window.__s03DraftIdentity?.revision]
   .filter(m=>typeof m==='string'&&m.length>0);
 const markerLeak=value=>markers.some(m=>String(value).includes(m));
 const leakage=()=>{
   for(const storage of [localStorage,sessionStorage])
     for(let i=0;i<storage.length;i++){
       const k=storage.key(i),v=storage.getItem(k)||'';
        if(markerLeak(k)||markerLeak(v))return true;
     }
   return markerLeak(location.href)||window.__s03ConsoleLeak
     ||window.__s03StorageLeak;
 };
 window.__s03={visible,find,value,back,resume,editorFocus,hiddenForms,stop,stopOkay,stopFocus,leakage};
 window.__s03Trace=[];window.__s03ConsoleLeak=false;window.__s03StorageLeak=false;
 const originalSetItem=Storage.prototype.setItem;
 Storage.prototype.setItem=function(key,value){
    if(markerLeak(key)||markerLeak(value))
     window.__s03StorageLeak=true;
   return originalSetItem.call(this,key,value);
 };
 const originalFetch=window.fetch;
 window.fetch=async(url,options={})=>{
   const method=(options.method||'GET').toUpperCase(),path=new URL(url,location.href).pathname;
    // No authentication capabilities, account bodies or raw configuration logged.
    const attempt={path,method};
    window.__s03Trace.push(attempt);
    try{
      const response=await originalFetch(url,options);
      attempt.status=response.status;
      return response;
    }catch(error){
      attempt.transport_rejected=true;
      throw error;
    }
 };
 for(const method of ['log','info','warn','error','debug']){
   const original=console[method].bind(console);
   console[method]=(...args)=>{
      if(args.some(a=>typeof a==='string'&&markerLeak(a)))
       window.__s03ConsoleLeak=true;
     original(...args);
   };
 }
})()"""


async def prepare(cdp, fixture):
    await cdp.call("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                   deviceScaleFactor=1, mobile=False)
    expected = dict(id="browser-service", port="19123", members=["east:alpha", "west:beta"],
                    revision=fixture.control.store.snapshot()["revision"], dirty=True)
    await cdp.evaluate("window.__s03DraftIdentity=" + json.dumps(
        {"id": expected["id"], "revision": expected["revision"]}))
    await cdp.evaluate(HELPERS)
    return expected


async def edit(cdp):
    await click(cdp, 'button[data-service-id="browser-service"]')
    await cdp.evaluate("""(()=>{
      const e=[...document.querySelectorAll('input[data-selection-key]')].find(
        e=>e.dataset.selectionKey==='endpoint:west:beta');
      if(!e)throw Error('Missing canonical mixed-member checkbox');
      if(!e.checked)e.click();
      const p=document.getElementById('port');p.value='19123';
      p.dispatchEvent(new Event('input',{bubbles:true}));
    })()""")


async def draft_value(cdp):
    return await cdp.evaluate("window.__s03.value()")


async def transition(cdp, kind):
    return await cdp.evaluate(f"""(()=>{{
      const e=window.__s03.{kind}();if(!e)return false;e.focus();e.click();return true;
    }})()""")


async def decision(cdp, selector, answer):
    await cdp.evaluate(f"""window.__s03DecisionCount=0;
      window.__s03OriginalConfirm=window.confirm;
      window.confirm=()=>{{window.__s03DecisionCount++;return {json.dumps(answer)};}};""")
    try:
        await click(cdp, selector)
        return await cdp.evaluate("window.__s03DecisionCount===1")
    finally:
        await cdp.evaluate("window.confirm=window.__s03OriginalConfirm")


async def refresh(cdp):
    before = await cdp.evaluate("window.__s03Trace.filter(e=>e.path==='/api/configuration').length")
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    return await cdp.evaluate(
        f"window.__s03Trace.filter(e=>e.path==='/api/configuration').length>{before}")


async def no_mutations(cdp):
    return await cdp.evaluate("""!window.__s03Trace.some(e=>
      !['GET','HEAD'].includes(e.method)&&!['/api/login','/api/logout'].includes(e.path))""")


async def navigation(cdp, fixture, expected):
    facts = {}
    original = fixture.state.config_path.read_bytes()
    await edit(cdp)
    obj = await cdp.call("Runtime.evaluate",
                         expression="document.getElementById('service-form')", returnByValue=False)
    listeners = await cdp.call("DOMDebugger.getEventListeners", objectId=obj["result"]["objectId"])
    layout = await cdp.evaluate("""({
      one_form:['service-form','service-id','port','endpoint-search'].every(
        id=>document.querySelectorAll('#'+id).length===1),
      editor_visible:window.__s03.visible(document.getElementById('editor')),
      overview_hidden:!window.__s03.visible(document.getElementById('services')),
      unrelated_forms_hidden_unfocusable:window.__s03.hiddenForms()})""")
    layout["one_submit_handler"] = sum(e["type"] == "submit" for e in listeners["listeners"]) == 1
    facts[CASES["navigation"][0]] = layout
    continuity = {}
    await click(cdp, "#status-tab")
    continuity["status_observed"] = await cdp.evaluate(
        "window.__s03.visible(document.getElementById('status'))&&!window.__s03.visible(document.getElementById('editor'))")
    continuity["after_status"] = await draft_value(cdp)
    await click(cdp, "#control-tab")
    if not await cdp.evaluate("window.__s03.visible(document.getElementById('editor'))"):
        continuity["status_return_via_resume"] = await transition(cdp, "resume")
        if (continuity["status_return_via_resume"] is not True
                or not exact_draft(await draft_value(cdp), expected)):
            raise AssertionError("Visible Resume did not preserve the exact authorized draft")
        await cdp.settle("window.__s03.visible(document.getElementById('editor'))")
    await click(cdp, "#editor-import")
    continuity["library_observed"] = await cdp.evaluate(
        "window.__s03.visible(document.getElementById('import-region'))")
    continuity["after_library"] = await draft_value(cdp)
    await click(cdp, "#library-close")
    back_found = await transition(cdp, "back")
    continuity["back_observed"] = back_found and await cdp.evaluate(
        "window.__s03.visible(document.getElementById('services'))&&!window.__s03.visible(document.getElementById('editor'))")
    continuity["after_back"] = await draft_value(cdp)
    resumed = await transition(cdp, "resume") if back_found else False
    continuity["resume_observed"] = resumed and await cdp.evaluate(
        "window.__s03.visible(document.getElementById('editor'))")
    continuity["resume_exact_editor_focus"] = await cdp.evaluate("window.__s03.editorFocus()")
    continuity["after_resume"] = await draft_value(cdp)
    facts[CASES["navigation"][1]] = continuity
    # An overview-only Add affordance may require leaving the editor first.
    await transition(cdp, "back")
    rejected = {"incompatible_decision_observed": await decision(cdp, "#add-service", False),
                "after_incompatible": await draft_value(cdp)}
    await transition(cdp, "resume")
    rejected["cancel_decision_observed"] = await decision(cdp, "#cancel-edit", False)
    rejected["after_cancel"] = await draft_value(cdp)
    facts[CASES["navigation"][2]] = rejected
    accepted = {"discard_decision_observed": await decision(cdp, "#cancel-edit", True)}
    accepted.update(await cdp.evaluate("""({
      draft_cleared:draft===null,editor_hidden:!window.__s03.visible(document.getElementById('editor')),
      exact_origin_focus:document.activeElement?.tagName==='BUTTON'
        &&document.activeElement.dataset.serviceId==='browser-service'
        &&/configure/i.test(document.activeElement.textContent)})"""))
    accepted["saved_bytes_unchanged"] = fixture.state.config_path.read_bytes() == original
    facts[CASES["navigation"][3]] = accepted
    facts[CASES["navigation"][5]] = {
        "no_non_auth_mutation": await no_mutations(cdp), "no_runtime_action": not fixture.actions(),
        "no_storage_url_console_leak": not await cdp.evaluate("window.__s03.leakage()")}
    await edit(cdp)
    await cdp.evaluate("document.getElementById('endpoint-search').focus()")
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                   windowsVirtualKeyCode=13, text="\r")
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
    await cdp.settle("!busy")
    facts[CASES["navigation"][4]] = {
        "native_enter_dispatched": True,
        "no_service_mutation": not fixture.save_calls,
        "observed_save_count": len(fixture.save_calls),
        "observed_service_HTTP": await cdp.evaluate(
            "window.__s03Trace.filter(e=>e.path==='/api/services'&&['POST','PUT'].includes(e.method))"),
        "saved_bytes_unchanged": fixture.state.config_path.read_bytes() == original,
        "after_enter": await draft_value(cdp)}
    return facts, {CASES["navigation"][1]} if not back_found or not resumed else set()


async def save_failure(cdp, fixture, expected, conflict=False):
    await edit(cdp)
    if conflict:
        fixture.document["synthetic_external_revision"] = "stage03-conflict"
        fixture.write_configuration()
    else:
        fixture.fail_save = True
    original = fixture.state.config_path.read_bytes()
    await click(cdp, "#save")
    await cdp.settle("!busy")
    after = await draft_value(cdp)
    fixture.fail_save = False
    observed_refresh = await refresh(cdp)
    trace = await cdp.evaluate("window.__s03Trace.filter(e=>e.path==='/api/services'&&['POST','PUT'].includes(e.method))")
    exact_body = len(fixture.save_calls) == 1 and fixture.save_calls[0] == {
        "expected_revision": expected["revision"], "service_id": expected["id"],
        "port": 19123, "endpoint_ids": expected["members"], "region": "east"}
    # Membership order is not semantic, but the exact deduplicated set is.
    if len(fixture.save_calls) == 1:
        body = dict(fixture.save_calls[0])
        body["endpoint_ids"] = sorted(body["endpoint_ids"])
        exact_body = body == {"expected_revision": expected["revision"], "service_id": expected["id"],
                             "port": 19123, "endpoint_ids": expected["members"], "region": "east"}
    f = {"one_exact_save": exact_body, "after_failure": after,
         "after_refresh": await draft_value(cdp), "refresh_observed": observed_refresh,
         "observed_service_HTTP": trace,
         "observed_save_count": len(fixture.save_calls),
         "no_retry": len(trace) == 1 and len(fixture.save_calls) == 1,
         "no_runtime_action": not fixture.actions()}
    status = 409 if conflict else 500
    f[f"real_server_{status}"] = len(trace) == 1 and trace[0]["status"] == status
    unchanged = fixture.state.config_path.read_bytes() == original
    if conflict:
        f.update(await cdp.evaluate("""({
          save_fenced:document.getElementById('save').disabled,
          truthful_hold:/changed|stale|revision|conflict/i.test(
            document.getElementById('save-blocker').textContent+' '+document.getElementById('message').textContent)})"""))
        f["latest_bytes_unchanged"] = unchanged
    else:
        f["saved_bytes_unchanged"] = unchanged
        f["no_false_saved_message"] = await cdp.evaluate(
            "!/configuration saved|saved successfully/i.test(document.getElementById('message').textContent)")
    return {CASES["conflict" if conflict else "failed-save"][0]: f}, set()


async def start(cdp):
    await click(cdp, 'button[data-control-service-id="browser-service"][data-control-action="start"]')
    await cdp.settle("!busy")


async def auth(cdp, fixture, expected):
    await start(cdp)
    await edit(cdp)
    await transition(cdp, "back")
    await cdp.evaluate("""document.getElementById('account-username').value='stage03-secret-only';
      document.getElementById('account-password').value='stage03-secret-only';""")
    await click(cdp, 'button[data-control-service-id="browser-service"][data-control-action="stop"]')
    await cdp.settle("document.getElementById('control-dialog').open")
    f = {"preview_existed": await cdp.evaluate("document.getElementById('control-dialog').open")}
    before_actions = len(fixture.actions())
    # Invalidate this synthetic session at the real authority, then let real401
    # processing clear the UI while a real Stop plan/review is pending.
    await cdp.evaluate("api('/api/logout','POST',{})")
    await cdp.evaluate("api('/api/session').catch(()=>{})")
    await cdp.settle("!busy&&!document.getElementById('login').hidden")
    f.update(await cdp.evaluate("""({
      preview_cleared:!document.getElementById('control-dialog').open
        &&historyPreview===null&&archivePreview===null&&archiveExport===null,
      secrets_cleared:['account-username','account-password'].every(id=>document.getElementById(id).value===''),
      signedout_protected_values_cleared:['service-id','port'].every(id=>document.getElementById(id).value==='')
        &&!['endpoints','selection-review'].some(id=>/east:alpha|west:beta/.test(document.getElementById(id).textContent)),
      loss_notice:/draft|unsaved/i.test(document.getElementById('message').textContent)
        &&/discard|lost|cleared|not retained|not restored|cannot.*restore/i.test(document.getElementById('message').textContent),
      no_storage_url_console_leak:!window.__s03.leakage(),
      actual_401:window.__s03Trace.some(e=>e.path==='/api/session'&&e.status===401)})"""))
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    await login(cdp, fixture)
    f["no_draft_after_reauth"] = await cdp.evaluate("draft===null")
    f["no_replay"] = len(fixture.actions()) == before_actions and not fixture.save_calls
    return {CASES["auth"][0]: f}, set()


async def cleanup(cdp, fixture, expected):
    await start(cdp)
    await edit(cdp)
    back_found = await transition(cdp, "back")
    f = {"back_observed": back_found and await cdp.evaluate(
        "!window.__s03.visible(document.getElementById('editor'))&&window.__s03.visible(document.getElementById('services'))"),
         "after_back": await draft_value(cdp)}
    fixture.control._records["browser-service"].phase = "cleanup_failed"
    fixture.fail_configuration = True
    await cdp.evaluate("""const original=window.fetch;
      window.fetch=(url,options)=>['/api/status','/api/inventory'].includes(url)
        ?Promise.resolve(new Response('Synthetic read failure',{status:500})):original(url,options);""")
    await refresh(cdp)
    f["stop_visible_enabled_exact"] = await cdp.evaluate("window.__s03.stopOkay()")
    await cdp.evaluate("window.__s03StopStyle=window.__s03.stop().style.display;window.__s03.stop().style.display='none'")
    f["hidden_stop_rejected"] = not await cdp.evaluate("window.__s03.stopOkay()")
    await cdp.evaluate("window.__s03.stop().style.display=window.__s03StopStyle")
    count = len(fixture.actions())
    await click(cdp, 'button[data-control-service-id="browser-service"][data-control-action="stop"]')
    await cdp.settle("document.getElementById('control-dialog').open")
    for event in ("keyDown", "keyUp"):
        await cdp.call("Input.dispatchKeyEvent", type=event, key="Escape", code="Escape", windowsVirtualKeyCode=27)
    await cdp.settle("!busy&&!document.getElementById('control-dialog').open")
    f["cancel_no_action"] = len(fixture.actions()) == count
    f["cancel_exact_stop_focus"] = await cdp.evaluate("window.__s03.stopFocus()")
    resumed = await transition(cdp, "resume") if back_found else False
    f["resume_observed"] = resumed and await cdp.evaluate(
        "window.__s03.visible(document.getElementById('editor'))")
    f["resume_exact_editor_focus"] = await cdp.evaluate("window.__s03.editorFocus()")
    f["after_resume"] = await draft_value(cdp)
    return {name: f for name in CASES["cleanup"]}, {CASES["cleanup"][1]} if not back_found or not resumed else set()


CAPACITY_PROOFS = (
    "attempt_before_await", "rejection_recorded", "no_status_on_rejection",
    "same_error_rethrown", "response_status_recorded", "one_attempt_per_call",
    "only_allowlisted_trace_fields", "stubbed_fetch_only_no_fixture_mutation",
    "id_only_storage_detected", "base_only_storage_detected",
    "id_only_URL_detected", "base_only_URL_detected",
    "id_only_console_detected", "base_only_console_detected",
    "opaque_auth_and_advanced_allowed",
)


def assess_capacity(facts):
    return all(facts.get(name) is True for name in CAPACITY_PROOFS)


async def capacity_canary(cdp, fixture, output, baseline, source=None):
    """Run extracted JS in existing guarded Chrome/V8; never emulate it in Python."""
    source = source or Path(__file__)
    raw = source.read_bytes()
    module = ast.parse(raw.decode("utf-8"))
    helpers = next(ast.literal_eval(node.value) for node in module.body
                   if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == "HELPERS"
                           for target in node.targets))
    identity = {"id": "browser-service", "revision": fixture.control.store.snapshot()["revision"]}
    await cdp.evaluate("window.__s03DraftIdentity=" + json.dumps(identity))
    await cdp.evaluate("""(()=>{
      window.__s03CanaryRealFetch=window.fetch;
      window.__s03CanaryConsole=Object.fromEntries(['log','info','warn','error','debug'].map(k=>[k,console[k]]));
      for(const k of Object.keys(window.__s03CanaryConsole))console[k]=()=>{};
      window.__s03CanaryFetchCalls=0;window.__s03CanaryMode='reject';
      window.__s03CanaryError=new Error('Synthetic transport rejection');
      window.fetch=()=>{
        window.__s03CanaryFetchCalls++;
        if(window.__s03CanaryMode==='response')return Promise.resolve(new Response(null,{status:204}));
        return new Promise((resolve,reject)=>{window.__s03CanaryReject=()=>reject(window.__s03CanaryError);});
      };
    })()""")
    try:
        await cdp.evaluate(helpers)
        await cdp.evaluate("""window.__s03CanaryRequest=fetch('/api/services',{
          method:'PUT',headers:{'X-Canary':'must-not-be-recorded'},body:'opaque-body-not-recorded'})
          .catch(error=>{window.__s03CanarySameError=error===window.__s03CanaryError;});void 0;""")
        facts = {"attempt_before_await": await cdp.evaluate("""window.__s03Trace.length===1
          &&window.__s03Trace[0].path==='/api/services'&&window.__s03Trace[0].method==='PUT'
          &&!Object.hasOwn(window.__s03Trace[0],'status')""")}
        await cdp.evaluate("window.__s03CanaryReject();window.__s03CanaryRequest")
        facts.update(await cdp.evaluate("""(()=>{
          const e=window.__s03Trace[0];return {
            rejection_recorded:e?.transport_rejected===true,
            no_status_on_rejection:!!e&&!Object.hasOwn(e,'status'),
            same_error_rethrown:window.__s03CanarySameError===true};
        })()"""))
        await cdp.evaluate("window.__s03CanaryMode='response';fetch('/api/services',{method:'PUT'})")
        facts.update(await cdp.evaluate("""({
          response_status_recorded:window.__s03Trace.at(-1)?.status===204
            &&!Object.hasOwn(window.__s03Trace.at(-1),'transport_rejected'),
          one_attempt_per_call:window.__s03CanaryFetchCalls===2&&window.__s03Trace.length===2,
          only_allowlisted_trace_fields:window.__s03Trace.every(e=>Object.keys(e).every(
            k=>['path','method','status','transport_rejected'].includes(k)))})"""))
        markers = await cdp.evaluate("""(()=>{
          const facts={},reset=()=>{window.__s03StorageLeak=false;window.__s03ConsoleLeak=false;};
          for(const [name,value] of Object.entries(window.__s03DraftIdentity)){
            const prefix=name==='id'?'id':'base';
            reset();localStorage.setItem('__s03_capacity',JSON.stringify({[name]:value}));
            facts[prefix+'_only_storage_detected']=window.__s03.leakage();
            localStorage.removeItem('__s03_capacity');
            reset();const before=location.href;
            history.replaceState(null,'',location.pathname+'#'+encodeURIComponent(value));
            facts[prefix+'_only_URL_detected']=window.__s03.leakage();
            history.replaceState(null,'',before);
            reset();console.log(value);
            facts[prefix+'_only_console_detected']=window.__s03.leakage();
          }
          reset();
          const key='nexus.management.advanced',old=localStorage.getItem(key);
          const capability=sessionStorage.getItem('nexus.management.session');
          localStorage.setItem(key,'true');
          if(capability!==null)sessionStorage.setItem('nexus.management.session',capability);
          facts.opaque_auth_and_advanced_allowed=capability!==null&&!window.__s03.leakage();
          if(old===null)localStorage.removeItem(key);else localStorage.setItem(key,old);
          return facts;
        })()""")
        facts.update(markers)
        facts["stubbed_fetch_only_no_fixture_mutation"] = not fixture.save_calls and not fixture.actions()
        report = {
            "scope": "Extracted actual wrapper/marker JS executed in guarded existing Chrome/V8",
            "outcome": "PASS_SCOPED" if assess_capacity(facts) else "NOT_QUALIFIED",
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "extracted_HELPERS_sha256": hashlib.sha256(helpers.encode()).hexdigest(),
            "facts": facts,
            "status": "BASELINE_COUNTEREXAMPLE" if baseline else "CAPACITY_ONLY",
            "limits": "No real mutation/network; fetch stub rejects/returns locally. No draft identity/base, auth capability, bodies or raw logs exported.",
        }
        (output / "independent-stage03-capacity.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8")
        if not baseline and not assess_capacity(facts):
            raise AssertionError("Stage03 capacity JS canary not qualified")
        return facts, []
    finally:
        await cdp.evaluate("""window.fetch=window.__s03CanaryRealFetch;
          for(const [name,value] of Object.entries(window.__s03CanaryConsole))console[name]=value;""")


async def exercise(cdp, fixture, output, case, baseline, canary_source=None):
    if case == "capacity":
        return await capacity_canary(cdp, fixture, output, baseline, canary_source)
    expected = await prepare(cdp, fixture)
    if case == "navigation":
        facts, absent = await navigation(cdp, fixture, expected)
    elif case in ("failed-save", "conflict"):
        facts, absent = await save_failure(cdp, fixture, expected, conflict=case == "conflict")
    elif case == "auth":
        facts, absent = await auth(cdp, fixture, expected)
    else:
        facts, absent = await cleanup(cdp, fixture, expected)
    results = {name: None if name in absent else evaluate_case(name, facts[name], expected)
               for name in CASES[case]}
    report = {"scope": "Independent installed synthetic stage03 subset; no VPN",
              "outcome": "BASELINE_NOT_QUALIFIED" if baseline else "NOT_QUALIFIED",
              "case": case, "results": results, "facts": facts, "expected_draft": expected,
              "absent_capabilities": sorted(absent),
              "limit": "No stage05 reconciliation, full accessibility, viewport matrix or human acceptance"}
    try:
        if not baseline:
            qualify(results, CASES[case])
            report["outcome"] = "PASS_SCOPED"
    finally:
        (output / "independent-stage03.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return results, []


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--case", required=True, choices=(*CASES, "capacity"))
    parser.add_argument("--canary-source", type=Path,
                        help="Capacity case only: extract HELPERS from a preserved owned source snapshot")
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()

    async def selected(cdp, fixture, output):
        return await exercise(cdp, fixture, output, args.case, args.baseline, args.canary_source)

    print(asyncio.run(asyncio.wait_for(run(
        args, fixture_class=ReviewFixture, exercise_case=selected), timeout=120)))
