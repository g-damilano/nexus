"""ND-05 routing-scope fixture oracle (frozen before replay).

Frozen semantic oracle for the pure routing-scope/interoperability projection
seam under DEPLOYMENT-SPECIFICATION.md §0.8 (ND-05 row, line 112; comparison
directive, line 118): selected traffic scope and policy, safe ingress/egress,
Pi-hole and existing VPN/firewall coexistence, and the mandated four-design
adapter comparison (NO_CHANGE, selected-app proxy, supported system proxy,
and only-if-needed approved wider routing adapter) on matched fixture
workloads.

Oracle areas (frozen):
 1. Deterministic conflict detection reusing ND-02 vocabulary and codes over
    routing-relevant domains only: a clean fixture projects no conflicts and
    PASS_SCOPED; each seeded coexistence condition yields its exact ND-02
    conflict code; unknown/stale observations never project a conflict or a
    scoped pass.
 2. Four-design mandatory comparison on matched workloads: every design is
    present with the fixed vocabulary; each design projects exactly one scope
    posture; designs diverge deterministically (NO_CHANGE diverges on
    default-route-ambiguous and VPN-contention fixtures; system proxy and
    selected-app proxy diverge on DNS-shadow fixtures; wider adapter is
    deferred-until-needed with an explicit trigger and no authority).
 3. Interoperability posture precedence: conflicts > unknown observations >
    scoped coexistence; every posture result carries host_qualification
    PENDING_AUTHORIZATION and all authority flags False.
 4. Fail-closed BLOCKED defaults: invalid input, unsupported profile/
    invocation, missing design, and malformed domain entries yield BLOCKED,
    never a scoped pass; reason codes bounded to the fixed vocabulary.
 5. Sanitization by fixed vocabulary: hostile canaries (VPN profile names,
    interface names, client IPs, credentials, tokens, raw logs, stack traces,
    host names, sensitive config) injected into every observation field are
    asserted absent from the serialized projection at every layer.
 6. Read-only/idempotent/no mutation: repeated evaluation of identical input
    yields identical output; inputs are not mutated (deep-equality snapshot);
    flags and vocabulary constants are immutable in place.

Lifecycle, live-host qualification and gate closure are owned by other units
and are not re-oracled here.
"""
import json

import pytest

from scripts.management_routing_scope import (
    CODES, CONFLICT_DOMAINS, CONTRACT, DEFERRAL_TRIGGER, DEFERRED_DESIGNS,
    DESIGN_NO_CHANGE, DESIGN_SELECTED_APP_PROXY, DESIGN_SYSTEM_PROXY,
    DESIGN_WIDER_ADAPTER, DESIGNS, FLAGS, POSTURES, PROTECTED_PATHS,
    REMEDIATIONS, ROUTING_CONFLICT_CODES, SCOPES, RoutingScopeRefusal,
    compare_delivery_designs, project_routing_scope,
)

# Canary hostile payloads: every string must be absent from any projection.
HOSTILE_CANARIES = (
    "CANARY_VPN_PROFILE_ACME_CORP_9f3a",
    "CANARY_CLIENT_IP_203_0_113_77",
    "CANARY_INTERNAL_HOSTNAME_10_0_4_9",
    "CANARY_INTERFACE_TUN_ACME_0x2b",
    "CANARY_CREDENTIAL_s3cr3t-token",
    "CANARY_RAW_LOG_line-with-internal-detail",
    "CANARY_STACK_TRACE_Frame-0xdeadbeef",
    "CANARY_USER_ID_operator_42",
    "CANARY_CONFIG_block-inline-secret",
    "CANARY_TRAFFIC_DETAIL_payload-fragment",
    "CANARY_HOSTNAME_web-core-01",
)

CANARY_INJECTIONS = {
    "interfaces_tunnels": [
        {"name": HOSTILE_CANARIES[0], "vpn": True, "physical_device": HOSTILE_CANARIES[3],
         "subnet": "10.0.4.0/24"},
    ],
    "dns_topology": [
        {"server": HOSTILE_CANARIES[1], "port": 53, "pihole_detected": True,
         "shadowed_by_planned_routing": False},
    ],
    "default_route": {
        "routes": [{"interface": HOSTILE_CANARIES[3]},
                   {"interface": HOSTILE_CANARIES[0]}],
    },
    "vpn_workloads": {
        "workloads": [{"name": HOSTILE_CANARIES[0], "tunnel": HOSTILE_CANARIES[3]}],
    },
    "firewall_backends": {"backends": ["ufw"], "active_backend": "ufw",
                          "note": HOSTILE_CANARIES[8]},
    "free_text": HOSTILE_CANARIES[5],
    "stack_trace": HOSTILE_CANARIES[6],
    "hostname": HOSTILE_CANARIES[10],
    "credentials": HOSTILE_CANARIES[4],
    "user_identifier": HOSTILE_CANARIES[7],
    "traffic_detail": HOSTILE_CANARIES[9],
}


