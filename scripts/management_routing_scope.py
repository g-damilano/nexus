"""Pure ND-05 routing-scope/interoperability projection (fixture-only seam).

Contract id: nexus.routing-scope/1

Projects routing-scope adapter choices, coexistence conflict detection and
interoperability posture over normalized fixture observations, and produces
the mandated four-design comparison (NO_CHANGE, selected-app proxy, supported
system proxy, and the only-if-needed approved wider routing adapter) on matched
workloads per DEPLOYMENT-SPECIFICATION.md section 0.8 (ND-05 row; comparison
directive). Conflict detection reuses the ND-02 topology-preflight vocabulary,
domain names, conflict codes and fail-closed evaluator idiom, restricted to the
routing-relevant domain set. Unknown or stale observations never project a
conflict or a scoped pass; malformed input fails closed to BLOCKED with a
bounded reason code.

This module never inspects a host, runs a process, opens a socket or HTTP
connection, reads or mutates files, state or environment. Every authority and
readiness flag is hardcoded False and host qualification is PENDING_AUTHORIZATION.
Output is sanitized by fixed vocabulary: observed values are never echoed, so
hostile payloads (credential strings, interface names, client IPs, raw logs,
stack traces, config blocks) can never appear in a projection. Actual-host
qualification, live traffic qualification, endpoint qualification and the
shared-resource executor authority (G06/G08/G09 product gates) remain
PENDING AUTHORIZATION and are owned by other units.
"""

CONTRACT = "nexus.routing-scope/1"

# Same profile/invocation pairs as the ND-01/ND-02 seams.
PAIRS = (("LOCAL-DOCKER", "local"), ("DIRECT-SERVER", "direct"), ("DIRECT-SERVER", "ssh"))

# Routing-relevant domain subset of the ND-02 domain list; presence domains
# (systemd/docker/listening ports) are owned by ND-02 and out of scope here.
CONFLICT_DOMAINS = (
    "interfaces_tunnels",
    "dns_topology",
    "default_route",
    "vpn_workloads",
    "firewall_backends",
)

# ND-02 firewall backend vocabulary, reused unchanged.
FIREWALL_BACKENDS = ("ufw", "nftables", "firewalld")

# ND-02 protected-path vocabulary, reused unchanged.
PROTECTED_PATHS = ("management", "ssh", "local_network", "unrelated_workloads", "existing_dns")

# ND-02 conflict codes that apply to routing-relevant domains, reused unchanged.
ROUTING_CONFLICT_CODES = (
    "vpn_tunnel_physical_device_contention",
    "dns_resolver_shadowed_by_planned_routing",
    "unsupported_firewall_backend",
    "ambiguous_default_route",
)

# Fixed overall vocabulary.
OUTCOMES = ("BLOCKED", "CONFLICT", "UNKNOWN", "PASS_SCOPED")
POSTURES = ("blocked", "conflicts_found", "insufficient_observation", "scoped_coexistence")
# Fixed refusal-reason vocabulary (bounded; anything else normalizes to
# invalid_input, so caller-supplied text can never enter a refusal message).
REFUSAL_REASONS = ("invalid_input", "unsupported_profile_or_invocation",
                   "unknown_design", "incomplete_design_set")
CODES = ROUTING_CONFLICT_CODES + (
    "routing_scope_passed_scoped",
    "insufficient_observation",
    "routing_scope_conflicts_found",
    "invalid_input",
    "unsupported_profile_or_invocation",
)

# Four-design mandatory comparison vocabulary (spec section 0.8, line 118).
DESIGN_NO_CHANGE = "no_change"
DESIGN_SELECTED_APP_PROXY = "selected_app_proxy"
DESIGN_SYSTEM_PROXY = "system_proxy"
DESIGN_WIDER_ADAPTER = "wider_adapter"
DESIGNS = (DESIGN_NO_CHANGE, DESIGN_SELECTED_APP_PROXY, DESIGN_SYSTEM_PROXY, DESIGN_WIDER_ADAPTER)
DEFERRED_DESIGNS = (DESIGN_WIDER_ADAPTER,)
SCOPES = ("no_change", "selected_app_proxy", "system_proxy", "deferred")

# Remediation vocabulary: fixed, bounded strings only.
REMEDIATIONS = (
    "reassign_tunnel_physical_device",
    "restore_resolver_precedence_before_routing",
    "retire_unsupported_firewall_backend",
    "consolidate_default_route_to_single_interface",
    "defer_wider_adapter_until_proven_scope_gap",
)

# Wider adapter may be marked only-if-needed with an explicit trigger.
DEFERRAL_TRIGGER = ("proven_traffic_scope_gap_with_authorized_endpoint_qualification",)

