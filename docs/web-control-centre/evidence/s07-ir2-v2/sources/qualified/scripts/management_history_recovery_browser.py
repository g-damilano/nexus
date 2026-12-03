"""Guarded installed encrypted-download/upload/preview/repair UI replay."""
import argparse
import asyncio
import base64
import json
from pathlib import Path
import socket

from scripts.management_control_browser import capture, click, login
from scripts.management_diagnostics_browser import run
from scripts.management_history_browser import HistoryFixture


class RecoveryFixture(HistoryFixture):
    async def _start(self, guard, *, port=0):
        from aiohttp import web
        from nexus.management.server import create_app
        self.listener = socket.socket()
        self.listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.listener.bind(("127.0.0.1", port))
        self.port = self.listener.getsockname()[1]
        guard.ports.add(self.port)
        self.base = f"http://127.0.0.1:{self.port}"
        self.api_calls = []
        self.lose_repair_response = False
        app = create_app(self.state, port=self.port, control_factory=self.factory)
        @web.middleware
        async def record(request, handler):
            response = await handler(request)
            if request.path.startswith("/api/history/") or request.path == "/api/service-control/action":
                entry = dict(path=request.path, status=response.status)
                self.api_calls.append(entry)  # No tokens, uploads or headers.
                if request.path.endswith("/confirm") and self.lose_repair_response and response.status == 200:
                    self.lose_repair_response = False
                    entry["delivered_status"] = 502
                    return web.Response(status=502, text="Synthetic lost repair response")
            return response
        app.middlewares.insert(0, record)
        self.runner = web.AppRunner(app, access_log=None)
        await self.runner.setup()
        await web.SockSite(self.runner, self.listener).start()


async def upload(cdp, path):
    document = await cdp.call("DOM.getDocument")
    node = await cdp.call("DOM.querySelector", nodeId=document["root"]["nodeId"], selector="#history-file")
    await cdp.call("DOM.setFileInputFiles", nodeId=node["nodeId"], files=[str(path.resolve())])