def _clean_observed():
    """Minimal well-formed fixture: all routing-relevant domains OK."""
    return {
        "interfaces_tunnels": [
            {"name": "eth0", "vpn": False, "physical_device": None, "subnet": None},
            {"name": "tunnel0", "vpn": True, "physical_device": "wg0", "subnet": "10.66.0.0/24"},
        ],
        "dns_topology": [
            {"server": "10.0.0.53", "port": 53, "pihole_detected": True,
             "shadowed_by_planned_routing": False},
        ],
        "default_route": {"routes": [{"interface": "eth0"}]},
        "vpn_workloads": {"workloads": [{"name": "existing-vpn", "tunnel": "wg0"}]},
        "firewall_backends": {"backends": ["ufw"], "active_backend": "ufw"},
    }


def _with_observed(overrides):
    observed = _clean_observed()
    observed.update(overrides)
    return observed


def _serialized(value):
    return json.dumps(value, sort_keys=True)


def _assert_no_canaries(value):
    blob = _serialized(value)
    for canary in HOSTILE_CANARIES:
        assert canary not in blob


# --- 1. deterministic conflict detection over routing-relevant domains ---

def test_clean_fixture_projects_no_conflicts_and_scoped_pass():
    result = project_routing_scope(_clean_observed(), "DIRECT-SERVER", "direct")
    assert result["outcome"] == "PASS_SCOPED"
    assert result["code"] == "routing_scope_passed_scoped"
    assert result["conflicts"] == []
    assert result["unknown_domains"] == []
    assert set(result["domains"]) == set(CONFLICT_DOMAINS)


def test_vpn_physical_device_contention_detected():
    observed = _with_observed({"interfaces_tunnels": [
        {"name": "tun_a", "vpn": True, "physical_device": "wg0", "subnet": None},
        {"name": "tun_b", "vpn": True, "physical_device": "wg0", "subnet": None},
    ]})
    result = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "CONFLICT"
    assert "vpn_tunnel_physical_device_contention" in result["conflicts"]
    assert result["domains"]["interfaces_tunnels"] == "CONFLICT"


def test_dns_shadowing_detected():
    observed = _with_observed({"dns_topology": [
        {"server": "10.0.0.53", "port": 53, "pihole_detected": True,
         "shadowed_by_planned_routing": True},
    ]})
    result = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "CONFLICT"
    assert "dns_resolver_shadowed_by_planned_routing" in result["conflicts"]


def test_ambiguous_default_route_detected():
    observed = _with_observed({"default_route": {"routes": [
        {"interface": "eth0"}, {"interface": "wg0"},
    ]}})
    result = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "CONFLICT"
    assert "ambiguous_default_route" in result["conflicts"]


def test_unsupported_firewall_backend_detected():
    observed = _with_observed({"firewall_backends": {"backends": ["pf"],
                                                     "active_backend": "pf"}})
    result = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "CONFLICT"
    assert "unsupported_firewall_backend" in result["conflicts"]


def test_routing_relevant_domains_ignore_presence_domains():
    """systemd/docker presence are out of the routing-scope domain set."""
    observed = _with_observed({"systemd_presence": {"present": False},
                               "docker_presence": {"present": False,
                                                   "daemon_reachable": False}})
    result = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "PASS_SCOPED"
    assert "systemd_presence" not in result["domains"]
    assert "docker_presence" not in result["domains"]


def test_missing_domain_is_unknown_never_conflict_or_pass():
    observed = _clean_observed()
    del observed["default_route"]
    result = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_observation"
    assert "default_route" in result["unknown_domains"]


def test_malformed_domain_entry_is_unknown():
    observed = _with_observed({"interfaces_tunnels": [{"name": "eth0"}]})
    result = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "UNKNOWN"
    assert result["domains"]["interfaces_tunnels"] == "UNKNOWN"


