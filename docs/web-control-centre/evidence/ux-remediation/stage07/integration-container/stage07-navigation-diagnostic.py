"""Read-only initial navigation diagnosis; exact origin guard, no login token."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

sys.path.insert(0, "G:/NexusQualification/integrate-ux-docker-v1")
import aiohttp
from scripts.management_browser_smoke import CDP
from scripts.management_browser_zoom import prepare_profile
from scripts.management_control_browser import SafetyGuard


async def main():
    stage = Path("G:/NexusQualification") / ("stage07-navigation-" + uuid.uuid4().hex[:12])
    stage.mkdir()
    profile = stage / "profile"
    prepare_profile(profile, 1)
    base = "http://127.0.0.1:18794"
    report = {"scope": "Initial navigation only; no login or mutation",
              "origin": base, "events": [], "replies": [], "outcome": "RUNNING"}
    command = ["C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new",
               "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
               f"--user-data-dir={profile}", "--window-size=1440,900",
               "--force-device-scale-factor=1", "--no-first-run",
               "--no-default-browser-check", "--disable-background-networking",
               "--disable-component-update", "about:blank"]
    guard = SafetyGuard()
    guard.ports.add(18794)
    guard.browser_command = tuple(command)
    sys.addaudithook(guard)
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if (profile / "DevToolsActivePort").exists():
                break
            if process.poll() is not None:
                raise RuntimeError("Owned browser exited")
            await asyncio.sleep(.1)
        port = int((profile / "DevToolsActivePort").read_text().splitlines()[0])
        guard.ports.add(port)
        async with aiohttp.ClientSession(trust_env=False, timeout=aiohttp.ClientTimeout(total=20)) as http:
            for path in ("/health", "/"):
                async with http.get(base + path, allow_redirects=False) as response:
                    data = await response.read()
                    report.setdefault("http", []).append(
                        {"path": path, "status": response.status, "sha256": hashlib.sha256(data).hexdigest()})
            async with http.get(f"http://127.0.0.1:{port}/json/list") as response:
                targets = await response.json()
            page = next(t for t in targets if t["type"] == "page")
            async with http.ws_connect(page["webSocketDebuggerUrl"]) as socket:
                class TraceSocket:
                    async def send_json(self, message):
                        report.setdefault("commands", []).append(message["method"])
                        await socket.send_json(message)

                    async def receive_json(self):
                        message = await socket.receive_json()
                        if "method" in message:
                            row = {"method": message["method"]}
                            if message["method"] == "Fetch.requestPaused":
                                row["same_origin"] = message["params"]["request"]["url"].startswith(base + "/")
                            report["events"].append(row)
                        if "id" in message:
                            report["replies"].append({"id": message["id"], "error": "error" in message})
                        return message

                cdp = CDP(TraceSocket(), base)
                await cdp.call("Fetch.enable", patterns=[{"urlPattern": "*"}])
                await cdp.call("Page.enable")
                report["navigate"] = await cdp.call("Page.navigate", url=base)
                await cdp.settle("document.readyState==='complete' && !!document.getElementById('login')")
                report.update(outcome="PASS_INITIAL_NAVIGATION", blocked=cdp.blocked)
    except Exception as exc:
        report.update(outcome="FAIL_INITIAL_NAVIGATION", failure_type=type(exc).__name__)
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        report["owned_browser_exit"] = process.returncode
        (stage / "result.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
        print(json.dumps({"stage": str(stage), **report}, indent=2))


asyncio.run(main())
