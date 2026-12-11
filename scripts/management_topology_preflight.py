"""Pure ND-02 topology/interoperability declaration and read-only evaluator,
extended with the ND-05 DNS-ownership and port-53 conflict vocabulary
(DEPLOYMENT-SPECIFICATION.md lines 42-44, 112; fixture-only).

Declaration lists the read-only inventory domains a qualified collector must
supply for each ND-01 profile/invocation pair. Evaluation maps structured
observations to per-domain OK/CONFLICT/UNKNOWN plus an overall code, and every
conflict carries a fixed, actionable diagnostic. Unknown or stale data never
becomes OK; malformed input fails closed. This module never inspects a host,
runs a process, opens a socket, mutates anything, echoes secret values or
claims readiness/launch/migration/routing/DNS-integration authority.
Actual-host inspection is a separate authorized obligation (ND-02 remains
source+fixture qualified only; H5 real DNS/traffic qualification remains
authority-gated). Collectors are thin and injectable.
"""
import ipaddress

CONTRACT = "nexus.deployment-topology-preflight/1"

PAIRS = (("LOCAL-DOCKER", "local"), ("DIRECT-SERVER", "direct"), ("DIRECT-SERVER", "ssh"))

MANAGEMENT_PORT = 8766

# DNS service port (Pi-hole/dnsmasq/systemd-resolved convention); ND-05 coexistence.
DNS_PORT = 53

FIREWALL_BACKENDS = ("ufw", "nftables", "firewalld")

PROTECTED_PATHS = ("management", "ssh", "local_network", "unrelated_workloads", "existing_dns")

DOMAINS = (
    "interfaces_tunnels",
    "listening_ports",
    "dns_topology",
    "dns_ownership",
    "firewall_backends",
    "default_route",
    "systemd_presence",
    "docker_presence",
    "vpn_workloads",
)

# Observation shapes (normalized by collectors; this module never collects):
#   interfaces_tunnels: [{"name": str, "vpn": bool, "physical_device": str|None,
#                         "subnet": str|None}, ...]
#   listening_ports:    [{"port": int, "process": str|None}, ...]
#   dns_topology:       [{"server": str|None, "port": int|None,
#                         "pihole_detected": bool|None,
#                         "shadowed_by_planned_routing": bool}, ...]
#   dns_ownership:      {"dns_server_present": bool,        # declared existing DNS resolver
#                        "pihole_present": bool,            # undeclared fails closed (bool required)
#                        "port53_occupants": [{"process": str|None, "dns_owner": bool}, ...],
#                        "nexus_publishes_dns": bool}       # planned competing resolver?
#   firewall_backends:  {"backends": [str], "active_backend": str|None}
#   default_route:      {"routes": [{"interface": str}, ...]}  (len>1 ambiguous)
#   systemd_presence:   {"present": bool}
#   docker_presence:    {"present": bool, "daemon_reachable": bool}
#   vpn_workloads:      {"workloads": [{"name": str, "tunnel": str|None}, ...]}
#   planned_docker_subnet: str CIDR or None (LOCAL-DOCKER only)

# Fixed, bounded actionable diagnostics per conflict code (fixed strings only;
# observed values are never echoed, so diagnostics can never carry caller text).
DIAGNOSTICS = {
    "management_port_occupied_by_other_listener":
        "free_management_port_or_move_the_non_nexus_listener_before_authorized_install",
    "vpn_tunnel_physical_device_contention":
        "reassign_contending_vpn_tunnels_to_distinct_physical_devices",
    "dns_resolver_shadowed_by_planned_routing":
        "restore_resolver_precedence_before_any_routing_change",
    "port_53_occupied_by_existing_listener":
        "keep_the_existing_port_53_listener_and_authorize_any_nexus_dns_publication_explicitly",
    "competing_dns_publication_with_existing_pihole":
        "preserve_pihole_filtering_and_authorize_any_competing_dns_publication_explicitly",
    "unsupported_firewall_backend":
        "retire_the_unsupported_firewall_backend_before_authorized_install",
    "ambiguous_default_route":
        "consolidate_the_default_route_to_a_single_interface",
    "planned_docker_subnet_overlaps_existing_network":
        "reallocate_the_planned_docker_subnet_outside_existing_networks",
    "invalid_planned_docker_subnet":
        "declare_a_valid_cidr_for_the_planned_docker_subnet",
    "docker_required_but_absent":
        "install_docker_before_local_docker_deployment",
    "docker_daemon_unreachable":
        "restore_docker_daemon_reachability_before_local_docker_deployment",
    "systemd_required_but_absent":
        "install_systemd_before_direct_server_deployment",
}


