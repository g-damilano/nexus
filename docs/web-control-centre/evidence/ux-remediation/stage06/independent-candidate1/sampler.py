"""Independent L01/L02 sampler; original qualified runner and guards, no UI model."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import sampler as baseline
from scripts import management_control_browser as control
from scripts import management_diagnostics_browser as runner
from scripts.management_ux_stage05_review_browser import (
    ReviewFixture, prepare, preserved, final_protocol, protocol_ok, final_body, trace, persisted,
)
from scripts.management_ux_stage03_review_browser import refresh, transition

PROFILE = "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC CA\n</ca>\n"
SECRET = "stage03-secret-only"


def saved_truth(text):
    """Fix the prior /not.*verified/ error without relaxing negative truth."""
    return ("Desired accounts saved." in text
            and "No runtime credentials were changed or verified." in text
            and not any(s in text.lower() for s in
                        ("connectivity verified", "authentication verified", "vpn ready")))


async def native(cdp, selector):
    assert await baseline.visible(cdp, selector), "native_control_not_actionable"
    # Actual keyboard-focus origin, followed by the existing bound native click.
    await cdp.evaluate(f"document.querySelector({json.dumps(selector)}).focus()")
    await baseline.native(cdp, selector)


async def put_file(cdp, name="one.ovpn", text=PROFILE, managed=False, region="UK"):
    await baseline.fill(cdp, "#import-region", region)
    assert await baseline.visible(cdp, "#import-file")
    await cdp.evaluate("""((name,text,managed)=>{
      const transfer=new DataTransfer();transfer.items.add(new File([text],name,{type:'text/plain'}));
      const e=document.getElementById('import-file');e.files=transfer.files;
      e.dispatchEvent(new Event('change',{bubbles:true}));
      const m=document.getElementById('import-managed-account');
      if(m.checked!==managed)m.click();
    })(""" + ",".join(json.dumps(v) for v in (name, text, managed)) + ")")


async def submit(cdp, selector):
    await native(cdp, selector)
    await cdp.settle("!busy")


async def account_selection(cdp):
    return await cdp.evaluate("[...document.querySelectorAll('#account-endpoints input:checked')].map(e=>e.dataset.endpointId).sort()")


async def manual_scope(cdp, ids):
    await native(cdp, "#editor-library")
    await native(cdp, "#library-accounts")
    for id_ in ids:
        await native(cdp, '#account-endpoints input[data-endpoint-id=' + json.dumps(id_) + ']')


async def credentials(cdp):
    await baseline.fill(cdp, "#account-username", "synthetic-reviewer")
    await baseline.fill(cdp, "#account-password", SECRET)


async def seams(cdp):
    # Installed before original HELPERS tracing. Therefore rejected delivery
    # after actual commit is recorded by the unchanged original attempt tracer.
    await cdp.evaluate("""(()=>{
      window.__s06={lose:null,failInventory:false,requests:[],commits:[],injected500:0};
      const original=window.fetch;
      window.fetch=async(url,options={})=>{
        const path=new URL(url,location.href).pathname,method=options.method||'GET';
        if(path==='/api/accounts'&&method==='PUT'){
          const b=JSON.parse(options.body);
          window.__s06.requests.push({ids:b.endpoint_ids,revision:b.expected_revision,
            keys:Object.keys(b).sort(),credentials_present:!!b.username&&!!b.password});
        }
        const r=await original(url,options);
        if(['/api/profiles','/api/accounts'].includes(path)&&['POST','PUT'].includes(method))
          window.__s06.commits.push({path,method,status:r.status});
        if(window.__s06.failInventory&&path==='/api/inventory'){
          await r.text();window.__s06.injected500++;
          return new Response('{"error":"Synthetic inventory unavailable"}',{status:500});
        }
        if(window.__s06.lose===path&&['POST','PUT'].includes(method)){
          window.__s06.lose=null;await r.text();throw new TypeError('Synthetic committed response lost');
        }return r;
      };
    })()""")


class Fixture(ReviewFixture):
    def __init__(self, directory):
        super().__init__(directory)
        # One existing managed endpoint is selected in saved config only for
        # problem-row scenario. This is canonical private fixture preparation,
        # never an application draft mutation.
        if CASE in ("problem", "context"):
            (self.state.profiles_path / "UK/b.ovpn").write_text(PROFILE + "auth-user-pass\n"
                + ("up /synthetic-blocked-script\n" if CASE == "problem" else ""))
            self.document["services"]["8001"]["endpoint_ids"] = ["UK:a", "UK:b"]
            self.write_configuration()


class Facts:
    def __init__(self):
        self.rows = {}

    def check(self, name, observed, expected=True):
        assert type(observed) is bool and type(expected) is bool
        self.rows[name] = dict(expected=expected, observed=observed,
                               status="PASS" if observed is expected else "FAIL")

    def not_run(self, name):
        self.rows[name] = dict(expected=True, observed=None, status="NOT_RUN")


async def exact_draft(cdp, expected, base):
    return await preserved(cdp, expected, base)


async def import_entry(cdp):
    await native(cdp, "#editor-import")


async def returned(cdp, expected, base, origin):
    return (await exact_draft(cdp, expected, base)
            and await cdp.evaluate("window.__s03.editorFocus()&&document.activeElement"
                                   + (".id===" + json.dumps(origin) if not origin.startswith("key:")
                                      else ".dataset.selectionKey===" + json.dumps(origin[4:]))))


async def core(cdp, fixture, expected, base, f):
    config = fixture.state.config_path.read_bytes()
    await manual_scope(cdp, ["UK:b", "DE:d"])
    f.check("general_manual_mixed_scope", await account_selection(cdp) == ["DE:d", "UK:b"])
    await native(cdp, "#library-close")
    await import_entry(cdp)
    f.check("one_visible_import_form", await cdp.evaluate("""window.__s03.visible(document.getElementById('import-form'))
      &&!window.__s03.visible(document.getElementById('account-form'))"""))
    await put_file(cdp, text=PROFILE + "auth-user-pass\n", managed=True)
    await submit(cdp, "#import-submit")
    profile = fixture.state.profiles_path / "UK/one.ovpn"
    f.check("accepted201_exact_persisted", profile.read_text() == PROFILE + "auth-user-pass\n"
            and await cdp.evaluate("window.__s03Trace.some(e=>e.path==='/api/profiles'&&e.status===201)"))
    f.check("no_autoselect_or_assignment", await exact_draft(cdp, expected, base)
            and fixture.state.config_path.read_bytes() == config and not fixture.saves and not fixture.requests)
    f.check("import_result_not_live", await cdp.evaluate("""/account setup required/.test(
      document.getElementById('import-result').textContent)&&/unverified/.test(
      document.getElementById('import-result').textContent)"""))
    await native(cdp, "#import-account-action")
    f.check("review_preserves_prior_scope_and_Save_fence",
            await account_selection(cdp) == ["DE:d", "UK:b"] and await cdp.evaluate(
                "document.getElementById('account-save').disabled"
                "&&document.getElementById('account-fields').disabled"
                "&&window.__s03.visible(document.getElementById('account-context'))"
                "&&document.getElementById('account-context-targets').textContent.includes('UK:one')"))
    await native(cdp, "#account-use-context")
    f.check("Use_only_replaces_credential_scope_not_members",
            await account_selection(cdp) == ["UK:one"] and await exact_draft(cdp, expected, base)
            and await cdp.evaluate("document.activeElement.id==='account-username'"))
    prior = json.loads(config)
    await credentials(cdp)
    await submit(cdp, "#account-save")
    writes = await cdp.evaluate("window.__s06.requests")
    f.check("one_exact_account_PUT", writes == [dict(
        ids=["UK:one"], revision=expected["revision"],
        keys=["endpoint_ids", "expected_revision", "password", "username"], credentials_present=True)]
        and await cdp.evaluate("window.__s03Trace.filter(e=>e.path==='/api/accounts'&&e.method==='PUT').length===1"
                              "&&window.__s03Trace.some(e=>e.path==='/api/accounts'&&e.status===200)"))
    after = json.loads(fixture.state.config_path.read_bytes())
    from nexus.utilities.secrets import decrypt_secret
    entries = after["credentials"]["entries"]
    target = next(e for e in entries if e["endpoint"] == "UK:one")
    f.check("encrypted_target_and_unrelated_envelope",
        sorted(e["endpoint"] for e in entries) == ["DE:d", "UK:one"]
        and next(e for e in entries if e["endpoint"] == "DE:d") == prior["credentials"]["entries"][0]
        and decrypt_secret(target["password_encrypted"], fixture.accounts._key()) == SECRET
        and SECRET.encode() not in fixture.state.config_path.read_bytes()
        and prior["services"] == after["services"] and prior["reviewer_opaque"] == after["reviewer_opaque"])
    f.check("saved_not_live_truth_corrected_evaluator", saved_truth(await cdp.evaluate(
        "document.getElementById('account-result').textContent")))
    f.check("save_clears_password", await cdp.evaluate(
        "!document.getElementById('account-password').value&&!document.getElementById('account-username').value"))
    revision = fixture.control.store.snapshot()["revision"]
    await native(cdp, "#library-close")
    f.check("original_import_origin_return_B_D_incarnation", await returned(cdp, expected, base, "editor-import"))
    f.check("account_revision_fences_service_no_hidden_CAS", revision != expected["revision"]
        and await cdp.evaluate("document.getElementById('save').disabled&&draft.accepted===undefined"))
    await native(cdp, "#review-updated")
    f.check("actual_Stage05_review", await baseline.visible(cdp, "#conflict-accept")
        and await exact_draft(cdp, expected, base))
    await native(cdp, "#conflict-accept")
    accepted = dict(expected, revision=revision)
    f.check("explicit_accept_not_Save_original_B", await exact_draft(cdp, accepted, base)
        and not fixture.saves and await baseline.visible(cdp, "#save"))
    await submit(cdp, "#save")
    f.check("separate_service_Save_exact_mandatory_proof",
        len(fixture.saves) == 1 and final_body(fixture.saves[0]["body"], accepted, base)
        and (await trace(cdp)) == [{"path": "/api/services", "method": "PUT", "status": 200}]
        and await protocol_ok(cdp) and persisted(fixture, accepted))
    f.check("no_runtime_and_unrelated_saved_account_unchanged",
        not fixture.requests and json.loads(fixture.state.config_path.read_bytes())["credentials"] == after["credentials"])


async def rejected(cdp, fixture, expected, base, f):
    await import_entry(cdp)
    for name, text, region, status, retained, message in (
        ("one.ovpn", PROFILE, "UK", 201, True, "imported"),
        ("one.ovpn", PROFILE + "#different\n", "UK", 409, True, "already exists"),
        ("blocked.ovpn", PROFILE + "up /synthetic-blocked-script\n", "UK", 422, False, "script"),
        ("invalid.ovpn", PROFILE, "bad/region", 400, False, "location"),
    ):
        path = fixture.state.profiles_path / region / name
        old = path.read_bytes() if path.is_file() else None
        await put_file(cdp, name=name, text=text, region=region)
        await submit(cdp, "#import-submit")
        f.check(f"{status}_HTTP_and_file_truth", await cdp.evaluate(
            f"window.__s03Trace.filter(e=>e.path==='/api/profiles'&&e.method==='POST').at(-1).status==={status}")
            and path.is_file() is retained and (old is None or path.read_bytes() == old))
        f.check(f"{status}_visible_truth", await cdp.evaluate(
            "window.__s03.visible(document.getElementById('import-result'))"
            "&&document.getElementById('import-result').textContent.toLowerCase().includes(" + json.dumps(message) + ")"))
        f.check(f"{status}_B_D_preserved", await exact_draft(cdp, expected, base))
    f.check("four_explicit_attempts_no_hidden_retry", await cdp.evaluate(
        "window.__s03Trace.filter(e=>e.path==='/api/profiles'&&e.method==='POST').length===4"))
    await native(cdp, "#return-to-selection")
    f.check("exact_import_return_focus", await returned(cdp, expected, base, "editor-import"))


async def import_fault(cdp, fixture, expected, base, f, *, lost):
    await import_entry(cdp)
    await put_file(cdp)
    await cdp.evaluate("window.__s06." + ("lose='/api/profiles'" if lost else "failInventory=true"))
    await submit(cdp, "#import-submit")
    f.check("actual_commit_persisted", (fixture.state.profiles_path / "UK/one.ovpn").read_text() == PROFILE
        and await cdp.evaluate("window.__s06.commits.some(e=>e.path==='/api/profiles'&&e.status===201)"))
    f.check("truth_distinguishes_delivery", await cdp.evaluate("""(()=>{
      const t=document.getElementById('import-result').textContent;
      return """ + ("(/could not be confirmed/i.test(t)&&!/Profile imported/i.test(t)"
                     "&&window.__s03Trace.some(e=>e.path==='/api/profiles'&&e.transport_rejected))" if lost
                    else "(/Profile imported, but inventory refresh failed/i.test(t)"
                     "&&window.__s06.injected500>0&&window.__s03Trace.some(e=>e.path==='/api/inventory'&&e.status===500))") + ";})()"))
    f.check("same_B_D_no_autoselect_before_recovery", await exact_draft(cdp, expected, base))
    await cdp.evaluate("window.__s06.failInventory=false")
    await refresh(cdp)
    await native(cdp, "#library-overview")
    await native(cdp, "#library-import")
    f.check("recovery_no_retry_or_fanout", await cdp.evaluate(
        "window.__s03Trace.filter(e=>e.path==='/api/profiles'&&e.method==='POST').length===1")
        and not fixture.saves and not fixture.requests and await exact_draft(cdp, expected, base))
    await native(cdp, "#library-close")
    f.check("recovery_exact_origin_focus", await returned(cdp, expected, base, "editor-import"))


async def account_lost(cdp, fixture, expected, base, f):
    await manual_scope(cdp, ["UK:a", "DE:d"])
    await credentials(cdp)
    prior = json.loads(fixture.state.config_path.read_bytes())
    await cdp.evaluate("window.__s06.lose='/api/accounts'")
    await submit(cdp, "#account-save")
    after = json.loads(fixture.state.config_path.read_bytes())
    f.check("account_actual_commit_then_transport_rejected", after["credentials"] != prior["credentials"]
        and await cdp.evaluate("window.__s06.commits.some(e=>e.path==='/api/accounts'&&e.status===200)"
        "&&window.__s03Trace.some(e=>e.path==='/api/accounts'&&e.method==='PUT'&&e.transport_rejected)"))
    f.check("account_uncertain_no_saved_claim_and_password_clear", await cdp.evaluate(
        "/could not be confirmed.*No automatic retry/i.test(document.getElementById('account-result').textContent)"
        "&&!document.getElementById('account-password').value&&document.getElementById('account-save').disabled"))
    # Actual hidden/disabled negative: bypass native adapter and all navigation.
    await cdp.evaluate("document.getElementById('account-form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))")
    await refresh(cdp)
    f.check("no_blind_replay_after_refresh", await cdp.evaluate("window.__s06.requests.length===1")
        and after == json.loads(fixture.state.config_path.read_bytes())
        and await account_selection(cdp) == ["DE:d", "UK:a"] and await exact_draft(cdp, expected, base))
    await native(cdp, "#library-close")
    f.check("known_canonical_revision_fenced_original_B_D",
        await exact_draft(cdp, expected, base) and await cdp.evaluate(
            "document.getElementById('save').disabled&&draft.accepted===undefined"))


async def auth_import(cdp, fixture, expected, base, f):
    await manual_scope(cdp, ["UK:a"])
    await credentials(cdp)
    await native(cdp, "#library-overview")
    await native(cdp, "#library-import")
    await put_file(cdp)
    config = fixture.state.config_path.read_bytes()
    # Revoke real server session but keep page unaware until actual import POST.
    status = await cdp.evaluate("""(async()=>{const r=await fetch('/api/logout',{method:'POST',
      headers:{'Content-Type':'application/json','X-Nexus-CSRF':csrf,'X-Nexus-Session':session},
      body:'{}'});return r.status;})()""")
    f.check("real_server_session_revoked", status == 200)
    await submit(cdp, "#import-submit")
    f.check("actual_import_submit401", await cdp.evaluate(
        "window.__s03Trace.some(e=>e.path==='/api/profiles'&&e.method==='POST'&&e.status===401)"))
    f.check("no_file_or_store_mutation", not (fixture.state.profiles_path / "UK/one.ovpn").exists()
        and config == fixture.state.config_path.read_bytes())
    f.check("auth_clears_context_draft_secrets", await cdp.evaluate("""draft===null&&accountContext===null
      &&importedAccountTarget===null&&!document.getElementById('account-password').value
      &&!document.getElementById('account-username').value&&!document.getElementById('import-file').value
      &&!document.getElementById('port').value&&document.getElementById('workspace').hidden
      &&/local session ended/i.test(document.getElementById('message').textContent)"""))
    atoms = await cdp.evaluate("""({
      draft: draft===null,context:accountContext===null,target:importedAccountTarget===null,
      password:!document.getElementById('account-password').value,
      username:!document.getElementById('account-username').value,
      file:!document.getElementById('import-file').value,port:!document.getElementById('port').value,
      workspace:document.getElementById('workspace').hidden,
      local_session_ended_text:/local session ended/i.test(document.getElementById('message').textContent),
      local_authorization_ended_text:/local authorization ended/i.test(document.getElementById('message').textContent),
      no_replay_notice:/no operation will be replayed/i.test(document.getElementById('message').textContent)
    })""")
    for key, value in atoms.items():
        f.check("auth_atom_" + key, value)
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    await control.login(cdp, fixture)
    f.check("reauth_no_restore_or_replay", await cdp.evaluate("draft===null&&accountContext===null"
        "&&window.__s03Trace.filter(e=>e.path==='/api/profiles'&&e.method==='POST').length===1")
        and fixture.state.config_path.read_bytes() == config)


async def problem(cdp, fixture, expected, base, f):
    # prepare removed UK:b; explicitly select it while originally checked? The
    # dedicated setup below retains original blocked member via real checkbox.
    key = "problem-account:UK:b"
    selector = '[data-selection-key="problem-account:UK:b"]'
    f.check("fixture_actually_managed_blocked_selected", await cdp.evaluate(
        "endpoints.some(e=>e.endpoint_id==='UK:b'&&e.credential_requirement==='managed_account'&&e.status==='blocked')"
        "&&draft.selected.has('UK:b')"))
    await native(cdp, selector)
    f.check("managed_problem_row_context", await cdp.evaluate(
        "accountContext.endpoint_id==='UK:b'&&document.activeElement.id==='account-use-context'"
        "&&document.getElementById('account-save').disabled") and await exact_draft(cdp, expected, base))
    await native(cdp, "#library-close")
    f.check("problem_origin_exact_return_focus", await returned(cdp, expected, base, "key:" + key))
    await native(cdp, selector)
    (fixture.state.profiles_path / "UK/b.ovpn").unlink()
    await refresh(cdp)
    f.check("disappeared_review_target_use_and_save_fenced", await cdp.evaluate(
        "document.getElementById('account-use-context').disabled&&document.getElementById('account-save').disabled"))
    await native(cdp, "#library-close")
    f.check("disappeared_context_fallback_focus",
        await returned(cdp, expected, base, "endpoint-search"))


async def exits(cdp, fixture, expected, base, f):
    config = fixture.state.config_path.read_bytes()
    await manual_scope(cdp, ["UK:a", "DE:d"])
    await credentials(cdp)
    await native(cdp, "#library-close")
    f.check("S06_A0_EXIT_RETENTION_fixed_native_Close", await cdp.evaluate(
        "!document.getElementById('account-password').value&&!document.getElementById('account-username').value"))
    for name, target in (("back", "#library-overview"), ("status", "#status-tab"), ("Control", "#control-tab")):
        if name == "back":
            await native(cdp, "#editor-library")
        elif await cdp.evaluate("controlView!=='library'"):
            await native(cdp, "#resume-edit")
            await native(cdp, "#editor-library")
        if await baseline.visible(cdp, "#library-accounts"):
            await native(cdp, "#library-accounts")
        await credentials(cdp)
        await native(cdp, target)
        f.check(name + "_exit_clears_password", await cdp.evaluate(
            "!document.getElementById('account-password').value&&!document.getElementById('account-username').value"))
        if name == "status":
            await native(cdp, "#control-tab")
    # Back to dirty editor through actual supported Resume or Close.
    if await baseline.visible(cdp, "#resume-edit"):
        await native(cdp, "#resume-edit")
    elif await baseline.visible(cdp, "#library-close"):
        await native(cdp, "#library-close")
    f.check("manual_scope_preserved_after_exits", await account_selection(cdp) == ["DE:d", "UK:a"]
        and await exact_draft(cdp, expected, base) and config == fixture.state.config_path.read_bytes())
    # Hidden account and import submissions: valid synthetic bodies/file; no
    # adapter navigation or private draft writes. These are intentional negatives.
    await cdp.evaluate("""(()=>{
      document.getElementById('account-username').value='synthetic-reviewer';
      document.getElementById('account-password').value='stage03-secret-only';
      document.getElementById('account-save').disabled=false;
      const d=new DataTransfer();d.items.add(new File(['client\\ndev tun\\nremote synthetic.invalid 1194\\n'],'hidden.ovpn'));
      document.getElementById('import-file').files=d.files;
      document.getElementById('import-region').value='UK';
      document.getElementById('account-form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));
      document.getElementById('import-form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));
    })()""")
    await cdp.settle("!busy")
    f.check("hidden_enabled_account_import_handlers_no_write", await cdp.evaluate(
        "window.__s06.requests.length===0&&!window.__s03Trace.some(e=>e.path==='/api/profiles'&&e.method==='POST')")
        and config == fixture.state.config_path.read_bytes() and not fixture.saves)
    f.check("hidden_password_focus_rejected", await cdp.evaluate("""(()=>{
      const before=document.activeElement,e=document.getElementById('account-password');e.focus();
      const rejected=document.activeElement!==e;before.focus();return rejected;})()"""))
    # Clear through an actual task entry before proceeding with cleanup.
    await native(cdp, "#editor-library")
    await native(cdp, "#library-close")
    await native(cdp, "#editor-back")
    fixture.control._records["browser-service"].phase = "cleanup_failed"
    fixture.fail_configuration = True
    await refresh(cdp)
    f.check("retained_Stop_after_failed_reads", await cdp.evaluate("window.__s03.stopOkay()"))
    await cdp.evaluate("window.__s03.stop().style.display='none'")
    f.check("hidden_Stop_rejected", not await cdp.evaluate("window.__s03.stopOkay()"))
    await cdp.evaluate("window.__s03.stop().style.display=''")
    await native(cdp, 'button[data-control-service-id="browser-service"][data-control-action="stop"]')
    await cdp.settle("document.getElementById('control-dialog').open")
    for event in ("keyDown", "keyUp"):
        await cdp.call("Input.dispatchKeyEvent", type=event, key="Escape", code="Escape", windowsVirtualKeyCode=27)
    await cdp.settle("!busy&&!document.getElementById('control-dialog').open")
    f.check("Stop_cancel_no_action_exact_focus", not fixture.actions() and await cdp.evaluate("window.__s03.stopFocus()"))
    f.check("stored_accounts_and_config_untouched", config == fixture.state.config_path.read_bytes())


async def context(cdp, fixture, expected, base, f):
    selector = '[data-selection-key="endpoint-account:UK:b"]'
    f.check("actual_canonical_managed_endpoint", await cdp.evaluate(
        "endpoints.some(e=>e.endpoint_id==='UK:b'&&e.credential_requirement==='managed_account')"))
    await native(cdp, selector)
    f.check("native_endpoint_context_review_fenced", await cdp.evaluate(
        "accountContext.endpoint_id==='UK:b'&&document.activeElement.id==='account-use-context'"
        "&&document.getElementById('account-save').disabled") and await exact_draft(cdp, expected, base))
    await native(cdp, "#library-close")
    f.check("exact_endpoint_origin_return", await returned(cdp, expected, base, "key:endpoint-account:UK:b"))
    await native(cdp, selector)
    (fixture.state.profiles_path / "UK/b.ovpn").unlink()
    await refresh(cdp)
    f.check("disappeared_target_actual_inventory_absence", await cdp.evaluate(
        "!endpoints.some(e=>e.endpoint_id==='UK:b')"))
    f.check("disappeared_review_target_use_and_Save_fenced", await cdp.evaluate(
        "document.getElementById('account-use-context').disabled&&document.getElementById('account-save').disabled"))
    await native(cdp, "#library-close")
    f.check("disappeared_origin_visible_fallback_focus", await returned(cdp, expected, base, "endpoint-search"))
    f.check("no_context_mutation", not fixture.saves and not fixture.requests)


async def cleanup(cdp, fixture, expected, base, f):
    await native(cdp, "#editor-back")
    count = len(fixture.actions())
    f.check("owned_simulated_start_created_retained_record",
            count == 1 and "browser-service" in fixture.control._records)
    fixture.control._records["browser-service"].phase = "cleanup_failed"
    config = fixture.state.config_path.read_bytes()
    fixture.fail_configuration = True
    await refresh(cdp)
    f.check("retained_Stop_after_failed_reads", await cdp.evaluate("window.__s03.stopOkay()"))
    await cdp.evaluate("window.__s03.stop().style.display='none'")
    f.check("hidden_Stop_rejected", not await cdp.evaluate("window.__s03.stopOkay()"))
    await cdp.evaluate("window.__s03.stop().style.display=''")
    await native(cdp, 'button[data-control-service-id="browser-service"][data-control-action="stop"]')
    await cdp.settle("document.getElementById('control-dialog').open")
    for event in ("keyDown", "keyUp"):
        await cdp.call("Input.dispatchKeyEvent", type=event, key="Escape", code="Escape", windowsVirtualKeyCode=27)
    await cdp.settle("!busy&&!document.getElementById('control-dialog').open")
    f.check("Stop_cancel_no_added_action_exact_focus",
            len(fixture.actions()) == count and await cdp.evaluate("window.__s03.stopFocus()"))
    f.check("draft_and_stored_accounts_untouched", await exact_draft(cdp, expected, base)
            and config == fixture.state.config_path.read_bytes())


async def overview_logout(cdp, fixture, expected, base, f):
    config = fixture.state.config_path.read_bytes()
    await native(cdp, "#editor-back")
    await native(cdp, "#library-open")
    f.check("Control_native_library_overview_zero_forms", await cdp.evaluate(
        "window.__s03.visible(document.getElementById('library-actions'))"
        "&&!window.__s03.visible(document.getElementById('account-form'))"
        "&&!window.__s03.visible(document.getElementById('import-form'))"))
    await native(cdp, "#library-import")
    await put_file(cdp)
    f.check("overview_Import_one_visible_form", await cdp.evaluate(
        "window.__s03.visible(document.getElementById('import-form'))"
        "&&!window.__s03.visible(document.getElementById('account-form'))"))
    await native(cdp, "#library-overview")
    f.check("back_clears_new_file_and_preserves_B_D", await cdp.evaluate(
        "!document.getElementById('import-file').value") and await exact_draft(cdp, expected, base))
    await native(cdp, "#library-accounts")
    f.check("overview_Manage_accounts_one_visible_form", await cdp.evaluate(
        "window.__s03.visible(document.getElementById('account-form'))"
        "&&!window.__s03.visible(document.getElementById('import-form'))"))
    await credentials(cdp)
    from scripts.management_ux_stage03_review_browser import decision
    f.check("explicit_discard_confirmation_for_native_logout",
            await decision(cdp, "#logout", True))
    await cdp.settle("!busy")
    f.check("native_logout200_clears_password_draft_context", await cdp.evaluate(
        "window.__s03Trace.some(e=>e.path==='/api/logout'&&e.status===200)"
        "&&draft===null&&accountContext===null&&!document.getElementById('account-password').value"
        "&&!document.getElementById('account-username').value&&document.getElementById('workspace').hidden"))
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    await control.login(cdp, fixture)
    f.check("stored_accounts_untouched_no_restore_or_replay",
        config == fixture.state.config_path.read_bytes() and not fixture.saves and not fixture.requests
        and await cdp.evaluate("draft===null&&window.__s06.requests.length===0"
        "&&!window.__s03Trace.some(e=>e.path==='/api/profiles'&&e.method==='POST')"))


async def exercise(cdp, fixture, output):
    f = Facts()
    report = dict(case=CASE, core="e4039b50", evidence="1704a97b", facts=f.rows, status="INCOMPLETE")
    try:
        custody = json.loads((ROOT / "custody-before.json").read_text())
        report["served_before"] = await baseline.assets(cdp, custody["package_sha256"])
        await seams(cdp)
        if CASE == "cleanup":
            # The original strict visibility helper is not installed until
            # prepare below. Install that unchanged helper before native setup.
            from scripts.management_ux_stage03_review_browser import HELPERS
            await cdp.evaluate(HELPERS)
            await submit(cdp, 'button[data-control-service-id="browser-service"][data-control-action="start"]')
        if CASE in ("problem", "context"):
            # Reuse original prepare helpers but don't toggle the blocked saved
            # member off: restore using the native checkbox while it is selected
            # is impossible, so set up this one owned form explicitly.
            from scripts.management_ux_stage03_review_browser import HELPERS
            from scripts.management_ux_stage04_review_browser import UI
            revision = fixture.control.store.snapshot()["revision"]
            await cdp.evaluate("window.__s03DraftIdentity=" + json.dumps({"id": "browser-service", "revision": revision}))
            await cdp.evaluate(HELPERS)
            await cdp.evaluate(UI)
            await native(cdp, 'button[data-service-id="browser-service"]')
            base = await cdp.evaluate("JSON.parse(JSON.stringify(draft.base))")
            await baseline.fill(cdp, "#port", "8002")
            from scripts.management_ux_stage04_review_browser import value
            expected = await value(cdp)
            # preserved() uses exact_D hardcoded A/C. Use a read-only same B/D
            # comparison for this specifically blocked A/B cohort instead.
            global exact_draft
            async def exact_draft(c, exp, b):
                return (await value(c) == exp and await c.evaluate("JSON.parse(JSON.stringify(draft.base))") == b)
        else:
            expected, base = await prepare(cdp, fixture)
        await final_protocol(cdp, base)
        if CASE == "core":
            await core(cdp, fixture, expected, base, f)
        elif CASE == "rejects":
            await rejected(cdp, fixture, expected, base, f)
        elif CASE in ("import-refresh", "import-lost"):
            await import_fault(cdp, fixture, expected, base, f, lost=CASE == "import-lost")
        elif CASE == "account-lost":
            await account_lost(cdp, fixture, expected, base, f)
        elif CASE == "auth-import":
            await auth_import(cdp, fixture, expected, base, f)
        elif CASE == "problem":
            await problem(cdp, fixture, expected, base, f)
        elif CASE == "exits":
            await exits(cdp, fixture, expected, base, f)
        elif CASE == "context":
            await context(cdp, fixture, expected, base, f)
        elif CASE == "cleanup":
            await cleanup(cdp, fixture, expected, base, f)
        elif CASE == "overview-logout":
            await overview_logout(cdp, fixture, expected, base, f)
        else:
            raise ValueError("unknown_case")
        f.check("no_storage_URL_string_console_leak", await cdp.evaluate("!window.__s03.leakage()"))
        logs = output / "private-logs"
        f.check("no_synthetic_password_in_own_logs",
            all(SECRET.encode() not in p.read_bytes() for p in logs.glob("*.log")))
        report["served_after"] = await baseline.assets(cdp, custody["package_sha256"])
        report["status"] = "PASS" if f.rows and all(v["status"] == "PASS" for v in f.rows.values()) else "FAIL"
        return {"independent_" + CASE: report["status"] == "PASS"}, []
    except Exception as error:
        import traceback
        report["exception_type"] = type(error).__name__
        report["exception_frames"] = [dict(file=Path(frame.filename).name, line=frame.lineno)
                                      for frame in traceback.extract_tb(error.__traceback__)]
        f.not_run("remaining_case_completion")
        report["status"] = "INCOMPLETE"
        raise
    finally:
        (output / "observations.json").write_text(json.dumps(report, indent=2) + "\n")


def main():
    global CASE
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True, choices=["core", "rejects", "import-refresh", "import-lost",
                                                       "account-lost", "auth-import", "problem", "exits", "context", "cleanup", "overview-logout"])
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--run-id", default="")
    args = parser.parse_args()
    CASE = args.case
    index = ROOT / (CASE + ("-" + args.run_id if args.run_id else "") + "-output.txt")
    assert not index.exists(), "fresh_case_required"
    temp = ROOT / "runs" / CASE
    temp.mkdir(parents=True, exist_ok=True)
    runner.TEMP = control.TEMP = temp
    try:
        output = asyncio.run(runner.run(args, fixture_class=Fixture, exercise_case=exercise))
    except Exception as error:
        # Preserve original failure observations without secret-bearing CDP
        # exception text or raw host/application logs in publishable output.
        print("INCOMPLETE:" + type(error).__name__)
        sys.exit(2)
    index.write_text(str(output))
    report = json.loads((output / "observations.json").read_text())
    print(CASE + ":" + report["status"] + ":" + str(output))
    sys.exit(0 if report["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
