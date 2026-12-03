"""Two bounded Stage06 A0 tasks on the qualified installed Stage05 runner."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "qualified"))
from scripts import management_control_browser as control
from scripts import management_diagnostics_browser as runner
from scripts.management_ux_stage05_review_browser import (
    ReviewFixture, prepare, preserved, final_protocol, protocol_ok, trace,
)

sha = lambda raw: hashlib.sha256(raw).hexdigest()


async def visible(cdp, selector):
    return await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
      return window.__s03.visible(e)&&!e.disabled&&!e.closest('fieldset:disabled');}})()""")


async def native(cdp, selector):
    # Stricter than the legacy click helper: exclude closed details, inert and
    # disabled fieldsets before using the original native-control helper.
    assert await visible(cdp, selector), "native_control_not_actionable"
    await control.click(cdp, selector)


async def fill(cdp, selector, text):
    assert await visible(cdp, selector), "input_not_actionable"
    await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
      e.focus();e.value={json.dumps(text)};e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()""")


async def assets(cdp, expected):
    observed = await cdp.evaluate("""(async()=>{
      const out={};
      for(const path of ['/','/app.js','/style.css','/components.css','/tokens.css','/nexus-mark.svg','/icons.svg']){
        const r=await fetch(path);if(!r.ok)throw Error('asset_fetch_failed');
        const b=await r.arrayBuffer();
        out[path]=[...new Uint8Array(await crypto.subtle.digest('SHA-256',b))]
          .map(x=>x.toString(16).padStart(2,'0')).join('');
      }return out;
    })()""")
    for path, digest in observed.items():
        name = "index.html" if path == "/" else path[1:]
        assert digest == expected["nexus/management/static/" + name], "served_asset_mismatch"
    return observed


async def exercise(cdp, fixture, output):
    facts = {}
    report = dict(
        cohort="a2bf7131/candidate5-installed only; not Stage06 candidate",
        tasks=facts,
        not_run=["duplicate/invalid/blocked import", "lost response/confirmed refresh failure",
                 "auth401/cleanup retained Stop", "blocked or empty selector contextual entry",
                 "Stage06 candidate", "batch/archive/schema/labels", "live verification"],
    )
    try:
        custody = json.loads((ROOT / "custody-before.json").read_text())
        report["served_before"] = await assets(cdp, custody["package_sha256"])
        expected, base = await prepare(cdp, fixture)
        await final_protocol(cdp, base)
        before = fixture.state.config_path.read_bytes()
        facts["single_import_return"] = imp = {}
        await native(cdp, "#editor-import")
        imp["actual_editor_import_entry"] = await cdp.evaluate("""controlView==='library'
          &&window.__s03.visible(document.getElementById('import-file'))
          &&document.activeElement.id==='import-region'""")
        imp["original_B_D_incarnation_preserved_on_entry"] = await preserved(cdp, expected, base)
        # A file input assignment, not an OS picker or real profile. This is one
        # synthetic file, using the original UI's file.arrayBuffer path.
        await fill(cdp, "#import-region", "UK")
        await cdp.evaluate("""(()=>{
          const transfer=new DataTransfer();
          transfer.items.add(new File(['client\\ndev tun\\nproto udp\\nremote synthetic.invalid 1194\\n'
            +'<ca>\\nSYNTHETIC CA\\n</ca>\\nauth-user-pass\\n'],'s06-one.ovpn',{type:'text/plain'}));
          const e=document.getElementById('import-file');e.files=transfer.files;
          e.dispatchEvent(new Event('change',{bubbles:true}));
        })()""")
        await native(cdp, "#import-managed-account")
        await native(cdp, "#import-submit")
        await cdp.settle("!busy")
        profile = fixture.state.profiles_path / "UK/s06-one.ovpn"
        imp["one_real_POST_accepted_persisted"] = profile.is_file() and await cdp.evaluate(
            "window.__s03Trace.filter(e=>e.path==='/api/profiles'&&e.method==='POST').length===1"
            "&&window.__s03Trace.some(e=>e.path==='/api/profiles'&&e.method==='POST'&&e.status===201)")
        imp["accepted_account_required_not_live"] = await cdp.evaluate("""(()=>{
          const e=document.getElementById('import-result');return window.__s03.visible(e)
            &&/imported.*account setup required/i.test(e.textContent)
            &&/no account was assigned/i.test(e.textContent)&&/unverified/i.test(e.textContent);
        })()""")
        imp["no_autoselect_no_service_or_account_write"] = (
            await preserved(cdp, expected, base) and fixture.state.config_path.read_bytes() == before
            and not fixture.saves and not fixture.requests
            and await cdp.evaluate("window.__s03Trace.every(e=>e.path!=='/api/accounts'||e.method==='GET')"))
        # Observe actual baseline task affordance: instructions require manual
        # checkbox lookup rather than inventing a new contextual target control.
        imp["manual_account_target_choice_required"] = await cdp.evaluate("""(()=>{
          const e=document.querySelector('#account-endpoints input[data-endpoint-id="UK:s06-one"]');
          return window.__s03.visible(e)&&!e.checked&&accountSelected.size===0
            &&document.getElementById('account-save').disabled;
        })()""")
        await native(cdp, "#return-to-selection")
        imp["exact_return_with_visible_search_focus"] = (
            await preserved(cdp, expected, base) and await cdp.evaluate(
                "controlView==='editor'&&window.__s03.editorFocus()&&document.activeElement.id==='endpoint-search'"))
        facts["explicit_account_return_review"] = acc = {}
        await native(cdp, "#editor-library")
        acc["actual_library_entry_and_draft"] = await preserved(cdp, expected, base)
        prior = json.loads(fixture.state.config_path.read_bytes())
        old_revision = fixture.control.store.snapshot()["revision"]
        old_incarnation = base["incarnation"]
        # Allowlisted trace: never record username/password, raw body/config or
        # encrypted envelope. Retain exact synthetic endpoint IDs and CAS only.
        await cdp.evaluate("""(()=>{
          window.__s06AccountWrites=[];const original=window.fetch;
          window.fetch=(url,options={})=>{
            if(url==='/api/accounts'&&options.method==='PUT'){
              const b=JSON.parse(options.body);
              window.__s06AccountWrites.push({ids:b.endpoint_ids,revision:b.expected_revision,
                keys:Object.keys(b).sort(),both_fields_present:!!b.username&&!!b.password});
            }return original(url,options);
          };
        })()""")
        await native(cdp, '#account-endpoints input[data-endpoint-id="UK:s06-one"]')
        await fill(cdp, "#account-username", "synthetic-reviewer")
        await fill(cdp, "#account-password", "stage03-secret-only")
        await native(cdp, "#account-save")
        await cdp.settle("!busy")
        after = json.loads(fixture.state.config_path.read_bytes())
        writes = await cdp.evaluate("window.__s06AccountWrites")
        acc["one_exact_canonical_target_request"] = (
            writes == [dict(ids=["UK:s06-one"], revision=old_revision,
                            keys=["endpoint_ids", "expected_revision", "password", "username"],
                            both_fields_present=True)]
            and await cdp.evaluate("window.__s03Trace.filter(e=>e.path==='/api/accounts'&&e.method==='PUT').length===1"
                                  "&&window.__s03Trace.some(e=>e.path==='/api/accounts'&&e.method==='PUT'&&e.status===200)"))
        entries = after["credentials"]["entries"]
        prior_peer = next(e for e in prior["credentials"]["entries"] if e["endpoint"] == "DE:d")
        acc["encrypted_exact_target_unrelated_envelope_preserved"] = (
            sorted(e["endpoint"] for e in entries) == ["DE:d", "UK:s06-one"]
            and next(e for e in entries if e["endpoint"] == "DE:d") == prior_peer
            and b"stage03-secret-only" not in fixture.state.config_path.read_bytes()
            and before != fixture.state.config_path.read_bytes())
        acc["account_save_no_service_membership_or_incarnation_change"] = (
            prior["services"] == after["services"] and prior["port_map"] == after["port_map"]
            and prior["reviewer_opaque"] == after["reviewer_opaque"]
            and not fixture.saves and not fixture.requests
            and await preserved(cdp, expected, base))
        acc["password_cleared_after_save_and_no_storage_URL_console_leak"] = await cdp.evaluate(
            "!document.getElementById('account-password').value"
            "&&!document.getElementById('account-username').value&&!window.__s03.leakage()")
        acc["saved_not_live_truth"] = await cdp.evaluate("""(()=>{
          const e=document.getElementById('account-result');return window.__s03.visible(e)
            &&/desired accounts saved/i.test(e.textContent)&&/not.*verified/i.test(e.textContent);
        })()""")
        new_revision = fixture.control.store.snapshot()["revision"]
        acc["known_revision_change_from_canonical_AccountStore"] = new_revision != old_revision
        await native(cdp, "#library-close")
        acc["exact_return_focus_and_B_D_not_hidden_CAS_adoption"] = (
            await preserved(cdp, expected, base) and await cdp.evaluate(
                "window.__s03.editorFocus()&&document.activeElement.id==='editor-library'"
                "&&document.getElementById('save').disabled&&draft.accepted===undefined"))
        # Verify the original a2 explicit review is actually usable after an
        # account-only revision. No private draft mutation or service save.
        acc["review_entry_visible_actionable"] = await visible(cdp, "#review-updated")
        if acc["review_entry_visible_actionable"]:
            await native(cdp, "#review-updated")
            acc["actual_explicit_review_visible"] = await visible(cdp, "#conflict-accept")
            acc["review_does_not_save_or_replace_B"] = await preserved(cdp, expected, base) and not fixture.saves
            if await visible(cdp, "#conflict-accept"):
                await native(cdp, "#conflict-accept")
                accepted = dict(expected, revision=new_revision)
                acc["explicit_accept_only_new_CAS_original_B_incarnation"] = (
                    await preserved(cdp, accepted, base)
                    and await cdp.evaluate("draft.accepted.revision") == new_revision
                    and base["incarnation"] == old_incarnation and not fixture.saves
                    and await visible(cdp, "#save"))
        # Distinguish leaving the library from a new account-task Cancel
        # capability. Record actual input custody, not an inferred leak.
        await native(cdp, "#editor-library")
        await fill(cdp, "#account-password", "stage03-secret-only")
        await native(cdp, "#library-close")
        acc["password_cleared_on_library_close"] = await cdp.evaluate(
            "!document.getElementById('account-password').value")
        acc["hidden_account_input_rejects_focus"] = await cdp.evaluate("""(()=>{
          const previous=document.activeElement,e=document.getElementById('account-password');
          e.focus();const rejected=document.activeElement!==e;previous.focus();return rejected;
        })()""")
        # Do not leave even synthetic secret inputs in a later fixture operation.
        await native(cdp, "#editor-library")
        await fill(cdp, "#account-password", "")
        await native(cdp, "#library-close")
        acc["no_repeat_no_service_save_no_runtime_action"] = (
            len(await trace(cdp)) == len(fixture.saves) == 0 and not fixture.requests
            and await cdp.evaluate("window.__s06AccountWrites.length===1&&!window.__s03.leakage()"))
        acc["canonical_protocol_retained"] = await protocol_ok(cdp)
        report["served_after"] = await assets(cdp, custody["package_sha256"])
        report["status"] = "BASELINE_CAPACITY_OBSERVED_NOT_STAGE06_ACCEPTANCE"
        report["all_boolean_facts_observed"] = all(type(v) is bool for f in facts.values() for v in f.values())
        assert report["all_boolean_facts_observed"]
        return {"two_baseline_tasks_completed": True}, []
    finally:
        # A failed assertion/fixture is preserved too; never emit raw config,
        # account envelopes, auth capabilities, CDP bodies or private logs.
        (output / "capacity.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    args = parser.parse_args()
    assert not (ROOT / "baseline-output.txt").exists(), "fresh_execution_required"
    before = json.loads((ROOT / "custody-before.json").read_text())
    source = Path("G:/NexusQualification/ux-stage05-runtime/candidate5-source")
    for name, digest in before["package_sha256"].items():
        assert sha((source / "src" / name).read_bytes()) == sha((source / name).read_bytes()) == digest
        assert sha((args.installed / name).read_bytes()) == digest
    # Same qualified runner, guard, Fixture and Chrome launch; relocate its TEMP
    # constant only, so every newly written fixture/profile/log is reviewer-owned.
    temp = ROOT / "runs"
    temp.mkdir(exist_ok=True)
    runner.TEMP = control.TEMP = temp
    output = asyncio.run(runner.run(args, fixture_class=ReviewFixture, exercise_case=exercise))
    (ROOT / "baseline-output.txt").write_text(str(output), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
