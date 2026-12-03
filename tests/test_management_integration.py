"""Trusted factory tests: synthetic accounts, live claims and fake processes only."""
import asyncio
from dataclasses import replace
import json
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

from cryptography.fernet import Fernet
import pytest

from nexus.management.accounts import AccountStore
from nexus.management.configuration import ConfigurationError, ConfigurationStore
from nexus.management.integration import QualificationRegistry, build_managed_control
from nexus.management.service_control import QualificationProof
from nexus.runtime import NexusRuntime
from nexus.runtime_config import RuntimeConfig
from nexus.utilities.credentials_store import CredentialsStore
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


@pytest.fixture
def saved(tmp_path):
    profiles = tmp_path / "profiles"
    north = profiles / "north"
    north.mkdir(parents=True)
    (north / "a.ovpn").write_text(
        "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
        "<ca>\nSYNTHETIC CA\n</ca>\n<cert>\nSYNTHETIC CERT\n</cert>\n"
        "<key>\nSYNTHETIC KEY\n</key>\n")
    path = tmp_path / "runtime.json"
    document = {
        "host": "127.0.0.2", "dry_run": False, "metrics_interval": 17,
        "port_map": {"18080": "north"}, "port_redistribution": {},
        "services": {"18080": {"service_id": "a", "endpoint_ids": ["north:a"]}},
        "vpn_pool_roles": {"north": {"main": 2, "rotation_interval": 23}},
        "vpn_dns_fallback": {"default": ["192.0.2.53"], "regions": {"north": ["192.0.2.54"]}},
        "metrics_server": {"enabled": False, "host": "127.0.0.3", "port": 18099},
    }
    path.write_text(json.dumps(document))
    key = tmp_path / "instance.key"
    key.write_bytes(Fernet.generate_key())
    store = ConfigurationStore(path)
    accounts = AccountStore(store, key)
    accounts.save(expected_revision=store.snapshot()["revision"], endpoint_ids=["north:a"],
                  username="synthetic-user", password="synthetic-password")
    return SimpleNamespace(store=store, profiles=profiles, key=key, accounts=accounts, path=path)


def build(saved, **kwargs):
    return build_managed_control(saved.store, saved.profiles, key_path=saved.key,
                                 environment_revision="synthetic-environment", **kwargs)


def edit(saved, **changes):
    data = json.loads(saved.path.read_text())
    data.update(changes)
    saved.path.write_text(json.dumps(data))


def intent(control):
    return control._intent(control.store.snapshot(), "a")


def proof(control, **changes):
    target = intent(control)
    records = ProfileInventory(VPNRegistry(regions_dir=control.profiles_path)).snapshot()
    fingerprints = tuple(sorted((r.endpoint_id, r.evidence_sha256) for r in records))
    now = time.time()
    # Simulated trusted claims, NOT acquired live evidence.
    return replace(QualificationProof(
        target.service_id, target.configuration_revision, target.desired_revision,
        fingerprints, control.context_provider().account_revision, "synthetic-environment",
        now - 1, now + 60, scope="live", checks=control.REQUIRED_CHECKS,
    ), **changes)


def failure(control):
    return control._qualification_failure(intent(control))


def test_registry_discards_only_the_exact_attempted_scope(saved):
    registry = QualificationRegistry()
    control = build(saved)
    target = intent(control)
    current = proof(control)
    peer = replace(current, service_id="peer")
    newer = replace(current, desired_revision=target.desired_revision + 1)
    for item in (current, peer, newer):
        registry.record(item)
    registry.discard(target)
    registry.discard(target)  # Repeated revocation is harmless, never a retry.
    assert registry.lookup(target) is None
    assert registry.lookup(replace(target, service_id="peer")) is peer
    assert registry.lookup(replace(target, desired_revision=target.desired_revision + 1)) is newer


