"""Read-only workspace trial against an explicitly authorized local instance.

The code arrives on stdin, never in argv, files, reports or error messages.
Reuses the existing isolated CDP transport; activates the real login form.
Does not create services, import profiles or invoke VPN controls.
"""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from management_browser_smoke import CDP, origin
import aiohttp


def qualify_workspace(report):
    mutations = [
        r for r in report["requests"]
        if r["method"] not in {"GET", "HEAD", "OPTIONS"}
    ]
    if mutations != [{"path": "/api/login", "method": "POST", "status": 200}]:
        raise RuntimeError("unexpected_trial_mutation")
    expected_reads = {
        "/api/inventory", "/api/status", "/api/configuration",
        "/api/accounts", "/api/service-control",
    }
    successful_reads = {
        r["path"] for r in report["requests"]
        if r["method"] == "GET" and r["status"] == 200
    }
    if not expected_reads <= successful_reads:
        raise RuntimeError("workspace_read_incomplete")
    if not all(report[key] is True for key in (
        "initial_login_visible", "login_form_submitted",
        "authenticated_workspace", "token_input_cleared",
    )):
        raise RuntimeError("login_form_contract_failed")


async def run(browser, output, url, *, handoff=False):
    base = origin(url)
    output.mkdir(exist_ok=False)
    profile = output / "browser-profile"
    if handoff:
        # A real operator session belongs under the OS user's private profile,
        # never in a source/evidence directory that might later be published.
        profile = Path(tempfile.mkdtemp(
            prefix="nexus-server-handoff-",
            dir=Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode",
        ))
    report = {
        "outcome": "HOLD", "origin": base, "login_form_submitted": False,
        "authenticated_workspace": False, "runtime_actions": 0,
        "scope": "Actual existing trial instance; real browser login DOM handler and read-only workspace.",
    }
    process = None
    token = ""
    handed_off = False
    phase = "browser-start"
    try:
        process = subprocess.Popen([
            str(browser), *([] if handoff else ["--headless=new"]),
            "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
            f"--user-data-dir={profile}", "--no-first-run",
            "--no-default-browser-check", "--disable-background-networking",
            "--disable-component-update", "about:blank",
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        async with asyncio.timeout(60):
            while not (profile / "DevToolsActivePort").exists():
                if process.poll() is not None:
                    raise RuntimeError("browser_unavailable")
                await asyncio.sleep(.1)
            port = int((profile / "DevToolsActivePort").read_text().splitlines()[0])
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=15), trust_env=False
            ) as http:
                async with http.get(f"http://127.0.0.1:{port}/json/list") as response:
                    targets = await response.json()
                page = next(t for t in targets if t["type"] == "page")
                async with http.ws_connect(page["webSocketDebuggerUrl"]) as socket:
                    cdp = CDP(socket, base)
                    await cdp.call("Fetch.enable", patterns=[{"urlPattern": "*"}])
                    await cdp.call("Page.enable")
                    await cdp.call("Page.navigate", url=base)
                    if handoff:
                        # The shared render settle waits for animation frames;
                        # activate the operator's tab rather than relaxing its
                        # readiness oracle on an occluded/background window.
                        await cdp.call("Page.bringToFront")
                    phase = "login-form"
                    await cdp.settle(
                        "document.readyState==='complete' && !!document.getElementById('token')"
                    )
                    report["initial_login_visible"] = await cdp.evaluate(
                        "!document.getElementById('login').hidden"
                    )
                    if handoff:
                        report["handoff_document_visible"] = await cdp.evaluate(
                            "document.visibilityState==='visible'"
                        )
                        if not report["handoff_document_visible"]:
                            raise RuntimeError("operator_document_not_visible")
                    token = sys.stdin.readline().strip()
                    if len(token) != 43 or any(
                        c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-"
                        for c in token
                    ):
                        raise RuntimeError("trial_code_unavailable")
                    # Observe request identity/status only, never bodies or credentials.
                    await cdp.evaluate("""(()=>{
                      window.trialRequests=[];
                      const original=window.fetch;
                      window.fetch=async(...args)=>{
                        const response=await original(...args);
                        window.trialRequests.push({
                          path:new URL(args[0],location.href).pathname,
                          method:(args[1]?.method||'GET').toUpperCase(),
                          status:response.status});
                        return response;
                      };
                    })()""")
                    await cdp.evaluate(
                        "(()=>{const box=document.getElementById('token');"
                        f"box.value={json.dumps(token)};"
                        "box.dispatchEvent(new Event('input',{bubbles:true}));"
                        "document.getElementById('login-form').requestSubmit();return true;})()"
                    )
                    token = ""
                    report["login_form_submitted"] = True
                    phase = "workspace"
                    await cdp.settle(
                        "!!document.getElementById('workspace') && "
                        "!document.getElementById('workspace').hidden && "
                        "typeof snapshot!=='undefined' && snapshot!==null"
                    )
                    report["authenticated_workspace"] = True
                    report["token_input_cleared"] = await cdp.evaluate(
                        "document.getElementById('token').value===''"
                    )
                    report["requests"] = await cdp.evaluate("window.trialRequests")
                    mutations = [
                        r for r in report["requests"]
                        if r["method"] not in {"GET", "HEAD", "OPTIONS"}
                    ]
                    report["runtime_actions"] = sum(
                        r["path"].startswith("/api/service-control/")
                        for r in mutations
                    )
                    qualify_workspace(report)
                    report["foreign_requests_blocked"] = cdp.blocked
                    report["outcome"] = "PASS_ACTUAL_BROWSER_LOGIN_AND_READONLY_WORKSPACE"
                    if handoff:
                        (output / "browser-custody-private.json").write_text(json.dumps({
                            "pid": process.pid, "profile": str(profile),
                            "ownership": "Operator handoff; keep the authenticated application open.",
                        }, indent=2) + "\n")
                        report["authenticated_browser_handed_to_operator"] = True
                        handed_off = True
                    else:
                        # Test-only mode clears its session; real operator mode
                        # must not consume a one-time code and then discard access.
                        await cdp.evaluate("sessionStorage.clear();true")
                        await cdp.call("Browser.close")
    except Exception:
        report["outcome"] = "HOLD"
        report["failure_phase"] = phase
        report["failure"] = "trial_incomplete_private_details_suppressed"
    finally:
        token = ""
        if process is not None and not handed_off:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                # Only the isolated browser process we started; never Nexus/WSH.
                process.terminate()
                process.wait(timeout=10)
        (output / "result.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
    return report["outcome"].startswith("PASS_")


if __name__ == "__main__":
    handoff = len(sys.argv) == 5 and sys.argv[4] == "--handoff"
    if len(sys.argv) != 4 and not handoff:
        raise SystemExit("browser, fresh output, loopback URL and optional --handoff required")
    raise SystemExit(0 if asyncio.run(run(
        Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], handoff=handoff,
    )) else 1)
