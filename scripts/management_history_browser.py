"""Guarded installed authenticated-server restart/recovery replay, no VPN.

Fresh app/runtime-adapter objects and real private disk history cross server
restarts. Admission and terminal execution remain synthetic, not kernel evidence.
"""
import argparse
import asyncio
from contextlib import asynccontextmanager
from dataclasses import replace
import json
from pathlib import Path
import socket
import time
from unittest.mock import AsyncMock

from scripts.management_control_browser import capture, click, login
from scripts.management_diagnostics_browser import DiagnosticFixture, run


class HistoryFixture(DiagnosticFixture):
    def factory(self, store, profiles):
        control = super().factory(store, profiles)
        service = self.runtime.services[19080]
        self.runtime.services[19080] = replace(service,
            desired_revision=self.document["services"]["19080"]["desired_revision"])
        self.proxy = self.runtime._create_proxy_controller(19080)
        self.runtime._controllers[19080] = self.proxy
        self.proxy.proxy_executor.execute_transaction = AsyncMock(return_value=self.result)
        self.adapter.diagnostics.clock = time.time
        return control

    async def _start(self, guard, *, port=0):
        from aiohttp import web
        from nexus.management.server import create_app
        self.listener = socket.socket()
        self.listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.listener.bind(("127.0.0.1", port))
        self.port = self.listener.getsockname()[1]
        guard.ports.add(self.port)
        self.base = f"http://127.0.0.1:{self.port}"
        self.runner = web.AppRunner(create_app(self.state, port=self.port,
                                               control_factory=self.factory), access_log=None)
        await self.runner.setup()
        await web.SockSite(self.runner, self.listener).start()

    @asynccontextmanager
    async def server(self, guard):
        self.guard = guard
        try:
            await self._start(guard)
            yield self
        finally:
            await self.runner.cleanup()
            self.listener.close()

    async def restart(self):
        from nexus.management.bootstrap import prepare_state
        port = self.port
        await self.runner.cleanup()
        self.listener.close()
        self.state = prepare_state(self.state.directory)
        await self._start(self.guard, port=port)


async def exercise(cdp, fixture, output):
    scenarios, captures = {}, []
    async def refresh():
        await click(cdp, "#refresh")
        await cdp.settle("!busy")
    def text(value):
        return f"document.getElementById('status-services').textContent.includes({json.dumps(value)})"
    async def restarted():
        await fixture.restart()
        await refresh()
        assert await cdp.evaluate("!document.getElementById('login').hidden")
        await login(cdp, fixture)
        await click(cdp, "#status-tab")
    await click(cdp, "#status-tab")
    await fixture.observe(503)
    await refresh()
    assert await cdp.evaluate(text("Open at last observation"))
    assert await cdp.evaluate(text("Private retained history"))
    scenarios["incident_saved_from_runtime_through_authenticated_api"] = True
    canonical = {p: p.read_bytes() for p in (
        fixture.state.config_path, fixture.state.identity_path, fixture.state.key_path)}
    await restarted()
    assert await cdp.evaluate(text("Availability unknown"))
    assert await cdp.evaluate(text("before restart"))
    assert await cdp.evaluate(text("Coverage lost · recovery unknown"))
    assert not await cdp.evaluate(text("Resolved by a completed request"))
    assert await cdp.evaluate(text("Recorded coverage gaps"))
    captures += await capture(cdp, output, "restart-gap")
    scenarios["restart_reauth_historical_only_no_recovery_inference"] = True
    assert all(p.read_bytes() == raw for p, raw in canonical.items())
    scenarios["configuration_identity_and_key_preserved"] = True
    await fixture.observe(200)
    await refresh()
    assert await cdp.evaluate(text("Available · last observed request"))
    assert await cdp.evaluate(text("Coverage lost · recovery unknown"))
    assert not await cdp.evaluate(text("Resolved by a completed request"))
    captures += await capture(cdp, output, "new-generation-sample")
    scenarios["new_process_success_cannot_resolve_prior_incident"] = True
    fixture.document["services"]["19080"]["desired_revision"] += 1
    fixture.write_configuration()
    await restarted()
    assert await cdp.evaluate(text("Availability unknown"))
    await fixture.observe(200)
    await refresh()
    assert await cdp.evaluate(text("prior configuration/route generation"))
    captures += await capture(cdp, output, "configuration-isolation")
    scenarios["configuration_generations_separate_in_actual_ui"] = True
    path = fixture.adapter.diagnostics._store.path
    bad = b'{"schema":999,"synthetic":"preserve-invalid-bytes"}'
    path.write_bytes(bad)
    await restarted()
    assert await cdp.evaluate(text("History storage unavailable"))
    assert await cdp.evaluate(text("Availability unknown"))
    assert path.read_bytes() == bad
    captures += await capture(cdp, output, "corrupt-history-hold")
    scenarios["corrupt_history_preserved_disclosed_not_auto_reset"] = True
    scenarios["restart_reuses_application_schema_and_private_store"] = True
    return scenarios, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    output = asyncio.run(run(parser.parse_args(),
                             fixture_class=HistoryFixture, exercise_case=exercise))
    report = json.loads((output / "report.json").read_text())
    report["restart_scope"] = ("Fresh app/runtime-adapter instances and real HTTP listener/session restart "
                              "in one Python process; private bytes persist, not power-loss/process-kill qualification.")
    (output / "report.json").write_text(json.dumps(report, indent=2))
    print(output)
