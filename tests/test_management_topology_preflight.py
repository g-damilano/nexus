"""Pure topology preflight declaration/evaluator counterexamples. No Docker/network/process."""
from copy import deepcopy

import pytest

# Retargeted 2026-12-14 to the canonical packaged module (installed-command
# slice); the scripts/ entry is now a compatibility reexport wrapper.
from nexus.management.topology_preflight import (
    CONTRACT, DIAGNOSTICS, DNS_PORT, DOMAINS, FIREWALL_BACKENDS, MANAGEMENT_PORT, PAIRS,
    PROTECTED_PATHS, evaluate_topology, topology_contract,
)


def dns_ownership_base(pihole_present=False, nexus_publishes_dns=False, occupants=None):
    return {
        "dns_server_present": True,
        "pihole_present": pihole_present,
        "port53_occupants": occupants if occupants is not None else [
            {"process": "dnsmasq", "dns_owner": True},
        ],
        "nexus_publishes_dns": nexus_publishes_dns,
    }


def clean_host(local=True):
    return {
        "interfaces_tunnels": [
            {"name": "eth0", "vpn": False, "physical_device": "eth0", "subnet": "192.168.1.0/24"},
        ],
        "listening_ports": [{"port": 22, "process": "sshd"}],
        "dns_topology": [
            {"server": "192.168.1.1", "port": 53, "pihole_detected": False,
             "shadowed_by_planned_routing": False},
        ],
        "dns_ownership": {
            "dns_server_present": True,
            "pihole_present": False,
            "port53_occupants": [{"process": "router", "dns_owner": True}],
            "nexus_publishes_dns": False,
        },
        "firewall_backends": {"backends": ["ufw"], "active_backend": "ufw"},
        "default_route": {"routes": [{"interface": "eth0"}]},
        "systemd_presence": {"present": True},
        "docker_presence": {"present": True, "daemon_reachable": True},
        "vpn_workloads": {"workloads": []},
        "planned_docker_subnet": "172.21.0.0/16" if local else None,
    }


def read_only_flags(result):
    for field in ("launch_authorized", "authentication_change_authorized", "migration_authorized",
                  "management_ready", "routing_verified", "actual_host_inspection_authorized"):
        assert result[field] is False


@pytest.mark.parametrize("profile,invocation,docker,systemd", [
    ("LOCAL-DOCKER", "local", True, False),
    ("DIRECT-SERVER", "direct", False, True),
    ("DIRECT-SERVER", "ssh", False, True),
])
def test_declaration_lists_read_only_domains_without_inspection_or_authority(
    profile, invocation, docker, systemd,
):
    result = topology_contract(profile, invocation)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "CONTRACT_ONLY"
    assert result["inventory_domains"] == DOMAINS
    assert result["management_port"] == MANAGEMENT_PORT
    assert result["firewall_backends"] == FIREWALL_BACKENDS
    assert result["protected_paths"] == PROTECTED_PATHS
    assert result["pihole_coexistence_required"] is True
    assert result["docker_required"] is docker
    assert result["systemd_required"] is systemd
    assert result["planned_docker_subnet_declared"] is docker
    assert result["required_gates"] == (
        "authorized_host_inspection", "conflict_resolution_qualified", "dns_firewall_vpn_coexistence")
    read_only_flags(result)


@pytest.mark.parametrize("profile,invocation", [
    (None, "local"), ([], "direct"), ({}, "ssh"), (True, "direct"),
    ("LOCAL-DOCKER", None), ("LOCAL-DOCKER", "ssh"), ("LOCAL-DOCKER", "direct"),
    ("DIRECT-SERVER", "local"), ("SERVER-DOCKER", "ssh"), ("", ""),
    ("local-docker", "local"), ("DIRECT-SERVER", "/PRIVATE_TOKEN/command"),
])
def test_unknown_pairs_are_rejected_without_echoing_inputs(profile, invocation):
    result = topology_contract(profile, invocation)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    assert "inventory_domains" not in result
    read_only_flags(result)
    assert "PRIVATE_TOKEN" not in str(result)


