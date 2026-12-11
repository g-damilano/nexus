"""Passive, bounded traffic observations; never an active probe.

Only the trusted runtime adapter installs this observer. No HTTP API accepts
evidence. Samples describe completed requests, not continuous uptime or SLA.
"""
from collections import OrderedDict, deque
from copy import deepcopy
import math
import time
import hashlib
import json
import secrets
from dataclasses import asdict

from .service_control import ServiceIntent
from .diagnostic_history import DiagnosticHistoryStore, _number
from .status_projection import empty_public_observation


class ServiceDiagnostics:
    TTL = 60
    MAX_SERVICES = 128
    MAX_HISTORY = 64
    MAX_INCIDENTS = 32

    def __init__(self, adapter, *, clock=time.time, monotonic=time.monotonic):
        self.adapter = adapter
        self.clock, self.monotonic = clock, monotonic
        self._records = OrderedDict()
        self._sequence = 0
        self._epoch = secrets.token_hex(16)
        self._store = None
        self.storage_state = "memory_only"

    @staticmethod
    def _generation(binding):
        return hashlib.sha256(json.dumps(
            [tuple(asdict(intent) for intent in binding[0]), binding[1]],
            sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def _gap(self, record, reason, now):
        gaps = record["gaps"]
        if len(gaps) == gaps.maxlen:
            record["gaps_dropped"] += 1
        gaps.append(dict(observed_at=now, reason=reason))

    def attach_store(self, store):
        """One management lifetime; restored evidence is never current authority."""
        if self._store is not None or self._records:
            raise ValueError("History storage must be bound before collecting observations")
        self._store = store
        try:
            rows = store.load()
            self._restore_records(rows, "restart")
            self._persist()
        except Exception:
            self.storage_state = "unavailable"

    def _restore_records(self, rows, reason):
        """Validated historical data only; a new epoch also fences old callbacks."""
        self._epoch = secrets.token_hex(16)
        self._records = OrderedDict()
        self._sequence = 0
        now = self.clock()
        for row in rows:
            incidents = deepcopy(row["incidents"])
            for incident in incidents:
                if incident["state"] == "open":
                    incident["state"] = "coverage_lost"
            record = dict(history=deque(deepcopy(row["history"]), maxlen=self.MAX_HISTORY),
                incidents=deque(incidents, maxlen=self.MAX_INCIDENTS),
                gaps=deque(deepcopy(row["gaps"]), maxlen=16),
                dropped=int(row["history_truncated"]), incidents_dropped=int(row["incidents_truncated"]),
                gaps_dropped=int(row["gaps_truncated"]), binding=None, tick=None, invalidated=True)
            self._gap(record, reason, now)
            self._records[row["service_id"]] = record
            self._sequence = max([self._sequence] + [i["sequence"] for i in row["history"]]
                                 + [i["incident_id"] for i in incidents])

    def _export_records(self):
        return [dict(service_id=name, history=list(record["history"]),
            incidents=list(record["incidents"]), gaps=list(record["gaps"]),
            history_truncated=bool(record["dropped"]), incidents_truncated=bool(record["incidents_dropped"]),
            gaps_truncated=bool(record["gaps_dropped"])) for name, record in self._records.items()]

    def _retention(self):
        if self._store is None:
            return False
        now = self.clock()
        if type(now) not in (int, float) or not math.isfinite(now):
            return False
        changed = False
        cutoff = now - self._store.RETENTION_SECONDS
        for service_id, record in list(self._records.items()):
            for key, stamp, flag in (("history", "observed_at", "dropped"),
                                     ("incidents", "last_observed_at", "incidents_dropped"),
                                     ("gaps", "observed_at", "gaps_dropped")):
                before = record[key]
                after = [item for item in before if item[stamp] >= cutoff]
                record[key] = deque(after, maxlen=before.maxlen)
                record[flag] += len(before) - len(after)
                changed = changed or len(before) != len(after)
            if not record["history"] and not record["incidents"]:
                del self._records[service_id]
                changed = True
        return changed

    def _persist(self):
        if self._store is None:
            return
        try:
            self._retention()
            self._store.save(self._export_records())
            self.storage_state = "durable"
        except Exception:
            self.storage_state = "unavailable"

    def _binding(self, proxy, route):
        runtime = self.adapter.runtime
        ingress = proxy._ingress_port
        source, target = runtime.services.get(ingress), runtime.services.get(route)
        if source is None or target is None or not source.endpoint_ids or not target.endpoint_ids:
            return None
        if (runtime._controllers.get(ingress) is not proxy or proxy._admission_closed
                or source.service_id not in runtime.active_service_ids
                or target.service_id not in runtime.active_service_ids
                or self.adapter.scope != "live"
                or any(getattr(component, "dry_run", None) is not False for component in (
                    proxy, proxy.proxy_executor, proxy.transaction_executor,
                    proxy.transaction_controller, runtime.connection_executor))):
            return None
        proxy._validate_service_route(ingress, route)
        def intent(service, port):
            return ServiceIntent(service.service_id, self.adapter.configuration_revision,
                                 service.desired_revision, port, service.endpoint_ids,
                                 runtime.port_map[port])
        intents = (intent(source, ingress), intent(target, route))
        fingerprints = tuple(self.adapter.profile_fingerprints(item) for item in intents)
        if any(value is None for value in fingerprints):
            return None
        return (intents, fingerprints, proxy, runtime._controllers.get(route))

    def begin(self, proxy, transaction):
        """Capture route/generation before awaiting; never trust response identity."""
        route = transaction.get("proxy_port_route")
        if type(route) is not int:
            return None
        binding = self._binding(proxy, route)
        if binding is None:
            return None
        service = binding[0][0]
        started = self.monotonic()
        epoch = self._epoch

        def complete(result=None, *, failed=False):
            # Recheck stop/restart, mode, revision, membership and profile changes.
            current = self._binding(proxy, route)
            now, tick = self.clock(), self.monotonic()
            if (epoch != self._epoch or current != binding or not all(type(n) in (int, float) and math.isfinite(n)
                    for n in (now, tick, started)) or not 0 <= tick - started <= self.TTL):
                return
            if failed:
                outcome = "degraded"
            elif (type(result) is dict and result.get("execution_scope") == "live"
                    and result.get("status") == "success"
                    and result.get("endpoint") in binding[0][0].endpoint_ids
                    and result.get("endpoint") in binding[0][1].endpoint_ids
                    and type(result.get("status_code")) is int
                    and 100 <= result["status_code"] <= 599):
                # HTTP errors still prove transport, but are request incidents,
                # not proof that the VPN itself failed or the service is down.
                outcome = "available" if result["status_code"] < 500 else "degraded"
            else:
                return
            self._record(service.service_id, binding, outcome, now, tick)
        return complete

    def _record(self, service_id, binding, outcome, now, tick):
        self._retention()
        record = self._records.get(service_id)
        if record is None:
            if len(self._records) >= self.MAX_SERVICES:
                self._records.popitem(last=False)
            record = dict(history=deque(maxlen=self.MAX_HISTORY), incidents_dropped=0,
                          incidents=deque(maxlen=self.MAX_INCIDENTS), dropped=0,
                          binding=None, tick=None, gaps=deque(maxlen=16), gaps_dropped=0)
            self._records[service_id] = record
        self._records.move_to_end(service_id)
        continuous = (not record.get("invalidated", False)
                      and record["binding"] == binding and record["tick"] is not None
                      and 0 <= tick - record["tick"] < self.TTL)
        incidents = record["incidents"]
        generation = self._generation(binding)
        if record["history"] and not continuous:
            self._gap(record, "configuration_generation_changed"
                if record["history"][-1]["generation"] != generation else "observation_gap", now)
        active = incidents[-1] if incidents and incidents[-1]["state"] == "open" else None
        if active and not continuous:
            active["state"] = "coverage_lost"
            active = None
        self._sequence += 1
        event = dict(sequence=self._sequence, observed_at=now, availability=outcome,
                     desired_revision=binding[0][0].desired_revision,
                     configuration_revision=binding[0][0].configuration_revision,
                     evidence="passive_runtime_request", generation=generation, epoch=self._epoch)
        if len(record["history"]) == self.MAX_HISTORY:
            record["dropped"] += 1
        record["history"].append(event)
        if outcome == "degraded":
            if active is None:
                active = dict(incident_id=self._sequence, started_at=now,
                               last_observed_at=now, resolved_at=None, state="open",
                               reason="request_failed_or_upstream_error",
                               generation=generation, epoch=self._epoch)
                if len(incidents) == self.MAX_INCIDENTS:
                    record["incidents_dropped"] += 1
                incidents.append(active)
            else:
                active["last_observed_at"] = now
        elif active is not None:
            active.update(state="resolved", resolved_at=now)
        record.update(binding=binding, tick=tick, invalidated=False)
        self._persist()

    def snapshot(self, row, configuration_revision, *, historical_only=False):
        if self._retention():
            self._persist()  # Lazily retire expired bytes on authenticated projection.
        result = dict(availability="unknown", last_observation=None, history=[], incidents=[],
                      observation_coverage="not_collected", fresh_for_seconds=0,
                      history_truncated=False,
                      incidents_truncated=False,
                      gaps=[], gaps_truncated=False, current_generation=None,
                      history_storage=self.storage_state,
                      retention_seconds=self._store.RETENTION_SECONDS if self._store else None,
                      reason="No retained bound live runtime request observations are available.")
        record = self._records.get(row["service_id"])
        if record is None:
            return result
        tick = self.monotonic()
        age = tick - record["tick"] if record["tick"] is not None else None
        event = record["history"][-1] if record["history"] else None
        binding = record["binding"]
        wall, context = None, None
        try:
            wall = self.clock()
            intent = ServiceIntent(row["service_id"], configuration_revision,
                                   row["desired_revision"], row["port"],
                                   tuple(row["endpoint_ids"] or ()), row["region"])
            current_binding = (self._binding(binding[2], binding[0][1].port)
                               if not historical_only and binding is not None and intent == binding[0][0]
                               else None)
            context = (intent, current_binding, historical_only)
        except Exception:
            pass
        generation_current, valid, _ = self._evaluate_currentness(record, event, age, wall, context=context)
        result.update(last_observation=deepcopy(event), history=deepcopy(list(record["history"])),
                      incidents=deepcopy(list(record["incidents"])),
                      observation_coverage="bounded_retained_request_samples",
                      history_truncated=record["dropped"] > 0,
                      incidents_truncated=record["incidents_dropped"] > 0,
                      gaps=deepcopy(list(record["gaps"])),
                      gaps_truncated=record["gaps_dropped"] > 0,
                      current_generation=self._generation(binding) if generation_current else None,
                      reason="Observations are stale or no longer bound to current runtime intent.")
        if valid:
            result.update(availability=event["availability"], fresh_for_seconds=self.TTL - age,
                          reason="Last completed live runtime request; not continuous monitoring or uptime.")
        else:
            record["invalidated"] = True
            for incident in record["incidents"]:
                if incident["state"] == "open":
                    incident["state"] = "coverage_lost"
            for incident in result["incidents"]:
                if incident["state"] == "open":
                    incident["state"] = "coverage_lost"
        for item in result["history"] + result["incidents"]:
            item["before_restart"] = item["epoch"] != self._epoch
        return result

    @classmethod
    def _evaluate_currentness(cls, record, event, age, wall, *, context):
        """Pure facts only. Null context cannot establish current attribution."""
        generation_current = valid = timely = False
        try:
            binding = record["binding"]
            generation_current = (
                context is not None and not context[2] and binding is not None
                and context[0] == binding[0][0] and context[1] == binding)
            timely = (event is not None
                      and type(age) in (int, float) and math.isfinite(age) and 0 <= age < cls.TTL
                      and type(wall) in (int, float) and math.isfinite(wall)
                      and wall >= event["observed_at"])
            valid = generation_current and not record.get("invalidated", False) and timely
        except Exception:
            pass
        return generation_current, valid, timely

    def observation_view(self, *, wall, monotonic):
        """Bounded memory-only public evidence, never a currentness producer.

        Read eligibility on copies/references without touching retention, identity,
        binding callbacks or history storage. All returned containers are new.
        """
        unknown = empty_public_observation(unknown=True)
        try:
            if not _number(wall) or type(self._records) not in (dict, OrderedDict):
                return unknown
            if len(self._records) > self.MAX_SERVICES:
                return unknown
            cutoff = wall - DiagnosticHistoryStore.RETENTION_SECONDS
            candidates = []
            previous = "unknown"
            for record in tuple(self._records.values()):
                if type(record) is not dict or not {"history", "incidents", "binding", "tick"} <= set(record):
                    return unknown
                history, incidents = record["history"], record["incidents"]
                if (type(history) not in (deque, list, tuple) or len(history) > self.MAX_HISTORY
                        or type(incidents) not in (deque, list, tuple) or len(incidents) > self.MAX_INCIDENTS):
                    return unknown
                events = tuple(history)
                for event in events:
                    if (type(event) is not dict or not _number(event.get("observed_at"))
                            or event.get("evidence") != "passive_runtime_request"
                            or event.get("availability") not in ("available", "degraded")
                            or type(event.get("epoch")) is not str or len(event["epoch"]) != 32):
                        return unknown
                    stamp = event["observed_at"]
                    if stamp > wall:
                        return unknown  # Never hide clock rollback by selecting an older sample.
                    if stamp < cutoff:
                        continue
                    historical = (self.adapter is None or record["binding"] is None
                                  or record.get("invalidated", False) or event["epoch"] != self._epoch)
                    age = None
                    if (event is events[-1] and type(monotonic) in (int, float)
                            and type(record["tick"]) in (int, float)):
                        age = monotonic - record["tick"]
                    # Intentionally no public saved-intent/current-binding hook.
                    _, _, timely = self._evaluate_currentness(record, event, age, wall, context=None)
                    if historical:
                        freshness = "historical"
                    elif type(age) not in (int, float) or not math.isfinite(age) or age < 0:
                        freshness = "unknown"
                    else:
                        freshness = "unverified" if timely else "stale"
                    candidates.append((stamp, freshness, "historical" if historical else "unknown"))
                for incident in tuple(incidents):
                    if (type(incident) is not dict or not _number(incident.get("last_observed_at"))
                            or incident.get("state") not in ("open", "resolved", "coverage_lost")
                            or incident.get("reason") != "request_failed_or_upstream_error"):
                        return unknown
                    if incident["last_observed_at"] > wall:
                        return unknown
                    if incident["last_observed_at"] >= cutoff:
                        previous = "request_issue_observed"
            result = empty_public_observation()
            result["incidents"]["previous"] = previous
            if candidates:
                latest = max(item[0] for item in candidates)
                tied = [item for item in candidates if item[0] == latest]
                precedence = {"unverified": 0, "stale": 1, "historical": 2, "unknown": 3}
                result.update(
                    evidence_kind="passive_runtime_request", last_observed_minute=int(latest // 60) * 60,
                    freshness=max((item[1] for item in tied), key=precedence.__getitem__),
                    binding="historical" if all(item[2] == "historical" for item in tied) else "unknown",
                )
            return result
        except Exception:
            return unknown
