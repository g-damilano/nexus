"""Frozen source-candidate replay, loopback only; synthetic adapters, never VPN.

Not an installed-wheel, visible-browser or human-accessibility qualification.
--candidate contains nexus/ and synthetic_adapters.py copied from the tests.
"""
import argparse
import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import aiohttp
from aiohttp import web
from management_browser_smoke import CDP


async def trial(candidate, output):
    temp = Path(tempfile.mkdtemp(prefix="nexus-provider-browser-",
                                dir=Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode"))
    os.environ["NEXUS_LOG_DIR"] = str(temp / "logs")
    sys.path.insert(0, str(candidate))
    from nexus.management.admin_auth import AdminAuthentication
    from nexus.management.bootstrap import prepare_state
    from nexus.management.server import create_app
    from synthetic_adapters import synthetic_factory

    files = {str(p.relative_to(candidate)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in candidate.rglob("*") if p.is_file()}
    assert not any("__pycache__" in p for p in files)
    output.mkdir()
    report = {"scope": "frozen source candidate; synthetic only; headless real DOM",
              "files": files, "checks": {}, "outcome": "HOLD"}
    phase, browser, runners, cdp = "bootstrap", None, [], None
    checks = report["checks"]
    password = "synthetic administrator password"
    async def start(synthetic):
        state = prepare_state(temp / ("synthetic" if synthetic else "default"))
        AdminAuthentication(state.directory).set_password(password)
        # Reserve the port before create_app so Host/Origin protections use it.
        import socket
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        sock.listen(128)
        port = sock.getsockname()[1]
        runner = web.AppRunner(create_app(state, port=port,
            provider_setup_factory=synthetic_factory if synthetic else None))
        await runner.setup()
        await web.SockSite(runner, sock).start()
        runners.append(runner)
        return state, f"http://127.0.0.1:{port}"

    try:
        async with asyncio.timeout(100):
            default_state, default_url = await start(False)
            state, base = await start(True)
            original = state.config_path.read_bytes()
            profile = temp / "browser"
            browser = subprocess.Popen(["C:/Program Files/Google/Chrome/Application/chrome.exe",
                "--headless=new", "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
                f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
                "--disable-background-networking", "--disable-component-update", "about:blank"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(100):
                if (profile / "DevToolsActivePort").exists():
                    break
                if browser.poll() is not None:
                    raise RuntimeError("browser_exited")
                await asyncio.sleep(.1)
            debug = int((profile / "DevToolsActivePort").read_text().splitlines()[0])
            async with aiohttp.ClientSession(trust_env=False) as http:
                async with http.get(f"http://127.0.0.1:{debug}/json/list") as response:
                    target = next(t for t in await response.json() if t["type"] == "page")
                async with http.ws_connect(target["webSocketDebuggerUrl"]) as socket:
                    cdp = CDP(socket, default_url)
                    await cdp.call("Fetch.enable", patterns=[{"urlPattern": "*"}])
                    await cdp.call("Page.enable")
                    await cdp.call("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                                   deviceScaleFactor=1, mobile=False)

                    async def evaluate(expression):
                        return await cdp.evaluate(expression)

                    async def screenshot(name):
                        image = await cdp.call("Page.captureScreenshot", format="png")
                        (output / f"{name}.png").write_bytes(base64.b64decode(image["data"]))

                    async def login_settings(url):
                        cdp.base = url
                        await cdp.call("Page.navigate", url=url)
                        await cdp.settle("document.readyState==='complete' && !document.getElementById('sign-in').disabled")
                        await evaluate(f"document.getElementById('token').value={json.dumps(password)};document.getElementById('login-form').requestSubmit()")
                        await cdp.settle("!document.getElementById('workspace').hidden && !busy")
                        await evaluate("""window.__providerRequests=[];window.__fetch=window.fetch;
                          window.fetch=async(...args)=>{const r=await window.__fetch(...args);
                            window.__providerRequests.push({path:String(args[0]),method:args[1]?.method||'GET',status:r.status});return r}""")
                        await evaluate("document.getElementById('status-tab').click();document.getElementById('settings-open').click()")
                        await cdp.settle("providerProjection!==null")

                    phase = "production-default"
                    await login_settings(default_url)
                    checks["empty_default_unavailable"] = await evaluate("providerProjection.verification_scope==='unavailable' && providerProjection.providers.length===0 && document.getElementById('provider-select').disabled && document.getElementById('provider-setup-panel').hidden")
                    await screenshot("default-unavailable")
                    phase = "synthetic-settings"
                    await login_settings(base)
                    checks["simulation_named"] = await evaluate("document.getElementById('provider-scope').textContent.includes('Simulation only') && document.getElementById('provider-select').options.length===2")
                    checks["initial_gate"] = await evaluate("document.getElementById('provider-test').disabled && document.getElementById('provider-complete').disabled")

                    async def stage(secret):
                        await evaluate(f"""document.getElementById('provider-username').value='synthetic-user';
                          document.getElementById('provider-password').value={json.dumps(secret)};
                          document.getElementById('provider-credentials-form').requestSubmit()""")
                        await cdp.settle("!providerPending.size && currentProvider().phase==='sample_required'")

                    phase = "rejected-login"
                    await stage("reject")
                    checks["input_secrets_cleared"] = await evaluate("!document.getElementById('provider-username').value && !document.getElementById('provider-password').value")
                    await evaluate("document.getElementById('provider-test').click()")
                    await cdp.settle("!providerPending.size && currentProvider().phase==='credentials_rejected'")
                    checks["rejected_gate"] = await evaluate("document.getElementById('provider-complete').disabled && document.getElementById('provider-phase').textContent.includes('rejected')")
                    await screenshot("credentials-rejected")
                    phase = "provider-isolation"
                    await evaluate("document.getElementById('provider-select').value='beta';document.getElementById('provider-select').dispatchEvent(new Event('change'))")
                    checks["independent_beta"] = await evaluate("currentProvider().phase==='credentials_required' && !currentProvider().credentials_staged && document.getElementById('provider-complete').disabled")
                    await evaluate("document.getElementById('provider-select').value='alpha';document.getElementById('provider-select').dispatchEvent(new Event('change'))")
                    checks["alpha_failure_retained"] = await evaluate("currentProvider().phase==='credentials_rejected'")
                    phase = "sample-success"
                    await stage("synthetic-valid")
                    await evaluate("document.getElementById('provider-test').click()")
                    await cdp.settle("!providerPending.size && currentProvider().phase==='sample_verified'")
                    checks["sample_gate_opens_only_now"] = await evaluate("!document.getElementById('provider-complete').disabled && document.getElementById('provider-phase').textContent.includes('simulation only')")
                    await evaluate("document.getElementById('provider-password').value='unsaved';document.getElementById('provider-password').dispatchEvent(new Event('input'))")
                    checks["unstaged_edit_blocks_old_proof"] = await evaluate("document.getElementById('provider-complete').disabled")
                    await evaluate("document.getElementById('provider-credentials-form').reset();renderProviderSetup()")

                    for width, height in ((360, 800), (768, 1024), (1440, 900)):
                        phase = f"render-{width}"
                        await cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=height,
                                       deviceScaleFactor=1, mobile=False)
                        await cdp.settle(f"innerWidth==={width}")
                        checks[f"overflow_{width}"] = await evaluate("document.documentElement.scrollWidth<=innerWidth && document.getElementById('settings-dialog').scrollWidth<=document.getElementById('settings-dialog').clientWidth")
                        await screenshot(f"sample-verified-{width}")
                    phase = "keyboard-completion"
                    report["page_focus_before_keyboard"] = await evaluate("document.hasFocus()")
                    if not report["page_focus_before_keyboard"]:
                        await cdp.call("Page.bringToFront")
                    await evaluate("document.getElementById('provider-complete').focus()")
                    report["before_keyboard"] = await evaluate("""({
                      focus:document.activeElement.id,page_focus:document.hasFocus(),phase:currentProvider().phase,
                      disabled:document.getElementById('provider-complete').disabled,
                      pending:providerPending.size,
                      dirty:!!(document.getElementById('provider-username').value||document.getElementById('provider-password').value)})""")
                    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                                   windowsVirtualKeyCode=13, nativeVirtualKeyCode=13,
                                   text="\r", unmodifiedText="\r")
                    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
                    try:
                        await cdp.settle("!providerPending.size && currentProvider().phase==='setup_simulated'")
                    except RuntimeError:
                        report["keyboard_stop"] = await evaluate("""({
                          focus:document.activeElement.id,phase:currentProvider()?.phase,
                          disabled:document.getElementById('provider-complete').disabled,
                          pending:providerPending.size,result:document.getElementById('provider-result').textContent,
                          requests:window.__providerRequests})""")
                        await screenshot("keyboard-stop")
                        raise
                    checks["completion_is_only_simulated"] = await evaluate("document.getElementById('provider-phase').textContent.includes('No durable provider account') && !currentProvider().credentials_staged")
                    await screenshot("setup-simulated")
                    phase = "cancel-and-close"
                    await evaluate("document.getElementById('provider-select').value='beta';document.getElementById('provider-select').dispatchEvent(new Event('change'))")
                    await stage("synthetic-beta")
                    await evaluate("document.getElementById('provider-cancel').click()")
                    await cdp.settle("!providerPending.size && currentProvider().phase==='cancelled'")
                    checks["cancel_clears_draft"] = await evaluate("!currentProvider().credentials_staged && document.getElementById('provider-complete').disabled")
                    await evaluate("document.getElementById('settings-close').click()")
                    await cdp.settle("!document.getElementById('settings-dialog').open && document.activeElement.id==='settings-open'")
                    checks["focus_and_origin_return"] = await evaluate("mode==='status'")
                    checks["configuration_unchanged"] = state.config_path.read_bytes() == original
                    checks["no_foreign_requests"] = cdp.blocked == 0
                    assert all(checks.values()), "failed_atoms"
                    report["outcome"] = "PASS_SCOPED_SYNTHETIC_DOM"
    except Exception as error:
        report["stop"] = {"phase": phase, "type": type(error).__name__}
        if cdp is not None:
            try:
                report["failure_atoms"] = await cdp.evaluate("""({
                  focus:document.activeElement.id,phase:currentProvider()?.phase,
                  disabled:document.getElementById('provider-complete').disabled,
                  pending:providerPending.size,result:document.getElementById('provider-result').textContent,
                  requests:window.__providerRequests})""")
                image = await cdp.call("Page.captureScreenshot", format="png")
                (output / "failure.png").write_bytes(base64.b64decode(image["data"]))
            except Exception:
                report["failure_capture"] = "unavailable"
        raise
    finally:
        if browser is not None and browser.poll() is None:
            browser.terminate()
            browser.wait(timeout=8)
        for runner in runners:
            await runner.cleanup()
        (output / "results.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    asyncio.run(trial(args.candidate.resolve(), args.output.resolve()))
