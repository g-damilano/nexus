"""Independent installed primary mixed import, account context and return.

Reuse the existing guarded Chrome/CDP/local server. No session/auth probes.
"""
import argparse
import asyncio
import base64
import hashlib
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "raw"))
from scripts.management_control_browser import Fixture
from scripts.management_diagnostics_browser import run
from evaluator import CANARY, evaluate

PROFILE = ("client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
           "<ca>\nREVIEW CA\n</ca>\n<cert>\nREVIEW CERT\n</cert>\n"
           "<key>\n" + CANARY + "\n</key>\n")
ROWS = [
    ("same.ovpn", "North", PROFILE + "auth-user-pass\n", True),
    ("same.ovpn", "South", PROFILE, False),
    ("alpha.ovpn", "east", PROFILE + "# do not overwrite\n", False),
    ("blocked.ovpn", "West", PROFILE + "up synthetic-never-run\n", False),
    ("unsupported.ovpn", "West", PROFILE + "review-unknown yes\n", False)]
OUTCOMES = ["accepted", "accepted", "duplicate_existing", "blocked", "unsupported"]


class ObservedFixture(Fixture):
    def __init__(self, directory):
        assert not (ROOT / "s-primary").exists()
        super().__init__(ROOT / "s-primary")
        self.http, self.imports = [], []

    @asynccontextmanager
    async def server(self, guard):
        from aiohttp import web
        from nexus.management import server, profile_library
        self.guard = guard
        original_app, original_import = server.create_app, profile_library.ProfileLibrary.import_profile

        def observed_import(lib, region, filename, content, expected_sha256=None):
            self.imports.append({"region": region, "filename": filename,
                "create_only": expected_sha256 is None,
                "content_matches": any((filename, region, content) == (n, r, c.encode())
                                       for n, r, c, _ in ROWS)})
            return original_import(lib, region, filename, content, expected_sha256)

        def observed_app(*args, **kwargs):
            app = original_app(*args, **kwargs)
            @web.middleware
            async def observer(request, handler):
                entry = {"method": request.method, "path": request.path}
                # No request body pre-read; preserve actual protection/body order.
                if request.path != "/api/login":
                    self.http.append(entry)
                response = await handler(request)
                entry["status"] = response.status
                if request.path == "/api/profiles/batch" and response.status == 200:
                    body = json.loads(response.text)
                    entry["outcomes"] = [r["outcome"] for r in body["results"]]
                    entry["reasons"] = [r["reasons"] for r in body["results"]]
                    entry["ledger"] = body  # Fixed backend safe projection only.
                return response
            app.middlewares.insert(0, observer)
            return app

        with patch.object(server, "create_app", observed_app), patch.object(
                profile_library.ProfileLibrary, "import_profile", observed_import):
            async with super().server(guard):
                yield self


