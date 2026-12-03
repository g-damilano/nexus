"""Installed diagnostic UI/HTTP replay; synthetic traffic, no VPN or host service.

Reuse the existing exact-process/loopback guard and CDP/layout harness.
Admission and executor outcomes are synthetic trusted test claims. Actual
runtime observer, history, authenticated API and installed browser UI are used.
"""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

from scripts.management_control_browser import (
    CDP, TEMP, Fixture, SafetyGuard, capture, click, installed_path, login,
)


class DiagnosticFixture(Fixture):
    def factory(self, store, profiles):
        from nexus.management.runtime_adapter import RuntimeServiceAdapter
        from nexus.management.service_control import ManagedServiceControl
        from nexus.runtime import NexusRuntime
        from nexus.runtime_config import ServiceConfig
        from nexus.utilities.vpn_registry import VPNRegistry
        self.runtime = NexusRuntime(
            port_map={19080: "east"}, services={19080: ServiceConfig(
                "browser-service", ("east:alpha",))}, dry_run=False,
            vpn_registry=VPNRegistry(regions_dir=profiles, port_region_map={19080: "east"}),
            dns_state_path=self.state.directory / "dns-unused.json")
        self.adapter = RuntimeServiceAdapter(self.runtime, store.snapshot()["revision"])
        self.clock = SimpleNamespace(wall=time.time(), tick=100.0)
        self.adapter.diagnostics.clock = lambda: self.clock.wall
        self.adapter.diagnostics.monotonic = lambda: self.clock.tick
        self.runtime._managed_active_service_ids.add("browser-service")
        self.proxy = self.runtime._create_proxy_controller(19080)
        self.runtime._controllers[19080] = self.proxy
        self.result = dict(status="success", endpoint="east:alpha", status_code=200,
                           execution_scope="live", body=b"SYNTHETIC PRIVATE BODY")
        self.proxy.proxy_executor.execute_transaction = AsyncMock(return_value=self.result)
        self.control = ManagedServiceControl(store, profiles, adapter=self.adapter)
        return self.control

    async def observe(self, status):
        self.result["status_code"] = status
        transaction = await self.proxy.wrap_transaction({"protocol": "http", "path": "/"})
        await self.proxy.execute_transaction(transaction)


async def exercise(cdp, fixture, output):
    scenarios, captures = {}, []
    async def refresh():
        await click(cdp, "#refresh")
        await cdp.settle("!busy")
    def contains(text):
        return f"document.getElementById('status-services').textContent.includes({json.dumps(text)})"
    await click(cdp, "#status-tab")
    assert await cdp.evaluate(contains("Availability unknown"))
    assert await cdp.evaluate(contains("History unavailable"))
    scenarios["empty_history_not_healthy"] = True
    await fixture.observe(503)
    await refresh()
    assert await cdp.evaluate(contains("Degraded · request incident"))
    assert await cdp.evaluate(contains("Open at last observation"))
    captures += await capture(cdp, output, "degraded")
    scenarios["runtime_to_http_to_incident_ui"] = True
    fixture.clock.tick += 1
    fixture.clock.wall += 1
    await fixture.observe(200)
    await refresh()
    assert await cdp.evaluate(contains("Available · last observed request"))
    assert await cdp.evaluate(contains("Resolved by a completed request"))
    assert "SYNTHETIC PRIVATE" not in await cdp.evaluate("document.body.textContent")
    captures += await capture(cdp, output, "available")
    scenarios["request_recovery_not_vpn_outage_claim"] = True
    fixture.clock.tick += 61
    fixture.clock.wall += 61
    await refresh()
    assert await cdp.evaluate(contains("Availability unknown"))
    assert await cdp.evaluate(contains("Recent request observations"))
    captures += await capture(cdp, output, "stale-history")
    scenarios["stale_history_preserved_unknown_gaps"] = True
    await fixture.observe(200)
    fixture.runtime.dry_run = True
    await refresh()
    assert await cdp.evaluate(contains("Availability unknown"))
    scenarios["dry_run_mode_never_live_health"] = True
    fixture.runtime.dry_run = False
    await fixture.observe(200)
    fixture.runtime._managed_active_service_ids.clear()
    await refresh()
    assert await cdp.evaluate(contains("Availability unknown"))
    scenarios["external_stop_invalidates_health"] = True
    assert await cdp.evaluate("document.querySelector('#status-tab').getAttribute('aria-current')==='page'")
    # Keyboard activation uses the native accessible link, not application internals.
    await cdp.evaluate("document.getElementById('control-tab').focus()")
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
    assert await cdp.evaluate("!document.getElementById('control').hidden")
    scenarios["keyboard_mode_navigation"] = True
    # Do this after captures: an exhausted CDP virtual-time budget pauses
    # rendering and is not an ordinary screenshot clock.
    fixture.runtime._managed_active_service_ids.add("browser-service")
    await fixture.observe(200)
    await refresh()
    await click(cdp, "#status-tab")
    await cdp.call("Emulation.setVirtualTimePolicy", policy="advance", budget=61000)
    await cdp.settle(contains("Availability unknown"))
    scenarios["browser_timer_expires_without_refresh"] = True
    return scenarios, captures


