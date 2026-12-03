"""Explicit custody transfer of fixed private encrypted recovery archives only."""
import hashlib
import hmac
import math
import re
import secrets

from .bootstrap import instance_lock
from .history_recovery import _sync
from .service_control import ControlError


class ArchiveCustody:
    EXPORT_SECONDS = 300

    def __init__(self, recovery):
        self.recovery = recovery
        self.store = recovery.store
        self._plan = None

    def cancel(self):
        self._plan = None

    def _path(self, archive_id):
        if type(archive_id) is not str or not re.fullmatch(r"[0-9a-f]{32}", archive_id):
            raise ControlError(400, "archive_id_rejected")
        return self.store.directory / ("recovery-" + archive_id + ".nxbak")

    def _inventory(self):
        self.recovery._check_installation()
        paths = sorted(self.store.directory.glob("recovery-*.nxbak"))
        if len(paths) > self.recovery.MAX_ARCHIVES:
            raise ControlError(409, "archive_custody_held")
        result = []
        for path in paths:
            archive_id = path.name.removeprefix("recovery-").removesuffix(".nxbak")
            self._path(archive_id)
            before = self.recovery._identity(path)
            raw = self.store._read_file(path, self.recovery.MAX_EVIDENCE_BYTES)
            if raw is None or self.recovery._identity(path) != before:
                raise ControlError(409, "archive_changed")
            result.append(dict(archive_id=archive_id, identity=before,
                               bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        return result

    def _read(self, entry):
        path = self._path(entry["archive_id"])
        raw = self.store._read_file(path, self.recovery.MAX_EVIDENCE_BYTES)
        if (raw is None or self.recovery._identity(path) != entry["identity"]
                or hashlib.sha256(raw).hexdigest() != entry["sha256"]):
            raise ControlError(409, "archive_changed")
        # Authentication checks ciphertext provenance; preserved corrupt bytes
        # inside are intentionally not interpreted, rendered or re-imported.
        value = self.store._decode(self.recovery._evidence_cipher.decrypt(raw))
        if (type(value) is not dict
                or set(value) != {"schema", "kind", "instance", "saved_at", "custody_fingerprint",
                                  "main", "pending", "memory"}
                or type(value.get("schema")) is not int or value["schema"] != 1
                or value.get("kind") != "preserved-diagnostic-evidence"
                or value.get("instance") != self.store.identity
                or type(value.get("custody_fingerprint")) is not dict
                or value.get("main") is not None and type(value["main"]) is not str
                or type(value.get("pending")) is not list or type(value.get("memory")) is not list
                or type(value.get("saved_at")) not in (int, float)
                or not math.isfinite(value["saved_at"]) or value["saved_at"] < 0):
            raise ValueError("unknown evidence")
        return raw, value["saved_at"]

    def _tick(self):
        tick = self.recovery.monotonic()
        if type(tick) not in (int, float) or not math.isfinite(tick):
            raise ControlError(409, "archive_review_expired")
        return tick

    def _take(self, token, session, phase):
        plan, self._plan = self._plan, None
        if (plan is None or plan["phase"] != phase or type(token) is not str
                or len(token) > 128 or not hmac.compare_digest(token, plan["token"])
                or session != plan["session"]):
            raise ControlError(409, "archive_review_required")
        seconds = self.EXPORT_SECONDS if phase == "export" else self.recovery.PREVIEW_SECONDS
        if not 0 <= self._tick() - plan["tick"] < seconds:
            raise ControlError(409, "archive_review_expired")
        return plan

    def inventory(self):
        try:
            with instance_lock(self.store.directory):
                entries = self._inventory()
                items = []
                for entry in entries:
                    _, saved_at = self._read(entry)
                    items.append({k: entry[k] for k in ("archive_id", "bytes", "sha256")})
                    items[-1]["saved_at"] = saved_at
                return dict(archives=items, capacity=self.recovery.MAX_ARCHIVES,
                            automatic_deletion=False, runtime_applied=False)
        except ControlError:
            raise
        except Exception:
            raise ControlError(409, "archive_custody_held") from None

    def export(self, archive_id, session):
        self.cancel()
        try:
            self._path(archive_id)
            with instance_lock(self.store.directory):
                entries = self._inventory()
                entry = next(e for e in entries if e["archive_id"] == archive_id)
                raw, saved_at = self._read(entry)
                token = secrets.token_urlsafe(32)
                self._plan = dict(phase="export", token=token, session=session,
                    entries=entries, selected=entry, tick=self._tick(), saved_at=saved_at)
                return dict(export_token=token, expires_in=self.EXPORT_SECONDS,
                    download=dict(format=1, kind="encrypted-preserved-evidence",
                        archive_id=archive_id, sha256=entry["sha256"], content=raw.decode("ascii")),
                    runtime_applied=False)
        except ControlError:
            raise
        except Exception:
            raise ControlError(409, "archive_custody_held") from None

    def preview(self, token, session, saved_copy_confirmed):
        plan = self._take(token, session, "export")
        if saved_copy_confirmed is not True:
            raise ControlError(400, "archive_saved_copy_acknowledgement_required")
        try:
            with instance_lock(self.store.directory):
                if self._inventory() != plan["entries"]:
                    raise ControlError(409, "archive_changed")
                self._read(plan["selected"])
            plan.update(phase="remove", token=secrets.token_urlsafe(32), tick=self._tick())
            self._plan = plan
            return dict(preview_token=plan["token"], expires_in=self.recovery.PREVIEW_SECONDS,
                archive_id=plan["selected"]["archive_id"], bytes=plan["selected"]["bytes"],
                sha256=plan["selected"]["sha256"], saved_at=plan["saved_at"],
                removes_local_copy=True, downloaded_copy_verified=False, runtime_applied=False)
        except ControlError:
            raise
        except Exception:
            raise ControlError(409, "archive_custody_held") from None

    def confirm(self, token, session):
        plan = self._take(token, session, "remove")
        try:
            with instance_lock(self.store.directory):
                if self._inventory() != plan["entries"]:
                    raise ControlError(409, "archive_changed")
                self.recovery._check_installation()
                self._read(plan["selected"])
                # Authentication can be costly. Recheck after it, not only
                # before decryption, and bind the exact inode being removed.
                if self._inventory() != plan["entries"]:
                    raise ControlError(409, "archive_changed")
                if not 0 <= self._tick() - plan["tick"] < self.recovery.PREVIEW_SECONDS:
                    raise ControlError(409, "archive_review_expired")
                self._path(plan["selected"]["archive_id"]).unlink()
                _sync(self.store.directory)
            return dict(local_archive_removed=True, removed_archive_id=plan["selected"]["archive_id"],
                        runtime_applied=False, history_changed=False)
        except ControlError:
            raise
        except Exception:
            raise ControlError(409, "archive_removal_uncertain_refresh_required") from None
