"""Trusted Python-only construction; no bootstrap wiring or evidence acquisition.

Recording a proof is a trusted embedding operation, not authorization to run
probes. HTTP callers cannot construct this binding, grant permission or issue
proofs. Construction does not start listeners, tunnels or metrics.
"""
from __future__ import annotations

from dataclasses import asdict, is_dataclass
import copy
import hashlib
import ipaddress
from pathlib import Path
from threading import RLock

from nexus.runtime import NexusRuntime
from nexus.runtime_config import RuntimeConfig
from nexus.utilities.vpn_registry import VPNRegistry
from .accounts import AccountStore
from .configuration import ConfigurationError, ConfigurationStore
from .runtime_adapter import RuntimeServiceAdapter
from .service_control import (
    ExecutionContext, ManagedServiceControl, QualificationProof, ServiceIntent,
)


class QualificationRegistry:
    """Process-local custody of externally acquired, explicitly live proofs.

    This is not a producer or persistence format. The manager independently
    checks freshness, fingerprints and the current account/environment context.
    """

    def __init__(self) -> None:
        self._lock = RLock()
        self._proofs: dict[tuple, QualificationProof] = {}

    @staticmethod
    def _key(value) -> tuple:
        return value.service_id, value.configuration_revision, value.desired_revision

    def record(self, proof: QualificationProof) -> None:
        if (
            not isinstance(proof, QualificationProof)
            or proof.scope != "live"
            or proof.checks != ManagedServiceControl.REQUIRED_CHECKS
            or not isinstance(proof.endpoint_fingerprints, tuple)
            or not all(isinstance(pair, tuple) and len(pair) == 2
                       and all(isinstance(v, str) and v for v in pair)
                       for pair in proof.endpoint_fingerprints)
            or not isinstance(proof.checks, frozenset)
        ):
            raise ValueError("An explicit live qualification proof is required")
        with self._lock:
            self._proofs[self._key(proof)] = proof

    def lookup(self, intent: ServiceIntent) -> QualificationProof | None:
        with self._lock:
            proof = self._proofs.get(self._key(intent))
            if proof is None or {e for e, _ in proof.endpoint_fingerprints} != set(intent.endpoint_ids):
                return None
            return proof

    def discard(self, intent: ServiceIntent) -> None:
        """Revoke this exact scope before a new trusted acquisition attempt."""
        with self._lock:
            self._proofs.pop(self._key(intent), None)


def _freeze(value):
    """An immutable, type-sensitive comparison snapshot; never serialized."""
    if is_dataclass(value):
        value = asdict(value)
    if isinstance(value, dict):
        return tuple(sorted((_freeze(k), _freeze(v)) for k, v in value.items()))
    if isinstance(value, (tuple, list)):
        return tuple(_freeze(v) for v in value)
    return type(value).__name__, value


_FIELDS = (
    "host", "port_map", "port_redistribution", "vpn_pool_roles", "services",
    "dry_run", "metrics_interval", "vpn_dns_fallback", "vpn_dns_region_fallback",
)
_METRICS_FIELDS = ("enable_metrics_server", "metrics_server_host", "metrics_server_port")
_EXECUTOR_FIELDS = (
    "dry_run", "_fallback_dns_servers", "_region_fallback_dns",
    "_ignore_redirect_gateway", "_emergency_dns_servers",
    "_dns_state_path",
)


def _settings(runtime):
    return _freeze({
        **{name: getattr(runtime, name) for name in _FIELDS + _METRICS_FIELDS},
        "executor": {name: getattr(runtime.connection_executor, name) for name in _EXECUTOR_FIELDS},
        "registry": {
            "path": str(runtime.vpn_registry.regions_dir),
            "ports": runtime.vpn_registry.port_region_map,
            "dry_run": runtime.vpn_registry.dry_run,
        },
    })


class _BoundRuntimeServiceAdapter(RuntimeServiceAdapter):
    """Fence actual engine inputs, not only the saved revision label."""

    def __init__(self, runtime, revision, config, credentials, registry):
        expected = {name: getattr(config, name) for name in _FIELDS}
        actual = {name: getattr(runtime, name) for name in _FIELDS}
        if (
            _freeze(expected) != _freeze(actual)
            or runtime.credentials_store is not credentials
            or runtime.connection_executor.credentials_store is not credentials
            or runtime.vpn_registry is not registry
            or registry.port_region_map != config.port_map
            or runtime.enable_metrics_server is not config.metrics_server.enabled
            or runtime.metrics_server_host != config.metrics_server.host
            or runtime.metrics_server_port != config.metrics_server.port
            or runtime.connection_executor.dry_run is not config.dry_run
        ):
            raise ConfigurationError("Runtime construction changed the managed configuration.")
        self._credentials = credentials
        self._credential_contents = _freeze(credentials.list_credentials())
        self._credential_endpoints = frozenset(credentials.list_credentials())
        self._credential_mode = credentials.dry_run
        self._registry = registry
        self._executor = runtime.connection_executor
        self._settings = _settings(runtime)
        super().__init__(runtime, revision, allow_managed_auth=True)

    def validate(self, intent):
        try:
            return (
                super().validate(intent)
                and set(intent.endpoint_ids).issubset(self._credential_endpoints)
                and self.runtime.vpn_registry is self._registry
                and self.runtime.connection_executor is self._executor
                and self.runtime.credentials_store is self._credentials
                and self._executor.credentials_store is self._credentials
                and self._credentials.dry_run is self._credential_mode
                and _freeze(self._credentials.list_credentials()) == self._credential_contents
                and _settings(self.runtime) == self._settings
            )
        except Exception:
            return False

    async def stop(self, intent):
        # Cleanup retains the original generation even when activation settings
        # or secrets were mutated. Do not adopt current disk state or secrets.
        if not RuntimeServiceAdapter.validate(self, intent):
            raise ValueError("Service intent does not match the bound runtime configuration")
        return await self.runtime.stop_service(intent.service_id, authority=self._authority)


