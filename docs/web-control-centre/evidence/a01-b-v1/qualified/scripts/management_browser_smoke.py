"""Isolated Chromium/CDP render probe; synthetic local management instances only."""
import argparse
import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil
import tempfile
from urllib.parse import urlsplit

import aiohttp

TEMP = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "Temp/opencode"
VIEWPORTS = ((360, 800), (768, 1024), (1440, 900))
STATES = {"control": "control-tab", "status": "status-tab", "editor": "add-service",
          "advanced": "advanced", "import": "import-toggle"}
PANELS = {"control": "control", "status": "status", "editor": "editor",
          "advanced": "advanced-panel", "import": "import-form"}
PHASE = "initialization"
LAYOUT = """JSON.stringify((()=>{
 const visible=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'};
 const controls=[...document.querySelectorAll('button,input,select,textarea,a[href],[role=button],summary')].filter(visible).map(e=>{
 const r=e.getBoundingClientRect();const label=e.labels&&[...e.labels].map(x=>x.textContent).join(' ');
 const rawTarget44=r.width>=44&&r.height>=44;
 const labelTarget=['checkbox','radio'].includes(e.type)&&e.labels&&[...e.labels].filter(visible).map(x=>x.getBoundingClientRect()).find(x=>x.width>=44&&x.height>=44);
 return {tag:e.tagName,id:e.id,disabled:e.disabled===true,width:r.width,height:r.height,
 name:e.getAttribute('aria-label')||[...(e.getAttribute('aria-labelledby')||'').split(' ')].map(id=>document.getElementById(id)?.textContent||'').join(' ').trim()||label||e.textContent.trim()||e.getAttribute('title')||'',
 rawTarget44,target44:rawTarget44||!!labelTarget,targetBasis:rawTarget44?'element':labelTarget?'associated-label':'element',
 labelTarget:labelTarget?{width:labelTarget.width,height:labelTarget.height}:null};});
 return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,
 pageOverflow:document.documentElement.scrollWidth>innerWidth+1,
 reducedMotion:matchMedia('(prefers-reduced-motion: reduce)').matches,controls};
})())"""


def origin(url):
    parts = urlsplit(url)
    if (parts.scheme != "http" or parts.hostname not in {"127.0.0.1", "[::1]", "::1"}
            or parts.username or parts.password or parts.path not in {"", "/"}
            or parts.query or parts.fragment or not parts.port):
        raise ValueError("Supply an explicit numeric loopback HTTP origin and port.")
    return f"{parts.scheme}://{parts.netloc}"


def allowed_request(url, base):
    parts = urlsplit(url)
    return parts.scheme in {"http", "https"} and f"{parts.scheme}://{parts.netloc}" == base


