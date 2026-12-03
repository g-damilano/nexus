"""Bounded installed account UI replay using the existing CDP and safety guard.

Only synthetic credentials; a private browser profile, numeric loopback and no VPN.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from scripts.management_browser_smoke import CDP, LAYOUT, VIEWPORTS, origin
from scripts.management_control_browser import SafetyGuard, TEMP, click, installed_path, login


async def capture_accounts(cdp, output):
    captures = []
    for width, height in VIEWPORTS:
        await cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=height,
                       deviceScaleFactor=1, mobile=False)
        await cdp.call("Emulation.setEmulatedMedia", features=[
            {"name": "prefers-reduced-motion", "value": "reduce"}])
        await cdp.evaluate("document.getElementById('account-form').scrollIntoView({block:'start'})")
        await cdp.evaluate("document.fonts.ready")
        layout = json.loads(await cdp.evaluate(LAYOUT))
        name = f"{width}x{height}-accounts"
        image = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
        (output / (name + ".png")).write_bytes(base64.b64decode(image["data"]))
        (output / (name + ".json")).write_text(json.dumps(layout, indent=2), encoding="utf-8")
        captures.append({"name": name, "pageOverflow": layout["pageOverflow"],
                         "unnamedControls": sum(not c["name"] for c in layout["controls"]),
                         "smallTargets": sum(not c["target44"] for c in layout["controls"])})
    return captures


async def exercise(cdp, fixture, output):
    results = {}

    async def check(expression):
        assert await cdp.evaluate(expression), expression

    async def fill():
        await cdp.evaluate("""(()=>{
          document.getElementById('account-username').value='synthetic-browser-user';
          document.getElementById('account-password').value='synthetic-browser-password';
        })()""")

    async def save():
        await fill()
        await cdp.evaluate("document.getElementById('account-form').requestSubmit()")
        await cdp.settle("!busy")
        await check("!document.getElementById('account-username').value && !document.getElementById('account-password').value")

    await click(cdp, "#add-service")
    await click(cdp, '#endpoints input[data-selection-key="endpoint:east:alpha"]')
    await cdp.evaluate("document.getElementById('service-id').value='unsaved-account-draft'; document.getElementById('service-id').dispatchEvent(new Event('input'))")
    await click(cdp, '#account-endpoints input[data-endpoint-id="east:alpha"]')
    # Simulate a failed request without exposing server text containing secrets.
    await cdp.evaluate("""window.accountOriginalFetch=window.fetch;
      window.fetch=(url,options)=> url==='/api/accounts' && options?.method==='PUT'
        ? Promise.resolve(new Response('synthetic-browser-password',{status:500}))
        : window.accountOriginalFetch(url,options);""")
    await save()
    await check("document.getElementById('account-result').textContent.includes('No automatic retry')")
    await check("!document.body.textContent.includes('synthetic-browser-password')")
    await check("draft.dirty && draft.selected.has('east:alpha') && document.getElementById('service-id').value==='unsaved-account-draft'")
    results["failure_clears_secrets_preserves_dirty_draft"] = True
    await cdp.evaluate("window.fetch=window.accountOriginalFetch")
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    await check("document.querySelector('#account-endpoints input').checked")
    await save()
    await check("document.getElementById('account-result').textContent.includes('Desired accounts saved')")
    await check("draft.stale && draft.dirty && draft.selected.size===1 && draft.selected.has('east:alpha')")
    await check("document.getElementById('save').disabled")
    await check("[...document.querySelectorAll('[data-control-action]')].every(e=>e.disabled)")
    results["save_stales_but_preserves_service_draft_default_runtime_disabled"] = True
    # A fresh application instance reads persisted metadata, never old usernames.
    from nexus.management.server import Management
    restarted = Management(fixture.state, int(fixture.base.rsplit(':', 1)[1]))
    metadata = restarted.accounts.snapshot()
    assert metadata["accounts"] == [{"endpoint_id": "east:alpha", "configured": True}]
    assert "synthetic-browser" not in repr(metadata)
    results["fresh_manager_persisted_metadata"] = True
    await check("""![localStorage,sessionStorage].some(s=>Object.keys(s).some(k=>
      /synthetic-browser/.test(k+s.getItem(k))))""")
    results["no_secrets_in_webstorage"] = True
    await cdp.evaluate("document.getElementById('account-username').focus()")
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Tab", code="Tab",
                   windowsVirtualKeyCode=9)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Tab", code="Tab",
                   windowsVirtualKeyCode=9)
    await check("document.activeElement.id==='account-password'")
    results["keyboard_account_field_order"] = True
    fixture.captures = await capture_accounts(cdp, output)
    # Metadata outage must not erase independent control evidence.
    await cdp.evaluate("""window.fetch=(url,options)=>url==='/api/accounts'
      ? Promise.resolve(new Response('unavailable',{status:500}))
      : window.accountOriginalFetch(url,options);""")
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    await check("controlFresh && document.getElementById('account-fields').disabled")
    await check("document.getElementById('account-summary').textContent.includes('unavailable')")
    results["metadata_outage_independent_control"] = True
    await cdp.evaluate("window.fetch=window.accountOriginalFetch; draft.dirty=false")
    await click(cdp, "#logout")
    await cdp.settle("document.getElementById('workspace').hidden")
    await check("!document.getElementById('account-username').value && !document.getElementById('account-password').value")
    results["signout_clears_fields"] = True
    return results


async def run(args):
    import aiohttp
    from aiohttp import web
    import socket

    candidate = installed_path(args.installed)
    if any(name == "nexus" or name.startswith("nexus.") for name in sys.modules):
        raise RuntimeError("Select the installed candidate before importing Nexus.")
    sys.path.insert(0, str(candidate))
    for key in tuple(os.environ):
        if key.startswith("NEXUS_") or key == "VPN_LIBRARY_PATH":
            del os.environ[key]
    TEMP.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="management-accounts-", dir=TEMP))
    previous = Path.cwd()
    os.chdir(output)
    os.environ["NEXUS_LOG_DIR"] = str(output / "private-logs")
    os.environ["NEXUS_LOG_LEVEL"] = "CRITICAL"
    os.environ["NEXUS_REGIONS_DIR"] = str(output / "state/profiles")
    os.environ["VPN_LIBRARY_PATH"] = str(output / "state/profiles")
    os.environ["NEXUS_DNS_STATE"] = str(output / "unused-dns.json")
    guard = SafetyGuard()
    sys.addaudithook(guard)
    process = None
    runner = None
    listener = None
    profile = output / "browser-profile"
    try:
        from nexus.management.bootstrap import prepare_state
        from nexus.management.server import create_app
        from types import SimpleNamespace
        fixture = SimpleNamespace(state=prepare_state(output / "state"))
        region = fixture.state.profiles_path / "east"
        region.mkdir()
        (region / "alpha.ovpn").write_text(
            "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
            "<ca>\nSYNTHETIC\n</ca>\n", encoding="utf-8")
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        guard.ports.add(port)
        fixture.base = origin(f"http://127.0.0.1:{port}")
        runner = web.AppRunner(create_app(fixture.state, port=port), access_log=None)
        await runner.setup()
        await web.SockSite(runner, listener).start()
        command = [str(args.browser.resolve()), "--headless=new",
            "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
            f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
            "--disable-background-networking", "--disable-component-update",
            "--disable-sync", "--disable-extensions", "--no-proxy-server", "about:blank"]
        guard.browser_command = tuple(command)
        process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if (profile / "DevToolsActivePort").exists():
                break
            if process.poll() is not None:
                raise RuntimeError("Owned browser exited.")
            await asyncio.sleep(.1)
        debug_port = int((profile / "DevToolsActivePort").read_text().splitlines()[0])
        guard.ports.add(debug_port)
        async with aiohttp.ClientSession(trust_env=False, timeout=aiohttp.ClientTimeout(total=20)) as http:
            async with http.get(f"http://127.0.0.1:{debug_port}/json/list") as response:
                page = next(p for p in await response.json() if p["type"] == "page")
            async with http.ws_connect(page["webSocketDebuggerUrl"]) as ws:
                cdp = CDP(ws, fixture.base)
                await cdp.call("Fetch.enable", patterns=[{"urlPattern": "*"}])
                await cdp.call("Page.enable")
                await cdp.call("Page.navigate", url=fixture.base)
                await cdp.settle("document.readyState==='complete' && !!document.getElementById('token')")
                await login(cdp, fixture)
                scenarios = await exercise(cdp, fixture, output)
                report = {
                    "synthetic_only": True, "scenarios": scenarios,
                    "scope": "Real installed UI and account HTTP/storage; synthetic credentials; no runtime binding",
                    "import_path": str(Path(sys.modules["nexus"].__file__).resolve()),
                    "browser": await cdp.call("Browser.getVersion"),
                    "captures": fixture.captures,
                    "actual_browser_zoom_200": "NOT_RUN; viewport checks are not browser zoom",
                    "guard_events": guard.events, "blocked_page_requests": cdp.blocked,
                    "asset_sha256": {name: hashlib.sha256((candidate / "nexus/management/static" / name).read_bytes()).hexdigest()
                                     for name in ("app.js", "index.html", "style.css")},
                }
                (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
                await ws.send_json({"id": 999999, "method": "Browser.close"})
        return output
    finally:
        if runner is not None:
            await runner.cleanup()
        if listener is not None:
            listener.close()
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        guard.enabled = False
        shutil.rmtree(profile, ignore_errors=True)
        os.chdir(previous)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    print(asyncio.run(run(parser.parse_args())))