@pytest.mark.parametrize("profile,invocation", PAIRS)
def test_clean_host_fixture_passes_scoped_without_any_readiness_claim(profile, invocation):
    result = evaluate_topology(clean_host(profile == "LOCAL-DOCKER"), profile, invocation)
    assert result["outcome"] == "PASS_SCOPED"
    assert result["code"] == "topology_preflight_passed_scoped"
    assert all(status == "OK" for status in result["domains"].values())
    assert "management_ready" not in result or result["management_ready"] is False
    read_only_flags(result)
    assert "installed" not in str(result) and "deployed" not in str(result)


@pytest.mark.parametrize("mutate,code", [
    (lambda o: o.update({"listening_ports": [{"port": MANAGEMENT_PORT, "process": "nginx"}]}),
     "management_port_occupied_by_other_listener"),
    (lambda o: o.update({"interfaces_tunnels": [
        {"name": "tun0", "vpn": True, "physical_device": "eth0", "subnet": None},
        {"name": "tun1", "vpn": True, "physical_device": "eth0", "subnet": None},
     ]}), "vpn_tunnel_physical_device_contention"),
    (lambda o: o.update({"dns_topology": [
        {"server": "127.0.0.1", "port": 53, "pihole_detected": True,
         "shadowed_by_planned_routing": True},
     ]}), "dns_resolver_shadowed_by_planned_routing"),
    (lambda o: o.update({"firewall_backends": {"backends": ["pf"], "active_backend": "pf"}}),
     "unsupported_firewall_backend"),
    (lambda o: o.update({"default_route": {"routes": [
        {"interface": "eth0"}, {"interface": "wg0"},
     ]}}), "ambiguous_default_route"),
    (lambda o: o.update({"planned_docker_subnet": "192.168.0.0/16"}),
     "planned_docker_subnet_overlaps_existing_network"),
    (lambda o: o.update({"planned_docker_subnet": "not-a-cidr"}),
     "invalid_planned_docker_subnet"),
])
def test_concrete_conflicts_are_reported_as_conflicts(mutate, code):
    observed = clean_host()
    mutate(observed)
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "coexistence_conflicts_found"
    assert code in result["conflicts"]
    read_only_flags(result)


def test_local_docker_without_docker_conflicts():
    observed = clean_host()
    observed["docker_presence"] = {"present": False, "daemon_reachable": False}
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "CONFLICT"
    assert "docker_required_but_absent" in result["conflicts"]


def test_local_docker_with_unreachable_daemon_conflicts():
    observed = clean_host()
    observed["docker_presence"] = {"present": True, "daemon_reachable": False}
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "CONFLICT"
    assert "docker_daemon_unreachable" in result["conflicts"]


def test_direct_server_without_systemd_conflicts():
    observed = clean_host(local=False)
    observed["systemd_presence"] = {"present": False}
    result = evaluate_topology(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "CONFLICT"
    assert "systemd_required_but_absent" in result["conflicts"]


@pytest.mark.parametrize("observed", [
    None, [], "observation", 42, {}, {"interfaces_tunnels": "eth0"},
    {"interfaces_tunnels": [None]}, {"listening_ports": [{"port": "8766"}]},
    {"dns_topology": [{"server": None, "port": 53, "pihole_detected": None,
                       "shadowed_by_planned_routing": False}]},
    {"firewall_backends": {"backends": "ufw", "active_backend": "ufw"}},
    {"default_route": {"routes": "eth0"}},
    {"systemd_presence": {"present": "yes"}},
    {"docker_presence": {"present": True}},
    {"vpn_workloads": {"workloads": [{"name": 7}]}},
])
def test_missing_or_malformed_observation_fails_closed_as_unknown(observed):
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] in ("BLOCKED", "UNKNOWN")
    if result["outcome"] == "BLOCKED":
        assert result["code"] == "invalid_observation"
    else:
        assert result["code"] == "insufficient_observation"
        assert result["domains"]
    read_only_flags(result)