class CDP:
    def __init__(self, socket, base):
        self.socket, self.base, self.serial = socket, base, 0
        self.blocked = 0

    async def call(self, method, **params):
        self.serial += 1
        identity = self.serial
        await self.socket.send_json({"id": identity, "method": method, "params": params})
        while True:
            message = await asyncio.wait_for(self.socket.receive_json(), 15)
            if message.get("method") == "Fetch.requestPaused":
                request = message["params"]
                allowed = allowed_request(request["request"]["url"], self.base)
                self.blocked += not allowed
                args = {"requestId": request["requestId"]}
                if not allowed:
                    args["errorReason"] = "BlockedByClient"
                await self.socket.send_json({"id": 0, "method":
                    "Fetch.continueRequest" if allowed else "Fetch.failRequest", "params": args})
            if message.get("id") == identity:
                if "error" in message:
                    raise RuntimeError("CDP command failed: " + method)
                return message.get("result", {})

    async def evaluate(self, expression):
        result = await self.call("Runtime.evaluate", expression=expression,
                                 awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in result:
            raise RuntimeError("Browser evaluation failed (details suppressed).")
        return result["result"].get("value")

    async def settle(self, expression):
        for _ in range(100):
            if await self.evaluate(expression):
                await self.evaluate("document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))")
                return
            await asyncio.sleep(.05)
        raise RuntimeError("Application readiness condition timed out.")


async def exercise_editor(cdp):
    """Activate real DOM handlers on synthetic profiles; not a pointer UX test."""
    global PHASE
    PHASE = "editor-selection"
    await cdp.evaluate("""(()=>{
      document.getElementById('add-service').click();
      const valid=endpoints.filter(e=>e.status==='static_valid');
      const regions=[...new Set(valid.map(e=>e.region))];
      if(regions.length<2)throw Error('Two synthetic locations required');
      const a=valid.filter(e=>e.region===regions[0]),b=valid.find(e=>e.region===regions[1]);
      const input=key=>[...document.querySelectorAll('input[data-selection-key]')].find(e=>e.dataset.selectionKey===key);
      input('region:'+regions[0]).click();
      for(const e of a.slice(1))input('endpoint:'+e.endpoint_id).click();
      input('endpoint:'+b.endpoint_id).click();
      const expected=[a[0].endpoint_id,b.endpoint_id].sort();
      const search=document.getElementById('endpoint-search');search.value=b.endpoint_id;search.dispatchEvent(new Event('input',{bubbles:true}));
      if(JSON.stringify([...draft.selected].sort())!==JSON.stringify(expected)||input('endpoint:'+a[0].endpoint_id))throw Error('Hidden selection lost');
      if(!expected.every(id=>document.getElementById('selection-review').textContent.includes(id)))throw Error('Review omitted selected member');
      window.__nexusProbe={id:document.getElementById('service-id').value,members:expected};
      document.getElementById('save').click();
    })()""")
    PHASE = "editor-create-settlement"
    await cdp.settle("!busy && draft===null && snapshot.services.some(s=>s.service_id===window.__nexusProbe.id)")
    PHASE = "editor-port-edit"
    await cdp.evaluate("""(()=>{
      const p=window.__nexusProbe,s=snapshot.services.find(s=>s.service_id===p.id);
      if(s.desired_revision!==1||JSON.stringify([...s.endpoint_ids].sort())!==JSON.stringify(p.members))throw Error('Saved membership mismatch');
      p.created_revision=s.desired_revision;
      [...document.querySelectorAll('button[data-service-id]')].find(e=>e.dataset.serviceId===p.id).click();
      let port=s.port+1;const used=new Set(snapshot.services.map(s=>s.port));used.add(Number(location.port));
      while(used.has(port))port++;if(port>65535)throw Error('No synthetic edit port');
      p.port=port;const field=document.getElementById('port');field.value=port;field.dispatchEvent(new Event('input',{bubbles:true}));
      document.getElementById('service-form').requestSubmit();
    })()""")
    PHASE = "editor-edit-settlement"
    await cdp.settle("!busy && draft===null && snapshot.services.some(s=>s.service_id===window.__nexusProbe.id&&s.port===window.__nexusProbe.port)")
    PHASE = "editor-readback"
    return await cdp.evaluate("""(async()=>{
      const p=window.__nexusProbe,v=await api('/api/configuration'),s=v.services.find(s=>s.service_id===p.id);
      if(v.runtime_applied!==false||s.desired_revision!==2||JSON.stringify([...s.endpoint_ids].sort())!==JSON.stringify(p.members))throw Error('Edited intent mismatch');
      return {service_id:p.id,selected_members:p.members,port:s.port,created_revision:p.created_revision,edited_revision:s.desired_revision,
        hidden_search_membership_preserved:true,runtime_applied:v.runtime_applied,scope:'real DOM handlers and saved API intent; synthetic only'};
    })()""")


async def exercise_upload(cdp):
    """Synthetic File objects submitted via the application's real import form."""
    global PHASE
    PHASE = "upload-setup"
    await cdp.evaluate("""(()=>{
      if(endpoints.length)throw Error('Upload replay requires initially empty synthetic library');
      window.__uploadProbe={statuses:[],before:snapshot.revision};
      const original=window.fetch;
      window.fetch=async(...args)=>{
        if(args[0]==='/api/inventory'&&window.__uploadProbe.failInventory){
          window.__uploadProbe.failInventory=false;throw Error('Synthetic refresh failure');
        }
        const response=await original(...args);
        if(args[0]==='/api/profiles')window.__uploadProbe.statuses.push(response.status);
        return response;
      };
      window.__submitSynthetic=(name,region,extra='')=>{
        const text='client\\ndev tun\\nproto udp\\nremote synthetic.invalid 1194\\n<ca>\\nSYNTHETIC CA\\n</ca>\\n'+extra;
        const transfer=new DataTransfer();transfer.items.add(new File([text],name,{type:'application/octet-stream'}));
        document.getElementById('import-file').files=transfer.files;
        document.getElementById('import-region').value=region;
        document.getElementById('import-form').requestSubmit();
      };
      document.getElementById('add-service').click();
      document.getElementById('editor-import').click();
      window.__submitSynthetic('alpha.ovpn','East');
    })()""")
    async def settled(count, expected):
        await cdp.settle(f"!busy && window.__uploadProbe.statuses.length==={count}")
        await cdp.evaluate(f"""(()=>{{
          if(window.__uploadProbe.statuses.at(-1)!=={expected})throw Error('Upload status mismatch');
          if(snapshot.revision!==window.__uploadProbe.before)throw Error('Import changed saved intent');
        }})()""")
    PHASE = "upload-first-profile"
    await settled(1, 201)
    await cdp.evaluate("""(()=>{
      if(!endpoints.some(e=>e.endpoint_id==='East:alpha'&&e.status==='static_valid'&&e.connectivity==='unverified'))throw Error('Fresh inventory missing');
      if(draft.selected.size||document.getElementById('import-file').files.length)throw Error('Automatic selection or retained file');
      document.getElementById('return-to-selection').click();
      if(document.activeElement.id!=='endpoint-search')throw Error('Selection focus not restored');
      document.querySelector('input[data-selection-key="region:East"]').click();
      window.__submitSynthetic('beta.ovpn','East');
    })()""")
    PHASE = "upload-membership-preservation"
    await settled(2, 201)
    await cdp.evaluate("""(()=>{
      if(JSON.stringify([...draft.selected])!==JSON.stringify(['East:alpha'])||draft.stale)throw Error('Draft changed');
      if(!document.querySelector('input[data-selection-key="region:East"]').indeterminate)throw Error('Group silently widened');
      window.__submitSynthetic('gamma.ovpn','West');
    })()""")
    await settled(3, 201)
    await cdp.evaluate("""(()=>{
      document.querySelector('input[data-selection-key="endpoint:West:gamma"]').click();
      const search=document.getElementById('endpoint-search');search.value='West';search.dispatchEvent(new Event('input',{bubbles:true}));
      window.__uploadProbe.members=[...draft.selected].sort();
      for(const [id,value] of [['service-id','draft-kept'],['port','19091']]){
        const input=document.getElementById(id);input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}));
      }
      window.__submitSynthetic('retry.ovpn','West','up /synthetic/never-run\\n');
    })()""")
    PHASE = "upload-rejection"
    await settled(4, 422)
    await cdp.evaluate("""(()=>{
      if(!document.getElementById('import-result').textContent.includes('unsafe directive'))throw Error('Rejection guidance missing');
      window.__submitSynthetic('alpha.ovpn','East','# collision must not overwrite\\n');
    })()""")
    PHASE = "upload-conflict"
    await settled(5, 409)
    await cdp.evaluate("""(()=>{
      if(!document.getElementById('import-result').textContent.includes('Nothing was overwritten'))throw Error('Conflict recovery missing');
      window.__uploadProbe.failInventory=true;
      window.__submitSynthetic('retry.ovpn','West');
    })()""")
    PHASE = "upload-refresh-failure-and-retry"
    await settled(6, 201)
    await cdp.evaluate("""(()=>{
      if(!document.getElementById('import-result').textContent.includes('Profile imported, but inventory refresh failed'))throw Error('Refresh failure not disclosed');
      if(document.getElementById('import-file').files.length)throw Error('Successful upload retained for accidental retry');
      document.getElementById('refresh').click();
    })()""")
    await cdp.settle("!busy&&endpoints.length===4")
    return await cdp.evaluate("""(async()=>{
      const p=window.__uploadProbe,config=await api('/api/configuration'),inventory=await api('/api/inventory');
      if(JSON.stringify([...draft.selected].sort())!==JSON.stringify(p.members))throw Error('Search-hidden membership lost');
      if(config.revision!==p.before||config.services.length||config.runtime_applied!==false)throw Error('Saved intent changed');
      if(inventory.endpoints.length!==4||!inventory.endpoints.some(e=>e.endpoint_id==='West:retry'&&e.status==='static_valid'))throw Error('Corrected retry missing');
      if(document.getElementById('service-id').value!=='draft-kept'||document.getElementById('port').value!=='19091'||document.getElementById('endpoint-search').value!=='West')throw Error('Dirty fields changed');
      if(!document.getElementById('import-result').textContent.includes('Inventory refreshed.'))throw Error('Recovered refresh still shown as failure');
      const result={statuses:p.statuses,imported_profiles:inventory.endpoints.length,selected_members:p.members,
        group_did_not_widen:true,search_hidden_members_preserved:true,configuration_unchanged:true,
        corrected_retry_imported:true,refresh_failure_disclosed:true,dirty_fields_preserved:true,
        runtime_applied:false,scope:'synthetic File objects; actual DOM handlers and HTTP; no pointer/file-picker UX qualification'};
      const confirm=window.confirm;window.confirm=()=>true;
      document.getElementById('cancel-edit').click();window.confirm=confirm;
      if(draft!==null||!document.getElementById('return-to-selection').hidden)throw Error('Inert return control after cancel');
      result.cancel_hides_return_control=true;return result;
    })()""")


async def exercise_upload_expiry(cdp):
    global PHASE
    PHASE = "upload-expired-session"
    await cdp.evaluate("""(async()=>{
      await api('/api/logout','POST',{});
      window.__submitSynthetic('expired.ovpn','East');
    })()""")
    await cdp.settle("!busy&&!document.getElementById('login').hidden")
    return await cdp.evaluate("""(()=>{
      if(document.getElementById('message').hidden||!document.getElementById('message').textContent.includes('Import was not confirmed'))throw Error('Expiry hidden');
      if(document.activeElement.id!=='token'||sessionStorage.getItem('nexus.management.session')||document.getElementById('import-file').files.length)throw Error('Expiry recovery incorrect');
      if(window.__uploadProbe.statuses.at(-1)!==401)throw Error('Expired upload did not reach auth boundary');
      return {upload_status:401,visible_explanation:true,login_focus:true,capability_and_file_input_cleared:true};
    })()""")


async def run(args):
    global PHASE
    PHASE = "startup"
    base = origin(args.url)
    token = args.token_file.read_text(encoding="utf-8").strip()
    if not token or len(token) > 256:
        raise ValueError("Invalid synthetic token file.")
    TEMP.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="management-render-", dir=TEMP))
    profile = output / "profile"
    process = subprocess.Popen([str(args.browser), "--headless=new",
        "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
        f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
        "--disable-background-networking", "--disable-component-update", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if (profile / "DevToolsActivePort").exists():
                break
            if process.poll() is not None:
                raise RuntimeError("Isolated browser exited before CDP was ready.")
            await asyncio.sleep(.1)
        port = int((profile / "DevToolsActivePort").read_text().splitlines()[0])
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20), trust_env=False) as http:
            async with http.get(f"http://127.0.0.1:{port}/json/list") as response:
                targets = await response.json()
            page = next(t for t in targets if t["type"] == "page")
            async with http.ws_connect(page["webSocketDebuggerUrl"]) as socket:
                cdp = CDP(socket, base)
                await cdp.call("Fetch.enable", patterns=[{"urlPattern": "*"}])
                await cdp.call("Page.enable")
                await cdp.call("Page.navigate", url=base)
                PHASE = "login"
                await cdp.settle("document.readyState==='complete' && !!document.getElementById('login')")
                # Use the application's real one-use login endpoint, never a DOM token field.
                await cdp.evaluate(f"""(async()=>{{const r=await fetch('/api/login',{{method:'POST',
                    headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{token:{json.dumps(token)}}})}});
                    if(!r.ok)throw Error('Login failed');const v=await r.json();
                    sessionStorage.setItem('nexus.management.session',v.session);}})()""")
                token = ""
                PHASE = "workspace"
                await cdp.call("Page.reload")
                await cdp.settle("!!document.getElementById('workspace') && !document.getElementById('workspace').hidden && typeof snapshot!=='undefined' && snapshot!==null")
                report = {"synthetic_only": True, "origin": base, "captures": [],
                          "actual_browser_zoom_200": "NOT_RUN; CSS-equivalent is not browser zoom"}
                if args.exercise_upload:
                    report["functional_upload"] = await exercise_upload(cdp)
                if args.exercise_editor:
                    report["functional_editor"] = await exercise_editor(cdp)
                PHASE = "capture"
                report["browser"] = await cdp.call("Browser.getVersion")
                report["asset_sha256"] = {}
                for asset in ("/", "/app.js", "/style.css", "/tokens.css", "/components.css", "/icons.svg", "/nexus-mark.svg"):
                    async with http.get(base + asset, allow_redirects=False) as response:
                        if response.status != 200:
                            raise RuntimeError("Required source asset unavailable.")
                        report["asset_sha256"][asset] = hashlib.sha256(await response.read()).hexdigest()
                sizes = [(w, h, 1, "viewport") for w, h in VIEWPORTS]
                if args.zoom_equivalent:
                    sizes.append((720, 450, 2, "200pct-css-equivalent"))
                for width, height, scale, kind in sizes:
                    await cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=height,
                                   deviceScaleFactor=scale, mobile=False)
                    await cdp.call("Emulation.setEmulatedMedia", features=[
                        {"name": "prefers-reduced-motion", "value": "reduce"}])
                    for state in args.states:
                        await cdp.evaluate("""(()=>{const close=document.getElementById('cancel-edit');
                            if(close&&!close.closest('[hidden]'))close.click();
                             const advanced=document.getElementById('advanced');if(advanced.checked)advanced.click();
                            const importer=document.getElementById('profile-import');if(importer)importer.open=false;
                            document.getElementById('control-tab').click();})()""")
                        await cdp.evaluate(f"document.getElementById({json.dumps(STATES[state])}).click()")
                        await cdp.settle(f"(()=>{{const p=document.getElementById({json.dumps(PANELS[state])});return !!p&&!p.closest('[hidden]')&&getComputedStyle(p).display!=='none';}})()")
                        if state in {"control", "status"}:
                            await cdp.evaluate("window.scrollTo(0,0)")
                        else:
                            await cdp.evaluate(f"document.getElementById({json.dumps(PANELS[state])}).scrollIntoView({{block:'start'}})")
                        await cdp.evaluate("document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))")
                        layout = json.loads(await cdp.evaluate(LAYOUT))
                        if (layout["width"], layout["height"]) != (width, height):
                            raise RuntimeError("Actual viewport does not match requested metrics.")
                        ax = await cdp.call("Accessibility.getFullAXTree")
                        # Value properties are intentionally omitted from the accessibility snapshot.
                        snapshot = [{"role": n.get("role", {}).get("value"),
                                     "name": n.get("name", {}).get("value")}
                                    for n in ax["nodes"] if not n.get("ignored")]
                        name = f"{width}x{height}-{kind}-{state}"
                        (output / (name + ".json")).write_text(json.dumps(
                            {"layout": layout, "accessibility": snapshot}, indent=2), encoding="utf-8")
                        image = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
                        (output / (name + ".png")).write_bytes(base64.b64decode(image["data"]))
                        if state in {"editor", "import"}:
                            metrics = await cdp.call("Page.getLayoutMetrics")
                            image = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=True,
                                clip={"x": 0, "y": 0, "width": width,
                                      "height": min(metrics["cssContentSize"]["height"], 12000), "scale": 1})
                            (output / (name + "-full.png")).write_bytes(base64.b64decode(image["data"]))
                        report["captures"].append({"name": name, "pageOverflow": layout["pageOverflow"],
                            "unnamedControls": sum(not c["name"] for c in layout["controls"]),
                            "smallTargets": sum(not c["target44"] for c in layout["controls"])})
                report["blocked_page_requests"] = cdp.blocked
                for asset, digest in report["asset_sha256"].items():
                    async with http.get(base + asset, allow_redirects=False) as response:
                        if response.status != 200 or hashlib.sha256(await response.read()).hexdigest() != digest:
                            raise RuntimeError("Source assets changed during render; rerun the candidate.")
                PHASE = "logout"
                if args.exercise_upload:
                    report["expired_upload"] = await exercise_upload_expiry(cdp)
                else:
                    await cdp.evaluate("""fetch('/api/logout',{method:'POST',headers:{
                        'X-Nexus-Session':sessionStorage.getItem('nexus.management.session'),
                        'X-Nexus-CSRF':csrf}}).then(r=>{if(!r.ok)throw Error('Logout failed');sessionStorage.clear();})""")
                (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
                await socket.send_json({"id": 999999, "method": "Browser.close"})
        return output
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        # Remove only this run's disposable profile; screenshots/receipts remain.
        shutil.rmtree(profile, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--token-file", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    parser.add_argument("--states", nargs="+", choices=STATES, default=["control", "status", "editor"])
    parser.add_argument("--zoom-equivalent", action="store_true")
    parser.add_argument("--exercise-editor", action="store_true",
                        help="Create/edit synthetic desired intent through real DOM handlers")
    parser.add_argument("--exercise-upload", action="store_true",
                        help="Import/reject/conflict synthetic profiles into an initially empty library")
    args = parser.parse_args()
    try:
        print(asyncio.run(run(args)))
    except Exception:
        parser.exit(1, f"Browser smoke failed at {PHASE}; private details suppressed.\n")


if __name__ == "__main__":
    main()