async def run(args, *, fixture_class=DiagnosticFixture, exercise_case=exercise):
    import aiohttp
    candidate = installed_path(args.installed)
    if any(n == "nexus" or n.startswith("nexus.") for n in sys.modules):
        raise RuntimeError("Select installed candidate before importing Nexus.")
    sys.path.insert(0, str(candidate))
    for key in tuple(os.environ):
        if key.startswith("NEXUS_") or key == "VPN_LIBRARY_PATH":
            del os.environ[key]
    output = Path(tempfile.mkdtemp(prefix="nexus-diagnostics-browser-", dir=TEMP))
    previous = Path.cwd()
    os.chdir(output)
    os.environ.update(NEXUS_LOG_DIR=str(output / "private-logs"), NEXUS_LOG_LEVEL="CRITICAL",
                      VPN_LIBRARY_PATH=str(output / "state/profiles"),
                      NEXUS_REGIONS_DIR=str(output / "state/profiles"))
    guard, process = SafetyGuard(), None
    sys.addaudithook(guard)
    profile = output / "owned-profile"
    try:
        fixture = fixture_class(output / "state")
        async with fixture.server(guard):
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
                    raise RuntimeError("Owned browser exited")
                await asyncio.sleep(.1)
            port = int((profile / "DevToolsActivePort").read_text().splitlines()[0])
            guard.ports.add(port)
            async with aiohttp.ClientSession(trust_env=False) as http:
                async with http.get(f"http://127.0.0.1:{port}/json/list") as response:
                    page = next(t for t in await response.json() if t["type"] == "page")
                async with http.ws_connect(page["webSocketDebuggerUrl"]) as ws:
                    cdp = CDP(ws, fixture.base)
                    await cdp.call("Fetch.enable", patterns=[{"urlPattern": "*"}])
                    await cdp.call("Page.enable")
                    await cdp.call("Page.addScriptToEvaluateOnNewDocument",
                                   source="window.__diagnosticErrors=0;addEventListener('error',()=>window.__diagnosticErrors++)")
                    await cdp.call("Page.navigate", url=fixture.base)
                    await cdp.settle("document.readyState==='complete'&&!!document.getElementById('token')")
                    await login(cdp, fixture)
                    scenarios, captures = await exercise_case(cdp, fixture, output)
                    errors = await cdp.evaluate("window.__diagnosticErrors")
                    assert errors == 0 and not guard.events and not cdp.blocked
                    assert all(not c["pageOverflow"] and not c["unnamedControls"]
                               and not c["smallTargets"] for c in captures)
                    report = dict(synthetic_only=True, scenarios=scenarios, captures=captures,
                        browser=await cdp.call("Browser.getVersion"), guard_events=guard.events,
                        blocked_page_requests=cdp.blocked, page_errors=errors,
                        scope="Real installed runtime observer/HTTP/UI; admission and execution mocked; no VPN",
                        limits="No actual zoom, full accessibility, platform install or live availability acceptance",
                        asset_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in (candidate / "nexus/management/static").iterdir() if p.is_file()})
                    (output / "report.json").write_text(json.dumps(report, indent=2))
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
        os.chdir(previous)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    print(asyncio.run(run(parser.parse_args())))
