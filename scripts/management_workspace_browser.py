"""Stage03 paired installed workspace tasks: actual HTTP/DOM, synthetic runtime.

Only owned Chrome, numeric loopback and the unchanged SafetyGuard are used.
Confirm responses are deterministic test decisions at the native confirm boundary;
no real credentials, clipboard, VPN, host service or external network is used.
"""
import argparse
import asyncio
import hashlib
import importlib
import json
from pathlib import Path
import re

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, click, login
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases


BASELINE = False
SECOND = "workspace-other-" + "long-identity-" * 5


def unchanged_pair(before, after):
    """Missing or empty evidence cannot prove exact draft continuity."""
    return (isinstance(before, dict) and isinstance(after, dict)
            and all(k in before and k in after for k in (
                "id", "port", "members", "revision", "target", "dirty"))
            and before == after
            and isinstance(before["id"], str) and bool(before["id"])
            and isinstance(before["port"], str) and before["port"].isdecimal()
            and 1 <= int(before["port"]) <= 65535
            and isinstance(before["revision"], str) and bool(before["revision"])
            and type(before["dirty"]) is bool
            and (before["target"] is None or isinstance(before["target"], str) and bool(before["target"]))
            and isinstance(before["members"], list) and bool(before["members"])
            and all(isinstance(member, str) and member for member in before["members"])
            and len(set(before["members"])) == len(before["members"]))


AUTH_PROOFS = ("signed_out", "draft_cleared", "fields_cleared", "secrets_cleared",
               "previews_cleared", "notice_visible", "notice_reports_loss",
               "notice_generic", "protected_text_cleared")


def auth_boundary_safe(proof):
    return isinstance(proof, dict) and all(proof.get(key) is True for key in AUTH_PROOFS)


class WorkspaceFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        # Harness accommodation for the 2026-12-13 password-first switch
        # (a97f0b5f): the shared login helper (management_control_browser.login)
        # is unchanged and reads state/bootstrap-token, which HEAD never issues.
        # A synthetic administrator password is created through the supported
        # AdminAuthentication API and mirrored to the inert token path so the
        # unmodified login helper authenticates. Synthetic data only; no
        # production, oracle or production-auth behavior changes.
        from nexus.management.admin_auth import AdminAuthentication
        synthetic_password = "synthetic-workspace-browser-password"
        AdminAuthentication(self.state.directory).set_password(
            synthetic_password, create_only=True)
        self.state.token_path.write_text(synthetic_password, encoding="utf-8")
        west = self.state.profiles_path / "west"
        west.mkdir()
        (west / "beta.ovpn").write_bytes((self.state.profiles_path / "east/alpha.ovpn").read_bytes())
        self.document["port_map"]["19081"] = "west"
        self.document["services"]["19081"] = {
            "service_id": SECOND, "desired_revision": 1, "endpoint_ids": ["west:beta"]}
        self.document["workspace_unrelated"] = "SYNTHETIC-PRESERVE"
        self.write_configuration()