def topology_contract(profile, invocation):
    """Declare required read-only inventory domains only; never inspect or grant.

    Same three explicit ND-01 pairs as the profile seam. The declaration is not
    host inspection, a permission token, a readiness proof or enforced policy.
    """
    result = {
        "contract": CONTRACT,
        "outcome": "BLOCKED",
        "code": "unsupported_profile_or_invocation",
        "launch_authorized": False,
        "authentication_change_authorized": False,
        "migration_authorized": False,
        "management_ready": False,
        "routing_verified": False,
        "actual_host_inspection_authorized": False,
    }
    if not isinstance(profile, str) or not isinstance(invocation, str):
        return result
    if (profile, invocation) not in PAIRS:
        return result
    local = profile == "LOCAL-DOCKER"
    return dict(
        result, outcome="CONTRACT_ONLY", code="topology_declaration",
        profile=profile, invocation=invocation,
        inventory_domains=DOMAINS,
        management_port=MANAGEMENT_PORT,
        dns_port=DNS_PORT,
        firewall_backends=FIREWALL_BACKENDS,
        protected_paths=PROTECTED_PATHS,
        docker_required=local,
        systemd_required=not local,
        docker_daemon_reachability_required=local,
        pihole_coexistence_required=True,
        dns_ownership_declaration_required=True,
        planned_docker_subnet_declared=local,
        inspection="read_only_collector_required_separately_authorized",
        required_gates=("authorized_host_inspection", "conflict_resolution_qualified",
                        "dns_firewall_vpn_coexistence"),
    )


def _is_bool(value):
    return isinstance(value, bool)


def _interfaces(observed):
    """Return (status, code) for interface/tunnel coexistence, else UNKNOWN."""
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


def _listening_ports(observed):
    """Port 8766 bound by a non-Nexus listener is a concrete conflict."""
    entries = observed.get("listening_ports")
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        return "UNKNOWN", None
    for entry in entries:
        port, process = entry.get("port"), entry.get("process")
        if not isinstance(port, int) or isinstance(port, bool):
            return "UNKNOWN", None
        if "process" not in entry or (process is not None and not isinstance(process, str)):
            return "UNKNOWN", None
        if port == MANAGEMENT_PORT and process != "nexus":
            return "CONFLICT", "management_port_occupied_by_other_listener"
    return "OK", None


def _dns_topology(observed):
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


def _dns_ownership(observed):
    """DNS-ownership and port-53 conflict modelling (ND-05, spec lines 42-44).

    Declaration inputs only; nothing is probed. Existing DNS ownership (Pi-hole
    or any declared resolver) is preserved by modelling: a planned Nexus DNS
    publication that collides with declared port-53 occupants or with declared
    Pi-hole ownership is a CONFLICT with a fixed actionable diagnostic, because
    this fixture model never carries publication approval (all authority flags
    are hardcoded False). Undeclared, malformed or self-contradictory ownership
    data fails closed to UNKNOWN; ownership present with no publication is OK.
    """
    entry = observed.get("dns_ownership")
    if not isinstance(entry, dict):
        return "UNKNOWN", None
    server_present, pihole, publishes = (entry.get("dns_server_present"),
                                         entry.get("pihole_present"),
                                         entry.get("nexus_publishes_dns"))
    if not _is_bool(server_present) or not _is_bool(pihole) or not _is_bool(publishes):
        return "UNKNOWN", None
    occupants = entry.get("port53_occupants")
    if not isinstance(occupants, list) or not all(isinstance(o, dict) for o in occupants):
        return "UNKNOWN", None
    for occupant in occupants:
        process, owner = occupant.get("process"), occupant.get("dns_owner")
        if "process" not in occupant or (process is not None and not isinstance(process, str)):
            return "UNKNOWN", None
        if "dns_owner" not in occupant or not _is_bool(owner):
            return "UNKNOWN", None
    if not server_present and occupants:
        # Self-contradictory declaration: occupants exist without a DNS server.
        return "UNKNOWN", None
    if publishes:
        if occupants:
            return "CONFLICT", "port_53_occupied_by_existing_listener"
        if pihole:
            return "CONFLICT", "competing_dns_publication_with_existing_pihole"
    return "OK", None


def _firewall_backends(observed):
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


def _default_route(observed):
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


def _systemd_presence(observed):
    entry = observed.get("systemd_presence")
    if not isinstance(entry, dict) or not _is_bool(entry.get("present")):
        return "UNKNOWN", None
    return "OK", None