def test_factory_propagates_actual_canonical_inputs_without_start(saved, monkeypatch):
    for name in ("start", "start_service"):
        monkeypatch.setattr(NexusRuntime, name, AsyncMock(side_effect=AssertionError("no start")))
    control = build(saved)
    runtime = control.adapter.runtime
    assert runtime.host == "127.0.0.2"
    assert runtime.port_map == {18080: "north"}
    assert runtime.port_redistribution == {}
    assert runtime.metrics_interval == 17
    assert runtime.vpn_pool_roles["north"].default.main == 2
    assert runtime.vpn_pool_roles["north"].rotation_interval == 23
    assert runtime.vpn_dns_fallback == ("192.0.2.53",)
    assert runtime.connection_executor._fallback_dns_servers == ("192.0.2.53",)
    assert runtime.connection_executor._region_fallback_dns == {"north": ("192.0.2.54",)}
    assert runtime.metrics_server_host == "127.0.0.3"
    assert runtime.metrics_server_port == 18099
    assert runtime.enable_metrics_server is False
    assert runtime.vpn_registry.regions_dir == saved.profiles.resolve()
    assert runtime.vpn_registry.port_region_map == runtime.port_map
    assert runtime.credentials_store is runtime.connection_executor.credentials_store
    assert runtime.credentials_store.get_credentials("north:a") == ("synthetic-user", "synthetic-password")
    assert runtime.credentials_store.dry_run is False
    assert control.adapter.validate(intent(control))
    assert not runtime._started and not runtime.active_service_ids
    assert not runtime._listeners and runtime._metrics_task is None
    assert NexusRuntime.start.await_count == NexusRuntime.start_service.await_count == 0


def test_from_dict_matches_load_including_legacy_defaults(saved):
    document = json.loads(saved.path.read_text())
    document.pop("credentials")
    saved.path.write_text(json.dumps(document))
    assert RuntimeConfig.load(saved.path).to_dict() == RuntimeConfig.from_dict(document).to_dict()
    assert RuntimeConfig.from_dict({}).to_dict() == RuntimeConfig().to_dict()


def test_factory_uses_instance_dns_state_not_environment_cache(saved, monkeypatch):
    foreign = saved.path.parent / "foreign-synthetic-cache.json"
    foreign_content = json.dumps({"north:a": ["192.0.2.123"]})
    foreign.write_text(foreign_content)
    instance = saved.path.parent / "dns-state.json"
    instance.write_text(json.dumps({"north:a": ["192.0.2.124"]}))
    monkeypatch.setenv("NEXUS_DNS_STATE", str(foreign))
    control = build(saved)
    executor = control.adapter.runtime.connection_executor
    assert executor._dns_state_path == instance
    assert executor._persisted_dns_servers == {"north:a": ("192.0.2.124",)}
    assert foreign.read_text() == foreign_content
    assert control.adapter.validate(intent(control))
    executor._dns_state_path = foreign
    assert not control.adapter.validate(intent(control))


@pytest.mark.parametrize("changes", [
    {"dry_run": "false"}, {"dry_run": 0}, {"host": "localhost"},
    {"host": "0.0.0.0"}, {"host": "192.0.2.1"}, {"host": None},
    {"metrics_server": {"enabled": True}},
    {"port_map": {}}, {"services": {}},
    {"services": {"18080": {"service_id": "a"}}},
    {"services": {"18080": {"service_id": "a", "endpoint_ids": []}}},
    {"port_map": {"18080": "north", "18081": "north"}},
])
def test_unsafe_or_legacy_configuration_never_falls_back(saved, changes):
    edit(saved, **changes)
    with pytest.raises(ConfigurationError):
        build(saved)


def test_empty_document_has_no_managed_default_ports(saved):
    saved.path.write_text("{}")
    with pytest.raises(ConfigurationError):
        build(saved)


@pytest.mark.parametrize("revision", ["", " ", None, 1])
def test_environment_revision_is_explicit_trusted_string(saved, revision):
    with pytest.raises(ValueError):
        build_managed_control(saved.store, saved.profiles, key_path=saved.key,
                              environment_revision=revision)


@pytest.mark.parametrize("kind", ["missing", "wrong", "corrupt", "legacy", "foreign_key"])
def test_account_errors_never_use_legacy_key_sources(saved, monkeypatch, kind):
    monkeypatch.setenv("NEXUS_CREDENTIAL_KEY", saved.key.read_text())
    if kind == "missing":
        saved.key.unlink()
    elif kind == "wrong":
        saved.key.write_bytes(Fernet.generate_key())
    elif kind == "corrupt":
        saved.key.write_text("not-a-key")
    elif kind == "legacy":
        edit(saved, credentials={"entries": [{"endpoint": "north:a", "username": "legacy", "password": "legacy"}]})
    else:
        document = json.loads(saved.path.read_text())
        document["credentials"]["fernet_key_file"] = str(saved.key.parent / "foreign.key")
        saved.path.write_text(json.dumps(document))
    with pytest.raises(ConfigurationError):
        build(saved)