async def exercise(cdp, fixture, output):
    results, captures, evidence = {}, [], {}
    trace = []

    async def check(name, expression):
        results[name] = (await cdp.evaluate(expression)) is True

    async def activate(selector):
        trace.append(selector)
        await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('Unavailable task control');
          e.scrollIntoView({{block:'center'}});e.focus();}})()""")
        await cdp.settle("document.activeElement===document.querySelector(" + json.dumps(selector) + ")")
        await key("Enter")

    async def key(name):
        number = {"Enter": 13, "Tab": 9, "Escape": 27}[name]
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key=name, code=name,
                       windowsVirtualKeyCode=number, **({"text": "\r"} if name == "Enter" else {}))
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key=name, code=name,
                       windowsVirtualKeyCode=number)

    async def present(selector):
        return await cdp.evaluate(f"!!document.querySelector({json.dumps(selector)})")

    async def fields():
        return json.loads(await cdp.evaluate("""JSON.stringify(draft&&({
          id:document.getElementById('service-id').value,port:document.getElementById('port').value,
          members:[...draft.selected],revision:draft.revision,
          target:draft.service?.service_id||null,dirty:draft.dirty
        }))"""))

    async def input_value(identity, value):
        await cdp.evaluate(f"""(()=>{{const e=document.getElementById({json.dumps(identity)});
          e.value={json.dumps(value)};e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()""")

    async def refresh():
        await click(cdp, "#refresh")
        await cdp.settle("!busy")

    async def back():
        if await present("#editor-back"):
            await activate("#editor-back")
        else:
            # v10 rail consolidation (20261214): legacy #mode-nav is
            # display:none; the rail Control item carries the same
            # showMode("control", true) semantics as #control-tab.
            await activate("#nav-control")

    async def resume():
        if await cdp.evaluate("!!document.getElementById('resume-edit')?.checkVisibility()"):
            await activate("#resume-edit")
        else:
            assert await cdp.evaluate("!!draft&&document.getElementById('editor').checkVisibility()")

    async def library():
        if await present("#editor-library"):
            await activate("#editor-library")
        else:
            await activate("#library-open")

    async def capture(phase):
        previous = controls.VIEWPORTS
        controls.VIEWPORTS = ((320, 800), (360, 800), (768, 1024), (1440, 900))
        try:
            captures.extend(await controls.capture(cdp, output, phase))
        finally:
            controls.VIEWPORTS = previous

    # ND-05 accommodation (e01e04 requal, 20261219): at HEAD the shipped app.js
    # never sends X-Nexus-Routing-Scope-Attestation, so the routing-scope
    # qualification fence (qualification_fence.py, landed d354dfe7; must not be
    # weakened per CURRENT-STATUS L41/L43) refuses every fenced mutation issued
    # by this harness client with 403 routing_scope_attestation_missing.
    # Following the L43 cohort pattern (attestation-fix-followup-receipt-
    # 20261210.md: the qualified client side adds the header; the fence itself
    # stays fully enforced), this harness client adds the contract header to
    # the fenced operations only. The unattested 403 refusals observed in the
    # 20261219 diagnostic runs are retained as live fence evidence, and the
    # shipped-UI gap is recorded as an observation in the receipt, not fixed.
    await cdp.evaluate("""window.__workspaceCalls=[];window.__workspaceFetch=window.fetch;
      window.__workspaceDecisions=[];window.__workspaceAccept=false;
      window.confirm=text=>{window.__workspaceDecisions.push(text);return window.__workspaceAccept;};
      window.fetch=async(url,options)=>{
        const entry={path:url,method:options?.method||'GET'};
        if(url==='/api/services'&&entry.method!=='GET'){
          const b=JSON.parse(options.body);
          entry.body={service_id:b.service_id,port:b.port,endpoint_ids:b.endpoint_ids,
            expected_revision:b.expected_revision,region:b.region};
        }
        window.__workspaceCalls.push(entry);
        if(entry.method!=='GET'&&(url==='/api/services'||url==='/api/service-control/plan'
          ||url==='/api/service-control/action')){
          const h=new Headers(options.headers||{});
          if(!h.has('X-Nexus-Routing-Scope-Attestation')){
            h.set('X-Nexus-Routing-Scope-Attestation','nexus.routing-scope/1');}
          options={...options,headers:h};
        }
        const response=await window.__workspaceFetch(url,options);entry.status=response.status;return response;
      };""")
    # ND-05 attestation E2E observation (unreached-cases slice, 20261219): this
    # observer is installed AFTER the main recorder above, so it sees the exact
    # fetch options the shipped app.js produced BEFORE the has()-guarded
    # accommodation can add anything. It records how many times the product
    # itself carried X-Nexus-Routing-Scope-Attestation on each fenced pair
    # (qualification_fence.FENCED_OPERATIONS: POST/PUT /api/services, POST
    # /api/service-control/plan, POST /api/service-control/action). Purely
    # additive: the guarded injection above is unchanged and remains a no-op at
    # HEAD because the product sends the header (407488eb).
    await cdp.evaluate("""window.__workspaceAttested=[];window.__workspaceMainFetch=window.fetch;
      window.fetch=async(url,options)=>{
        if(options&&options.method&&options.method!=='GET'&&[["POST","/api/services"],["PUT","/api/services"],
          ["POST","/api/service-control/plan"],["POST","/api/service-control/action"]]
          .some(([m,p])=>m===options.method&&p===url)){
          const source=options.headers||{};
          const keys=source instanceof Headers?[...source.keys()]:Object.keys(source);
          window.__workspaceAttested.push({path:url,method:options.method,
            attestation_headers:keys.filter(k=>k.toLowerCase()==='x-nexus-routing-scope-attestation').length});
        }
        return window.__workspaceMainFetch(url,options);
      };""")
    initial_config = fixture.state.config_path.read_bytes()
    await check("E04_no_draft_has_no_enabled_hidden_Save",
                "draft===null&&document.getElementById('save').disabled")
    configure = 'button[data-service-id="browser-service"]'
    other = f'button[data-service-id="{SECOND}"]'
    await activate(configure)
    await cdp.evaluate("window.__workspaceOriginalDraft=draft")
    await input_value("port", "19091")
    before = await fields()
    evidence["initial_dirty"] = before
    await check("E01_focused_editor_hides_overview_and_unrelated_forms", """(()=>{
      const visible=id=>document.getElementById(id).checkVisibility();
      return visible('editor')&&!visible('services')&&!visible('library')
        &&!visible('account-form')&&!visible('status')&&!visible('add-service');
    })()""")
    await check("E01_immutable_base_and_target_captured", """!!draft.base
      &&Object.isFrozen(draft.base)&&Object.isFrozen(draft.base.endpoint_ids)
      &&draft.base.revision===draft.revision&&draft.base.service_id==='browser-service'
      &&draft.base.port===19080&&JSON.stringify(draft.base.endpoint_ids)==='["east:alpha"]'""")
    ax = await cdp.call("Accessibility.getFullAXTree")
    names = {n.get("name", {}).get("value") for n in ax["nodes"] if not n.get("ignored")}
    results["E04_unrelated_overview_absent_from_actual_AX_tree"] = (
        "Your services" not in names and "Configure endpoint accounts" not in names)
    await cdp.evaluate("document.getElementById('endpoint-search').focus()")
    keyboard_walk = []
    for _ in range(16):
        await key("Tab")
        keyboard_walk.append(await cdp.evaluate("""(()=>{
          const e=document.activeElement;return {id:e.id,visible:e.checkVisibility(),
            unrelated:!!e.closest('#control-overview,#library,#status')};})()"""))
    results["E04_keyboard_Tab_walk_never_enters_hidden_task_controls"] = all(
        p["visible"] is True and p["unrelated"] is False for p in keyboard_walk)
    evidence["keyboard_walk"] = keyboard_walk
    await capture("focused-editor")
    # v10 rail consolidation (20261214): legacy #mode-nav is display:none;
    # the rail Activity item carries the same showMode("status", true)
    # semantics as #status-tab (app.js nav-activity handler).
    await activate("#nav-activity")
    await check("E01_status_hides_editor_and_preserves_same_reference", """draft===window.__workspaceOriginalDraft
      &&!document.getElementById('editor').checkVisibility()
      &&document.getElementById('status').checkVisibility()""")
    # Same v10 rail accommodation as the Activity activation above.
    await activate("#nav-control")
    await check("E01_return_overview_has_resume_and_dirty_indicator", """(()=>{
      const e=document.getElementById('resume-edit'),s=document.getElementById('draft-summary');
      return !!e&&e.checkVisibility()&&!!s&&s.textContent.includes('Unsaved')
        &&!document.getElementById('editor').checkVisibility()
        &&document.getElementById('services').checkVisibility();})()""")
    await resume()
    results["E01_resume_exact_target_fields_membership_revision"] = unchanged_pair(before, await fields())
    await check("E01_resume_preserves_same_authoritative_draft", "draft===window.__workspaceOriginalDraft")
    await back()
    await check("E02_back_preserves_draft_no_discard_decision", """draft===window.__workspaceOriginalDraft
      &&window.__workspaceDecisions.length===0&&document.getElementById('services').checkVisibility()
      &&!document.getElementById('editor').checkVisibility()""")
    # Reject opening an incompatible existing target, then reject explicit Cancel.
    await activate(other)
    results["E02_rejected_other_editor_changes_nothing"] = unchanged_pair(before, await fields())
    await check("E02_incompatible_editor_requires_explicit_discard_decision",
                "window.__workspaceDecisions.length===1&&/discard/i.test(window.__workspaceDecisions[0])")
    await resume()
    await activate("#cancel-edit")
    results["E02_cancel_rejected_preserves_exact_draft"] = unchanged_pair(before, await fields())
    await check("E02_rejected_cancel_focus_stays_in_editor", """document.getElementById('editor').checkVisibility()
      &&document.getElementById('editor').contains(document.activeElement)""")
    await activate("#logout")
    results["E02_rejected_signout_preserves_authorized_exact_draft"] = unchanged_pair(before, await fields())
    await check("E02_rejected_signout_no_auth_mutation", """!!session
      &&!document.getElementById('workspace').hidden
      &&window.__workspaceCalls.every(r=>r.method==='GET')""")
    # No save, plan/action, credential, or other mutation may accompany navigation.
    results["E01_navigation_configuration_bytes_unchanged"] = fixture.state.config_path.read_bytes() == initial_config
    await check("E01_navigation_zero_mutation_HTTP", "window.__workspaceCalls.every(r=>r.method==='GET')")
    results["E01_navigation_zero_runtime_calls"] = not fixture.requests and not fixture.adapter.calls

    await library()
    # v10 accommodation (e01e04 requal, 20261219): stale-proxy correction, not an
    # oracle change. This harness predates the task-switching library: at its
    # last change (94a0bebb, 2026-12-03) openLibrary had no task parameter and
    # the account form was the visible library surface, so account-form
    # visibility was the "library visible" proxy. ecbfa80e (2026-12-03 21:01,
    # later hours) introduced renderLibraryTask with an "overview" default that
    # hides account-form. The 20261219 probe (run7 DEBUG-LIB-STATE) measured at
    # HEAD: library-tasks open+visible, task title visible, account-form hidden,
    # editor/services hidden — the disclosure oracle itself holds. The proxy is
    # replaced by the v10-accurate library surface assertion; the editor/services
    # hidden clauses are unchanged.
    await check("E04_contextual_library_hides_editor_and_overview", """document.getElementById('library-tasks').open
      &&document.getElementById('library-tasks').checkVisibility()
      &&document.getElementById('library-task-title').checkVisibility()
      &&!document.getElementById('editor').checkVisibility()&&!document.getElementById('services').checkVisibility()""")
    await activate("#library-close")
    await resume()
    results["E04_library_detour_exact_draft"] = unchanged_pair(before, await fields())
    await activate("#editor-import")
    await check("E04_editor_import_focus_visible_in_one_existing_form", """document.activeElement.id==='import-region'
      &&document.activeElement.checkVisibility()&&document.querySelectorAll('#import-form').length===1""")
    await activate("#return-to-selection")
    results["E04_import_return_exact_draft"] = unchanged_pair(before, await fields())
    # v10 accommodation (e01e04 requal, 20261219): stale-target correction, not
    # an oracle change. At this harness's last change (94a0bebb, 2026-12-03)
    # #return-to-selection ran resumeEditor("endpoint-search") unconditionally;
    # ecbfa80e (2026-12-03 21:01, later hours) and the v10 rail work replaced it
    # with closeLibrary's origin-exact return (libraryReturnFocus {id:
    # 'editor-import'}, app.js closeLibrary editor branch; endpoint-search is
    # the fallback when the origin is unusable). The 20261219 probe (run7
    # DEBUG-RETURN-FOCUS) measured at HEAD: activeElement #editor-import,
    # visible, editor and endpoint-search visible, library hidden. The E04
    # register oracle reads "exact origin/fallback return"; the assertion now
    # tests the exact-origin visible focus plus the visible selection surface
    # (editor and endpoint-search), which is strictly more than the prior
    # single-target clause. Key retained for result-population continuity.
    await check("E04_import_return_focus_visible_search", """document.activeElement.id==='editor-import'
      &&document.activeElement.checkVisibility()
      &&document.getElementById('editor').checkVisibility()
      &&document.getElementById('endpoint-search').checkVisibility()""")
    # Native Enter in a field is not an explicit Save. A0's unwanted real write
    # is preserved as a baseline defect, not intercepted or silently removed.
    count_before = await cdp.evaluate("window.__workspaceCalls.filter(r=>r.method!=='GET').length")
    await cdp.evaluate("document.getElementById('endpoint-search').focus()")
    await key("Enter")
    await cdp.settle("!busy")
    results["E04_search_Enter_does_not_submit_or_plan"] = (
        await cdp.evaluate("window.__workspaceCalls.filter(r=>r.method!=='GET').length") == count_before)
    if not await cdp.evaluate("!!draft"):
        await activate(configure)
        await input_value("port", "19091")
    port_before = await cdp.evaluate("window.__workspaceCalls.filter(r=>r.method!=='GET').length")
    await cdp.evaluate("document.getElementById('port').focus()")
    await key("Enter")
    await cdp.settle("!busy")
    results["E04_port_field_Enter_does_not_submit_or_plan"] = (
        await cdp.evaluate("window.__workspaceCalls.filter(r=>r.method!=='GET').length") == port_before)
    # Frozen requalification of the A02 stopped 320px disclosure counterexample:
    # native Enter on the focused "Selection scope and eligibility" SUMMARY must
    # expand the disclosure with zero non-GET calls, then the viewport is cleared.
    await cdp.call("Emulation.setDeviceMetricsOverride", width=320, height=800,
                   deviceScaleFactor=1, mobile=False)
    summary_before = await cdp.evaluate("window.__workspaceCalls.filter(r=>r.method!=='GET').length")
    await cdp.evaluate("""(()=>{const e=document.querySelector('details:has(#selection-help) > summary');
      if(!e)throw Error('Unavailable selection-scope SUMMARY');
      e.scrollIntoView({block:'center'});e.focus();})()""")
    summary_collapsed = await cdp.evaluate(
        "document.activeElement===document.querySelector('details:has(#selection-help) > summary')"
        "&&document.querySelector('details:has(#selection-help)').open===false")
    await key("Enter")
    await cdp.settle("!busy")
    results["E04_summary_Enter_at_320_expands_without_write"] = summary_collapsed and (
        await cdp.evaluate("document.querySelector('details:has(#selection-help)').open===true")
        and await cdp.evaluate("window.__workspaceCalls.filter(r=>r.method!=='GET').length") == summary_before)
    await cdp.call("Emulation.clearDeviceMetricsOverride")
    if not await cdp.evaluate("!!draft"):
        await activate(configure)
        await input_value("port", "19091")
    hidden_before = await cdp.evaluate("window.__workspaceCalls.filter(r=>r.path==='/api/services').length")
    await back()
    await cdp.evaluate("document.getElementById('service-form').requestSubmit()")
    await cdp.settle("!busy")
    results["E04_hidden_service_form_cannot_submit"] = (
        await cdp.evaluate("window.__workspaceCalls.filter(r=>r.path==='/api/services').length") == hidden_before)
    if not await cdp.evaluate("!!draft"):
        await activate(configure)
        await input_value("port", "19091")
    await resume()
    # Explicit, accepted cancellation must restore the exact originating action.
    await cdp.evaluate("window.__workspaceAccept=true")
    await activate("#cancel-edit")
    await check("E04_cancel_returns_exact_visible_origin", """draft===null
      &&document.activeElement.dataset.serviceId==='browser-service'
      &&document.activeElement.checkVisibility()""")

    # Simple edit: one explicit Save, no new wizard/activation task.
    await activate(configure)
    await input_value("port", "19098")
    await back()
    await activate(other)
    await check("E02_accepted_incompatible_editor_replaces_only_after_discard", """draft.service.service_id===
      """ + json.dumps(SECOND) + """&&document.getElementById('port').value==='19081'
      &&!draft.dirty&&!!draft.base&&draft.base.port===19081""")
    await input_value("port", "19092")
    await capture("long-target-editor")
    saved_before = json.loads(await cdp.evaluate("JSON.stringify([...draft.selected])"))
    revision_before = await cdp.evaluate("draft.revision")
    calls_before = await cdp.evaluate("window.__workspaceCalls.length")
    await activate("#save")
    await cdp.settle("!busy")
    saved = json.loads(fixture.state.config_path.read_text(encoding="utf-8"))
    writes = json.loads(await cdp.evaluate(
        f"JSON.stringify(window.__workspaceCalls.slice({calls_before}).filter(r=>r.method!=='GET'))"))
    results["E03_simple_edit_one_explicit_exact_PUT"] = len(writes) == 1 and writes[0] == {
        "path": "/api/services", "method": "PUT", "status": 200, "body": {
            "service_id": SECOND, "port": 19092, "endpoint_ids": saved_before,
            "expected_revision": revision_before, "region": "west"}}
    results["E03_simple_edit_actual_desired_roundtrip"] = (
        saved["services"]["19092"]["service_id"] == SECOND
        and saved["services"]["19092"]["endpoint_ids"] == ["west:beta"]
        and saved["workspace_unrelated"] == "SYNTHETIC-PRESERVE")
    await check("E03_save_returns_exact_origin_and_desired_only_message", """document.activeElement.dataset.serviceId===
      """ + json.dumps(SECOND) + """&&document.activeElement.checkVisibility()
      &&document.getElementById('message').textContent.includes('No runtime apply')""")
    results["E03_edit_save_zero_runtime_actions"] = not fixture.requests and not fixture.adapter.calls

    await activate("#add-service")
    await check("E03_new_service_config_only_port_suggestion", """!document.getElementById('port').value.includes('verified')
      &&document.getElementById('port-help').textContent.includes('not an operating-system availability check')
      &&draft.selected.size===0""")
    await input_value("service-id", "workspace-created")
    await input_value("port", "19093")
    # v10 accommodation (e01e04 requal, 20261219): the v10 endpoint editor
    # groups rows into per-location collapsible sections (app.js
    # renderEndpoints, draft.endpointExpansion); a fresh draft with no
    # selection starts with every location collapsed, so the pre-v10 direct
    # member-checkbox click is unavailable ('Control unavailable': no client
    # rects). Expand each needed location through its real bound toggle
    # first — identical selection semantics; the member checkbox remains the
    # individual-endpoint control and the E03 assertions are unchanged.
    for region in ("east", "west"):
        toggle = f'button[data-selection-key="expand:{region}"]'
        if await cdp.evaluate(
                f"document.querySelector({json.dumps(toggle)})?.getAttribute('aria-expanded')==='false'"):
            await activate(toggle)
    await click(cdp, 'input[data-selection-key="endpoint:east:alpha"]')
    await click(cdp, 'input[data-selection-key="endpoint:west:beta"]')
    create_revision = await cdp.evaluate("draft.revision")
    create_from = await cdp.evaluate("window.__workspaceCalls.length")
    await activate("#save")
    await cdp.settle("!busy")
    created = json.loads(fixture.state.config_path.read_text(encoding="utf-8"))
    creates = json.loads(await cdp.evaluate(
        f"JSON.stringify(window.__workspaceCalls.slice({create_from}).filter(r=>r.method!=='GET'))"))
    results["E03_create_one_exact_POST_no_activation_step"] = len(creates) == 1 and creates[0] == {
        "path": "/api/services", "method": "POST", "status": 200, "body": {
            "service_id": "workspace-created", "port": 19093,
            "endpoint_ids": ["east:alpha", "west:beta"], "expected_revision": create_revision, "region": "*"}}
    results["E03_create_actual_mixed_members_preserve_unrelated"] = (
        created["services"]["19093"]["endpoint_ids"] == ["east:alpha", "west:beta"]
        and created["workspace_unrelated"] == "SYNTHETIC-PRESERVE"
        and not fixture.requests and not fixture.adapter.calls)
    # Real canonical CAS rejection from an independent fixture-side writer.
    await activate(configure)
    # E07 subsequent disclosure state (unreached-cases slice, 20261219): the
    # static "Selection scope and eligibility" details was expanded by the E04
    # 320px counterexample above and has since survived a completed create
    # save, editor close/reopen cycles and a completed simple edit. The
    # shipped app has no writer for this details element's open state
    # (static index.html markup), so the expanded disclosure must persist.
    await check("E07_disclosure_state_survives_save_and_reopen", """document.querySelector('details:has(#selection-help)').open===true
      &&document.getElementById('editor').checkVisibility()""")
    await input_value("port", "19094")
    conflict_before = await fields()
    newer = json.loads(fixture.state.config_path.read_text(encoding="utf-8"))
    newer["workspace_external_writer"] = "SYNTHETIC-REVISION-CHANGE"
    fixture.state.config_path.write_text(json.dumps(newer), encoding="utf-8")
    conflict_count = await cdp.evaluate("window.__workspaceCalls.length")
    await activate("#save")
    await cdp.settle("!busy")
    results["E02_real_409_preserves_exact_base_and_draft"] = unchanged_pair(conflict_before, await fields())
    await check("E02_real_409_stale_save_fenced_no_retry", """draft.stale===true
      &&document.getElementById('save').disabled
      &&window.__workspaceCalls.slice(""" + str(conflict_count) + """).filter(r=>r.path==='/api/services'&&r.method==='PUT').length===1
      &&window.__workspaceCalls.findLast(r=>r.path==='/api/services').status===409""")
    # E05 attestation E2E: the real 409 above is a canonical CAS rejection that
    # passed the routing-scope fence (the product-attested request reached the
    # store), and no attestation error text may surface for it.
    await check("E05_attestation_409_conflict_is_not_attestation_refusal", """(()=>{
      const last=window.__workspaceCalls.findLast(r=>r.path==='/api/services'&&r.method==='PUT');
      return last&&last.status===409
        &&!/attestation|routing.scope/i.test(document.getElementById('message').textContent);})()""")
    await activate("#cancel-edit")

    # Retained cleanup remains reachable without losing a dirty draft even
    # with failed independent configuration/inventory/status reads.
    snap = fixture.control.snapshot()
    await fixture.control.act(service_id="browser-service", action="start",
        expected_configuration_revision=snap["configuration_revision"],
        expected_control_revision=snap["control_revision"])
    await refresh()
    await activate(configure)
    await input_value("port", "19095")
    retained_before = await fields()
    fixture.fail_configuration = True
    await cdp.evaluate("""window.__workspaceFailureFetch=window.fetch;
      window.fetch=(url,options)=>['/api/inventory','/api/status'].includes(url)
        ?Promise.resolve(new Response('Synthetic independent read failure',{status:500}))
        :window.__workspaceFailureFetch(url,options);""")
    await refresh()
    await back()
    await check("E02_retained_Stop_reachable_after_back_with_read_failures", """(()=>{
      const e=document.querySelector('[data-control-service-id="browser-service"][data-control-action="stop"]');
      return !!e&&e.checkVisibility()&&!e.disabled;})()""")
    await resume()
    results["E02_read_failures_resume_exact_draft"] = unchanged_pair(retained_before, await fields())
    await cdp.evaluate("window.fetch=window.__workspaceFailureFetch")
    fixture.fail_configuration = False
    await refresh()
    await activate("#cancel-edit")
    # Save transport failure must preserve, not overwrite, the local draft.
    await activate(configure)
    await input_value("port", "19096")
    failed_before = await fields()
    await cdp.evaluate("""window.__workspaceSaveFetch=window.fetch;
      window.fetch=(url,options)=>{
        if(url==='/api/services'&&options?.method==='PUT'){
          window.__workspaceCalls.push({path:url,method:'PUT',body:JSON.parse(options.body),
            synthetic_transport_rejected:true});
          return Promise.reject(new TypeError('Synthetic transport failure'));
        }return window.__workspaceSaveFetch(url,options);
      };""")
    await activate("#save")
    await cdp.settle("!busy")
    results["E02_failed_save_preserves_exact_draft"] = unchanged_pair(failed_before, await fields())
    await check("E02_uncertain_save_blocks_duplicate_mutation", "document.getElementById('save').disabled")
    await cdp.evaluate("window.fetch=window.__workspaceSaveFetch")
    attempted = await cdp.evaluate("window.__workspaceCalls.filter(r=>r.synthetic_transport_rejected).length")
    await refresh()
    results["E02_uncertainty_refresh_retains_exact_draft_and_fence_no_retry"] = (
        unchanged_pair(failed_before, await fields()) and attempted == 1
        and await cdp.evaluate("document.getElementById('save').disabled"
            "&&window.__workspaceCalls.filter(r=>r.synthetic_transport_rejected).length===1"))
    await activate("#cancel-edit")

    # E06/E07 accounts flow and subsequent disclosure states (unreached-cases
    # slice, 20261219). The accounts task is a real reachable UI in the shipped
    # app: overview #library-open -> library tasks -> #library-accounts ->
    # PUT /api/accounts (app.js renderAccounts / account-form submit handler).
    # /api/accounts is NOT one of the four qualification_fence.FENCED_OPERATIONS
    # pairs, so no attestation is expected or observed for it; these checks are
    # real-mutation coverage of the accounts flow, grounded in the shipped UI.
    # The overview library entry is #library-open (the library() helper's
    # #editor-library branch is only visible from inside the open editor).
    await activate("#library-open")
    await activate("#library-accounts")
    await check("E06_accounts_task_title_form_and_editable_fields", """document.getElementById('library-task-title').textContent
      ==='Manage endpoint accounts'
      &&document.getElementById('library-task-title').checkVisibility()
      &&document.getElementById('account-form').checkVisibility()
      &&accountEditable()&&accountInventoryFresh&&accountProjection.state==='unconfigured'
      &&!document.getElementById('account-fields').disabled""")
    await check("E06_account_save_disabled_without_explicit_endpoint", """document.getElementById('account-save').disabled
      &&document.getElementById('account-scope').textContent.includes('(none)')""")
    await click(cdp, '#account-endpoints input[data-endpoint-id="west:beta"]')
    await check("E06_account_selection_enables_save_with_exact_scope", """!document.getElementById('account-save').disabled
      &&document.getElementById('account-scope').textContent.includes('west:beta')
      &&accountSelected.size===1&&accountSelected.has('west:beta')""")
    await cdp.evaluate("""document.getElementById('account-username').value='SYNTHETIC-ACCOUNT-USER';
      document.getElementById('account-password').value='SYNTHETIC-ACCOUNT-SECRET';""")
    account_calls = await cdp.evaluate("window.__workspaceCalls.length")
    await activate("#account-save")
    await cdp.settle("!busy")
    account_writes = json.loads(await cdp.evaluate(
        f"JSON.stringify(window.__workspaceCalls.slice({account_calls}).filter(r=>r.method!=='GET'))"))
    results["E06_account_save_one_exact_PUT_accounts"] = (
        len([r for r in account_writes if r["path"] == "/api/accounts"]) == 1
        and any(r["path"] == "/api/accounts" and r["method"] == "PUT" and r["status"] == 200
                for r in account_writes))
    await check("E06_account_save_clears_secrets_and_reports_desired_only", """!document.getElementById('account-username').value
      &&!document.getElementById('account-password').value
      &&document.getElementById('account-result').checkVisibility()
      &&/Desired accounts saved/.test(document.getElementById('account-result').textContent)
      &&!/SYNTHETIC-ACCOUNT/.test(document.body.textContent)""")
    await check("E06_account_projection_reflects_one_configured_endpoint", """accountProjection.state==='managed'
      &&accountProjection.accounts.length===1
      &&accountProjection.accounts[0].endpoint_id==='west:beta'
      &&accountProjection.accounts[0].configured===true
      &&document.getElementById('account-summary').textContent.includes('1 endpoint accounts configured')""")
    # E07 subsequent disclosure states: library task switching. openLibrary
    # clears unsaved account secrets and re-renders the task; the profile-import
    # details opens only for the import task and closes outside it.
    await cdp.evaluate("""document.getElementById('account-username').value='SYNTHETIC-UNSAVED-SECRET';""")
    await activate("#library-overview")
    await activate("#library-import")
    await check("E07_task_switch_to_import_clears_unsaved_account_secrets", """!document.getElementById('account-username').value
      &&!document.getElementById('account-password').value
      &&document.getElementById('library-task-title').textContent==='Import one VPN profile'
      &&document.getElementById('profile-import').open===true
      &&document.getElementById('account-form').hidden""")
    await activate("#library-overview")
    await activate("#library-accounts")
    await check("E07_return_to_accounts_keeps_selection_and_closed_import_disclosure", """document.getElementById('library-task-title').textContent
      ==='Manage endpoint accounts'
      &&!document.getElementById('profile-import').open
      &&document.getElementById('account-form').checkVisibility()
      &&!document.getElementById('account-username').value
      &&accountSelected.has('west:beta')""")
    await activate("#library-close")

    # Real server session invalidation; same URL/config is explicitly NOT
    # identity proof. No operator continuity is assumed or granted by this test.
    await activate(configure)
    await input_value("port", "19097")
    await library()
    await cdp.evaluate("""document.getElementById('account-username').value='SYNTHETIC-USER';
      document.getElementById('account-password').value='SYNTHETIC-SECRET';""")
    await activate("#library-close")
    await resume()
    await cdp.evaluate("""window.__workspaceLossFetch=window.fetch;
      window.fetch=(url,options)=>window.__workspaceLossFetch(url,options);
      window.__workspaceLossFetch('/api/logout',{method:'POST',headers:{
        'X-Nexus-Session':session,'X-Nexus-CSRF':csrf,'Content-Type':'application/json'},body:'{}'});""")
    await refresh()
    await check("E02_auth_loss_clears_draft_fields_secrets_previews", """draft===null
      &&!document.getElementById('service-id').value&&!document.getElementById('port').value
      &&!document.getElementById('account-username').value&&!document.getElementById('account-password').value
      &&!document.getElementById('token').value&&!historyPreview&&!archivePreview&&!archiveExport
      &&!document.getElementById('save-review').textContent
      &&!document.getElementById('selection-review').textContent
      &&!document.getElementById('control-review').textContent
      &&document.getElementById('workspace').hidden""")
    await check("E02_auth_loss_notice_visible_generic_no_false_retention", """(()=>{
      const e=document.getElementById('message'),t=e.textContent;
      return e.checkVisibility()&&/draft/i.test(t)&&/clear|not retained/i.test(t)
        &&!/preserved|browser-service|19097|east:alpha|SYNTHETIC-SECRET|SYNTHETIC-USER/.test(t);})()""")
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    runtime_before = len(fixture.requests)
    await login(cdp, fixture)
    await check("E02_reauth_does_not_restore_or_replay_prior_draft", """draft===null
      &&!document.getElementById('service-id').value&&!document.getElementById('port').value
      &&!document.getElementById('editor').checkVisibility()
      &&![localStorage,sessionStorage].some(s=>Object.keys(s).some(k=>/19097|SYNTHETIC-SECRET/.test(k+s.getItem(k))))""")
    results["E02_reauth_zero_runtime_replay"] = len(fixture.requests) == runtime_before
    # E05 attestation E2E conclusion (unreached-cases slice, 20261219): the
    # shipped app.js (407488eb) carries X-Nexus-Routing-Scope-Attestation
    # exactly once on every fenced operation this run issued; no fenced
    # mutation was refused 403 by the routing-scope fence, and no attestation
    # error text surfaced anywhere in the workspace DOM. The has()-guarded
    # harness accommodation above remained a no-op throughout (observer sees
    # the product headers before the guard can add anything).
    await check("E05_attestation_product_header_sent_exactly_once", """window.__workspaceAttested.length===3
      &&window.__workspaceAttested.every(r=>r.attestation_headers===1)""")
    await check("E05_attestation_no_fenced_403_refusal", """(()=>{
      const fenced=window.__workspaceCalls.filter(r=>r.method!=='GET'
        &&['/api/services','/api/service-control/plan','/api/service-control/action'].includes(r.path));
      return fenced.length>=3&&fenced.every(r=>r.status!==403)&&fenced.some(r=>r.status===200);})()""")
    await check("E05_attestation_no_error_surface_after_all_fenced_flows", """(()=>{
      return !/attestation|routing.scope/i.test(document.body.textContent)
        &&!document.getElementById('workspace').hidden;})()""")
    results["E04_viewports_named_controls_targets_no_overflow"] = all(
        not c["pageOverflow"] and not c["smallTargets"] and not c["unnamedControls"] for c in captures)
    evidence.update(
        calls=json.loads(await cdp.evaluate("JSON.stringify(window.__workspaceCalls)")),
        attestation=json.loads(await cdp.evaluate("JSON.stringify(window.__workspaceAttested)")),
        decisions=json.loads(await cdp.evaluate("JSON.stringify(window.__workspaceDecisions)")),
        runtime_requests=fixture.requests, adapter_calls=fixture.adapter.calls,
        initial_config_sha256=hashlib.sha256(initial_config).hexdigest(),
        final_service_intent=json.loads(fixture.state.config_path.read_text(encoding="utf-8"))["services"],
        trace=trace)
    (output / "workspace.json").write_text(json.dumps({
        "baseline": BASELINE, "results": results, "evidence": evidence,
        "limits": "Synthetic admission/confirm decisions; actual HTTP/DOM/runtime control; no VPN or human acceptance"
    }, indent=2), encoding="utf-8", newline="\n")
    qualify_cases(results, baseline=BASELINE)
    return results, captures


async def auth_exercise(cdp, fixture, output):
    """Real 401 at distinct handlers, plus accepted explicit logout."""
    operation = AUTH_OPERATION
    calls = []
    await cdp.evaluate("""window.__authCalls=[];window.__authFetch=window.fetch;
      window.confirm=()=>true;
      window.fetch=async(url,options)=>{
        const row={path:url,method:options?.method||'GET'};
        window.__authCalls.push(row);
        const response=await window.__authFetch(url,options);row.status=response.status;return response;
      };""")
    if operation == "control":
        snap = fixture.control.snapshot()
        await fixture.control.act(service_id="browser-service", action="start",
            expected_configuration_revision=snap["configuration_revision"],
            expected_control_revision=snap["control_revision"])
        await click(cdp, "#refresh")
        await cdp.settle("!busy")
    await click(cdp, 'button[data-service-id="browser-service"]')
    await cdp.evaluate("""document.getElementById('port').value='19177';
      document.getElementById('port').dispatchEvent(new Event('input',{bubbles:true}));""")
    if operation in {"account", "import"}:
        entry = "#editor-library" if await cdp.evaluate(
            "!!document.getElementById('editor-library')") else "#library-open"
        await click(cdp, entry)
        if operation == "account":
            await click(cdp, '#account-endpoints input[data-endpoint-id="east:alpha"]')
            await cdp.evaluate("""document.getElementById('account-username').value='SYNTHETIC-AUTH-USER';
              document.getElementById('account-password').value='SYNTHETIC-AUTH-SECRET';""")
        else:
            await click(cdp, "#import-toggle")
            await cdp.evaluate("""document.getElementById('import-region').value='auth-import-canary';
              const t=new DataTransfer();t.items.add(new File(
                ['client\\ndev tun\\nproto udp\\nremote synthetic.invalid 1194\\n<ca>\\nSYNTHETIC\\n</ca>\\n'],
                'auth-import-canary.ovpn',{type:'text/plain'}));
              document.getElementById('import-file').files=t.files;""")
    if operation == "control":
        if await cdp.evaluate("!!document.getElementById('editor-back')"):
            await click(cdp, "#editor-back")
        await click(cdp, '[data-control-service-id="browser-service"][data-control-action="stop"]')
        await cdp.settle("document.getElementById('control-dialog').open")
    if operation != "logout":
        # Bypass only the recorder for fixture-side revocation, not server auth.
        await cdp.evaluate("""window.__authFetch('/api/logout',{method:'POST',headers:{
          'X-Nexus-Session':session,'X-Nexus-CSRF':csrf,'Content-Type':'application/json'},body:'{}'})""")
    before_files = sorted(str(p.relative_to(fixture.state.profiles_path))
                          for p in fixture.state.profiles_path.rglob("*") if p.is_file())
    before_config = fixture.state.config_path.read_bytes()
    await click(cdp, {
        "refresh": "#refresh", "save": "#save", "account": "#account-save",
        "import": "#import-submit", "control": "#control-confirm", "logout": "#logout"
    }[operation])
    await cdp.settle("!busy&&document.getElementById('workspace').hidden")
    proof = json.loads(await cdp.evaluate("""JSON.stringify((()=>{
      const notice=document.getElementById('message'),text=notice.textContent;
      return {signed_out:!session&&document.getElementById('workspace').hidden,
        draft_cleared:draft===null,
        fields_cleared:!document.getElementById('service-id').value&&!document.getElementById('port').value
          &&!document.getElementById('endpoint-search').value,
        secrets_cleared:!document.getElementById('account-username').value
          &&!document.getElementById('account-password').value&&!document.getElementById('token').value,
        previews_cleared:!historyPreview&&!archivePreview&&!archiveExport
          &&!document.getElementById('control-dialog').open
          &&!document.getElementById('control-review').textContent
          &&!document.getElementById('history-review').textContent,
        notice_visible:notice.checkVisibility(),
        notice_reports_loss:/draft/i.test(text)&&/clear|not retained/i.test(text),
        notice_generic:!/preserved|browser-service|19177|east:alpha|SYNTHETIC-AUTH|auth-import-canary/.test(text),
        protected_text_cleared:!/browser-service|19177|east:alpha|SYNTHETIC-AUTH|auth-import-canary/.test(
          document.body.textContent)};
    })())"""))
    calls = json.loads(await cdp.evaluate("JSON.stringify(window.__authCalls)"))
    path = {"refresh": "/api/configuration", "save": "/api/services", "account": "/api/accounts",
            "import": "/api/profiles", "control": "/api/service-control/action", "logout": "/api/logout"}[operation]
    results = {
        f"E02_{operation}_real_boundary_executed": any(
            c["path"] == path and c.get("status") == (200 if operation == "logout" else 401) for c in calls),
        f"E02_{operation}_no_protected_state_or_false_retention_notice": auth_boundary_safe(proof),
        f"E02_{operation}_unauthorized_configuration_bytes_unchanged":
            before_config == fixture.state.config_path.read_bytes(),
        f"E02_{operation}_unauthorized_import_not_retained": before_files == sorted(
            str(p.relative_to(fixture.state.profiles_path))
            for p in fixture.state.profiles_path.rglob("*") if p.is_file()),
    }
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    count_before = len(calls)
    actions_before = len(fixture.actions())
    await login(cdp, fixture)
    results[f"E02_{operation}_no_unauthorized_draft_restoration"] = await cdp.evaluate(
        "draft===null&&!document.getElementById('service-id').value&&!document.getElementById('port').value")
    after_calls = json.loads(await cdp.evaluate("JSON.stringify(window.__authCalls)"))
    results[f"E02_{operation}_reauth_zero_replayed_mutation"] = (
        len(fixture.actions()) == actions_before
        and all(c["method"] == "GET" or c["path"] == "/api/login" for c in after_calls[count_before:]))
    (output / "workspace-auth.json").write_text(json.dumps({
        "operation": operation, "baseline": BASELINE, "results": results, "proof": proof,
        "calls": after_calls, "runtime_requests": fixture.requests,
        "limits": "Actual handler/server401; synthetic fixture credentials and admission; no continuity assumed"
    }, indent=2), encoding="utf-8", newline="\n")
    qualify_cases(results, baseline=BASELINE)
    return results, []


async def save_failure_exercise(cdp, fixture, output):
    """Actual authenticated server500 from an injected offline store failure."""
    await click(cdp, 'button[data-service-id="browser-service"]')
    await cdp.evaluate("""document.getElementById('port').value='19179';
      document.getElementById('port').dispatchEvent(new Event('input',{bubbles:true}));
      window.__failureCalls=[];window.__failureFetch=window.fetch;
      window.fetch=async(url,options)=>{
        const row={path:url,method:options?.method||'GET'};window.__failureCalls.push(row);
        const response=await window.__failureFetch(url,options);row.status=response.status;return response;
      };
      window.__failureFields=JSON.stringify({id:document.getElementById('service-id').value,
        port:document.getElementById('port').value,members:[...draft.selected],revision:draft.revision});
      window.__failureBase=draft.base;""")
    before = fixture.state.config_path.read_bytes()
    original = fixture.control.store.edit_service
    def fail(**_body):
        raise OSError("Synthetic offline store failure")
    fixture.control.store.edit_service = fail
    try:
        await click(cdp, "#save")
        await cdp.settle("!busy")
    finally:
        fixture.control.store.edit_service = original
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    calls = json.loads(await cdp.evaluate("JSON.stringify(window.__failureCalls)"))
    results = {
        "E02_real_server500_one_attempt_no_refresh_retry": [
            r for r in calls if r["path"] == "/api/services"] == [
                {"path": "/api/services", "method": "PUT", "status": 500}],
        "E02_real_server500_configuration_bytes_unchanged": before == fixture.state.config_path.read_bytes(),
        "E02_real_server500_exact_fields_members_revision_base_retained": await cdp.evaluate(
            """!!draft&&JSON.stringify({id:document.getElementById('service-id').value,
            port:document.getElementById('port').value,members:[...draft.selected],revision:draft.revision})
              ===window.__failureFields&&draft.base===window.__failureBase"""),
        "E02_real_server500_uncertain_save_remains_fenced": await cdp.evaluate(
            "document.getElementById('save').disabled"),
        "E02_real_server500_no_runtime_requests": not fixture.requests and not fixture.adapter.calls,
    }
    (output / "workspace-save500.json").write_text(json.dumps({
        "baseline": BASELINE, "results": results, "calls": calls,
        "scope": "Actual authenticated HTTP500; only the offline store method throws; no external effects"
    }, indent=2), encoding="utf-8", newline="\n")
    qualify_cases(results, baseline=BASELINE)
    return results, []


async def smoke_editor_exercise(cdp, fixture, output):
    from scripts.management_browser_smoke import exercise_editor
    original = await exercise_editor(cdp)
    config = json.loads(fixture.state.config_path.read_text(encoding="utf-8"))
    saved = config["services"][str(original["port"])]
    results = {
        "E03_original_smoke_editor_assertions_complete": (
            original["created_revision"] == 1 and original["edited_revision"] == 2
            and original["hidden_search_membership_preserved"] is True
            and original["runtime_applied"] is False),
        "E03_original_smoke_editor_exact_persisted_mixed_members": (
            saved["service_id"] == original["service_id"]
            and sorted(saved["endpoint_ids"]) == sorted(original["selected_members"])
            and config["workspace_unrelated"] == "SYNTHETIC-PRESERVE"),
        "E03_original_smoke_editor_no_runtime_requests": not fixture.requests and not fixture.adapter.calls,
    }
    (output / "workspace-smoke-editor.json").write_text(json.dumps({
        "results": results, "original_assertions": original,
        "scope": "Original exercise_editor source/assertions unchanged; actual installed create/edit and persisted intent"
    }, indent=2), encoding="utf-8", newline="\n")
    qualify_cases(results)
    return results, []


class VisibleWorkspaceReplay:
    """Explicit layout adapter; original files/assertions remain untouched.

    Only visible Back/Resume/library navigation is added before a frozen runner
    focuses/activates a now-hidden control. Each added transition must preserve
    configuration bytes and runtime request count. One contradictory old auth
    oracle has a separately labelled opt-in stronger replacement, never a claim
    that the unchanged unsafe-retention assertion passed.
    """
    OLD_AUTH_ASSERTION = "document.getElementById('port').value==='19099'"

    def __init__(self, cdp, fixture, *, auth_policy=False):
        self.cdp, self.fixture, self.auth_policy = cdp, fixture, auth_policy
        self.adaptations = []

    async def call(self, *args, **kwargs):
        return await self.cdp.call(*args, **kwargs)

    async def settle(self, *args, **kwargs):
        return await self.cdp.settle(*args, **kwargs)

    async def navigate(self, selector):
        before = self.fixture.state.config_path.read_bytes()
        runtime_count = len(self.fixture.requests) if hasattr(self.fixture, "requests") else None
        attempted = await self.cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('Replay navigation unavailable');
          const original=window.fetch,attempted=[];
          window.fetch=(url,options)=>{{attempted.push({{path:url,method:options?.method||'GET'}});
            return original(url,options);}};
          try{{e.click();}}finally{{window.fetch=original;}}
          return attempted;}})()""")
        assert before == self.fixture.state.config_path.read_bytes()
        assert attempted == [], "View navigation attempted HTTP"
        if runtime_count is not None:
            assert runtime_count == len(self.fixture.requests)
        self.adaptations.append({"visible_navigation": selector, "configuration_unchanged": True,
                                 "observed_attempted_HTTP": attempted,
                                 "runtime_requests_unchanged": True if runtime_count is not None else
                                 "Default adapter-free account harness; attempted HTTP proof recorded instead"})

    async def prepare(self, selector):
        facts = await self.cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          return e?{{visible:e.checkVisibility(),overview:!!e.closest('#control-overview'),
            editor:!!e.closest('#editor'),library:!!e.closest('#library'),
            status:!!e.closest('#status')}}:null;}})()""")
        if not facts or facts["visible"]:
            return
        if facts["overview"]:
            if await self.cdp.evaluate("document.getElementById('editor-back').checkVisibility()"):
                await self.navigate("#editor-back")
            else:
                await self.navigate("#control-tab")
        elif facts["editor"]:
            await self.navigate("#resume-edit")
        elif facts["library"]:
            if await self.cdp.evaluate("document.getElementById('editor-library').checkVisibility()"):
                await self.navigate("#editor-library")
            else:
                await self.prepare("#library-open")
                await self.navigate("#library-open")
        elif facts["status"]:
            await self.navigate("#status-tab")
        assert await self.cdp.evaluate(
            f"document.querySelector({json.dumps(selector)}).checkVisibility()"), selector

    async def evaluate(self, expression):
        if self.auth_policy and expression == self.OLD_AUTH_ASSERTION:
            safe = await self.cdp.evaluate("""draft===null
              &&!document.getElementById('port').value&&!document.getElementById('service-id').value
              &&!document.getElementById('editor').checkVisibility()""")
            self.adaptations.append({"superseded_unsafe_auth_oracle": self.OLD_AUTH_ASSERTION,
                                     "stronger_reauth_clear_proof": safe})
            return safe
        if self.auth_policy and expression == (
                "!document.getElementById('login').hidden&&document.activeElement.id==='token'"):
            cleared = await self.cdp.evaluate("""draft===null
              &&!document.getElementById('port').value&&!document.getElementById('service-id').value
              &&!document.getElementById('account-password').value
              &&document.getElementById('message').checkVisibility()
              &&/draft/i.test(document.getElementById('message').textContent)
              &&/cleared|not retained/i.test(document.getElementById('message').textContent)
              &&!/19099|browser-service|east:alpha|preserved/.test(document.getElementById('message').textContent)""")
            self.adaptations.append({"stronger_auth_loss_proof_before_reauth": cleared})
            return cleared and await self.cdp.evaluate(expression)
        # Frozen click helpers and direct focus setup use these actual locators.
        selectors = re.findall(r'document\.querySelector\(("(?:\\.|[^"\\])*")\)', expression)
        if ".click()" in expression or ".focus()" in expression:
            for raw in selectors[:1]:
                await self.prepare(json.loads(raw))
            for selector in re.findall(r"document\.querySelector\('([^']+)'\)\.focus", expression):
                await self.prepare(selector)
            for identity in re.findall(r"document\.getElementById\('([^']+)'\)\.focus", expression):
                await self.prepare("#" + identity)
        if re.search(r"getElementById\(['\"]service-form['\"]\)\.requestSubmit", expression):
            await self.prepare("#save")
        return await self.cdp.evaluate(expression)


async def compatibility(args):
    suites = {
        "projection": ("management_ux_projection_browser", "DiagnosticFixture"),
        "action": ("management_ux_action_browser", "Fixture"),
        "empty": ("management_ux_empty_browser", "EmptyFixture"),
        "stage01-review": ("management_ux_stage01_review_browser", "DiagnosticFixture"),
        "narrow": ("management_ux_narrow_browser", "NarrowFixture"),
        "diagnostics": ("management_diagnostics_browser", "DiagnosticFixture"),
        "history": ("management_history_browser", "HistoryFixture"),
        "history-repair": ("management_history_recovery_browser", "RecoveryFixture"),
        "archives": ("management_archive_custody_browser", "RecoveryFixture"),
        "control": ("management_control_browser", "Fixture"),
        "composition": ("management_composition_browser", "CompositionFixture"),
        "accounts": ("management_accounts_browser", None),
        "onboarding": ("management_onboarding_browser", None),
    }
    module_name, fixture_name = suites[args.compatibility]
    module = importlib.import_module("scripts." + module_name)
    if args.compatibility == "composition":
        module.COUNT = args.count
    original = module.exercise

    async def wrapped(cdp, fixture, output):
        adapter = VisibleWorkspaceReplay(cdp, fixture, auth_policy=args.compatibility_auth_policy)
        try:
            if args.compatibility == "control":
                result = await original(adapter, fixture)
                value, captures = result, []
            else:
                result = await original(adapter, fixture, output)
                value, captures = result if isinstance(result, tuple) else (result, [])
            key = "expired_session_reauth_no_replay_dirty_draft_retained"
            if args.compatibility_auth_policy and key in value:
                value["expired_session_no_replay_stricter_clear_policy"] = value.pop(key)
            return (value, captures) if fixture_name is not None else value
        finally:
            (output / "workspace-compatibility-adaptations.json").write_text(json.dumps({
                "suite": args.compatibility, "auth_policy_opt_in": args.compatibility_auth_policy,
                "adaptations": adapter.adaptations,
                "scope": "Original frozen assertions unchanged except explicitly labelled stronger auth policy result"
            }, indent=2), encoding="utf-8", newline="\n")

    if fixture_name is None:
        from scripts import management_accounts_browser as account_runner
        account_runner.exercise = wrapped
        return await account_runner.run(args)
    return await run(args, fixture_class=getattr(module, fixture_name), exercise_case=wrapped)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--auth-operation", choices=("refresh", "save", "account", "import", "control", "logout"))
    parser.add_argument("--save-failure", action="store_true")
    parser.add_argument("--smoke-editor", action="store_true")
    parser.add_argument("--compatibility", choices=("projection", "action", "empty", "stage01-review",
        "narrow", "diagnostics", "history", "history-repair", "archives", "control",
        "composition", "accounts", "onboarding"))
    parser.add_argument("--compatibility-auth-policy", action="store_true")
    parser.add_argument("--count", type=int, choices=(1, 5, 25), default=1)
    args = parser.parse_args()
    BASELINE = args.baseline
    AUTH_OPERATION = args.auth_operation
    print(asyncio.run(compatibility(args) if args.compatibility else run(
        args, fixture_class=WorkspaceFixture, exercise_case=(
            auth_exercise if AUTH_OPERATION else save_failure_exercise if args.save_failure else
            smoke_editor_exercise if args.smoke_editor else exercise))))
