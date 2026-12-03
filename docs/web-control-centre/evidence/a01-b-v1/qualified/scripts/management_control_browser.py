"""Isolated installed-UI replay with simulated trusted claims, never a VPN.

Requires aiohttp and a Chromium-family executable, not Playwright. All state and
browser profiles are newly allocated below the approved temporary directory.
The Python audit and CDP guards are defensive allowlists, not an OS sandbox.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
from contextlib import asynccontextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time

from scripts.management_browser_smoke import CDP, LAYOUT, VIEWPORTS, origin


TEMP = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "Temp/opencode"
PHASE = "initialization"


def installed_path(path):
    path = Path(path).resolve()
    repository = Path(__file__).resolve().parents[1]
    if path.is_relative_to(repository) or not (path / "nexus/management/server.py").is_file():
        raise ValueError("Use a separate installed candidate, not source checkout.")
    return path


class SafetyGuard:
    """Only numeric loopback connections and one exact owned browser launch."""
    def __init__(self):
        self.ports = set()
        self.browser_command = ()
        self.events = []
        self.enabled = True

    def __call__(self, event, args):
        if not self.enabled:
            return
        if event == "subprocess.Popen":
            expected = (subprocess.list2cmdline(self.browser_command)
                        if isinstance(args[1], str) else self.browser_command)
            actual = args[1] if isinstance(args[1], str) else tuple(args[1])
            allowed = actual == expected and bool(self.browser_command)
        elif event in {"socket.bind", "socket.connect"}:
            address = args[1]
            allowed = (isinstance(address, tuple) and address[0] == "127.0.0.1"
                       and (address[1] in self.ports or event == "socket.bind" and address[1] == 0))
            # asyncio's Windows wakeup socketpair is not application traffic.
            frame = sys._getframe(1)
            if frame.f_code is getattr(socket.socketpair, "__code__", None):
                allowed = address[0] in {"127.0.0.1", "::1"}
        elif event == "socket.getaddrinfo":
            allowed = args[0] == "127.0.0.1" and args[1] in self.ports
        elif event in {"socket.gethostbyname", "socket.gethostbyaddr", "socket.sendto",
                       "os.system", "os.posix_spawn"}:
            allowed = False
        else:
            return
        if not allowed:
            self.events.append(event)
            raise RuntimeError("Isolated browser guard blocked " + event)


class SimulatedAdapter:
    # Deliberately a simulated trusted contract claim, NOT live qualification.
    scope = "live"

    def __init__(self, profiles):
        self.profiles = profiles
        self.active = set()
        self.calls = []
        self.fail_start = False

    @property
    def active_service_ids(self):
        return frozenset(self.active)

    def validate(self, intent):
        return True

    def profile_fingerprints(self, intent):
        from nexus.utilities.profile_inventory import ProfileInventory
        from nexus.utilities.vpn_registry import VPNRegistry
        records = {r.endpoint_id: r for r in ProfileInventory(
            VPNRegistry(regions_dir=self.profiles, dry_run=True)).snapshot()}
        return tuple(sorted((e, records[e].evidence_sha256) for e in intent.endpoint_ids))

    def routing_dependents(self, service_id):
        return ("synthetic-routing-peer",)

    def reconnect_blocked(self, intent):
        return False

    async def start(self, intent):
        self.calls.append({"action": "start", "service_id": intent.service_id})
        if self.fail_start:
            raise RuntimeError("Synthetic adapter failure")
        self.active.add(intent.service_id)

    async def stop(self, intent):
        from nexus.executors.connection_executor import ReleaseResult
        self.calls.append({"action": "stop", "service_id": intent.service_id})
        self.active.discard(intent.service_id)
        return ReleaseResult(intent.endpoint_ids, ())


class Fixture:
    """Real management/coordinator; only adapter and proof acquisition simulated."""
    def __init__(self, directory):
        from nexus.management.bootstrap import prepare_state
        self.state = prepare_state(directory)
        self.requests = []
        self.qualified = True
        self.lose_action_response = False
        self.fail_configuration = False
        self.adapter = SimulatedAdapter(self.state.profiles_path)
        folder = self.state.profiles_path / "east"
        folder.mkdir()
        (folder / "alpha.ovpn").write_text(
            "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
            "<ca>\nSYNTHETIC CA\n</ca>\n", encoding="utf-8")
        self.document = {
            "host": "127.0.0.1", "port_map": {"19080": "east"},
            "services": {"19080": {"service_id": "browser-service",
                "desired_revision": 1, "endpoint_ids": ["east:alpha"]}},
        }
        self.write_configuration()

    def write_configuration(self):
        self.state.config_path.write_text(json.dumps(self.document), encoding="utf-8")

    def factory(self, store, profiles):
        from nexus.management.service_control import (
            ExecutionContext, ManagedServiceControl, QualificationProof,
        )
        def proof(intent):
            if not self.qualified:
                return None
            now = time.time()
            return QualificationProof(
                intent.service_id, intent.configuration_revision, intent.desired_revision,
                self.adapter.profile_fingerprints(intent), "synthetic-account",
                "synthetic-environment", now - 1, now + 120, scope="live",
                checks=ManagedServiceControl.REQUIRED_CHECKS)
        self.control = ManagedServiceControl(
            store, profiles, adapter=self.adapter, qualification_provider=proof,
            context_provider=lambda: ExecutionContext(
                "synthetic-account", "synthetic-environment", True))
        return self.control

    @asynccontextmanager
    async def server(self, guard):
        from aiohttp import web
        from nexus.management.server import create_app
        listener = socket.socket()
        runner = None
        try:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
            guard.ports.add(port)
            self.base = origin(f"http://127.0.0.1:{port}")
            app = create_app(self.state, port=port, control_factory=self.factory)
            @web.middleware
            async def observe(request, handler):
                if request.path == "/api/configuration" and self.fail_configuration:
                    return web.Response(status=500, text="Synthetic configuration read failure")
                entry = None
                if request.path.startswith("/api/service-control/"):
                    body = await request.json()
                    entry = {"path": request.path, "action": body.get("action"),
                             "service_id": body.get("service_id"),
                             "impact_acknowledged": bool(body.get("impact_token"))}
                    self.requests.append(entry)
                response = await handler(request)
                if entry is not None:
                    entry["status"] = response.status
                    if request.path.endswith("/action") and self.lose_action_response:
                        self.lose_action_response = False
                        entry["delivered_status"] = 502
                        # Actual coordinator completed; browser receives uncertain failure.
                        return web.Response(status=502, text="Synthetic lost response")
                return response
            app.middlewares.insert(0, observe)
            runner = web.AppRunner(app, access_log=None)
            await runner.setup()
            await web.SockSite(runner, listener).start()
            yield self
        finally:
            if runner is not None:
                await runner.cleanup()
            listener.close()

    def actions(self):
        return [r for r in self.requests if r["path"].endswith("/action")]


async def click(cdp, selector):
    """Invoke the real bound DOM handler, never a private application function."""
    await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
      if(!e||e.disabled||!e.getClientRects().length)throw Error('Control unavailable');
      e.click();}})()""")


