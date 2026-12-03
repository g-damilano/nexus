"""Packaged launcher tests; no real FD, signal, root, service or Linux operations."""
import asyncio
from copy import deepcopy
from types import SimpleNamespace

import pytest

from nexus.management import probe_service as service
from nexus.management.qualification import ProbeTarget
from nexus.management.service_control import ServiceIntent


@pytest.fixture
def policydata():
    return dict(version=1, enabled=True, namespace="nexus-probe-test", namespace_identity=[10, 20],
                management_uid=1001, environment_revision="synthetic-environment",
                destination=dict(dns_server="192.0.2.53", hostname="probe.invalid", address="192.0.2.80"),
                issued_at=100., expires_at=160., recovery=False, configuration_revision="c" * 64,
                account_revision="d" * 64, service_id="svc", fingerprints={"North:a": "f" * 64})


@pytest.fixture
def source(policydata):
    return SimpleNamespace(clock=lambda: 100., current=lambda: service.parse_policy(policydata, 100.))


def target():
    return ProbeTarget(ServiceIntent("svc", "c" * 64, 1, 18080, ("North:a",), "North"),
                       "North:a", "f" * 64, "d" * 64, "synthetic-environment", 100.)


@pytest.mark.parametrize("changes", [
    {"enabled": 1}, {"recovery": 1}, {"management_uid": 0}, {"management_uid": True},
    {"namespace_identity": [True, 20]}, {"namespace": "nexus-probe-../x"},
    {"expires_at": 100.}, {"expires_at": 401.}, {"issued_at": 101.},
    {"expires_at": float("nan")}, {"configuration_revision": "unverified"},
    {"fingerprints": {}}, {"fingerprints": {"North:a": "bad"}}, {"command": ["sh"]},
    {"destination": {"dns_server": "localhost", "hostname": "x", "address": "192.0.2.80"}},
])
def test_root_policy_rejects_forged_stale_ambiguous_or_excessive_permission(policydata, changes):
    with pytest.raises(ValueError):
        service.parse_policy(policydata | changes, 100.)


def test_default_policy_is_literal_disabled_no_implicit_approval():
    assert service.parse_policy({"version": 1, "enabled": False}, 100.) is None
    for disabled in (0, None, "false"):
        with pytest.raises(ValueError):
            service.parse_policy({"version": 1, "enabled": disabled}, 100.)


def test_exact_scope_and_fresh_binding_required_by_all_factory_grants(source, policydata, monkeypatch):
    from dataclasses import replace
    monkeypatch.setattr(service, "_management_uid", lambda: 1001)
    owner = service.build_supervisor(source)
    item = target()
    assert owner.permission_provider(owner).authorized is True
    assert owner.permission_provider(owner).recovery is False
    assert owner.broker.authorization_provider(1001, item) is True
    assert owner.driver.authorization_provider(item).authorized is True
    assert owner.broker.authorization_provider(1001, replace(item, account_revision="foreign")) is False
    widened = replace(item, intent=replace(item.intent, endpoint_ids=("North:a", "West:x")))
    assert owner.broker.authorization_provider(1001, widened) is False
    assert owner.driver.work_directory is None and owner._active is False
    policydata["enabled"] = False
    with pytest.raises(ValueError):
        owner.permission_provider(owner)


@pytest.mark.parametrize("field,value", [
    ("namespace_identity", [10, 21]), ("environment_revision", "changed"),
    ("management_uid", 1002), ("destination", dict(dns_server="192.0.2.54",
      hostname="probe.invalid", address="192.0.2.80")),
])
def test_policy_binding_change_cannot_silently_reconfigure_existing_driver(source, policydata, monkeypatch,
                                                                          field, value):
    monkeypatch.setattr(service, "_management_uid", lambda: 1001)
    owner = service.build_supervisor(source)
    policydata[field] = value
    with pytest.raises(ValueError):
        owner.permission_provider(owner)
    with pytest.raises(ValueError):
        owner.driver.authorization_provider(target())


@pytest.mark.parametrize("environ", [
    {}, {"LISTEN_PID": "foreign", "LISTEN_FDS": "1", "LISTEN_FDNAMES": "nexus-probe"},
    {"LISTEN_FDS": "2"}, {"LISTEN_PID": "1", "LISTEN_FDS": "1", "LISTEN_FDNAMES": "http"},
])
def test_invalid_activation_does_not_touch_descriptor(environ, monkeypatch):
    def forbidden(*args):
        raise AssertionError("descriptor must not be touched")
    monkeypatch.setattr(service.os, "dup", forbidden)
    with pytest.raises(service.ServiceError):
        service.activation_socket(environ)