def build_managed_control(
    store: ConfigurationStore, profiles_path: Path | str, *, key_path: Path | str,
    environment_revision: str, qualification_registry: QualificationRegistry | None = None,
    authorization_provider=None,
) -> ManagedServiceControl:
    """Bind one exact saved snapshot without activating it.

    ``environment_revision`` and the optional zero-argument authorization
    callback come from the trusted embedding, not request data. Only the literal
    result ``True`` grants authorization. Empty proof custody denies activation.
    """
    if not isinstance(environment_revision, str) or not environment_revision.strip():
        raise ValueError("A trusted nonempty environment revision is required")
    if qualification_registry is not None and not isinstance(qualification_registry, QualificationRegistry):
        raise TypeError("A trusted QualificationRegistry is required")
    if authorization_provider is not None and not callable(authorization_provider):
        raise TypeError("authorization_provider must be callable")
    profiles_path = Path(profiles_path).resolve()
    accounts = AccountStore(store, key_path)
    proofs = qualification_registry if qualification_registry is not None else QualificationRegistry()
    with store._lock:
        content, document = store._read()
        revision = hashlib.sha256(content).hexdigest()
        edited = store._validate(document)
        if not edited.port_map or set(edited.services) != set(edited.port_map) or any(
            not service.endpoint_ids for service in edited.services.values()
        ):
            raise ConfigurationError("Managed control requires explicit nonempty services for every listener.")
        if "dry_run" in document and type(document["dry_run"]) is not bool:
            raise ConfigurationError("Managed dry_run must be a boolean.")
        try:
            host = document.get("host", RuntimeConfig().host)
            if not isinstance(host, str) or not ipaddress.ip_address(host).is_loopback:
                raise ValueError
        except ValueError:
            raise ConfigurationError("Managed listeners require a numeric loopback host.") from None
        # Never expose legacy loader key-file/environment/inline-key handling.
        safe_document = copy.deepcopy(document)
        safe_document.pop("credentials", None)
        try:
            config = RuntimeConfig.from_dict(safe_document)
        except Exception:
            raise ConfigurationError("Managed runtime settings are invalid.") from None
        if (
            config.port_map != edited.port_map
            or _freeze(config.port_redistribution) != _freeze(edited.port_redistribution)
            or config.metrics_server.enabled is not False
        ):
            raise ConfigurationError("Managed defaults or metrics exposure are not qualified.")
        account_snapshot = accounts.snapshot()
        if account_snapshot["configuration_revision"] != revision:
            raise ConfigurationError("Configuration changed during managed construction.")
        credentials = accounts.load_credentials(expected_revision=revision)
        credentials.set_dry_run(config.dry_run)
        registry = VPNRegistry(
            regions_dir=profiles_path, port_region_map=config.port_map, dry_run=config.dry_run,
        )
        runtime = NexusRuntime(
            **{name: getattr(config, name) for name in _FIELDS},
            credentials_store=credentials, vpn_registry=registry,
            dns_state_path=store.path.parent / "dns-state.json",
            enable_metrics_server=config.metrics_server.enabled,
            metrics_server_host=config.metrics_server.host,
            metrics_server_port=config.metrics_server.port,
        )
        # Exact bytes, before binding: no adoption of a runtime built from stale
        # input. This lock is process-local, not a filesystem transaction.
        current, _ = store._read()
        store._check_revision(current, revision)
        adapter = _BoundRuntimeServiceAdapter(runtime, revision, config, credentials, registry)
        current, _ = store._read()
        store._check_revision(current, revision)

    def context():
        current_accounts = accounts.snapshot()
        return ExecutionContext(
            current_accounts["account_revision"], environment_revision,
            authorized=authorization_provider is not None and authorization_provider() is True,
        )

    return ManagedServiceControl(
        store, profiles_path, adapter=adapter,
        qualification_provider=proofs.lookup, context_provider=context,
    )


def build_trusted_control_factory(identity_path, key_path):
    """Trusted embedding factory for create_app(control_factory=...).

    Binds the managed runtime through build_managed_control when the saved
    configuration is managed-ready. Any trusted-construction failure (empty
    or malformed configuration, account-state errors, unreadable instance
    identity) degrades to the plain ManagedServiceControl, so first-run and
    unconfigured startup behavior is unchanged and startup never fails here.
    """
    def factory(store, profiles_path):
        try:
            environment_revision = Path(identity_path).read_text(encoding="utf-8").strip()
            if not environment_revision:
                raise ValueError("empty instance identity")
            return build_managed_control(
                store, profiles_path, key_path=key_path,
                environment_revision=environment_revision,
                qualification_registry=None, authorization_provider=None,
            )
        except (ConfigurationError, ValueError, OSError):
            return ManagedServiceControl(store, profiles_path)
    return factory