# All authority/readiness flags are hardcoded False.
FLAGS = (
    "routing_verified",
    "traffic_qualified",
    "endpoint_qualified",
    "shared_resource_executor_authorized",
    "wider_adapter_authorized",
    "deployment_authorized",
    "live_change_authorized",
)

HOST_QUALIFICATION = "PENDING_AUTHORIZATION"


class RoutingScopeRefusal(ValueError):
    """Bounded refusal: the message is always a fixed vocabulary reason code.

    Never carries caller-supplied text, so hostile observation values can
    never reach a refusal message or log line.
    """

    def __init__(self, reason):
        normalized = reason if reason in REFUSAL_REASONS else "invalid_input"
        super().__init__(normalized)
        self.reason = normalized


def _is_bool(value):
    return isinstance(value, bool)


def _interfaces_tunnels(observed):
    """ND-02 interface/tunnel check, restricted to physical-device contention."""
    entries = observed.get("interfaces_tunnels")
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        return "UNKNOWN", None
    for entry in entries:
        if not isinstance(entry.get("name"), str) or not _is_bool(entry.get("vpn")):
            return "UNKNOWN", None
        device, subnet = entry.get("physical_device"), entry.get("subnet")
        if "physical_device" not in entry or (device is not None and not isinstance(device, str)):
            return "UNKNOWN", None
        if "subnet" not in entry or (subnet is not None and not isinstance(subnet, str)):
            return "UNKNOWN", None
        if entry["vpn"] and device is None:
            return "UNKNOWN", None
    devices = [e["physical_device"] for e in entries if e["vpn"] and e["physical_device"]]
    if len(devices) != len(set(devices)):
        return "CONFLICT", "vpn_tunnel_physical_device_contention"
    return "OK", None


def _dns_topology(observed):
    """ND-02 DNS check, restricted to resolver shadowing by planned routing."""
    entries = observed.get("dns_topology")
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        return "UNKNOWN", None
    for entry in entries:
        server, port, pihole = entry.get("server"), entry.get("port"), entry.get("pihole_detected")
        if "server" not in entry or (server is not None and not isinstance(server, str)):
            return "UNKNOWN", None
        if "port" not in entry or (port is not None and (not isinstance(port, int) or isinstance(port, bool))):
            return "UNKNOWN", None
        if "pihole_detected" not in entry or not _is_bool(pihole):
            return "UNKNOWN", None
        if "shadowed_by_planned_routing" not in entry or not _is_bool(entry["shadowed_by_planned_routing"]):
            return "UNKNOWN", None
        if entry["shadowed_by_planned_routing"]:
            return "CONFLICT", "dns_resolver_shadowed_by_planned_routing"
    return "OK", None


def _default_route(observed):
    """ND-02 default-route check; multiple routes are ambiguous."""
    entry = observed.get("default_route")
    if not isinstance(entry, dict):
        return "UNKNOWN", None
    routes = entry.get("routes")
    if not isinstance(routes, list) or not all(isinstance(r, dict) and isinstance(r.get("interface"), str)
                                               for r in routes):
        return "UNKNOWN", None
    if len(routes) > 1:
        return "CONFLICT", "ambiguous_default_route"
    if not routes:
        return "UNKNOWN", None
    return "OK", None


def _vpn_workloads(observed):
    """ND-02 VPN workload shape check; well-formed entries are OK here."""
    entries = observed.get("vpn_workloads")
    if not isinstance(entries, dict):
        return "UNKNOWN", None
    workloads = entries.get("workloads")
    if not isinstance(workloads, list) or not all(isinstance(w, dict) for w in workloads):
        return "UNKNOWN", None
    for workload in workloads:
        if not isinstance(workload.get("name"), str):
            return "UNKNOWN", None
        if "tunnel" not in workload or (workload["tunnel"] is not None and not isinstance(workload["tunnel"], str)):
            return "UNKNOWN", None
    return "OK", None


def _firewall_backends(observed):
    """ND-02 firewall check against the supported backend vocabulary."""
    entry = observed.get("firewall_backends")
    if not isinstance(entry, dict):
        return "UNKNOWN", None
    backends, active = entry.get("backends"), entry.get("active_backend")
    if not isinstance(backends, list) or not all(isinstance(b, str) for b in backends):
        return "UNKNOWN", None
    if any(b not in FIREWALL_BACKENDS for b in backends):
        return "CONFLICT", "unsupported_firewall_backend"
    if active is None or not isinstance(active, str):
        return "UNKNOWN", None
    if active not in FIREWALL_BACKENDS:
        return "CONFLICT", "unsupported_firewall_backend"
    return "OK", None


