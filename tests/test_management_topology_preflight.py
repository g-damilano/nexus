"""Pure topology preflight declaration/evaluator counterexamples. No Docker/network/process."""
from copy import deepcopy

import pytest

from scripts.management_topology_preflight import (
    CONTRACT, DOMAINS, FIREWALL_BACKENDS, MANAGEMENT_PORT, PAIRS, PROTECTED_PATHS,
    evaluate_topology, topology_contract,
)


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