async def exercise(cdp, fixture, output):
    scenarios, captures = {}, []
    canonical = {p: p.read_bytes() for p in (fixture.state.key_path, fixture.state.identity_path)}
    def includes(id, text):
        return f"document.getElementById({json.dumps(id)}).textContent.includes({json.dumps(text)})"
    async def refresh():
        await click(cdp, "#refresh")
        await cdp.settle("!busy")
    async def preview():
        await click(cdp, "#history-preview")
        await cdp.settle("document.getElementById('history-dialog').open&&!document.getElementById('history-confirm').disabled")
    def confirmations():
        return len([r for r in fixture.api_calls if r["path"].endswith("/confirm")])
    await fixture.observe(503)
    await refresh()
    await click(cdp, "#status-tab")
    await click(cdp, "#history-tools > summary")
    downloads = output / "owned-downloads"
    downloads.mkdir()
    await cdp.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads))
    await click(cdp, "#history-export")
    await cdp.settle("!busy")
    backup = downloads / "nexus-history.nxbak"
    for _ in range(100):
        if backup.is_file():
            break
        await asyncio.sleep(.05)
    envelope = json.loads(backup.read_bytes())
    assert set(envelope) == {"format", "content"}
    assert "browser-service" not in backup.read_text()
    scenarios["actual_encrypted_browser_download"] = True
    invalid = output / "invalid-backup.nxbak"
    invalid.write_text('{"format":1,"content":"synthetic-invalid"}')
    await upload(cdp, invalid)
    await click(cdp, "#history-preview")
    await cdp.settle("!busy")
    assert await cdp.evaluate(includes("history-result", "Backup is invalid"))
    scenarios["invalid_upload_rejected_no_repair"] = True
    path = fixture.adapter.diagnostics._store.path
    corrupt = b'{"schema":999,"synthetic-private":"evidence must survive"}'
    path.write_bytes(corrupt)
    await fixture.observe(503)  # Actual observer detects that its private writer changed.
    await refresh()
    await upload(cdp, backup)
    await preview()
    assert await cdp.evaluate("document.activeElement.id==='history-cancel'")
    assert await cdp.evaluate(includes("history-review", "1 retained sample"))
    assert await cdp.evaluate("document.getElementById('history-result').hidden")
    assert not await cdp.evaluate("document.getElementById('history-review').textContent.includes('synthetic-private')")
    captures += await capture(cdp, output, "repair-preview")
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape", windowsVirtualKeyCode=27)
    await cdp.settle("!busy&&!document.getElementById('history-dialog').open")
    assert path.read_bytes() == corrupt and confirmations() == 0
    assert await cdp.evaluate("document.activeElement.id==='history-preview'")
    scenarios["keyboard_cancel_no_confirmation_focus_restored"] = True
    await preview()
    fixture.write_configuration()
    fixture.state.config_path.write_text(fixture.state.config_path.read_text()+"\n")
    expected_configuration = fixture.state.config_path.read_bytes()
    await click(cdp, "#history-confirm")
    await cdp.settle("!busy")
    assert await cdp.evaluate(includes("history-result", "changed"))
    assert path.read_bytes() == corrupt
    scenarios["stale_configuration_preview_rejected"] = True
    await preview()
    await click(cdp, "#history-confirm")
    await cdp.settle("!busy")
    assert await cdp.evaluate(includes("history-result", "History restored as historical only"))
    assert await cdp.evaluate(includes("status-services", "Availability unknown"))
    assert await cdp.evaluate(includes("status-services", "Coverage lost · recovery unknown"))
    assert not await cdp.evaluate(includes("status-services", "Resolved by a completed request"))
    from nexus.management.history_recovery import HistoryRecovery
    helper = HistoryRecovery(fixture.state, fixture.adapter.diagnostics, fixture.control.store)
    archives = list(path.parent.glob("recovery-*.nxbak"))
    assert len(archives) == 1
    preserved = json.loads(helper._evidence_cipher.decrypt(archives[0].read_bytes()))
    assert base64.b64decode(preserved["main"]) == corrupt
    captures += await capture(cdp, output, "historical-repair-complete")
    scenarios["corrupt_evidence_preserved_and_only_historical_state_restored"] = True
    await upload(cdp, backup)
    await preview()
    fixture.lose_repair_response = True
    before = confirmations()
    await click(cdp, "#history-confirm")
    await cdp.settle("!busy")
    assert await cdp.evaluate(includes("history-result", "not confirmed"))
    await refresh()
    assert confirmations() == before + 1
    scenarios["lost_success_response_no_automatic_retry"] = True
    captures += await capture(cdp, output, "uncertain-repair-response")
    await upload(cdp, backup)
    await preview()
    await cdp.evaluate("""fetch('/api/logout',{method:'POST',headers:{
      'Content-Type':'application/json','X-Nexus-Session':session,'X-Nexus-CSRF':csrf},
      body:'{}'}).then(r=>{if(!r.ok)throw Error('Fixture logout failed')})""")
    before = confirmations()
    await click(cdp, "#history-confirm")
    await cdp.settle("!busy&&!document.getElementById('login').hidden")
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    await login(cdp, fixture)
    assert confirmations() == before + 1
    assert await cdp.evaluate("document.getElementById('history-file').files.length===0")
    scenarios["expired_session_reauth_clears_upload_and_never_replays"] = True
    assert all(p.read_bytes() == raw for p, raw in canonical.items())
    assert fixture.state.config_path.read_bytes() == expected_configuration
    assert fixture.runtime.active_service_ids == frozenset({"browser-service"})
    assert not fixture.runtime._started
    assert not any(r["path"] == "/api/service-control/action" for r in fixture.api_calls)
    scenarios["no_runtime_activation_or_configuration_restore"] = True
    return scenarios, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    print(asyncio.run(run(parser.parse_args(),
                         fixture_class=RecoveryFixture, exercise_case=exercise)))