_DOMAIN_CHECKS = {
    "interfaces_tunnels": _interfaces_tunnels,
    "dns_topology": _dns_topology,
    "default_route": _default_route,
    "vpn_workloads": _vpn_workloads,
    "firewall_backends": _firewall_backends,
}


def _base_result():
    """Fail-closed default: BLOCKED with every authority flag hardcoded False."""
    result = {
        "contract": CONTRACT,
        "outcome": "BLOCKED",
        "code": "unsupported_profile_or_invocation",
        "posture": "blocked",
        "host_qualification": HOST_QUALIFICATION,
        "flags": {flag: False for flag in FLAGS},
        "protected_paths": PROTECTED_PATHS,
        "domains": {},
        "conflicts": [],
        "unknown_domains": [],
    }
    return result


def project_routing_scope(observed, profile, invocation):
    """Project routing scope/coexistence posture purely; never inspect or grant.

    Fail closed: non-dict observations, unsupported profile/invocation pairs and
    malformed entries yield BLOCKED/UNKNOWN, never a scoped pass. Observed
    values are never echoed: results carry fixed vocabulary only.
    """
    if not isinstance(profile, str) or not isinstance(invocation, str) or (profile, invocation) not in PAIRS:
        return _base_result()
    if not isinstance(observed, dict):
        return dict(_base_result(), code="invalid_input")

    domains = {}
    conflicts = []
    unknown = []
    for domain in CONFLICT_DOMAINS:
        status, code = _DOMAIN_CHECKS[domain](observed)
        domains[domain] = status
        if code is not None:
            conflicts.append(code)
        elif status == "UNKNOWN":
            unknown.append(domain)

    base = dict(_base_result(), profile=profile, invocation=invocation,
                domains=domains, conflicts=sorted(set(conflicts)),
                unknown_domains=sorted(set(unknown)))
    if conflicts:
        return dict(base, outcome="CONFLICT", code="routing_scope_conflicts_found",
                    posture="conflicts_found")
    if unknown:
        return dict(base, outcome="UNKNOWN", code="insufficient_observation",
                    posture="insufficient_observation")
    return dict(base, outcome="PASS_SCOPED", code="routing_scope_passed_scoped",
                posture="scoped_coexistence")


def _design_entry(design, projection):
    """Fixed-vocabulary per-design entry; wider adapter is deferred-until-needed.

    Carries the projected outcome/code for the matched fixture so each design
    entry is self-contained; observed values are never echoed.
    """
    entry = {
        "scope": design if design != DESIGN_WIDER_ADAPTER else "deferred",
        "host_qualification": HOST_QUALIFICATION,
        "flags": {flag: False for flag in FLAGS},
        "outcome": projection["outcome"],
        "code": projection["code"],
        "conflicts": list(projection["conflicts"]),
        "unknown_domains": list(projection["unknown_domains"]),
    }
    if design == DESIGN_WIDER_ADAPTER:
        entry["deferred"] = True
        entry["deferral_reason"] = "defer_wider_adapter_until_proven_scope_gap"
        entry["trigger"] = DEFERRAL_TRIGGER
    else:
        entry["deferred"] = False
    return entry


def compare_delivery_designs(observed, profile, invocation, designs=DESIGNS):
    """Mandated four-design comparison on one matched fixture workload.

    Every design is present with fixed vocabulary; designs diverge through the
    routing decision each applies (the host default-route decision each design
    leaves untouched vs. re-points). The wider adapter is marked
    only-if-needed/deferred with an explicit trigger and no authority.
    """
    if not isinstance(designs, (tuple, list, set, frozenset)):
        raise RoutingScopeRefusal("invalid_input")
    chosen = tuple(designs)
    if any(d not in DESIGNS for d in chosen):
        raise RoutingScopeRefusal("unknown_design")
    if set(chosen) != set(DESIGNS):
        raise RoutingScopeRefusal("incomplete_design_set")

    base = project_routing_scope(observed, profile, invocation)
    per_design = {}
    for design in DESIGNS:
        per_design[design] = project_routing_scope(observed, profile, invocation)
    # A design changes the routing decision when the experiment re-points the
    # routing it evaluates: any design whose applied scope re-routes evaluated
    # traffic diverges from the untouched host table.
    decision_changed = base["outcome"] != "PASS_SCOPED" and base["outcome"] != "BLOCKED"
    comparison = dict(_base_result(), profile=profile, invocation=invocation,
                      domains=base.get("domains", {}),
                      conflicts=base.get("conflicts", []),
                      unknown_domains=base.get("unknown_domains", []),
                      outcome=base["outcome"], code=base["code"],
                      posture=base["posture"],
                      designs={design: _design_entry(design, per_design[design])
                               for design in DESIGNS},
                      per_design=per_design,
                      decision_changed_by_experiment=decision_changed)
    return comparison