def test_ambiguous_or_unqualified_profile_rejects_evaluation():
    result = evaluate_topology(clean_host(), "DIRECT-SERVER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    assert "domains" not in result
    read_only_flags(result)


def test_secret_values_never_propagate_into_results():
    observed = clean_host()
    observed["vpn_workloads"] = {"workloads": [{"name": "secret", "tunnel": None,
                                                "password": "PRIVATE_TOKEN"}]}
    observed["dns_topology"] = [{"server": "192.168.1.1", "port": 53,
                                 "pihole_detected": False,
                                 "shadowed_by_planned_routing": False,
                                 "password": "PRIVATE_TOKEN"}]
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert "PRIVATE_TOKEN" not in str(result)
    blocked = topology_contract("DIRECT-SERVER", "/PRIVATE_TOKEN/command")
    assert "PRIVATE_TOKEN" not in str(blocked)


def test_evaluation_does_not_mutate_the_observation():
    observed = clean_host()
    before = deepcopy(observed)
    evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert observed == before


def test_direct_and_ssh_evaluate_identically_apart_from_invocation():
    direct = evaluate_topology(clean_host(local=False), "DIRECT-SERVER", "direct")
    ssh = evaluate_topology(clean_host(local=False), "DIRECT-SERVER", "ssh")
    assert direct.pop("invocation") == "direct" and ssh.pop("invocation") == "ssh"
    assert direct == ssh


# --- ND-05 DNS-ownership / port-53 coexistence vocabulary (fixture-only) ---


@pytest.mark.parametrize("profile,invocation", PAIRS)
def test_declaration_declares_dns_port_and_dns_ownership_domain(profile, invocation):
    result = topology_contract(profile, invocation)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "CONTRACT_ONLY"
    assert result["dns_port"] == DNS_PORT
    assert DNS_PORT == 53
    assert result["dns_ownership_declaration_required"] is True
    assert "dns_ownership" in result["inventory_domains"]
    assert result["inventory_domains"] == DOMAINS
    read_only_flags(result)


def test_declared_pihole_ownership_with_retained_filtering_passes_scoped():
    observed = clean_host()
    observed["dns_ownership"] = dns_ownership_base(pihole_present=True)
    observed["dns_topology"] = [
        {"server": "192.168.1.2", "port": 53, "pihole_detected": True,
         "shadowed_by_planned_routing": False},
    ]
    result = evaluate_topology(observed, "DIRECT-SERVER", "ssh")
    assert result["outcome"] == "PASS_SCOPED"
    assert result["code"] == "topology_preflight_passed_scoped"
    assert result["domains"]["dns_ownership"] == "OK"
    read_only_flags(result)


def test_absent_dns_ownership_passes_scoped():
    observed = clean_host(local=False)
    observed["dns_topology"] = []
    observed["dns_ownership"] = {
        "dns_server_present": False, "pihole_present": False,
        "port53_occupants": [], "nexus_publishes_dns": False,
    }
    result = evaluate_topology(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "PASS_SCOPED"
    assert result["domains"]["dns_ownership"] == "OK"
    read_only_flags(result)


def test_existing_port_53_owner_retained_without_publication_is_not_a_conflict():
    observed = clean_host()
    assert observed["dns_ownership"]["port53_occupants"]
    assert observed["dns_ownership"]["nexus_publishes_dns"] is False
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "PASS_SCOPED"
    assert result["domains"]["dns_ownership"] == "OK"
    assert "conflicts" not in result
    read_only_flags(result)


@pytest.mark.parametrize("dns_owner", [True, False])
def test_port_53_conflict_when_planned_publication_meets_existing_occupant(dns_owner):
    observed = clean_host()
    observed["dns_ownership"] = dns_ownership_base(
        occupants=[{"process": "dnsmasq", "dns_owner": dns_owner}])
    observed["dns_ownership"]["nexus_publishes_dns"] = True
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "coexistence_conflicts_found"
    assert "port_53_occupied_by_existing_listener" in result["conflicts"]
    assert result["diagnostics"] == [
        DIAGNOSTICS["port_53_occupied_by_existing_listener"]]
    read_only_flags(result)


def test_competing_dns_publication_with_existing_pihole_conflicts():
    observed = clean_host()
    observed["dns_ownership"] = dns_ownership_base(pihole_present=True,
                                                  nexus_publishes_dns=True,
                                                  occupants=[])
    observed["dns_topology"] = [
        {"server": "192.168.1.2", "port": 53, "pihole_detected": True,
         "shadowed_by_planned_routing": False},
    ]
    result = evaluate_topology(observed, "DIRECT-SERVER", "ssh")
    assert result["outcome"] == "CONFLICT"
    assert "competing_dns_publication_with_existing_pihole" in result["conflicts"]
    assert result["diagnostics"] == [
        DIAGNOSTICS["competing_dns_publication_with_existing_pihole"]]
    read_only_flags(result)


@pytest.mark.parametrize("mutate", [
    lambda o: o.pop("dns_ownership"),
    lambda o: o.update({"dns_ownership": None}),
    lambda o: o.update({"dns_ownership": "pihole"}),
    lambda o: o.update({"dns_ownership": {}}),
    lambda o: o["dns_ownership"].pop("dns_server_present"),
    lambda o: o["dns_ownership"].update({"dns_server_present": "yes"}),
    lambda o: o["dns_ownership"].pop("pihole_present"),
    lambda o: o["dns_ownership"].update({"pihole_present": "yes"}),
    lambda o: o["dns_ownership"].update({"pihole_present": None}),
    lambda o: o["dns_ownership"].pop("nexus_publishes_dns"),
    lambda o: o["dns_ownership"].update({"nexus_publishes_dns": 1}),
    lambda o: o["dns_ownership"].update({"port53_occupants": "dnsmasq"}),
    lambda o: o["dns_ownership"].update({"port53_occupants": [{"process": "dnsmasq"}]}),
    lambda o: o["dns_ownership"].update({"port53_occupants": [{"dns_owner": True}]}),
    lambda o: o["dns_ownership"].update({"port53_occupants": [{"process": 53, "dns_owner": True}]}),
    lambda o: o["dns_ownership"].update({"port53_occupants": [{"process": None, "dns_owner": "yes"}]}),
    lambda o: o["dns_ownership"].update({"dns_server_present": False}),
])
def test_dns_ownership_unknown_or_contradictory_fails_closed(mutate):
    observed = clean_host()
    mutate(observed)
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_observation"
    assert result["domains"]["dns_ownership"] == "UNKNOWN"
    assert "dns_ownership" in result["unknown_domains"]
    read_only_flags(result)


def test_dns_ownership_conflict_diagnostics_are_fixed_vocabulary_without_echo():
    observed = clean_host()
    observed["dns_ownership"] = dns_ownership_base(
        occupants=[{"process": "PRIVATE_TOKEN", "dns_owner": True}])
    observed["dns_ownership"]["nexus_publishes_dns"] = True
    observed["dns_ownership"]["password"] = "PRIVATE_TOKEN"
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "CONFLICT"
    assert result["diagnostics"] == [
        DIAGNOSTICS["port_53_occupied_by_existing_listener"]]
    assert "PRIVATE_TOKEN" not in str(result)
    read_only_flags(result)


def test_diagnostic_vocabulary_is_closed_and_covers_every_conflict_code():
    assert DIAGNOSTICS == {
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
    observed = clean_host()
    observed["listening_ports"] = [{"port": MANAGEMENT_PORT, "process": "nginx"}]
    observed["dns_ownership"] = dns_ownership_base(pihole_present=True,
                                                  nexus_publishes_dns=True,
                                                  occupants=[])
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "CONFLICT"
    assert set(result["conflicts"]) <= set(DIAGNOSTICS)
    assert result["diagnostics"] == [DIAGNOSTICS[c] for c in result["conflicts"]]
    read_only_flags(result)


# --- L75 oracle hardening (2026-12-11): converting L71 advisory findings into
# permanent oracles. Source: docs/web-control-centre/independent-review-l71-receipt-20261211.md
# findings at pin 4b50f056. Tests-only; module must remain byte-unmodified.

# L71 finding 1: the contradictory-declaration fail-closed rule
# (dns_server_present=False with non-empty port53_occupants -> UNKNOWN) was proven
# by exactly one mutation case (the last parametrize entry of
# test_dns_ownership_unknown_or_contradictory_fails_closed). This second case uses a
# DIFFERENT declaration shape — two occupants with mixed dns_owner and a planned
# publication declared — proving the rule is not single-case-specific. It also
# discriminates rule deletion: without the contradiction check, nexus_publishes_dns=True
# with occupants would yield CONFLICT port_53_occupied_by_existing_listener.
def test_contradictory_dns_declaration_with_multiple_occupants_fails_closed():
    observed = clean_host()
    observed["dns_ownership"] = {
        "dns_server_present": False,
        "pihole_present": False,
        "port53_occupants": [
            {"process": "dnsmasq", "dns_owner": True},
            {"process": "unbound", "dns_owner": False},
        ],
        "nexus_publishes_dns": True,
    }
    result = evaluate_topology(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_observation"
    assert result["domains"]["dns_ownership"] == "UNKNOWN"
    assert "dns_ownership" in result["unknown_domains"]
    # Fail-closed precedes conflict detection: no conflict code or diagnostic
    # vocabulary is emitted even though nexus_publishes_dns=True with occupants.
    assert "conflicts" not in result
    read_only_flags(result)


# L71 finding 2: the module's import set (ipaddress-only, I/O-freedom) was
# review-verified but NOT oracle-enforced. This static source-scan test pins the
# exact current import set (observed at pin 8c4176e5: sole import is `ipaddress`),
# so any added import in a future edit is deliberate and fails this test.
def test_module_imports_are_pinned_to_the_approved_stdlib_set():
    import ast
    from pathlib import Path

    import nexus.management.topology_preflight as module

    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module, "unexpected relative import"
            imported.add(node.module.split(".")[0])
    assert imported == {"ipaddress"}


# --- L80 oracle extension (2026-12-11): converting L78 Q2 advisory A into a
# permanent oracle. Source: docs/web-control-centre/independent-review-l78-receipt-20261211.md
# (advisory A): the import-statement oracle above pins only static import statements;
# a dynamic `__import__("...")` or `importlib.import_module("...")` call would evade
# it. This test AST-scans the module for dynamic-import / code-execution call vectors
# and asserts their ABSENCE at this pin, so any future use is a deliberate,
# test-visible change. exec/eval are included because arbitrary code execution is the
# strongest route to I/O or imports that bypass both static review and the
# import-set oracle, directly reinforcing the module's docstring claim that it never
# inspects a host or runs a process. Residual evasion remains possible (computed
# attribute names, getattr-based indirection, injected compiled code); no
# source-level oracle is complete. Tests-only; module must remain byte-unmodified.
def test_module_has_no_dynamic_import_or_code_execution_vectors():
    import ast
    from pathlib import Path

    import nexus.management.topology_preflight as module

    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    offenders = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "importlib":
                    offenders.append(f"import {alias.name} (line {node.lineno})")
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in {"__import__", "exec", "eval"}:
                offenders.append(f"call to {func.id} (line {node.lineno})")
            elif (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
                    and func.value.id == "importlib"
                    and func.attr in {"import_module", "__import__"}):
                offenders.append(f"importlib.{func.attr} call (line {node.lineno})")
    assert not offenders, (
        "dynamic import/code-execution vectors present: " + "; ".join(offenders)
    )