async def login(cdp, fixture):
    token = fixture.state.token_path.read_text(encoding="utf-8").strip()
    await cdp.evaluate(f"""(()=>{{const e=document.getElementById('token');
      e.value={json.dumps(token)};e.dispatchEvent(new Event('input',{{bubbles:true}}));
      e.form.requestSubmit();}})()""")
    await cdp.settle("!document.getElementById('workspace').hidden && !busy")


async def capture(cdp, output, state="control"):
    captures = []
    for width, height in VIEWPORTS:
        await cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=height,
                       deviceScaleFactor=1, mobile=False)
        await cdp.call("Emulation.setEmulatedMedia", features=[
            {"name": "prefers-reduced-motion", "value": "reduce"}])
        await cdp.evaluate("window.scrollTo(0,0)")
        layout = json.loads(await cdp.evaluate(LAYOUT))
        name = f"{width}x{height}-{state}"
        image = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
        (output / (name + ".png")).write_bytes(base64.b64decode(image["data"]))
        metrics = await cdp.call("Page.getLayoutMetrics")
        image = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=True,
            clip={"x": 0, "y": 0, "width": width,
                  "height": min(metrics["cssContentSize"]["height"], 12000), "scale": 1})
        (output / (name + "-full.png")).write_bytes(base64.b64decode(image["data"]))
        (output / (name + ".json")).write_text(json.dumps(layout, indent=2), encoding="utf-8")
        captures.append({"name": name, "pageOverflow": layout["pageOverflow"],
                         "unnamedControls": sum(not c["name"] for c in layout["controls"]),
                         "smallTargets": sum(not c["target44"] for c in layout["controls"])})
    return captures


