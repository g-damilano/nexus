"""Real Chromium 100%/200% zoom on an owned synthetic management instance.

Uses isolated Chromium profile preferences, not CSS zoom, pinch zoom, a smaller
emulated viewport or device emulation. No VPN/runtime action or config mutation.
This is a developer validation tool, not an installer or accessibility verdict.
"""
import argparse
import asyncio
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

import aiohttp
from scripts.management_browser_smoke import CDP, LAYOUT, origin
from scripts.management_control_browser import SafetyGuard


METRICS = """({
 innerWidth, innerHeight, outerWidth, outerHeight, devicePixelRatio,
 visualScale:visualViewport.scale,
 cssZoom:getComputedStyle(document.documentElement).zoom,
 bodyZoom:getComputedStyle(document.body).zoom
})"""


def prepare_profile(profile, factor):
    """Only create a new owned profile; never edit an existing browser profile."""
    if type(factor) is not int or factor not in (1, 2):
        raise ValueError("Only the qualified 100% and 200% factors are supported.")
    profile = Path(profile)
    profile.mkdir(mode=0o700)
    default = profile / "Default"
    default.mkdir(mode=0o700)
    preferences = {"partition": {"default_zoom_level": {
        "x": math.log(factor) / math.log(1.2)}}}
    # Chromium default-partition key is "x" + hex(empty relative path).
    # A scalar at default_zoom_level is ignored; it is not zoom evidence.
    (default / "Preferences").write_text(json.dumps(preferences), encoding="utf-8")
    return preferences


def qualify_zoom(normal, enlarged, methods):
    """Reject known CSS/pinch/device-proxy substitutes and ignored preferences."""
    forbidden = {"Emulation.setDeviceMetricsOverride",
                 "Emulation.setPageScaleFactor", "Emulation.setDeviceScaleFactor"}
    if forbidden.intersection(methods):
        raise ValueError("Device/pinch emulation cannot qualify browser zoom.")
    for value in (normal, enlarged):
        if (value["cssZoom"] != "1" or value["bodyZoom"] != "1"
                or type(value["visualScale"]) not in (int, float)
                or value["visualScale"] != 1):
            raise ValueError("CSS or visual-viewport scaling is not browser zoom.")
        if any(type(value[key]) not in (int, float) or not math.isfinite(value[key])
               or value[key] <= 0 for key in (
                   "innerWidth", "innerHeight", "outerWidth", "outerHeight", "devicePixelRatio")):
            raise ValueError("Missing or invalid browser dimensions.")
    if (normal["outerWidth"], normal["outerHeight"]) != (
            enlarged["outerWidth"], enlarged["outerHeight"]):
        raise ValueError("Physical browser window changed between comparisons.")
    if abs(enlarged["devicePixelRatio"] / normal["devicePixelRatio"] - 2) > .01:
        raise ValueError("Actual device-pixel ratio did not double.")
    for key in ("innerWidth", "innerHeight"):
        if abs(enlarged[key] * 2 - normal[key]) > 2:
            raise ValueError("CSS viewport did not halve at unchanged physical bounds.")
    return True


def qualify_guard_negative(observed):
    """CSP rejection alone is not proof that the CDP request guard executed."""
    if (type(observed.get("blocked_delta")) is not int
            or observed["blocked_delta"] != 1
            or observed.get("errorText") != "net::ERR_BLOCKED_BY_CLIENT"):
        raise ValueError("Page network guard failed its negative control.")
    return True


class RecordedCDP(CDP):
    def __init__(self, *args):
        super().__init__(*args)
        self.methods = []

    async def call(self, method, **params):
        self.methods.append(method)
        return await super().call(method, **params)