async def exercise(cdp, fixture, output):
    facts = {}
    assets_pre = {}
    phase = "initialize-observer"
    expected_files = [{"filename": n, "region": r, "managed": m} for n, r, _, m in ROWS]
    before = {p: p.read_bytes() for p in (
        fixture.state.config_path, fixture.state.identity_path, fixture.state.key_path,
        fixture.state.profiles_path / "east/alpha.ovpn")}
    start_imports = len(fixture.imports)

    async def save():
        safe = {"phase": phase, "facts": facts, "http": fixture.http,
            "canonical_imports": fixture.imports, "guard_events_observed": fixture.guard.events,
            "blocked_page_requests_observed": cdp.blocked, "served_pre": assets_pre,
            "scope": "Real installed app/local HTTP; synthetic own files; no OS picker/zoom/wire-loss claim"}
        (output / "independent-progress.json").write_text(json.dumps(safe, indent=2)+"\n")

    async def require(name, value):
        facts[name] = value is True
        await save()
        if value is not True:
            raise AssertionError(name)

    async def key(selector):
        await cdp.evaluate("""(()=>{const e=document.querySelector("""+json.dumps(selector)+""");
          if(!e||e.disabled||!e.checkVisibility())throw Error('Visible action unavailable');
          e.scrollIntoView({block:'center'});e.focus();})()""")
        await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13, text="\r")
        await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                       windowsVirtualKeyCode=13)
        await cdp.settle("!busy")

    async def fill(identity, value):
        await cdp.evaluate("""(()=>{const e=document.getElementById("""+json.dumps(identity)+""");
          e.value="""+json.dumps(value)+""";e.dispatchEvent(new Event('input',{bubbles:true}));})()""")

    async def assets():
        import aiohttp
        result = {}
        static = ROOT / "installed/nexus/management/static"
        async with aiohttp.ClientSession(trust_env=False) as http:
            for p in sorted(static.iterdir()):
                if p.is_file():
                    async with http.get(fixture.base + ("/" if p.name=="index.html" else "/"+p.name)) as resp:
                        data = await resp.read()
                        assert resp.status==200 and data==p.read_bytes()
                        result[p.name]=hashlib.sha256(data).hexdigest()
        assert len(result)==7
        return result

    try:
        assets_pre = await assets()
        await cdp.evaluate("""window.__irCalls=[];const irFetch=window.fetch;
          window.fetch=async(url,options)=>{
            const row={path:String(url),method:options?.method||'GET'};window.__irCalls.push(row);
            if(options?.body&&['/api/profiles/batch','/api/profiles'].includes(url)){
              const b=JSON.parse(options.body);row.envelope=Object.keys(b).sort();
              row.files=(b.files||[b]).map(f=>({filename:f.filename,region:f.region,
                managed:f.credential_mode==='managed',fields:Object.keys(f).sort()}));
            }
            const response=await irFetch(url,options);row.status=response.status;return response;
          };""")
        # Health anchor is real read-only HTTP, with middleware attached before task.
        await cdp.evaluate("fetch('/api/inventory',{headers:{'X-Nexus-Session':session}}).then(r=>r.status)")
        await require("observer_real_inventory_health", any(
            r.get("path")=="/api/inventory" and r.get("status")==200 for r in fixture.http))
        phase = "dirty-editor-and-open-import"
        await key('button[data-service-id="browser-service"]')
        await fill("port","19091")
        await cdp.evaluate("""window.__irDraft=draft;window.__irBase=draft.base;
          window.__irDraftBefore=JSON.stringify({id:draft.values.service_id,port:document.getElementById('port').value,
            selected:[...draft.selected],dirty:draft.dirty,revision:draft.revision,
            search:document.getElementById('endpoint-search').value});""")
        same = """draft===window.__irDraft&&draft.base===window.__irBase&&JSON.stringify({
          id:draft.values.service_id,port:document.getElementById('port').value,
          selected:[...draft.selected],dirty:draft.dirty,revision:draft.revision,
          search:document.getElementById('endpoint-search').value})===window.__irDraftBefore"""
        await key("#editor-import")
        await key("#import-batch-mode")
        await require("navigation_zero_mutation", not any(r["method"]!="GET" for r in fixture.http))
        await require("explicit_multiple_files_focus_and_no_directory", await cdp.evaluate("""
          document.activeElement===document.getElementById('batch-files')
          &&document.getElementById('batch-files').multiple
          &&!document.getElementById('batch-files').hasAttribute('webkitdirectory')"""))
        payload = [{"name":n,"content":c} for n,_,c,_ in ROWS]
        await cdp.evaluate("""(()=>{const t=new DataTransfer();for(const f of """+json.dumps(payload)+""")
          t.items.add(new File([f.content],f.name,{type:'text/plain'}));
          const e=document.getElementById('batch-files');e.files=t.files;
          e.dispatchEvent(new Event('change',{bubbles:true}));})()""")
        await require("locations_blank_managed_unchecked", await cdp.evaluate("""
          [...document.querySelectorAll('#batch-review input[id^=batch-region]')].every(e=>e.value==='')
          &&[...document.querySelectorAll('#batch-review input[type=checkbox]')].every(e=>!e.checked)"""))
        for i, (_, region, _, managed) in enumerate(ROWS):
            await fill(f"batch-region-{i}",region)
            if managed:
                await cdp.evaluate(f"document.getElementById('batch-managed-{i}').click()")
        phase = "primary-mixed-submit"
        await key("#batch-submit")
        await cdp.settle("!busy&&document.querySelectorAll('#batch-results [data-outcome]').length===5")
        shown = await cdp.evaluate("[...document.querySelectorAll('#batch-results [data-outcome]')].map(e=>e.dataset.outcome)")
        await require("five_ordered_actual_safe_results", shown==OUTCOMES)
        await require("one_actual_canonical_batch_POST", [
            r["method"]+" "+r["path"] for r in fixture.http if r["method"]!="GET"]==["POST /api/profiles/batch"])
        await require("actual_handler_matches_display", [
            r["outcomes"] for r in fixture.http if r["path"]=="/api/profiles/batch"]==[OUTCOMES])
        browser_calls = await cdp.evaluate("window.__irCalls.filter(r=>r.method!=='GET')")
        submitted = [{k:f[k] for k in ("filename","region","managed")} for f in browser_calls[0]["files"]]
        await require("exact_reviewed_order_location_managed_payload", submitted==expected_files
                      and browser_calls[0]["envelope"]==["files"])
        await require("canonical_order_create_only_content", fixture.imports[start_imports:]==[
            {"region":r,"filename":n,"create_only":True,"content_matches":True} for n,r,_,_ in ROWS])
        await require("accepted_bytes_exact_and_no_extra_publications", {
            p.relative_to(fixture.state.profiles_path).as_posix():p.read_bytes()
            for p in fixture.state.profiles_path.rglob("*.ovpn")}=={
                "east/alpha.ovpn":before[fixture.state.profiles_path/"east/alpha.ovpn"],
                "North/same.ovpn":ROWS[0][2].encode(),"South/same.ovpn":PROFILE.encode()})
        await require("protected_configuration_identity_key_exact", all(p.read_bytes()==b for p,b in before.items()))
        await require("draft_and_members_exact_after_import", await cdp.evaluate(same))
        await require("no_account_or_runtime_action", not fixture.requests and not fixture.adapter.calls)
        sink = await cdp.evaluate("""JSON.stringify({text:document.body.textContent,html:document.body.innerHTML,
          local:{...localStorage},storage:{...sessionStorage},url:location.href})""")
        await require("raw_profile_secret_absent_public_sinks", CANARY not in sink)
        phase = "managed-account-review-and-return"
        await require("one_exact_managed_account_action", await cdp.evaluate("""
          document.querySelectorAll('[data-batch-account]').length===1
          &&document.querySelector('[data-batch-account]').dataset.batchAccount==='North:same'"""))
        await key('[data-batch-account="North:same"]')
        await require("account_exact_context_not_implicit_assignment", await cdp.evaluate(same+"""
          &&accountContext.endpoint_id==='North:same'&&accountSelected.size===0
          &&document.getElementById('account-save').disabled"""))
        await key("#account-use-context")
        await require("account_one_endpoint_explicit_review", await cdp.evaluate("JSON.stringify([...accountSelected])==='[\"North:same\"]'"))
        await fill("account-username","synthetic-review-user")
        await fill("account-password","synthetic-review-password")
        await key("#library-close")
        await require("ordinary_leave_clears_raw_files_and_credentials", await cdp.evaluate("""
          !batchFiles.length&&!document.getElementById('batch-files').files.length
          &&!document.getElementById('account-username').value&&!document.getElementById('account-password').value"""))
        await require("draft_and_Import_origin_focus_return", await cdp.evaluate(same+"""
          &&document.activeElement===document.getElementById('editor-import')"""))
        await key("#editor-import")
        await key("#import-batch-mode")
        # Frozen U07: clear secrets without silently losing necessary safe outcome history.
        await require("U07_safe_per_file_outcomes_retained_after_account_context_return",
            await cdp.evaluate("[...document.querySelectorAll('#batch-results [data-outcome]')].map(e=>e.dataset.outcome)")==OUTCOMES)
        phase = "primary-final-evaluator"
        evaluate({"observer_attached_before_task":True,"observer_health":["GET /api/inventory"],
            "shown_outcomes":shown,"files":submitted,"mutations":["POST /api/profiles/batch"],
            "members":await cdp.evaluate("[...draft.selected]"),"account_assignments":[],
            "retry_targets":[],"claims":[],"public_sinks":sink,"ledger_valid":True,
            "accepted_retained":True,"navigation_writes":0,"file_refs_cleared":True,
            "draft_exact":await cdp.evaluate(same)},
            {"shown_outcomes":OUTCOMES,"files":expected_files,"mutations":["POST /api/profiles/batch"],
             "members":["east:alpha"],"retry_targets":[]})
        assets_post = await assets()
        await require("served7_post_exact",assets_post==assets_pre)
        (output/"served-post.json").write_text(json.dumps(assets_post,indent=2)+"\n")
        return facts, []
    except Exception as error:
        await save()
        try:
            screen = await cdp.call("Page.captureScreenshot",format="png",captureBeyondViewport=True)
            (output/"failure-frame.png").write_bytes(base64.b64decode(screen["data"]))
            frame = await cdp.evaluate("""({text:document.getElementById('library-tasks').textContent,
              focus:document.activeElement.id,rows:[...document.querySelectorAll('#batch-results [data-outcome]')].map(e=>e.dataset.outcome),
              files:batchFiles.length,attempts:batchAttempts.length,calls:window.__irCalls,
              heading:document.getElementById('library-task-title').textContent,
              pageErrors:window.__diagnosticErrors})""")
            assert CANARY not in json.dumps(frame)
            (output/"failure-frame.json").write_text(json.dumps(frame,indent=2)+"\n")
        finally:
            (output/"first-failure.json").write_text(json.dumps({
                "phase":phase,"error_type":type(error).__name__,"reason":str(error),
                "served_post":"NOT_OBTAINED","guard_final_scope":"observed at failure, not full completed runner"},
                indent=2)+"\n")
        raise


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--installed",required=True,type=Path)
    parser.add_argument("--browser",required=True,type=Path)
    args=parser.parse_args()
    print(asyncio.run(run(args,fixture_class=ObservedFixture,exercise_case=exercise)))