async def run(args):
    global PHASE
    import aiohttp
    candidate = installed_path(args.installed)
    if any(name == "nexus" or name.startswith("nexus.") for name in sys.modules):
        raise RuntimeError("Candidate must be selected before importing Nexus.")
    sys.path.insert(0, str(candidate))
    for key in tuple(os.environ):
        if key.startswith("NEXUS_") or key == "VPN_LIBRARY_PATH":
            del os.environ[key]
    TEMP.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="management-control-", dir=TEMP))
    previous_directory = Path.cwd()
    os.chdir(output)
    os.environ["NEXUS_LOG_DIR"] = str(output / "private-logs")
    os.environ["NEXUS_LOG_LEVEL"] = "CRITICAL"
    profile = output / "profile"
    os.environ["VPN_LIBRARY_PATH"] = str(output / "state/profiles")
    os.environ["NEXUS_REGIONS_DIR"] = str(output / "state/profiles")
    os.environ["NEXUS_DNS_STATE"] = str(output / "dns-unused.json")
    guard = SafetyGuard()
    sys.addaudithook(guard)
    process = None
    try:
        fixture = Fixture(output / "state")
        async with fixture.server(guard):
            command = [str(args.browser.resolve()), "--headless=new",
                "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
                f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
                "--disable-background-networking", "--disable-component-update",
                "--disable-sync", "--disable-extensions", "--no-proxy-server", "about:blank"]
            guard.browser_command = tuple(command)
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            PHASE = "browser-start"
            for _ in range(100):
                if (profile / "DevToolsActivePort").exists():
                    break
                if process.poll() is not None:
                    raise RuntimeError("Owned browser exited.")
                await asyncio.sleep(.1)
            port = int((profile / "DevToolsActivePort").read_text().splitlines()[0])
            guard.ports.add(port)
            async with aiohttp.ClientSession(trust_env=False,
                    timeout=aiohttp.ClientTimeout(total=20)) as http:
                async with http.get(f"http://127.0.0.1:{port}/json/list") as response:
                    page = next(t for t in await response.json() if t["type"] == "page")
                async with http.ws_connect(page["webSocketDebuggerUrl"]) as ws:
                    cdp = CDP(ws, fixture.base)
                    await cdp.call("Fetch.enable", patterns=[{"urlPattern": "*"}])
                    await cdp.call("Page.enable")
                    await cdp.call("Page.navigate", url=fixture.base)
                    await cdp.settle("document.readyState==='complete'&&!!document.getElementById('token')")
                    PHASE = "login"
                    await login(cdp, fixture)
                    PHASE = "control-scenarios"
                    scenarios = await exercise(cdp, fixture)
                    PHASE = "capture"
                    captures = await capture(cdp, output)
                    # Render the actual disruptive-action review at the same widths.
                    await click(cdp, 'button[data-control-action="start"]')
                    await cdp.settle("!busy")
                    await click(cdp, 'button[data-control-action="stop"]')
                    await cdp.settle("document.getElementById('control-dialog').open")
                    captures += await capture(cdp, output, "stop-review")
                    await click(cdp, "#control-cancel")
                    await cdp.settle("!busy")
                    import nexus
                    report = {"synthetic_only": True,
                        "scope": "Real installed UI/HTTP/coordinator; simulated adapter and trusted claims; no VPN",
                        "import_path": str(Path(nexus.__file__).resolve()),
                        "browser": await cdp.call("Browser.getVersion"),
                        "scenarios": scenarios, "captures": captures,
                        "requests": fixture.requests, "adapter_calls": fixture.adapter.calls,
                        "guard_events": guard.events, "blocked_page_requests": cdp.blocked,
                        "asset_sha256": {}}
                    for name in ("index.html", "app.js", "style.css"):
                        report["asset_sha256"][name] = hashlib.sha256(
                            (candidate / "nexus/management/static" / name).read_bytes()).hexdigest()
                    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
                    await ws.send_json({"id": 999999, "method": "Browser.close"})
        return output
    finally:
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        guard.enabled = False
        shutil.rmtree(profile, ignore_errors=True)
        os.chdir(previous_directory)


