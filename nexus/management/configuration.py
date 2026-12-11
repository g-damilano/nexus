"""Credential-preserving desired-configuration editing, without runtime apply.

Only the service editor is public. Raw documents and rollback bytes never leave
the store. Revisions hash exact file bytes, not just the service subset. Locks
coordinate store instances in this process; the final content check cannot
exclude an external writer racing between that check and ``os.replace``.
Windows does not provide the directory-fsync durability used on POSIX.
"""
from __future__ import annotations

import copy
import hashlib
import ipaddress
import json
import math
import os
from pathlib import Path
import stat
import tempfile
import threading
from typing import Any
import uuid

from nexus.runtime_config import (
    LISTENER_HOST, RuntimeConfig, ServiceConfig,
    _parse_vpn_pool_roles, default_vpn_pool_roles,
)


class ConfigurationError(ValueError):
    """Safe, operator-facing configuration failure."""


class RevisionConflict(ConfigurationError):
    """The entire saved document changed since the caller's snapshot."""


class IdentityConflict(RevisionConflict):
    """The opted-in original canonical service incarnation is no longer current."""


IDENTITY_PROTOCOL = "incarnation-v1"


_LOCKS: dict[str, threading.RLock] = {}
_LOCKS_GUARD = threading.Lock()
_UNSET = object()