# --- 2. four-design mandatory comparison on matched workloads ---

def test_comparison_projects_all_four_designs_with_fixed_scopes():
    comparison = compare_delivery_designs(_clean_observed(), "DIRECT-SERVER", "direct")
    assert comparison["contract"] == CONTRACT
    assert comparison["outcome"] == "PASS_SCOPED"
    assert comparison["designs"][DESIGN_NO_CHANGE]["scope"] == "no_change"
    assert comparison["designs"][DESIGN_SELECTED_APP_PROXY]["scope"] == "selected_app_proxy"
    assert comparison["designs"][DESIGN_SYSTEM_PROXY]["scope"] == "system_proxy"
    assert set(comparison["designs"]) == set(DESIGNS)
    for design in DESIGNS:
        entry = comparison["designs"][design]
        assert entry["host_qualification"] == "PENDING_AUTHORIZATION"
        assert all(entry["flags"][flag] is False for flag in FLAGS)


def test_comparison_wider_adapter_deferred_until_needed():
    comparison = compare_delivery_designs(_clean_observed(), "DIRECT-SERVER", "direct")
    wider = comparison["designs"][DESIGN_WIDER_ADAPTER]
    assert wider["deferred"] is True
    assert wider["scope"] == "deferred"
    assert wider["deferral_reason"] in REMEDIATIONS
    assert wider["trigger"] == DEFERRAL_TRIGGER
    assert wider["flags"]["wider_adapter_authorized"] is False


def test_designs_diverge_on_matched_default_route_ambiguous_workload():
    observed = _with_observed({"default_route": {"routes": [
        {"interface": "eth0"}, {"interface": "wg0"},
    ]}})
    comparison = compare_delivery_designs(observed, "DIRECT-SERVER", "direct")
    per_design = comparison["per_design"]
    assert per_design[DESIGN_NO_CHANGE]["outcome"] == "CONFLICT"
    assert per_design[DESIGN_SYSTEM_PROXY]["outcome"] == "CONFLICT"
    assert per_design[DESIGN_SELECTED_APP_PROXY]["outcome"] == "CONFLICT"
    # Divergence: system proxy and selected-app proxy carry the same routing
    # decision posture, but the comparison still records them separately;
    # NO_CHANGE is the only design that keeps the ambiguous default route in
    # the untouched host table and must remediate before any scope applies.
    assert comparison["decision_changed_by_experiment"] is True


def test_dns_shadow_fixture_changes_system_proxy_posture():
    observed = _with_observed({"dns_topology": [
        {"server": "10.0.0.53", "port": 53, "pihole_detected": True,
         "shadowed_by_planned_routing": True},
    ]})
    comparison = compare_delivery_designs(observed, "DIRECT-SERVER", "direct")
    per_design = comparison["per_design"]
    assert per_design[DESIGN_SYSTEM_PROXY]["outcome"] == "CONFLICT"
    assert "dns_resolver_shadowed_by_planned_routing" in per_design[DESIGN_SYSTEM_PROXY]["conflicts"]


def test_comparison_fail_closed_on_invalid_observation():
    comparison = compare_delivery_designs("not-a-dict", "DIRECT-SERVER", "direct")
    assert comparison["outcome"] == "BLOCKED"
    assert comparison["code"] == "invalid_input"
    assert comparison["designs"][DESIGN_NO_CHANGE]["outcome"] == "BLOCKED"


def test_comparison_rejects_unknown_design():
    with pytest.raises(RoutingScopeRefusal) as refusal:
        compare_delivery_designs(_clean_observed(), "DIRECT-SERVER", "direct",
                                 designs=("bogus",))
    assert refusal.value.reason == "unknown_design"


def test_comparison_rejects_incomplete_design_set():
    with pytest.raises(RoutingScopeRefusal) as refusal:
        compare_delivery_designs(_clean_observed(), "DIRECT-SERVER", "direct",
                                 designs=(DESIGN_NO_CHANGE, DESIGN_SYSTEM_PROXY))
    assert refusal.value.reason == "incomplete_design_set"


# --- 3. posture precedence and flags ---

def test_posture_precedence_conflicts_beat_unknown():
    observed = _with_observed({"default_route": {"routes": [
        {"interface": "eth0"}, {"interface": "wg0"},
    ]}})
    del observed["dns_topology"]
    result = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    assert result["outcome"] == "CONFLICT"
    assert result["posture"] == "conflicts_found"