async def exercise(cdp, fixture):
    results = {}
    def selector(action):
        return f'button[data-control-service-id="browser-service"][data-control-action="{action}"]'

    async def settled():
        await cdp.settle("!busy")

    async def refresh():
        await click(cdp, "#refresh")
        await settled()

    async def begin(action):
        await click(cdp, selector(action))
        if action == "start":
            await settled()
        else:
            await cdp.settle("document.getElementById('control-dialog').open")
            text = await cdp.evaluate("document.getElementById('control-review').textContent")
            assert all(t in text for t in (
                "browser-service", "19080", "east:alpha", "synthetic-routing-peer")), \
                "Confirmation omitted exact target or impact"
            assert await cdp.evaluate("document.activeElement.id==='control-cancel'")

    async def confirm(action):
        await begin(action)
        await click(cdp, "#control-confirm")
        await settled()

    # Default adapter-free management must have no usable runtime controls.
    fixture.control.adapter = None
    await refresh()
    assert await cdp.evaluate("""[...document.querySelectorAll(
      'button[data-control-action]')].every(e=>e.disabled)""")
    assert not fixture.requests
    results["default_no_adapter_controls_disabled"] = True
    fixture.control.adapter = fixture.adapter
    await refresh()

    # Blocked qualification must remain a real server plan with no action request.
    fixture.qualified = False
    await begin("start")
    assert not fixture.actions() and not fixture.adapter.calls
    assert "blocked" in await cdp.evaluate("document.getElementById('message').textContent")
    results["blocked_qualification_no_action"] = True
    fixture.qualified = True
    await begin("start")
    assert len(fixture.actions()) == 1 and fixture.requests[-1]["status"] == 200
    assert [r["path"].rsplit("/", 1)[-1] for r in fixture.requests[-2:]] == ["plan", "action"]
    assert fixture.adapter.active == {"browser-service"}
    text = await cdp.evaluate("document.getElementById('services').textContent")
    assert "Availability unknown" in text and "currently runtime-applied: yes" in text
    results["start_plan_action_unknown_availability"] = True
    # Account metadata is not cleanup authority: its outage cannot hide Stop.
    await cdp.evaluate("""window.__accountOutageFetch=window.fetch;
      window.fetch=(url,options)=>url==='/api/accounts'
        ? Promise.resolve(new Response('synthetic metadata outage',{status:500}))
        : window.__accountOutageFetch(url,options);""")
    await refresh()
    assert await cdp.evaluate(f"""controlFresh
      && !document.querySelector({json.dumps(selector('stop'))}).disabled
      && document.getElementById('account-fields').disabled""")
    await cdp.evaluate("window.fetch=window.__accountOutageFetch")
    await refresh()
    results["account_metadata_failure_retained_stop_reachable"] = True

    before = len(fixture.actions())
    await begin("stop")
    assert await cdp.evaluate("""busy&&[...document.querySelectorAll(
      '#services button, #save, #add-service, #refresh')].every(e=>e.disabled)""")
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Escape",
                   code="Escape", windowsVirtualKeyCode=27)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Escape",
                   code="Escape", windowsVirtualKeyCode=27)
    await settled()
    assert len(fixture.actions()) == before
    assert await cdp.evaluate(
        "document.activeElement.dataset.controlAction==='stop'&&!document.getElementById('control-dialog').open")
    results["keyboard_escape_cancel_focus_no_action"] = True
    results["pending_review_disables_duplicate_actions_and_edits"] = True
    await confirm("reconnect")
    assert fixture.actions()[-1]["impact_acknowledged"]
    assert [c["action"] for c in fixture.adapter.calls[-2:]] == ["stop", "start"]
    results["reconnect_exact_target_impact_confirmed"] = True

    # Preserve a real dirty editor across refresh/error/sign-in.
    await click(cdp, 'button[data-service-id="browser-service"]')
    await cdp.evaluate("""(()=>{const p=document.getElementById('port');p.value='19099';
      p.dispatchEvent(new Event('input',{bubbles:true}));})()""")
    before = len(fixture.actions())
    await begin("stop")
    fixture.control._revision += 1  # Simulated concurrent coordinator change.
    await click(cdp, "#control-confirm")
    await settled()
    assert fixture.actions()[-1]["status"] == 409
    assert fixture.adapter.active == {"browser-service"}
    await refresh()
    assert len(fixture.actions()) == before + 1
    results["stale_control_rejected_then_refresh_no_retry"] = True

    before = len(fixture.actions())
    await begin("reconnect")
    fixture.document["services"]["19080"]["desired_revision"] += 1
    fixture.write_configuration()
    await click(cdp, "#control-confirm")
    await settled()
    assert fixture.actions()[-1]["status"] == 409
    await refresh()
    assert len(fixture.actions()) == before + 1
    results["stale_configuration_rejected_then_refresh_no_retry"] = True

    await confirm("stop")
    assert fixture.actions()[-1]["impact_acknowledged"] and not fixture.adapter.active
    fixture.adapter.fail_start = True
    before = len(fixture.actions())
    await begin("start")
    assert fixture.actions()[-1]["status"] == 503
    await refresh()
    assert len(fixture.actions()) == before + 1 and not fixture.adapter.active
    results["failed_action_no_retry"] = True
    fixture.adapter.fail_start = False
    fixture.lose_action_response = True
    before = len(fixture.actions())
    await begin("start")
    assert fixture.adapter.active == {"browser-service"}
    assert "uncertain" in await cdp.evaluate("document.getElementById('message').textContent")
    text = await cdp.evaluate("document.getElementById('status-services').textContent")
    assert "Stale last snapshot" in text and "currently runtime-applied: yes" not in text
    await refresh()
    assert len(fixture.actions()) == before + 1
    results["lost_success_response_no_retry"] = True

    # Invalidate actual server session through its authenticated logout boundary.
    await begin("stop")
    await cdp.evaluate("""fetch('/api/logout',{method:'POST',headers:{
      'X-Nexus-Session':sessionStorage.getItem('nexus.management.session'),
      'X-Nexus-CSRF':csrf,'Content-Type':'application/json'},body:'{}'}).then(r=>{
      if(!r.ok)throw Error('Fixture logout failed');})""")
    before = len(fixture.actions())
    await click(cdp, "#control-confirm")
    await settled()
    assert fixture.actions()[-1]["status"] == 401
    assert await cdp.evaluate("!document.getElementById('login').hidden&&document.activeElement.id==='token'")
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    await login(cdp, fixture)
    assert len(fixture.actions()) == before + 1 and fixture.adapter.active == {"browser-service"}
    assert await cdp.evaluate("document.getElementById('port').value==='19099'")
    results["expired_session_reauth_no_replay_dirty_draft_retained"] = True

    # Last applied intent must not masquerade as current admission.
    fixture.adapter.active.clear()  # Synthetic administrative stop.
    await refresh()
    text = await cdp.evaluate("document.getElementById('services').textContent")
    assert "last applied: 2" in text and "current admission: inactive" in text
    assert "currently runtime-applied: not confirmed" in text and "Availability unknown" in text
    results["last_applied_current_admission_separated"] = True
    fixture.document["port_map"] = {}
    fixture.document["services"] = {}
    fixture.write_configuration()
    await refresh()
    assert await cdp.evaluate(f"!!document.querySelector({json.dumps(selector('stop'))})")
    await confirm("stop")
    assert not fixture.adapter.active and fixture.actions()[-1]["status"] == 200
    results["desired_removed_retained_stop_reachable"] = True
    # Repair desired state, acquire fresh synthetic intent, then corrupt it.
    fixture.document["port_map"] = {"19080": "east"}
    fixture.document["services"] = {"19080": {"service_id": "browser-service",
        "desired_revision": 3, "endpoint_ids": ["east:alpha"]}}
    fixture.write_configuration()
    await refresh()
    await begin("start")
    fixture.state.config_path.write_text("{synthetically corrupt", encoding="utf-8")
    await refresh()
    assert await cdp.evaluate(f"""(()=>{{
      const stop=document.querySelector({json.dumps(selector('stop'))});
      const start=document.querySelector({json.dumps(selector('start'))});
      const reconnect=document.querySelector({json.dumps(selector('reconnect'))});
      return stop&&!stop.disabled&&start.disabled&&reconnect.disabled&&document.getElementById('save').disabled;
    }})()""")
    await confirm("stop")
    assert not fixture.adapter.active and fixture.actions()[-1]["status"] == 200
    results["corrupt_configuration_retained_stop_reachable"] = True
    fixture.write_configuration()
    await refresh()
    await begin("start")
    fixture.fail_configuration = True
    await refresh()
    assert await cdp.evaluate(f"""(()=>{{
      const stop=document.querySelector({json.dumps(selector('stop'))});
      const start=document.querySelector({json.dumps(selector('start'))});
      const reconnect=document.querySelector({json.dumps(selector('reconnect'))});
      return stop&&!stop.disabled&&start.disabled&&reconnect.disabled&&document.getElementById('save').disabled;
    }})()""")
    await confirm("stop")
    assert not fixture.adapter.active and fixture.actions()[-1]["status"] == 200
    results["configuration_fetch_failure_fresh_control_stop_reachable"] = True
    fixture.fail_configuration = False
    await refresh()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(asyncio.run(run(args)))
    except Exception:
        parser.exit(1, f"Control browser replay failed at {PHASE}; private details suppressed.\n")


if __name__ == "__main__":
    main()