def _revision(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _port(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ConfigurationError("Listener ports must be integers from 1 to 65535.")
    try:
        port = int(value)
    except ValueError:
        raise ConfigurationError("Listener ports must be integers from 1 to 65535.") from None
    if not 1 <= port <= 65535:
        raise ConfigurationError("Listener ports must be integers from 1 to 65535.")
    return port


def _unique_object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ConfigurationError("Duplicate JSON object keys are not supported.")
        result[key] = value
    return result


class ConfigurationStore:
    """Edit explicit services while preserving the rest of an existing JSON file.

    Missing files are not silently initialized. An existing ``{}``, missing
    listener section, or explicit empty listener map means no managed listeners,
    not the runtime loader's default ports. This store does not qualify profile
    availability, validate untouched advanced settings, or activate configuration.
    """

    def __init__(self, path: Path | str):
        self.path = Path(path).resolve()
        with _LOCKS_GUARD:
            self._lock = _LOCKS.setdefault(os.path.normcase(str(self.path)), threading.RLock())
        # Tokens are store-local, single-use, and contain no file bytes.
        self._rollbacks: dict[str, tuple[str, bytes]] = {}
        # Same-store/process canonical lineage only; never persisted or field-derived.
        self._identity_revision: str | None = None
        self._incarnations: dict[str, str] = {}

    def _read(self) -> tuple[bytes, dict]:
        try:
            content = self.path.read_bytes()
        except OSError:
            self._identity_revision = None
            raise ConfigurationError("Unable to read configuration file.") from None
        if self._identity_revision is not None and self._identity_revision != _revision(content):
            # Read-only observation invalidates trust, not tokens. Restoring an
            # older digest cannot resurrect it; mint only at projection/commit.
            self._identity_revision = None
        try:
            document = json.loads(content, object_pairs_hook=_unique_object)
        except (ValueError, UnicodeError):
            raise ConfigurationError("Configuration must be an unambiguous JSON object.") from None
        if not isinstance(document, dict):
            raise ConfigurationError("Configuration must be a JSON object.")
        return content, document

    @staticmethod
    def _port_key(document: dict) -> str:
        if "port_map" in document and "ports" in document:
            raise ConfigurationError("Resolve conflicting port_map and ports sections before editing.")
        return "ports" if "ports" in document else "port_map"

    @classmethod
    def _validate(cls, document: dict) -> RuntimeConfig:
        raw_ports = document.get(cls._port_key(document), {})
        if not isinstance(raw_ports, dict):
            raise ConfigurationError("Listener configuration must be a mapping.")
        ports = {}
        for key, region in raw_ports.items():
            port = _port(key)
            if port in ports:
                raise ConfigurationError("Duplicate listener ports are not supported.")
            if not isinstance(region, str) or not region.strip():
                raise ConfigurationError("Listener regions must be non-empty strings.")
            ports[port] = region
        raw_redistribution = document.get("port_redistribution", {})
        if not isinstance(raw_redistribution, dict):
            raise ConfigurationError("Redistribution must be a mapping.")
        redistribution = {}
        for key, values in raw_redistribution.items():
            ingress = _port(key)
            if ingress in redistribution or not isinstance(values, list):
                raise ConfigurationError("Redistribution entries must be unique lists of listener ports.")
            targets = [_port(value) for value in values]
            if ingress not in ports or any(target not in ports for target in targets):
                raise ConfigurationError("Redistribution references a missing listener.")
            redistribution[ingress] = targets
        try:
            # Direct construction avoids legacy truthiness defaults and all
            # credential decryption. Only edited structure is being validated.
            return RuntimeConfig(
                port_map=ports,
                port_redistribution=redistribution,
                services=document.get("services", {}),
            )
        except (ValueError, TypeError, KeyError):
            raise ConfigurationError("Invalid service identity, membership, revisions, or redistribution.") from None

    @classmethod
    def _snapshot(cls, content: bytes, document: dict) -> dict:
        config = cls._validate(document)
        services = []
        for port, region in sorted(config.port_map.items()):
            service = config.service_for_port(port)
            services.append({
                "port": port,
                "region": region,
                "service_id": service.service_id if service else None,
                "endpoint_ids": (
                    list(service.endpoint_ids)
                    if service and service.endpoint_ids is not None else None
                ),
                "desired_revision": service.desired_revision if service else None,
                # A saved claim, not an observation or proof of application.
                "recorded_applied_revision": service.applied_revision if service else None,
                "configured_address": cls._configured_address(document, port),
            })
        return {
            "revision": _revision(content),
            "services": services,
            "state": "persisted_desired",
            "runtime_applied": False,
        }

    @staticmethod
    def _configured_address(document: dict, port: int) -> str | None:
        """Return configured local access intent, never listener/traffic evidence.

        Wildcard bindings include loopback. Other hostnames are not resolved or
        echoed, so unknown bindings cannot become invented copyable endpoints.
        """
        host = document.get("host", LISTENER_HOST)
        if not isinstance(host, str):
            return None
        if host == "localhost":
            return f"http://localhost:{port}"
        try:
            address = ipaddress.ip_address(host)
        except (ValueError, TypeError):
            return None
        if address.is_unspecified:
            address = ipaddress.ip_address("::1" if address.version == 6 else "127.0.0.1")
        formatted = f"[{address}]" if address.version == 6 else str(address)
        return f"http://{formatted}:{port}"

    def snapshot(self) -> dict:
        """Return only allowlisted service intent and an opaque content revision."""
        with self._lock:
            return self._snapshot(*self._read())

    @staticmethod
    def _pool_settings(document: dict) -> dict:
        """Reuse legacy parsing without loading/decrypting any credentials."""
        raw = document.get("vpn_pool_roles")
        try:
            settings = default_vpn_pool_roles()
            if raw is not None:
                if not isinstance(raw, dict):
                    raise ValueError
                # Legacy normalization is retained by the runtime. Editing an
                # alias/collision would obscure which saved region is affected.
                if any(not key or key != key.strip() for key in raw):
                    raise ValueError
                settings.update(_parse_vpn_pool_roles(raw))
            if any(not math.isfinite(row.rotation_interval) for row in settings.values()):
                raise ValueError
            return settings
        except (ValueError, TypeError, OverflowError):
            raise ConfigurationError("Regional pool settings require repair before editing.") from None

    @classmethod
    def _pool_snapshot(cls, content: bytes, document: dict) -> dict:
        snapshot = cls._snapshot(content, document)
        settings = cls._pool_settings(document)
        raw = document.get("vpn_pool_roles") or {}
        regions = []
        for region, row in sorted(settings.items()):
            affected = [
                {"port": service["port"], "service_id": service["service_id"]}
                for service in snapshot["services"]
                if (service["region"] if service["region"] in settings else "*") == region
            ]
            regions.append({
                "region": region, "main": row.default.main,
                "backup": row.default.backup, "discovery": row.default.discovery,
                "rotation_interval": row.rotation_interval,
                "editable": region in raw,
                "affected_services": affected,
            })
        return {
            "revision": snapshot["revision"], "regions": regions,
            "state": "persisted_desired", "runtime_applied": False,
        }

    def advanced_pool_snapshot(self) -> dict:
        """Allowlisted effective regional intent; defaults are never persisted."""
        with self._lock:
            return self._pool_snapshot(*self._read())

    def edit_advanced_pool_settings(
        self, *, expected_revision: str, region: str,
        main: Any = _UNSET, rotation_interval: Any = _UNSET,
    ) -> dict:
        """Save existing shared regional settings only, never activate them."""
        if not isinstance(region, str) or not region or region != region.strip():
            raise ConfigurationError("Choose an explicitly saved region.")
        if main is _UNSET and rotation_interval is _UNSET:
            raise ConfigurationError("Choose a regional setting to edit.")
        if main is not _UNSET and (type(main) is not int or main <= 0):
            raise ConfigurationError("Main count must be a positive integer.")
        if rotation_interval is not _UNSET:
            try:
                valid_rotation = (
                    type(rotation_interval) in (int, float)
                    and math.isfinite(rotation_interval)
                )
            except OverflowError:
                valid_rotation = False
            if not valid_rotation:
                raise ConfigurationError("Rotation interval must be a finite number.")

        with self._lock:
            previous, original = self._read()
            self._check_revision(previous, expected_revision)
            before = self._pool_snapshot(previous, original)
            raw = original.get("vpn_pool_roles")
            if not isinstance(raw, dict) or region not in raw:
                raise ConfigurationError("Inherited regional settings are read-only.")
            settings = self._pool_settings(original)[region]
            new_main = settings.default.main if main is _UNSET else main
            new_rotation = settings.rotation_interval if rotation_interval is _UNSET else rotation_interval
            if new_main == settings.default.main and new_rotation == settings.rotation_interval:
                return {"snapshot": before, "rollback_token": None}
            affected = next(row["affected_services"] for row in before["regions"] if row["region"] == region)
            projected = {}

            def mutation(document: dict, config: RuntimeConfig) -> None:
                saved = document["vpn_pool_roles"][region]
                if isinstance(saved, dict):
                    if main is not _UNSET:
                        saved["main"] = main
                    if rotation_interval is not _UNSET:
                        saved["rotation_interval"] = rotation_interval
                elif rotation_interval is _UNSET:
                    document["vpn_pool_roles"][region] = new_main
                else:
                    document["vpn_pool_roles"][region] = {
                        "main": new_main, "rotation_interval": new_rotation,
                    }
                self._pool_settings(document)
                affected_ports = {row["port"] for row in affected}
                for key, service in document.get("services", {}).items():
                    if int(key) in affected_ports:
                        # Preserve absent fields, exact membership and applied
                        # claims rather than reserializing a ServiceConfig.
                        service["desired_revision"] = config.services[int(key)].desired_revision + 1
                projected.update(self._pool_snapshot(b"", document))

            result = self._transact(expected_revision, mutation)
            # Project the committed candidate, not a potentially later external
            # writer's document after the atomic replacement boundary.
            projected["revision"] = result["snapshot"]["revision"]
            result["snapshot"] = projected
            return result

    def _record_identity(self, snapshot: dict, *, retain: bool) -> None:
        """Record only a successful commit or an explicit management observation."""
        old = self._incarnations if retain else {}
        self._incarnations = {
            row["service_id"]: old.get(row["service_id"]) or uuid.uuid4().hex
            for row in snapshot["services"] if row["service_id"] is not None
        }
        self._identity_revision = snapshot["revision"]

    def management_snapshot(self) -> dict:
        """Opt-in additive projection; default snapshot and file schema stay exact.

        An observed revision not recorded by this store invalidates all lineage.
        Unobserved byte-identical external ABA cannot be detected by this protocol.
        """
        with self._lock:
            snapshot = self._snapshot(*self._read())
            self._record_identity(snapshot, retain=self._identity_revision == snapshot["revision"])
            snapshot["identity_protocol"] = IDENTITY_PROTOCOL
            for row in snapshot["services"]:
                if row["service_id"] is not None:
                    row["incarnation"] = self._incarnations[row["service_id"]]
            return snapshot

    @staticmethod
    def valid_incarnation(value: Any) -> bool:
        return (isinstance(value, str) and len(value) == 32
                and all(c in "0123456789abcdef" for c in value))

    @staticmethod
    def _check_revision(content: bytes, expected_revision: str) -> None:
        if not isinstance(expected_revision, str) or _revision(content) != expected_revision:
            raise RevisionConflict("Configuration changed; reload before editing.")

    def _replace(self, content: bytes, expected_revision: str) -> None:
        temporary = None
        try:
            mode = stat.S_IMODE(self.path.stat().st_mode)
            with tempfile.NamedTemporaryFile(
                mode="wb", prefix=".nexus-config-", suffix=".tmp",
                dir=self.path.parent, delete=False,
            ) as handle:
                temporary = Path(handle.name)
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(temporary, mode)
            try:
                observed = self.path.read_bytes()
            except OSError:
                self._identity_revision = None  # Final boundary unreadable: continuity unknown.
                raise
            if self._identity_revision is not None and self._identity_revision != _revision(observed):
                self._identity_revision = None  # Observation only; never mint on a failed CAS.
            self._check_revision(observed, expected_revision)
            os.replace(temporary, self.path)
            temporary = None
        except RevisionConflict:
            raise
        except OSError:
            raise ConfigurationError("Unable to atomically persist configuration.") from None
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
        if os.name != "nt":
            # Replacement has succeeded; a failed directory sync must not
            # masquerade as a failed CAS with the old file still present.
            try:
                descriptor = os.open(self.path.parent, os.O_RDONLY)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
            except OSError:
                pass

    def _transact(
        self, expected_revision: str, mutation: Any, *,
        expected_identity: tuple[str, str] | None = None,
    ) -> dict:
        with self._lock:
            previous, original = self._read()
            self._check_revision(previous, expected_revision)
            known_identity = self._identity_revision == _revision(previous)
            if expected_identity is not None:
                service_id, incarnation = expected_identity
                if not self.valid_incarnation(incarnation):
                    raise ConfigurationError("A valid original service incarnation is required.")
                if not known_identity or self._incarnations.get(service_id) != incarnation:
                    raise IdentityConflict("Original service identity changed or continuity is unavailable. Discard this draft and explicitly choose a current target.")
            document = copy.deepcopy(original)
            config = self._validate(document)
            mutation(document, config)
            self._validate(document)
            try:
                content = (json.dumps(document, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
            except (ValueError, TypeError):
                raise ConfigurationError("Configuration cannot be represented safely as JSON.") from None
            snapshot = self._snapshot(content, document)
            self._replace(content, expected_revision)
            self._record_identity(snapshot, retain=known_identity)
            token = uuid.uuid4().hex
            # Only the most recent mutation on this store is rollbackable.
            self._rollbacks = {token: (snapshot["revision"], previous)}
            return {"snapshot": snapshot, "rollback_token": token}

    @staticmethod
    def _selection(service_id: str, endpoint_ids: Any, desired: int, applied: Any) -> ServiceConfig:
        try:
            service = ServiceConfig(service_id, endpoint_ids, desired, applied)
            if service.endpoint_ids is None:
                raise ValueError("Explicit membership is required.")
            service.validate_activation()
            return service
        except (TypeError, ValueError):
            raise ConfigurationError("Choose a stable service ID and a non-empty explicit endpoint set.") from None

    @staticmethod
    def _check_new_listener_exposure(document: dict) -> None:
        host = document.get("host", LISTENER_HOST)
        if host == "localhost":
            return
        try:
            local = ipaddress.ip_address(host).is_loopback
        except (ValueError, TypeError):
            local = False
        if not local:
            raise ConfigurationError(
                "Adding a non-loopback listener requires a separately authorized exposure workflow."
            )

    def create_service(
        self, *, expected_revision: str, service_id: str, port: int,
        endpoint_ids: Any, region: str = "*",
    ) -> dict:
        """Add one explicit listener; never alter host, credentials, or advanced settings."""
        port = _port(port)
        service = self._selection(service_id, endpoint_ids, 1, None)

        def mutation(document: dict, config: RuntimeConfig) -> None:
            self._check_new_listener_exposure(document)
            if port in config.port_map:
                raise ConfigurationError("Listener port is already configured.")
            key = self._port_key(document)
            document.setdefault(key, {})[str(port)] = region
            document.setdefault("services", {})[str(port)] = service.to_dict()
        return self._transact(expected_revision, mutation)

    def edit_service(
        self, *, expected_revision: str, service_id: str,
        port: Any = _UNSET, endpoint_ids: Any = _UNSET, region: Any = _UNSET,
        expected_incarnation: Any = _UNSET,
    ) -> dict:
        """Edit by stable ID, increment desired revision, preserve recorded applied revision."""
        def mutation(document: dict, config: RuntimeConfig) -> None:
            old_port, existing = self._find(config, service_id)
            new_port = old_port if port is _UNSET else _port(port)
            if new_port != old_port and new_port in config.port_map:
                raise ConfigurationError("Listener port is already configured.")
            if new_port != old_port:
                self._check_new_listener_exposure(document)
            members = existing.endpoint_ids if endpoint_ids is _UNSET else endpoint_ids
            service = self._selection(
                existing.service_id, members, existing.desired_revision + 1,
                existing.applied_revision,
            )
            key = self._port_key(document)
            # Preserve legacy numeric spelling for untouched entries, but remove
            # the old entry even if its spelling was not canonical (e.g. 08080).
            port_key = next(key for key in document[key] if int(key) == old_port)
            old_region = document[key].pop(port_key)
            document[key][str(new_port)] = old_region if region is _UNSET else region
            service_key = next(key for key in document["services"] if int(key) == old_port)
            del document["services"][service_key]
            document["services"][str(new_port)] = service.to_dict()
            if new_port != old_port:
                self._move_redistribution(document, old_port, new_port)
        return self._transact(expected_revision, mutation, expected_identity=(
            None if expected_incarnation is _UNSET else (service_id, expected_incarnation)))

    def record_applied_revision(self, *, service_id: str, desired_revision: Any) -> dict:
        """Persist one activation claim at a managed success boundary.

        Fail closed: an unknown service, legacy membership, an empty explicit
        selection, a stale desired revision, or a CAS conflict raises without
        writing. When the saved claim already equals the desired revision
        nothing is written and no rollback token is minted. No listener is
        added, so no exposure check applies; host, credentials, and advanced
        settings stay untouched.
        """
        if type(desired_revision) is not int or desired_revision <= 0:
            raise ConfigurationError("Applied revision claim requires a positive integer.")
        before = self.snapshot()
        row = next(
            (entry for entry in before["services"] if entry["service_id"] == service_id),
            None,
        )
        if row is None:
            raise ConfigurationError("Service was not found.")
        if row["recorded_applied_revision"] == desired_revision:
            return {"snapshot": before, "rollback_token": None}
        expected = before["revision"]

        def mutation(document: dict, config: RuntimeConfig) -> None:
            port, existing = self._find(config, service_id)
            if existing.endpoint_ids is None:
                raise ConfigurationError("Legacy services do not record applied revisions.")
            if not existing.endpoint_ids:
                raise ConfigurationError("explicit service selection is empty; activation is unsafe")
            if existing.desired_revision != desired_revision:
                raise ConfigurationError("Saved desired revision changed; discard the activation claim.")
            # Preserve legacy numeric spelling for untouched entries.
            service_key = next(key for key in document["services"] if int(key) == port)
            document["services"][service_key] = ServiceConfig(
                existing.service_id, existing.endpoint_ids,
                desired_revision, desired_revision,
            ).to_dict()

        return self._transact(expected, mutation)

    @staticmethod
    def _find(config: RuntimeConfig, service_id: str) -> tuple[int, ServiceConfig]:
        for port, service in config.services.items():
            if service.service_id == service_id:
                return port, service
        raise ConfigurationError("Service was not found.")

    @staticmethod
    def _move_redistribution(document: dict, old_port: int, new_port: int) -> None:
        raw = document.get("port_redistribution", {})
        moved = {}
        for ingress, targets in raw.items():
            moved[str(new_port) if int(ingress) == old_port else ingress] = [
                new_port if int(target) == old_port else target for target in targets
            ]
        if "port_redistribution" in document:
            document["port_redistribution"] = moved

    def remove_service(self, *, expected_revision: str, service_id: str) -> dict:
        """Remove a listener only when no other listener redistributes to it."""
        def mutation(document: dict, config: RuntimeConfig) -> None:
            port, _ = self._find(config, service_id)
            for ingress, targets in config.port_redistribution.items():
                if ingress != port and port in targets:
                    raise ConfigurationError("Another listener redistributes to this service.")
            key = self._port_key(document)
            del document[key][next(key for key in document[key] if int(key) == port)]
            del document["services"][next(key for key in document["services"] if int(key) == port)]
            raw = document.get("port_redistribution", {})
            for ingress in list(raw):
                if int(ingress) == port:
                    del raw[ingress]
        return self._transact(expected_revision, mutation)

    def rollback(self, *, expected_revision: str, rollback_token: str) -> dict:
        """Restore exact prior bytes only if this mutation is still current."""
        if not isinstance(rollback_token, str):
            raise ConfigurationError("Rollback token is unavailable.")
        with self._lock:
            record = self._rollbacks.get(rollback_token)
            if record is None:
                raise ConfigurationError("Rollback token is unavailable.")
            saved_revision, previous = record
            if expected_revision != saved_revision:
                raise RevisionConflict("Rollback revision does not match the saved mutation.")
            current, _ = self._read()
            self._check_revision(current, expected_revision)
            # Prior bytes were validated on entry; safe view uses only allowlists.
            document = json.loads(previous)
            snapshot = self._snapshot(previous, document)
            self._replace(previous, expected_revision)
            # Rollback restores bytes, never the old identity history.
            self._identity_revision = None
            self._incarnations.clear()
            del self._rollbacks[rollback_token]
            return snapshot