def _docker_presence(observed):
    entry = observed.get("docker_presence")
    if not isinstance(entry, dict) or not _is_bool(entry.get("present")):
        return "UNKNOWN", None
    if "daemon_reachable" not in entry or not _is_bool(entry["daemon_reachable"]):
        return "UNKNOWN", None
    return "OK", None


def _vpn_workloads(observed):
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


def _planned_docker_subnet(observed, local):
    """Subnet overlap between the planned Docker subnet and existing networks."""
    if not local:
        return "OK", None
    planned = observed.get("planned_docker_subnet")
    if planned is None:
        return "UNKNOWN", None
    if not isinstance(planned, str):
        return "UNKNOWN", None
    interfaces = observed.get("interfaces_tunnels")
    if not isinstance(interfaces, list) or not all(isinstance(e, dict) for e in interfaces):
        return "UNKNOWN", None
    try:
        planned_net = ipaddress.ip_network(planned, strict=False)
    except ValueError:
        return "CONFLICT", "invalid_planned_docker_subnet"
    for entry in interfaces:
        subnet = entry.get("subnet")
        if subnet is None:
            continue
        if not isinstance(subnet, str):
            return "UNKNOWN", None
        try:
            network = ipaddress.ip_network(subnet, strict=False)
        except ValueError:
            return "UNKNOWN", None
        if network.overlaps(planned_net):
            return "CONFLICT", "planned_docker_subnet_overlaps_existing_network"
    return "OK", None


_DOMAIN_CHECKS = {
    "interfaces_tunnels": _interfaces,
    "listening_ports": _listening_ports,
    "dns_topology": _dns_topology,
    "dns_ownership": _dns_ownership,
    "firewall_backends": _firewall_backends,
    "default_route": _default_route,
    "systemd_presence": _systemd_presence,
    "docker_presence": _docker_presence,
    "vpn_workloads": _vpn_workloads,
}


def evaluate_topology(observed, profile, invocation):
    """Evaluate a normalized observation dict purely; fail closed on unknown/malformed.

    Overall codes: coexistence_conflicts_found, insufficient_observation,
    topology_preflight_passed_scoped. Scoped pass is fixture-qualified source
    evaluation only: no launch, migration, readiness, routing or deployment
    authority, and no actual-host inspection is performed or implied.
    """
    result = {
        "contract": CONTRACT,
        "outcome": "BLOCKED",
        "code": "unsupported_profile_or_invocation",
        "launch_authorized": False,
        "authentication_change_authorized": False,
        "migration_authorized": False,
        "management_ready": False,
        "routing_verified": False,
        "actual_host_inspection_authorized": False,
    }
    if not isinstance(profile, str) or not isinstance(invocation, str):
        return result
    if (profile, invocation) not in PAIRS:
        return result
    if not isinstance(observed, dict):
        return dict(result, code="invalid_observation")

    local = profile == "LOCAL-DOCKER"
    domains = {}
    conflicts = []
    unknown = []
    for domain in DOMAINS:
        status, code = _DOMAIN_CHECKS[domain](observed)
        domains[domain] = status
        if code is not None:
            conflicts.append(code)
        elif status == "UNKNOWN":
            unknown.append(domain)
    status, code = _planned_docker_subnet(observed, local)
    domains["planned_docker_subnet"] = status
    if code is not None:
        conflicts.append(code)
    elif status == "UNKNOWN":
        unknown.append("planned_docker_subnet")

    if local:
        docker = observed.get("docker_presence")
        if isinstance(docker, dict) and _is_bool(docker.get("present")):
            if docker["present"] is False:
                conflicts.append("docker_required_but_absent")
            elif docker.get("daemon_reachable") is False:
                conflicts.append("docker_daemon_unreachable")
    if not local:
        systemd = observed.get("systemd_presence")
        if isinstance(systemd, dict) and _is_bool(systemd.get("present")) and systemd["present"] is False:
            conflicts.append("systemd_required_but_absent")

    if conflicts:
        return dict(result, outcome="CONFLICT", code="coexistence_conflicts_found",
                    profile=profile, invocation=invocation, domains=domains,
                    conflicts=sorted(set(conflicts)),
                    diagnostics=[DIAGNOSTICS[c] for c in sorted(set(conflicts))])
    if unknown:
        return dict(result, outcome="UNKNOWN", code="insufficient_observation",
                    profile=profile, invocation=invocation, domains=domains,
                    unknown_domains=sorted(set(unknown)))
    return dict(result, outcome="PASS_SCOPED", code="topology_preflight_passed_scoped",
                profile=profile, invocation=invocation, domains=domains)