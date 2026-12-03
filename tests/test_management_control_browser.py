"""Pure harness checks; actual browser replay is an explicit separate command."""
import asyncio
from pathlib import Path
import subprocess

import pytest

from scripts.management_control_browser import Fixture, SafetyGuard, installed_path


@pytest.mark.parametrize("event,args", [
    ("socket.connect", (None, ("example.invalid", 443))),
    ("socket.connect", (None, ("127.0.0.1", 443))),
    ("socket.bind", (None, ("0.0.0.0", 0))),
    ("socket.getaddrinfo", ("example.invalid", 443)),
    ("socket.sendto", (None, ("127.0.0.1", 19000))),
    ("subprocess.Popen", ("openvpn", ["openvpn", "--help"], None, None)),
    ("os.system", ("openvpn",)),
])
def test_guard_rejects_foreign_network_and_processes(event, args):
    guard = SafetyGuard()
    guard.ports.add(19000)
    with pytest.raises(RuntimeError, match="guard blocked"):
        guard(event, args)
    assert guard.events == [event]


def test_guard_permits_only_explicit_loopback_ports_and_exact_browser_argv():
    guard = SafetyGuard()
    guard.ports.add(19000)
    guard.browser_command = ("private-browser", "--headless", "--private-profile")
    for event, args in [
        ("socket.bind", (None, ("127.0.0.1", 0))),
        ("socket.connect", (None, ("127.0.0.1", 19000))),
        ("socket.getaddrinfo", ("127.0.0.1", 19000)),
        ("subprocess.Popen", ("private-browser", list(guard.browser_command), None, None)),
        ("subprocess.Popen", ("private-browser", subprocess.list2cmdline(guard.browser_command), None, None)),
    ]:
        guard(event, args)
    assert not guard.events
    with pytest.raises(RuntimeError):
        guard("subprocess.Popen", ("private-browser", ["private-browser", "openvpn"], None, None))


def test_source_checkout_is_not_an_installed_candidate():
    with pytest.raises(ValueError, match="separate installed"):
        installed_path(Path(__file__).resolve().parents[1] / "src")


def test_simulated_fixture_uses_real_coordinator_without_vpn(tmp_path):
    from nexus.management.configuration import ConfigurationStore
    fixture = Fixture(tmp_path)
    control = fixture.factory(ConfigurationStore(fixture.state.config_path), fixture.state.profiles_path)
    def args(action):
        state = control.snapshot()
        return dict(service_id="browser-service", action=action,
                    expected_configuration_revision=state["configuration_revision"] or "",
                    expected_control_revision=state["control_revision"])

    async def scenario():
        fixture.qualified = False
        assert not (await control.plan(**args("start")))["allowed"]
        assert not fixture.adapter.calls
        fixture.qualified = True
        await control.act(**args("start"))
        row = control.snapshot()["services"][0]
        assert row["runtime_applied"] and row["observed"]["availability"] == "unknown"
        fixture.state.config_path.write_text("{corrupt", encoding="utf-8")
        plan = await control.plan(**args("stop"))
        assert plan["allowed"] and plan["impact"]["routing_dependents"] == ["synthetic-routing-peer"]
        await control.act(**args("stop"), impact_token=plan["impact_token"])
        assert not fixture.adapter.active
        assert [c["action"] for c in fixture.adapter.calls] == ["start", "stop"]
    asyncio.run(scenario())
