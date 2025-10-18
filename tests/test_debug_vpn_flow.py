import asyncio
import socket
from types import SimpleNamespace

import pytest

from scripts import debug_vpn_flow


class _DummyConnection:
    dns_servers = ["10.0.0.53"]


@pytest.mark.asyncio
async def test_diagnose_dns_retries_with_ipv4(monkeypatch, capsys):
    host = "example.internal"
    loop = asyncio.get_running_loop()

    system_families: list[int] = []

    async def fake_getaddrinfo(hostname, port, *, family, type):  # type: ignore[override]
        system_families.append(family)
        if family == socket.AF_UNSPEC:
            raise socket.gaierror("temporary failure")
        return [(None, None, None, None, ("203.0.113.10", port))]

    monkeypatch.setattr(loop, "getaddrinfo", fake_getaddrinfo)

    resolver_calls: list[list[int]] = []

    class FakeResponse:
        addresses = ["198.51.100.20"]

    class FakeResolver:
        def __init__(self, nameservers):
            self.nameservers = nameservers
            self.calls: list[int] = []

        async def gethostbyname(self, hostname, family):
            self.calls.append(family)
            if family == socket.AF_UNSPEC:
                raise fake_aiodns.error.DNSError("temporary failure")
            return FakeResponse()

    def fake_dns_resolver(nameservers):
        resolver = FakeResolver(nameservers)
        resolver_calls.append(resolver.calls)
        return resolver

    fake_aiodns = SimpleNamespace(
        DNSResolver=fake_dns_resolver,
        error=SimpleNamespace(DNSError=RuntimeError),
    )

    monkeypatch.setattr(debug_vpn_flow, "aiodns", fake_aiodns)

    await debug_vpn_flow._diagnose_dns(
        _DummyConnection(),
        host,
        timeout=0.1,
        attempt_vpn_resolution=True,
    )

    captured = capsys.readouterr().out

    assert system_families == [socket.AF_UNSPEC, socket.AF_INET]
    assert resolver_calls[0] == [socket.AF_UNSPEC, socket.AF_INET]

    assert "System resolver lookup failed" in captured
    assert "Retrying with IPv4 only" in captured
    assert "System resolver addresses (IPv4-only fallback)" in captured
    assert "VPN resolver addresses via" in captured and "IPv4-only fallback" in captured