def test_unconfigured_accounts_construct_but_cannot_validate_even_with_live_claim(saved):
    document = json.loads(saved.path.read_text())
    document.pop("credentials")
    saved.path.write_text(json.dumps(document))
    proofs = QualificationRegistry()
    control = build(saved, qualification_registry=proofs, authorization_provider=lambda: True)
    proofs.record(proof(control))
    assert control.adapter.runtime.credentials_store.list_credentials() == {}
    assert not control.adapter.validate(intent(control))
    assert failure(control) == "runtime_configuration_mismatch"


def test_every_selected_endpoint_needs_explicit_bound_credentials(saved):
    edit(saved, services={"18080": {
        "service_id": "a", "endpoint_ids": ["north:a", "north:b"],
    }})
    control = build(saved, authorization_provider=lambda: True)
    assert control.adapter.runtime.credentials_store.get_credentials("north:a")
    assert not control.adapter.validate(intent(control))


def test_empty_explicit_redistribution_cannot_be_replaced_by_legacy_defaults(saved, monkeypatch):
    # Do not repair legacy truthiness behavior in the constructor: reject it.
    monkeypatch.setattr("nexus.runtime.PROXY_PORT_REDISTRIBUTION", {18080: [18080]})
    with pytest.raises(ConfigurationError, match="construction"):
        build(saved)


@pytest.mark.parametrize("authorization", [None, lambda: False, lambda: 1, lambda: "yes"])
def test_default_or_truthy_authorization_cannot_activate(saved, authorization):
    proofs = QualificationRegistry()
    control = build(saved, qualification_registry=proofs, authorization_provider=authorization)
    proofs.record(proof(control))
    assert failure(control) == "execution_not_authorized"


def test_absent_proof_and_dry_run_cannot_activate(saved):
    control = build(saved, authorization_provider=lambda: True)
    assert failure(control) == "qualification_unavailable"
    edit(saved, dry_run=True)
    proofs = QualificationRegistry()
    control = build(saved, qualification_registry=proofs, authorization_provider=lambda: True)
    proofs.record(proof(control))
    assert failure(control) == "live_runtime_unavailable"


@pytest.mark.parametrize("field,value", [
    ("scope", "dry_run"), ("scope", "unverified"), ("checks", frozenset({"tunnel"})),
])
def test_registry_does_not_promote_nonlive_or_partial_claims(saved, field, value):
    control = build(saved)
    with pytest.raises(ValueError):
        QualificationRegistry().record(replace(proof(control), **{field: value}))


@pytest.mark.parametrize("mutation", [
    lambda r: setattr(r, "host", "127.0.0.4"),
    lambda r: r.port_map.update({18081: "north"}),
    lambda r: r.port_redistribution.update({18080: (18080,)}),
    lambda r: setattr(r.vpn_pool_roles["north"].default, "main", 3),
    lambda r: setattr(r, "vpn_dns_fallback", ("192.0.2.1",)),
    lambda r: setattr(r, "enable_metrics_server", True),
    lambda r: setattr(r, "metrics_interval", 1),
    lambda r: setattr(r, "metrics_server_port", 18098),
    lambda r: r.connection_executor.set_dry_run(True),
    lambda r: setattr(r.connection_executor, "_fallback_dns_servers", ()),
    lambda r: setattr(r.connection_executor, "_ignore_redirect_gateway", False),
    lambda r: setattr(r, "credentials_store", CredentialsStore()),
    lambda r: setattr(r.connection_executor, "credentials_store", CredentialsStore()),
    lambda r: r.credentials_store.set_credentials("north:a", "changed", "changed"),
    lambda r: r.credentials_store.set_credentials("*", "changed", "changed"),
    lambda r: setattr(r.vpn_registry, "regions_dir", r.vpn_registry.regions_dir.parent),
    lambda r: setattr(r.vpn_registry, "dry_run", True),
    lambda r: r.vpn_registry.port_region_map.update({18081: "north"}),
    lambda r: setattr(r, "vpn_registry", VPNRegistry(regions_dir=r.vpn_registry.regions_dir)),
])
def test_actual_engine_mutation_invalidates_old_proof(saved, mutation):
    proofs = QualificationRegistry()
    control = build(saved, qualification_registry=proofs, authorization_provider=lambda: True)
    proofs.record(proof(control))
    assert failure(control) is None
    mutation(control.adapter.runtime)
    assert not control.adapter.validate(intent(control))
    assert failure(control) in {"runtime_configuration_mismatch", "live_runtime_unavailable"}