async def run(args):
    base = origin(args.url)
    approved = Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode"
    stage = args.stage.resolve()
    if not stage.is_relative_to(approved.resolve()):
        raise ValueError("Use an approved disposable stage, not an operator profile.")
    stage.mkdir(parents=True, exist_ok=False)
    token = args.token_file.read_text(encoding="utf-8").strip()
    if not token or len(token) > 256:
        raise ValueError("Invalid private bootstrap-token file.")
    guard = SafetyGuard()
    guard.ports.add(urlsplit(base).port)
    sys.addaudithook(guard)
    report = {"scope": "Actual installed application with synthetic state; browser zoom only",
              "outcome": "RUNNING", "captures": [], "methods": [], "method_sessions": [],
              "no_runtime_or_configuration_mutations_requested": True}
    capability = None
    phase = "initialize"
    try:
        for factor in (1, 2):
            phase = f"browser-{factor}"
            profile = stage / f"profile-{factor}"
            prepare_profile(profile, factor)
            command = [str(args.browser), "--headless=new",
                "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
                f"--user-data-dir={profile}", "--window-size=1440,900",
                "--force-device-scale-factor=1", "--no-first-run",
                "--no-default-browser-check", "--disable-background-networking",
                "--disable-component-update", "about:blank"]
            guard.browser_command = tuple(command)
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                for _ in range(100):
                    if (profile / "DevToolsActivePort").exists():
                        break
                    if process.poll() is not None:
                        raise RuntimeError("Owned browser exited during startup.")
                    await asyncio.sleep(.1)
                port = int((profile / "DevToolsActivePort").read_text().splitlines()[0])
                guard.ports.add(port)
                async with aiohttp.ClientSession(trust_env=False,
                        timeout=aiohttp.ClientTimeout(total=20)) as http:
                    async with http.get(f"http://127.0.0.1:{port}/json/list") as response:
                        targets = await response.json()
                    page = next(t for t in targets if t["type"] == "page")
                    async with http.ws_connect(page["webSocketDebuggerUrl"]) as socket:
                        cdp = RecordedCDP(socket, base)
                        report["method_sessions"].append(cdp.methods)
                        await cdp.call("Fetch.enable", patterns=[{"urlPattern": "*"}])
                        await cdp.call("Page.enable")
                        await cdp.call("Page.navigate", url=base)
                        await cdp.settle("document.readyState==='complete' && !!document.getElementById('login')")
                        phase = f"authenticate-{factor}"
                        if capability is None:
                            capability = await cdp.evaluate(f"""(async()=>{{
                              const r=await fetch('/api/login',{{method:'POST',
                              headers:{{'Content-Type':'application/json'}},
                              body:JSON.stringify({{token:{json.dumps(token)}}})}});
                              if(!r.ok)throw Error('Login failed');
                              return (await r.json()).session;}})()""")
                            token = ""
                        await cdp.evaluate(
                            f"sessionStorage.setItem('nexus.management.session',{json.dumps(capability)})")
                        await cdp.call("Page.reload")
                        await cdp.settle("!!document.getElementById('workspace') && !document.getElementById('workspace').hidden && snapshot!==null")
                        row = {"factor": factor, "metrics": await cdp.evaluate(METRICS),
                               "browser": await cdp.call("Browser.getVersion"), "states": {}}
                        report["captures"].append(row)
                        for state in ("control", "status"):
                            phase = f"capture-{factor}-{state}"
                            await cdp.evaluate(f"document.getElementById('{state}-tab').click()")
                            await cdp.settle(f"!document.getElementById('{state}').hidden")
                            layout = json.loads(await cdp.evaluate(LAYOUT))
                            image = await cdp.call("Page.captureScreenshot", format="png")
                            image_bytes = base64.b64decode(image["data"])
                            image_name = f"{factor}00-percent-{state}.png"
                            (stage / image_name).write_bytes(image_bytes)
                            row["states"][state] = {
                                "layout": layout, "screenshot": image_name,
                                "screenshot_sha256": hashlib.sha256(image_bytes).hexdigest()}
                        if cdp.blocked:
                            raise RuntimeError("Application requested a forbidden page resource.")
                        row["blocked_application_requests"] = 0
                        # A page fetch is intercepted first by the application's
                        # stricter connect-src 'self' CSP, not by this CDP guard.
                        # Top-level navigation reaches the Fetch boundary without
                        # weakening CSP or connecting to another loopback service.
                        blocked_before = cdp.blocked
                        denied_port = 65533 if urlsplit(base).port == 65534 else 65534
                        negative = await cdp.call("Page.navigate",
                            url=f"http://127.0.0.1:{denied_port}/forbidden")
                        row["guard_negative_expected"] = {
                            "blocked_delta": 1, "errorText": "net::ERR_BLOCKED_BY_CLIENT"}
                        row["guard_negative_observed"] = {
                            "blocked_delta": cdp.blocked - blocked_before,
                            "errorText": negative.get("errorText")}
                        qualify_guard_negative(row["guard_negative_observed"])
                        row["cross_origin_guard_negative_control"] = "PASS"
                        if factor == 1:
                            async with http.get(base + "/app.js", allow_redirects=False) as response:
                                if response.status != 200:
                                    raise RuntimeError("Installed application asset unavailable.")
                                report["app_js_sha256"] = hashlib.sha256(await response.read()).hexdigest()
            finally:
                try:
                    process.terminate()
                except ProcessLookupError:
                    pass
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        report["methods"] = [method for session_methods in report["method_sessions"]
                             for method in session_methods]
        qualify_zoom(report["captures"][0]["metrics"],
                     report["captures"][1]["metrics"], report["methods"])
        report["actual_browser_zoom_200"] = "PASS_SCOPED"
        report["outcome"] = "PASS"
    except Exception as error:
        report.update(outcome="FAIL", failure_type=type(error).__name__, failure_phase=phase)
        raise
    finally:
        report["methods"] = [method for session_methods in report["method_sessions"]
                             for method in session_methods]
        report["guard_events"] = guard.events
        report["capability_not_exported"] = True
        (stage / "report.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
        print(str(stage), flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--token-file", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--stage", required=True, type=Path)
    asyncio.run(run(parser.parse_args()))
