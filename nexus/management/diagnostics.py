"""Passive, bounded, process-local traffic observations; never an active probe.

Only the trusted runtime adapter installs this observer. No HTTP API accepts
evidence. Samples describe completed requests, not continuous uptime or SLA.
"""
from collections import OrderedDict, deque
from copy import deepcopy
import math
import time

from .service_control import ServiceIntent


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

        def complete(result=None, *, failed=False):
            # Recheck stop/restart, mode, revision, membership and profile changes.
            current = self._binding(proxy, route)
            now, tick = self.clock(), self.monotonic()
            if (current != binding or not all(type(n) in (int, float) and math.isfinite(n)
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
        record = self._records.get(service_id)
        if record is None:
            if len(self._records) >= self.MAX_SERVICES:
                self._records.popitem(last=False)
            record = dict(history=deque(maxlen=self.MAX_HISTORY), incidents_dropped=0,
                          incidents=deque(maxlen=self.MAX_INCIDENTS), dropped=0,
                          binding=None, tick=None)
            self._records[service_id] = record
        self._records.move_to_end(service_id)
        continuous = (not record.get("invalidated", False)
                      and record["binding"] == binding and record["tick"] is not None
                      and 0 <= tick - record["tick"] < self.TTL)
        incidents = record["incidents"]
        active = incidents[-1] if incidents and incidents[-1]["state"] == "open" else None
        if active and not continuous:
            active["state"] = "coverage_lost"
            active = None
        self._sequence += 1
        event = dict(sequence=self._sequence, observed_at=now, availability=outcome,
                     desired_revision=binding[0][0].desired_revision,
                     configuration_revision=binding[0][0].configuration_revision,
                     evidence="passive_runtime_request")
        if len(record["history"]) == self.MAX_HISTORY:
            record["dropped"] += 1
        record["history"].append(event)
        if outcome == "degraded":
            if active is None:
                active = dict(incident_id=self._sequence, started_at=now,
                              last_observed_at=now, resolved_at=None, state="open",
                              reason="request_failed_or_upstream_error")
                if len(incidents) == self.MAX_INCIDENTS:
                    record["incidents_dropped"] += 1
                incidents.append(active)
            else:
                active["last_observed_at"] = now
        elif active is not None:
            active.update(state="resolved", resolved_at=now)
        record.update(binding=binding, tick=tick, invalidated=False)

    def snapshot(self, row, configuration_revision):
        result = dict(availability="unknown", last_observation=None, history=[], incidents=[],
                      observation_coverage="not_collected", fresh_for_seconds=0,
                      history_truncated=False,
                      incidents_truncated=False,
                      reason="No retained bound live runtime request observations are available.")
        record = self._records.get(row["service_id"])
        if record is None:
            return result
        tick = self.monotonic()
        age = tick - record["tick"]
        event = record["history"][-1]
        binding = record["binding"]
        valid = False
        try:
            wall = self.clock()
            intent = ServiceIntent(row["service_id"], configuration_revision,
                                   row["desired_revision"], row["port"],
                                   tuple(row["endpoint_ids"] or ()), row["region"])
            valid = (not record.get("invalidated", False) and intent == binding[0][0]
                     and self._binding(binding[2], binding[0][1].port) == binding
                     and type(age) in (int, float) and math.isfinite(age)
                     and 0 <= age < self.TTL
                     and type(wall) in (int, float) and math.isfinite(wall)
                     and wall >= event["observed_at"])
        except Exception:
            pass
        result.update(last_observation=deepcopy(event), history=deepcopy(list(record["history"])),
                      incidents=deepcopy(list(record["incidents"])),
                      observation_coverage="bounded_process_lifetime_samples",
                      history_truncated=record["dropped"] > 0,
                      incidents_truncated=record["incidents_dropped"] > 0,
                      reason="Observations are stale or no longer bound to current runtime intent.")
        if valid:
            result.update(availability=event["availability"], fresh_for_seconds=self.TTL - age,
                          reason="Last completed live runtime request; not continuous monitoring or uptime.")
        else:
            record["invalidated"] = True
            for incident in result["incidents"]:
                if incident["state"] == "open":
                    incident["state"] = "coverage_lost"
        return result