@pytest.mark.parametrize("field,value,reason", [
    ("account_revision", "stale-account", "qualification_scope_mismatch"),
    ("environment_revision", "stale-env", "qualification_scope_mismatch"),
    ("configuration_revision", "stale-config", "qualification_unavailable"),
    ("checked_at", time.time() + 1000, "qualification_stale"),
    ("expires_at", time.time() - 1000, "qualification_stale"),
])
def test_proof_context_and_freshness_remain_checked(saved, field, value, reason):
    proofs = QualificationRegistry()
    control = build(saved, qualification_registry=proofs, authorization_provider=lambda: True)
    proofs.record(replace(proof(control), **{field: value}))
    assert failure(control) == reason


def test_profile_change_invalidates_claim(saved):
    proofs = QualificationRegistry()
    control = build(saved, qualification_registry=proofs, authorization_provider=lambda: True)
    proofs.record(proof(control))
    assert failure(control) is None
    (saved.profiles / "north" / "a.ovpn").write_text("client\nremote changed.invalid 1194\n")
    assert failure(control) is not None


def test_account_edit_invalidates_new_start_but_not_retained_adapter_binding(saved):
    control = build(saved, authorization_provider=lambda: True)
    old = intent(control)
    old_credentials = control.adapter.runtime.credentials_store
    old_account = control.context_provider().account_revision
    saved.accounts.save(expected_revision=saved.store.snapshot()["revision"],
                        endpoint_ids=["north:a"], username="new-user", password="new-password")
    assert control.context_provider().account_revision != old_account
    assert control._qualification_failure(old) == "configuration_changed"
    assert control.adapter.validate(old)
    assert old_credentials.get_credentials("north:a") == ("synthetic-user", "synthetic-password")
    assert not control.adapter.validate(intent(control))


def test_exact_revision_change_during_constructor_is_rejected_without_binding(saved, monkeypatch):
    original = NexusRuntime.__init__
    created = []

    def changed(runtime, **kwargs):
        original(runtime, **kwargs)
        created.append(runtime)
        saved.path.write_bytes(saved.path.read_bytes() + b"\n")

    monkeypatch.setattr(NexusRuntime, "__init__", changed)
    with pytest.raises(ConfigurationError):
        build(saved)
    assert len(created) == 1
    assert created[0]._managed_control_authority is None
    assert not created[0].active_service_ids


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", ["account_edit", "credential_mutation", "host_mutation"])
async def test_synthetic_qualified_lifecycle_and_stop_after_account_edit(saved, monkeypatch, mutation):
    """Explicit synthetic live claims + fake process/listener; no acquired proof."""
    proofs = QualificationRegistry()
    control = build(saved, qualification_registry=proofs, authorization_provider=lambda: True)
    runtime = control.adapter.runtime
    executor = runtime.connection_executor
    spawned, terminated, listeners = [], [], []

    async def spawn(endpoint, credentials):
        assert credentials == ("synthetic-user", "synthetic-password")
        ready = asyncio.get_running_loop().create_future()
        ready.set_result(None)
        connection = SimpleNamespace(process=SimpleNamespace(returncode=None), ready=ready)
        spawned.append(connection)
        return connection

    async def terminate(endpoint_id, connection):
        connection.process.returncode = 0
        terminated.append(connection)

    class Listener:
        def __init__(self, **kwargs):
            listeners.append(self)

        async def start(self):
            pass

        async def stop(self):
            pass

    monkeypatch.setattr(executor, "_spawn_openvpn", spawn)
    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    monkeypatch.setattr("nexus.runtime.ProxyListener", Listener)
    runtime._connection_tracer_for_region = lambda _: SimpleNamespace(
        start=AsyncMock(), record_connection_status=AsyncMock())
    for name in ("run_dns_diagnostics", "run_leak_test", "run_latency_test"):
        monkeypatch.setattr(executor, name, AsyncMock(side_effect=AssertionError("no probes")))
    proofs.record(proof(control))
    original = intent(control)
    await control.act("a", "start", original.configuration_revision, 0)
    assert runtime.active_service_ids == frozenset({"a"})
    assert len(spawned) == len(listeners) == 1
    if mutation == "account_edit":
        saved.accounts.save(expected_revision=saved.store.snapshot()["revision"],
                            endpoint_ids=["north:a"], username="new-user", password="new-password")
        assert control._qualification_failure(original) == "configuration_changed"
    elif mutation == "credential_mutation":
        runtime.credentials_store.set_credentials("north:a", "changed", "changed")
        assert control._qualification_failure(original) == "runtime_configuration_mismatch"
    else:
        runtime.host = "127.0.0.4"
        assert control._qualification_failure(original) == "runtime_configuration_mismatch"
    await control.act("a", "stop", saved.store.snapshot()["revision"], control.snapshot()["control_revision"])
    assert not runtime.active_service_ids
    assert terminated == spawned