def test_activation_duplicates_only_fd3_closes_inheritance_and_consumes_metadata(monkeypatch):
    from nexus.management import probe_socket
    closed, inherited, calls = [], [], []
    class Socket:
        family = 1
        type = 1
        def getsockname(self):
            return service.SOCKET_PATH
        def getsockopt(self, *args):
            return 1
        def close(self):
            closed.append("socket")
    def duplicate(fd):
        calls.append(fd)
        return 9
    monkeypatch.setattr(service.os, "dup", duplicate)
    monkeypatch.setattr(service.os, "set_inheritable", lambda fd, value: inherited.append((fd, value)))
    monkeypatch.setattr(service.socket, "AF_UNIX", 1, raising=False)
    monkeypatch.setattr(service.socket, "socket", lambda **kw: Socket())
    monkeypatch.setattr(probe_socket, "_protected_socket_path", lambda path: (1, 2))
    environ = dict(LISTEN_PID=str(service.os.getpid()), LISTEN_FDS="1", LISTEN_FDNAMES="nexus-probe")
    sock = service.activation_socket(environ)
    assert calls == [3] and inherited == [(9, False), (3, False)]
    assert not environ and not closed
    sock.close()


@pytest.mark.parametrize("raw", [b'{"version":1,"enabled":false,"enabled":true}',
                                 b'{"x":NaN}', b'{"x":Infinity}'])
def test_policy_json_cannot_smuggle_duplicate_or_nonfinite_authority(raw):
    with pytest.raises(ValueError):
        service._json(raw)


def test_policy_file_hot_reload_reads_actual_private_fixture_bytes(policydata, tmp_path, monkeypatch):
    import json
    from nexus.management import probe_custody
    monkeypatch.setattr(probe_custody, "root_directory", lambda *args, **kwargs: None)
    monkeypatch.setattr(probe_custody, "root_file", lambda *args, **kwargs: None)
    path = tmp_path / "approval.json"
    path.write_text(json.dumps(policydata))
    source = service.PolicyFile(path, clock=lambda: 100.)
    assert source.current().allows(target())
    path.write_text('{"version":1,"enabled":false}')
    assert source.current() is None
    path.write_text('{"version":1,"enabled":false,"enabled":true}')
    with pytest.raises(ValueError):
        source.current()


def test_policy_file_does_not_read_unbounded_data(tmp_path, monkeypatch):
    from nexus.management import probe_custody
    monkeypatch.setattr(probe_custody, "root_directory", lambda *args, **kwargs: None)
    monkeypatch.setattr(probe_custody, "root_file", lambda *args, **kwargs: None)
    path = tmp_path / "approval.json"
    path.write_bytes(b" " * 16385)
    with pytest.raises(ValueError):
        service.PolicyFile(path, clock=lambda: 100.).current()


class Owner:
    def __init__(self, state="ready"):
        self._active = False
        self.state = state
        self.calls = []
    async def prepare(self):
        self._active = True
        self.calls.append("prepare")
        return {"state": self.state}
    async def serve(self, listener, path):
        self.calls.append("serve")
    async def recover(self):
        self.calls.append("recover")
    async def shutdown(self, **kwargs):
        self.calls.append("shutdown")
        self._active = False
        return {"state": "stopped"}


@pytest.mark.asyncio
async def test_service_drains_on_stop_without_installing_or_enabling_units(source, monkeypatch):
    owner, closed = Owner(), []
    sock = SimpleNamespace(close=lambda: closed.append(True))
    monkeypatch.setattr(service.sys, "platform", "linux")
    monkeypatch.setattr(service.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(service, "activation_socket", lambda: sock)
    monkeypatch.setattr(service, "build_supervisor", lambda policy: owner)
    stop = asyncio.Event()
    original = owner.serve
    async def serve(listener, path):
        await original(listener, path)
        stop.set()
    owner.serve = serve
    assert await service.run_service(source, stop=stop) == 0
    assert owner.calls == ["prepare", "serve", "shutdown"] and closed == [True]


@pytest.mark.asyncio
async def test_recovery_requires_separate_mode_and_never_adopts_socket(source, monkeypatch):
    owner = Owner("recovery_required")
    monkeypatch.setattr(service.sys, "platform", "linux")
    monkeypatch.setattr(service.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(service, "build_supervisor", lambda policy: owner)
    monkeypatch.setattr(service, "activation_socket", lambda: pytest.fail("no socket in recovery mode"))
    assert await service.run_service(source, recover_only=True, stop=asyncio.Event()) == 0
    assert owner.calls == ["prepare", "recover", "shutdown"]


@pytest.mark.asyncio
async def test_default_service_never_automatically_recovers_dirty_custody(source, monkeypatch):
    owner = Owner("recovery_required")
    monkeypatch.setattr(service.sys, "platform", "linux")
    monkeypatch.setattr(service.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(service, "activation_socket", lambda: SimpleNamespace(close=lambda: None))
    monkeypatch.setattr(service, "build_supervisor", lambda policy: owner)
    with pytest.raises(service.ServiceError):
        await service.run_service(source, stop=asyncio.Event())
    assert owner.calls == ["prepare", "shutdown"]


@pytest.mark.asyncio
async def test_disabled_policy_has_no_fd_state_or_process_effect(monkeypatch):
    monkeypatch.setattr(service.sys, "platform", "linux")
    monkeypatch.setattr(service.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(service, "activation_socket", lambda: pytest.fail("disabled"))
    source = SimpleNamespace(current=lambda: None)
    with pytest.raises(service.ServiceError):
        await service.run_service(source)