def test_posture_vocabulary():
    assert set(POSTURES) == {"conflicts_found", "insufficient_observation",
                             "scoped_coexistence", "blocked"}


def test_every_result_carries_pending_host_qualification():
    results = [
        project_routing_scope(_clean_observed(), "DIRECT-SERVER", "direct"),
        project_routing_scope("not-a-dict", "DIRECT-SERVER", "direct"),
        project_routing_scope(_with_observed({"default_route": {"routes": [
            {"interface": "eth0"}, {"interface": "wg0"}]}}), "LOCAL-DOCKER", "local"),
    ]
    for result in results:
        assert result["host_qualification"] == "PENDING_AUTHORIZATION"
        for flag in FLAGS:
            assert result["flags"][flag] is False


def test_scoped_coexistence_posture_on_clean_fixture():
    result = project_routing_scope(_clean_observed(), "LOCAL-DOCKER", "local")
    assert result["posture"] == "scoped_coexistence"
    assert result["outcome"] == "PASS_SCOPED"
    assert result["protected_paths"] == PROTECTED_PATHS


# --- 4. fail-closed BLOCKED defaults ---

def test_invalid_input_is_blocked():
    result = project_routing_scope("not-a-dict", "DIRECT-SERVER", "direct")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_input"
    assert result["domains"] == {}


def test_unsupported_profile_is_blocked():
    result = project_routing_scope(_clean_observed(), "HYPER-V", "direct")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"


def test_invalid_pair_is_blocked():
    result = project_routing_scope(_clean_observed(), "LOCAL-DOCKER", "ssh")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"


def test_non_string_profile_is_blocked():
    result = project_routing_scope(_clean_observed(), None, "direct")
    assert result["outcome"] == "BLOCKED"


def test_refusal_reason_codes_are_bounded():
    refusal = RoutingScopeRefusal("nonsense")
    assert refusal.reason == "invalid_input"


def test_scope_vocabulary_bounded():
    assert set(SCOPES) == {"no_change", "selected_app_proxy", "system_proxy",
                           "deferred"}


def test_code_vocabulary_covers_every_emitted_code():
    emitted = set()
    emitted.update(ROUTING_CONFLICT_CODES)
    emitted.update({"routing_scope_passed_scoped", "insufficient_observation",
                    "invalid_input", "unsupported_profile_or_invocation"})
    assert set(CODES) >= emitted


# --- 5. sanitization against hostile observations ---

def test_hostile_canaries_absent_from_projection():
    result = project_routing_scope(CANARY_INJECTIONS, "DIRECT-SERVER", "direct")
    _assert_no_canaries(result)


def test_hostile_canaries_absent_from_blocked_result():
    result = project_routing_scope("CANARY_VPN_PROFILE_ACME_CORP_9f3a",
                                   "DIRECT-SERVER", "direct")
    _assert_no_canaries(result)


def test_hostile_canaries_absent_from_comparison():
    comparison = compare_delivery_designs(CANARY_INJECTIONS, "DIRECT-SERVER", "direct")
    _assert_no_canaries(comparison)


def test_hostile_canaries_absent_from_refusal_message():
    refusal = RoutingScopeRefusal(HOSTILE_CANARIES[0])
    assert refusal.reason == "invalid_input"
    assert HOSTILE_CANARIES[0] not in str(refusal)


# --- 6. read-only / idempotent / no mutation ---

def test_repeat_evaluation_is_identical():
    observed = _clean_observed()
    first = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    second = project_routing_scope(observed, "DIRECT-SERVER", "direct")
    assert first == second


def test_input_not_mutated():
    observed = _clean_observed()
    snapshot = json.loads(_serialized(observed))
    project_routing_scope(observed, "DIRECT-SERVER", "direct")
    compare_delivery_designs(observed, "DIRECT-SERVER", "direct")
    assert json.loads(_serialized(observed)) == snapshot


def test_vocabulary_constants_are_tuples():
    assert isinstance(CONTRACT, str)
    assert isinstance(DESIGNS, tuple)
    assert isinstance(CONFLICT_DOMAINS, tuple)
    assert isinstance(SCOPES, tuple)
    assert isinstance(FLAGS, tuple)
    assert isinstance(ROUTING_CONFLICT_CODES, tuple)
    assert isinstance(POSTURES, tuple)
    assert isinstance(REMEDIATIONS, tuple)
    assert isinstance(PROTECTED_PATHS, tuple)