"""Instance-bound encrypted history backup and single-use reviewed repair.

Never config/key restore, runtime control or proof acquisition. Displaced bytes
are encrypted privately before replacement; unsafe/unbounded files are held.
"""
import base64
from copy import deepcopy
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import time

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .bootstrap import instance_lock, private_write
from .diagnostic_history import DiagnosticHistoryStore
from .diagnostics import ServiceDiagnostics
from .service_control import ControlError


def _json(value):
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def _sync(directory):
    if os.name != "nt":
        descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


class HistoryRecovery:
    MAX_TRANSFER = 6 * 1024 * 1024
    MAX_ARCHIVES = 3
    MAX_EVIDENCE_BYTES = 24 * 1024 * 1024
    PREVIEW_SECONDS = 60

    def __init__(self, state, diagnostics, configuration, *, monotonic=time.monotonic):
        self.state, self.diagnostics, self.configuration = state, diagnostics, configuration
        self.store = diagnostics._store
        if not isinstance(self.store, DiagnosticHistoryStore):
            raise ControlError(409, "history_storage_unavailable")
        self.monotonic = monotonic
        self._plan = None
        key_raw = self.store._read_file(state.key_path, 1024)
        identity_raw = self.store._read_file(state.identity_path, 1024)
        key = key_raw.strip()
        if identity_raw.decode().strip() != self.store.identity:
            raise ControlError(409, "history_installation_changed")
        self._installation = self._installation_fingerprint()
        if (self._installation[0][1] != hashlib.sha256(identity_raw).hexdigest()
                or self._installation[1][1] != hashlib.sha256(key_raw).hexdigest()):
            raise ControlError(409, "history_installation_changed")
        Fernet(key)  # Validate existing canonical key; never create/rotate one.
        secret = base64.urlsafe_b64decode(key)
        def cipher(purpose):
            derived = HKDF(algorithm=hashes.SHA256(), length=32,
                salt=self.store.identity.encode(), info=purpose).derive(secret)
            return Fernet(base64.urlsafe_b64encode(derived))
        self._backup_cipher = cipher(b"nexus/history-backup/v1")
        self._evidence_cipher = cipher(b"nexus/history-preserved-evidence/v1")

    def cancel(self):
        self._plan = None
        if hasattr(self, "archive_custody"):
            self.archive_custody.cancel()

    @staticmethod
    def _identity(path):
        info = path.stat()
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)

    def _installation_fingerprint(self):
        return [(self._identity(path), hashlib.sha256(
            self.store._read_file(path, 1024)).hexdigest())
            for path in (self.state.identity_path, self.state.key_path)]

    def _check_installation(self):
        if self._installation_fingerprint() != self._installation:
            raise ControlError(409, "history_installation_changed")

    def _snapshot(self):
        self._check_installation()
        main = self.store._read()
        pending = sorted(self.store.directory.glob(".history-*"))
        restores = sorted(self.store.directory.glob(".restore-*"))
        if (len(pending) > 1 or len(restores) > 1
                or any(not re.fullmatch(r"\.restore-[0-9a-f]{32}", path.name) for path in restores)):
            raise ControlError(409, "history_evidence_requires_manual_custody")
        files = []
        # A generated scratch file can survive process termination. Never adopt
        # its contents: bind and preserve its exact bytes before explicit repair.
        for path in pending + restores:
            raw = self.store._read_file(path, self.store.MAX_BYTES)
            if raw is None:
                raise ControlError(409, "history_changed")
            files.append((path, raw))
        archives = sorted(self.store.directory.glob("recovery-*.nxbak"))
        if len(archives) >= self.MAX_ARCHIVES:
            raise ControlError(409, "history_evidence_capacity_reached")
        # No archive contents are read/exported by this workflow.
        fingerprint = dict(main=None if main is None else (self._identity(self.store.path),
            hashlib.sha256(main).hexdigest()), pending=[(p.name, self._identity(p),
            hashlib.sha256(raw).hexdigest()) for p, raw in files],
            archives=[(p.name, self._identity(p)) for p in archives],
            memory=hashlib.sha256(_json(self.diagnostics._export_records())).hexdigest(),
            epoch=self.diagnostics._epoch,
            configuration=self.configuration.snapshot()["revision"])
        return main, files, fingerprint, len(archives)

    def backup(self):
        try:
            with instance_lock(self.store.directory):
                self._check_installation()
                raw = self.store._read()
                if raw is None:
                    raise ValueError
                value = self.store._validate(self.store._decode(raw), self.store.clock())
                value = self.store._prune(value, self.store.clock())
                return dict(format=1, content=self._backup_cipher.encrypt(_json(value)).decode())
        except Exception:
            raise ControlError(409, "history_backup_unavailable") from None

    def preview(self, envelope, session):
        self._plan = None
        try:
            if (type(envelope) is not dict or set(envelope) != {"format", "content"}
                    or type(envelope["format"]) is not int or envelope["format"] != 1
                    or type(envelope["content"]) is not str
                    or len(envelope["content"]) > self.MAX_TRANSFER):
                raise ValueError
            raw = self._backup_cipher.decrypt(envelope["content"].encode("ascii"))
            if len(raw) > self.store.MAX_BYTES:
                raise ValueError
            now = self.store.clock()
            value = self.store._validate(self.store._decode(raw), now)
            rows = self.store._prune(value, now)["records"]
            with instance_lock(self.store.directory):
                main, files, fingerprint, used = self._snapshot()
            tick = self.monotonic()
            if type(tick) not in (int, float) or not math.isfinite(tick):
                raise ValueError
            token = secrets.token_urlsafe(32)
            counts = dict(services=len(rows), samples=sum(len(r["history"]) for r in rows),
                          incidents=sum(len(r["incidents"]) for r in rows))
            self._plan = dict(token=token, session=session, rows=deepcopy(rows),
                fingerprint=fingerprint, tick=tick, value=value)
            return dict(preview_token=token, expires_in=self.PREVIEW_SECONDS, **counts,
                service_names=[r["service_id"] for r in rows], backup_saved_at=value["saved_at"],
                expired_samples=sum(len(r["history"]) for r in value["records"])-counts["samples"],
                preserved_files=int(main is not None) + len(files), archive_slots_left=self.MAX_ARCHIVES-used,
                historical_only=True, runtime_applied=False,
                effect="Replace diagnostic history only; preserve displaced bytes privately; no VPN changes.")
        except ControlError:
            raise
        except Exception:
            raise ControlError(400, "history_backup_rejected") from None

    def confirm(self, token, session):
        plan, self._plan = self._plan, None  # One attempt, including stale/failed requests.
        if (plan is None or type(token) is not str or len(token) > 128
                or not hmac.compare_digest(token, plan["token"]) or session != plan["session"]):
            raise ControlError(409, "history_preview_required")
        archive = None
        try:
            tick = self.monotonic()
            if not math.isfinite(tick) or not 0 <= tick-plan["tick"] < self.PREVIEW_SECONDS:
                raise ControlError(409, "history_preview_expired")
            now = self.store.clock()
            rows = self.store._prune(self.store._validate(deepcopy(plan["value"]), now), now)["records"]
            if rows != plan["rows"]:
                raise ControlError(409, "history_preview_changed")
            scratch = ServiceDiagnostics(None, clock=lambda: now,
                                         monotonic=self.diagnostics.monotonic)
            scratch._restore_records(rows, "history_restore")
            value = self.store._validate(dict(schema=1, instance=self.store.identity,
                saved_at=now, records=scratch._export_records()), now)
            replacement = _json(value)
            if len(replacement) > self.store.MAX_BYTES:
                raise ControlError(409, "history_capacity_exceeded")
            with instance_lock(self.store.directory):
                main, files, fingerprint, used = self._snapshot()
                if fingerprint != plan["fingerprint"]:
                    raise ControlError(409, "history_preview_changed")
                evidence = dict(schema=1, kind="preserved-diagnostic-evidence",
                    instance=self.store.identity, saved_at=now,
                    custody_fingerprint=fingerprint,
                    main=None if main is None else base64.b64encode(main).decode(),
                    pending=[dict(name=p.name, content=base64.b64encode(raw).decode()) for p, raw in files],
                    memory=self.diagnostics._export_records())
                encrypted = self._evidence_cipher.encrypt(_json(evidence))
                if len(encrypted) > self.MAX_EVIDENCE_BYTES:
                    raise ControlError(409, "history_evidence_capacity_reached")
                archive = self.store.directory / ("recovery-" + secrets.token_hex(16) + ".nxbak")
                private_write(archive, encrypted, create_only=True)
                _sync(self.store.directory)  # Preserve displaced bytes before replacement.
                temporary = self.store.directory / (".restore-" + secrets.token_hex(16))
                try:
                    private_write(temporary, replacement, create_only=True)
                    self._check_installation()
                    current = self.store._read()
                    current_main = None if current is None else (
                        self._identity(self.store.path), hashlib.sha256(current).hexdigest())
                    if (current_main != fingerprint["main"]
                            or self.configuration.snapshot()["revision"] != fingerprint["configuration"]
                            or hashlib.sha256(_json(self.diagnostics._export_records())).hexdigest() != fingerprint["memory"]
                            or self.diagnostics._epoch != fingerprint["epoch"]):
                        raise OSError("history changed before commit")
                    os.replace(temporary, self.store.path)
                    _sync(self.store.directory)
                    for path, raw in files:
                        expected = next(item for item in fingerprint["pending"] if item[0] == path.name)
                        if (self.store._read_file(path, self.store.MAX_BYTES) != raw
                                or self._identity(path) != expected[1]):
                            raise OSError("pending history changed before preservation completed")
                        path.unlink()  # Only the exact previewed and now preserved private pending file.
                    _sync(self.store.directory)
                finally:
                    temporary.unlink(missing_ok=True)
                self.store._expected = hashlib.sha256(replacement).hexdigest()
                self.store._last_saved_at = now
                self.store._loaded = True
                self.diagnostics._records = scratch._records
                self.diagnostics._sequence = scratch._sequence
                self.diagnostics._epoch = scratch._epoch
                self.diagnostics.storage_state = "durable"
            return dict(history_restored=True, preserved_evidence=True,
                        historical_only=True, runtime_applied=False)
        except ControlError:
            raise
        except Exception:
            if archive is not None:
                self.diagnostics._epoch = secrets.token_hex(16)
                for record in self.diagnostics._records.values():
                    record["invalidated"] = True
                self.diagnostics.storage_state = "unavailable"
            raise ControlError(409, "history_repair_uncertain_refresh_required") from None
