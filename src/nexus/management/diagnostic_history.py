"""Bounded private history snapshots. Never restores current availability.

One fixed state subdirectory, atomic replacement, per-operation OS lock and
compare-and-swap custody. Unknown/corrupt data is preserved, never reset.
"""
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import stat
import time

from .bootstrap import _unlinked, _private_permissions, instance_lock, private_write


class HistoryError(ValueError):
    pass


def _number(value):
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 10**12


def _integer(value):
    return type(value) is int and 0 <= value < 2**63


def _hex(value, size=64):
    return type(value) is str and re.fullmatch("[0-9a-f]{" + str(size) + "}", value) is not None


class DiagnosticHistoryStore:
    MAX_BYTES = 4 * 1024 * 1024
    MAX_SERVICES, MAX_HISTORY, MAX_INCIDENTS, MAX_GAPS = 128, 64, 32, 16
    RETENTION_SECONDS = 7 * 24 * 60 * 60
    GAP_REASONS = {"restart", "configuration_generation_changed", "observation_gap", "history_restore"}

    def __init__(self, state, *, clock=time.time):
        self.directory = Path(state.directory).absolute() / "diagnostic-history"
        self.path = self.directory / "history.json"
        self.identity = state.identity_path.read_text().strip()
        self.clock = clock
        self._expected = None
        self._loaded = False
        self._last_saved_at = 0

    def _read(self):
        return self._read_file(self.path, self.MAX_BYTES)

    @staticmethod
    def _read_file(path, maximum):
        _unlinked(path)
        try:
            info = path.stat()
        except FileNotFoundError:
            return None
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_size > maximum
                or os.name != "nt" and (info.st_uid != os.getuid() or info.st_mode & 0o077)):
            raise HistoryError("history_file_rejected")
        _private_permissions(path)
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            if not os.path.samestat(info, os.fstat(stream.fileno())):
                raise HistoryError("history_file_changed")
            raw = stream.read(maximum + 1)
        if len(raw) > maximum:
            raise HistoryError("history_file_rejected")
        return raw

    @staticmethod
    def _decode(raw):
        def pairs(items):
            result = {}
            for key, value in items:
                if key in result:
                    raise HistoryError("history_schema_rejected")
                result[key] = value
            return result
        def constant(value):
            raise HistoryError("history_schema_rejected")
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)

    def _validate(self, value, now):
        def require(condition):
            if not condition:
                raise HistoryError("history_schema_rejected")
        require(_number(now))
        require(type(value) is dict and set(value) == {"schema", "instance", "saved_at", "records"})
        require(type(value["schema"]) is int and value["schema"] == 1
                and value["instance"] == self.identity and _number(value["saved_at"]))
        if now < value["saved_at"]:
            raise HistoryError("history_clock_unverified")
        records = value["records"]
        require(type(records) is list and len(records) <= self.MAX_SERVICES)
        seen = set()
        for row in records:
            require(type(row) is dict and set(row) == {
                "service_id", "history", "incidents", "gaps",
                "history_truncated", "incidents_truncated", "gaps_truncated"})
            name = row["service_id"]
            require(type(name) is str and 0 < len(name) <= 256 and name.isprintable())
            require(name not in seen)
            seen.add(name)
            require(all(type(row[k]) is bool for k in
                        ("history_truncated", "incidents_truncated", "gaps_truncated")))
            for key, maximum in (("history", self.MAX_HISTORY), ("incidents", self.MAX_INCIDENTS),
                                 ("gaps", self.MAX_GAPS)):
                require(type(row[key]) is list and len(row[key]) <= maximum)
            for event in row["history"]:
                require(type(event) is dict and set(event) == {
                    "sequence", "observed_at", "availability", "desired_revision",
                    "configuration_revision", "evidence", "generation", "epoch"})
                require(_integer(event["sequence"]) and _number(event["observed_at"])
                        and event["observed_at"] <= value["saved_at"]
                        and event["availability"] in {"available", "degraded"}
                        and _integer(event["desired_revision"]) and event["desired_revision"] > 0
                        and _hex(event["configuration_revision"])
                        and _hex(event["generation"]) and _hex(event["epoch"], 32)
                        and event["evidence"] == "passive_runtime_request")
            for incident in row["incidents"]:
                require(type(incident) is dict and set(incident) == {
                    "incident_id", "started_at", "last_observed_at", "resolved_at", "state",
                    "reason", "generation", "epoch"})
                require(_integer(incident["incident_id"]) and _number(incident["started_at"])
                        and _number(incident["last_observed_at"])
                        and incident["started_at"] <= incident["last_observed_at"] <= value["saved_at"]
                        and incident["state"] in {"open", "resolved", "coverage_lost"}
                        and incident["reason"] == "request_failed_or_upstream_error"
                        and _hex(incident["generation"]) and _hex(incident["epoch"], 32))
                resolved = incident["resolved_at"]
                require((incident["state"] == "resolved" and _number(resolved)
                         and incident["last_observed_at"] <= resolved <= value["saved_at"])
                        or (incident["state"] != "resolved" and resolved is None))
            for gap in row["gaps"]:
                require(type(gap) is dict and set(gap) == {"observed_at", "reason"})
                require(_number(gap["observed_at"]) and gap["observed_at"] <= value["saved_at"]
                        and gap["reason"] in self.GAP_REASONS)
        return value

    def _prune(self, value, now):
        value = deepcopy(value)
        cutoff = now - self.RETENTION_SECONDS
        for row in value["records"]:
            for key, time_key, flag in (("history", "observed_at", "history_truncated"),
                                       ("incidents", "last_observed_at", "incidents_truncated"),
                                       ("gaps", "observed_at", "gaps_truncated")):
                previous = row[key]
                row[key] = [item for item in previous if item[time_key] >= cutoff]
                if len(row[key]) != len(previous):
                    row[flag] = True
        value["records"] = [row for row in value["records"]
                            if row["history"] or row["incidents"]]
        return value

    def load(self):
        existing = self.directory.exists()
        with instance_lock(self.directory):
            raw = self._read()
            if raw is None and existing:
                raise HistoryError("history_snapshot_missing")
            now = self.clock()
            if not _number(now):
                raise HistoryError("history_clock_unverified")
            value = (dict(schema=1, instance=self.identity, saved_at=now, records=[])
                     if raw is None else self._validate(self._decode(raw), now))
            self._expected = None if raw is None else hashlib.sha256(raw).hexdigest()
            self._loaded = True
            self._last_saved_at = value["saved_at"]
            return self._prune(value, now)["records"]

    def save(self, records):
        if not self._loaded:
            raise HistoryError("history_unverified")
        with instance_lock(self.directory):
            previous = self._read()
            digest = None if previous is None else hashlib.sha256(previous).hexdigest()
            if digest != self._expected:
                raise HistoryError("history_writer_changed")
            now = self.clock()
            if not _number(now) or now < self._last_saved_at:
                raise HistoryError("history_clock_unverified")
            value = self._validate(dict(schema=1, instance=self.identity, saved_at=now,
                                        records=records), now)
            raw = json.dumps(self._prune(value, now), allow_nan=False, separators=(",", ":")).encode()
            if len(raw) > self.MAX_BYTES:
                raise HistoryError("history_capacity_exceeded")
            # A crash can leave one uncommitted private snapshot. Hold rather
            # than accumulate more files or delete an unverified prior write.
            if any(self.directory.glob(".history-*")):
                raise HistoryError("history_pending_recovery_required")
            temporary = self.directory / (".history-" + secrets.token_hex(16))
            try:
                private_write(temporary, raw, create_only=True)
                os.replace(temporary, self.path)
                if os.name != "nt":
                    descriptor = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
                    try:
                        os.fsync(descriptor)
                    finally:
                        os.close(descriptor)
                self._expected = hashlib.sha256(raw).hexdigest()
                self._last_saved_at = now
            finally:
                temporary.unlink(missing_ok=True)
