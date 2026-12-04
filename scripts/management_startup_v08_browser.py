"""Three bounded startup races using the unchanged independent fixture/adapter.

The original R1 sampler is executed separately first, without modification.
This driver holds real completed HTTP responses; no fake auth/projections.
"""
import argparse
import asyncio
from hashlib import sha256
import importlib.util
import json
from pathlib import Path


async def main(args):
    packet = args.packet.resolve()
    path = packet / "sampler-v2.py"
    assert sha256(path.read_bytes()).hexdigest() == "98d676d49254f8de5eb5ace4ca9be57b98612fa532bb1f17516c79139f2d1939"
    spec = importlib.util.spec_from_file_location("original_independent_sampler_v2", path)
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)

    async def exercise(cdp, fixture, output):
        facts, trace = {}, []
        before_assets = await original.assets(cdp, fixture)
        fixture.qualified = False  # Original trusted fixture proof absence, not auth.
        held_status = 401 if args.case == "late401" else -1
        hold_projection = args.case == "refresh-await"
        source = """(()=>{
          const real=window.fetch;window.__v08Calls=[];window.__v08Held=false;
          let sessionHold=STATUS,projectionHold=PROJECTION;
          window.fetch=async(path,options={})=>{
            const row={path:String(path),method:options.method||'GET'};window.__v08Calls.push(row);
            const r=await real(path,options);row.status=r.status;
            if((path==='/api/session'&&r.status===sessionHold)
              ||(path==='/api/configuration'&&r.status===200&&projectionHold)){
              sessionHold=-1;projectionHold=false;window.__v08Held=true;window.__v08HeldStatus=r.status;
              await new Promise(resolve=>window.__v08Release=resolve);
            }
            return r;
          };
        })()""".replace("STATUS", str(held_status)).replace("PROJECTION", str(hold_projection).lower())
        await cdp.call("Page.addScriptToEvaluateOnNewDocument", source=source)

        async def native(selector):
            await original.native(cdp, selector, trace)
            await cdp.settle("!busy")
        async def valid_backend():
            return await cdp.evaluate("""(async()=>{const p=await api('/api/session');
              return p.authenticated===true;})()""")
        async def expire_backend():
            assert await cdp.evaluate("""(async()=>{
              const r=await fetch('/api/logout',{method:'POST',headers:{
                'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},body:'{}'});
              return r.status===200;})()""")
        async def reissue_and_login():
            from nexus.management.bootstrap import prepare_state
            protected = {p:p.read_bytes() for p in (fixture.state.config_path,
                         fixture.state.key_path,fixture.state.identity_path)}
            prepare_state(fixture.state.directory)
            await original.controls.login(cdp, fixture)
            await cdp.settle("controlFresh&&!busy&&!managementEvents.pending")
            assert all(p.read_bytes()==raw for p,raw in protected.items())
        async def native_plan():
            start = len(fixture.requests)
            await native('button[data-control-action="start"]')
            rows = fixture.requests[start:]
            return [r["status"] for r in rows] == [200] and not fixture.actions()

        try:
            if args.case == "current":
                await cdp.call("Page.reload")
                await cdp.settle("window.__v08Calls?.some(r=>r.path==='/api/session'&&r.status===200)&&!document.getElementById('workspace').hidden&&controlFresh&&!busy")
                facts["current_real_A200_restores_usable_workspace_and_plan"] = await valid_backend() and await native_plan()
                await expire_backend()
                await cdp.call("Page.reload")
                await cdp.settle("window.__v08Calls?.some(r=>r.path==='/api/session'&&r.status===401)&&session===''&&!document.getElementById('login').hidden")
                facts["current_real_A401_clears_auth_and_blocks_workspace_without_replay"] = await cdp.evaluate("""csrf===''
                  &&document.getElementById('workspace').hidden&&draft===null&&managementEvents.page===null
                  &&managementEvents.timer===null&&!sessionStorage.getItem('nexus.management.session')
                  &&document.getElementById('message').textContent.includes('authorization ended')""") and not fixture.actions()
            elif args.case == "late401":
                await expire_backend()
                await cdp.call("Page.reload")
                await cdp.settle("!!window.__v08Release&&window.__v08HeldStatus===401")
                await reissue_and_login()
                b_csrf = await cdp.evaluate("csrf")
                b_message = await cdp.evaluate("document.getElementById('message').textContent")
                assert await valid_backend()
                await cdp.evaluate("window.__v08Release();window.__v08Release=null")
                await asyncio.sleep(.15)
                facts["late_real_startup_A401_does_not_revoke_B_or_replace_B_message"] = (
                    await cdp.evaluate("csrf") == b_csrf
                    and await cdp.evaluate("document.getElementById('message').textContent") == b_message
                    and await valid_backend())
                facts["late_error_B_native_plan_valid_without_action"] = await native_plan()
            else:
                await cdp.call("Page.reload")
                await cdp.settle("!!window.__v08Release&&window.__v08HeldStatus===200")
                assert await cdp.evaluate("!document.getElementById('workspace').hidden")
                await expire_backend()
                # Existing native current-A401 signout, not private auth assignment.
                await native("#logout")
                await cdp.settle("session===''&&!busy")
                await reissue_and_login()
                await native('button[data-service-id="browser-service"]')
                await original.fill(cdp, "#port", "19123")
                await native("#save")
                await cdp.settle("draft===null&&!busy&&controlFresh")
                saved = fixture.state.config_path.read_bytes()
                await native('button[data-service-id="browser-service"]')
                await original.fill(cdp, "#port", "19124")
                await native("#editor-back")
                await cdp.evaluate("""window.__v08BRefs={snapshot,controlProjection,statusProjection,
                  accountProjection,endpoints,draft,base:draft.base,message:document.getElementById('message').textContent};""")
                b_csrf = await cdp.evaluate("csrf")
                await cdp.evaluate("window.__v08Release();window.__v08Release=null")
                await asyncio.sleep(.15)
                facts["startup_projection_await_cannot_replace_B_config_control_status_or_draft"] = await cdp.evaluate("""(()=>{
                  const r=window.__v08BRefs;
                  return snapshot===r.snapshot&&controlProjection===r.controlProjection&&statusProjection===r.statusProjection
                    &&accountProjection===r.accountProjection&&endpoints===r.endpoints
                    &&draft===r.draft&&draft.base===r.base&&draft.values.port==='19124'
                    &&!draft.stale&&!draft.targetLost&&document.getElementById('message').textContent===r.message;
                })()""") and await cdp.evaluate("csrf") == b_csrf
                calls = await cdp.evaluate("window.__v08Calls.filter(r=>r.path==='/api/services'&&r.method==='PUT').map(r=>r.status)")
                facts["one_explicit_B_save_no_replay_or_config_change_after_old_projection"] = calls == [200] and fixture.state.config_path.read_bytes() == saved
                facts["B_current_CAS_draft_and_native_control_plan_remain_valid"] = await valid_backend() and await native_plan()
            facts["no_runtime_action_and_all_seven_served_assets_unchanged"] = not fixture.adapter.calls and not fixture.actions() and await original.assets(cdp, fixture) == before_assets
            assert facts and all(value is True for value in facts.values())
            return facts, []
        finally:
            (output / "startup-v08-facts.json").write_text(json.dumps(
                {"case":args.case,"facts":facts,"scope":"Actual same-server startup races, held real responses only",
                 "no_private_auth_generation_projection_assignment":True},indent=2),encoding="utf-8")

    return await original.run(args,fixture_class=original.EventFixture,exercise_case=exercise)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet",type=Path,required=True)
    parser.add_argument("--installed",type=Path,required=True)
    parser.add_argument("--browser",type=Path,required=True)
    parser.add_argument("--case",choices=("current","late401","refresh-await"),required=True)
    print(asyncio.run(main(parser.parse_args())))
