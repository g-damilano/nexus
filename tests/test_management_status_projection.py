"""ND-08 login-free status projection fixture-seam counterexamples.

No HTTP, no process, no network, no filesystem writes.

Oracle frozen before replay (7 areas; sourced from
DEPLOYMENT-SPECIFICATION.md §0.6 and the §0.8 ND-08 comparison directive):

1. Five-state deterministic aggregation. Overall state is one of
   operational/degraded/outage/maintenance/unknown, computed by fixed
   precedence: observed outage > observed degraded > any unavailable/stale
   probe > observed maintenance > all observed operational. No inferred
   healthy result.
2. Component set. management, routing_ingress, routing_egress always present;
   dns present only when dns_configured is True; an unconfigured DNS
   dependency projects "unconfigured", never healthy. Missing required
   component or non-boolean dns_configured fails closed.
3. Per-component last-observation freshness. evidence observed/unavailable/
   stale; stale or unavailable probes project state "unknown" and can never
   become green. A management HTTP 200 or container uptime is not modelled
   as health anywhere in this seam.
4. Sanitization against hostile seeded observations. Output contains only
   fixed vocabulary and bounded structure; hostile fields (endpoint IPs,
   internal hostnames, VPN profile names, user identifiers, client IPs,
   credentials, traffic details, raw logs, stack traces, sensitive config)
   are never echoed, even when present in the input.
5. Read-only/idempotent/no state writes. Same input plus design yields
   identical output; input structures are not mutated; the module performs
   no I/O (verified by construction and by deep-equality replay).
6. Design comparison across the seven seeded faults. same-process endpoint
   vs separate minimal responder under identical fixtures: the same-process
   design cannot answer management-down/total-outage (it cannot explain its
   own total failure); the separate responder survives management failure
   but not host/network outage; independent monitor considered-but-deferred
   (separate deployment authority required).
7. Sanitized incident summary only. The projection carries bounded overall/
   component vocabulary; no free-text, raw-log or identifier fields are
   produced (asserted via canary absence over the serialized result).

Lifecycle/probe semantics owned by other units are not re-oracled here.
"""
import json

import pytest

from scripts.management_status_projection import (
    CONTRACT, CORE_COMPONENTS, DEFERRED_DESIGNS, DESIGN_INDEPENDENT_MONITOR,
    DESIGN_SAME_PROCESS, DESIGN_SEPARATE_RESPONDER, DESIGNS, DNS_COMPONENT,
    FLAGS, OBSERVED_STATES, STATES, StatusProjectionRefusal,
    compare_delivery_designs, project_status, seeded_faults,
)

# Canary hostile payloads: every string must be absent from any projection.
HOSTILE_CANARIES = (
    "203.0.113.77", "10.10.0.5", "client-192-0-2-44",
    "vpn-core-eu-west-profile", "internal-dns-01.corp.example",
    "user:jdoe-42", "password=hunter2-fixture", "token:abc123fixture",
    "GET /admin?secret=1 raw-log-line", "Traceback (most recent call last):",
    "db_password=fixture-secret", "bytes_downloaded=9182736455",
)


def hostile(**overrides):
    """Healthy fixture wrapped with hostile extra fields on every layer."""
    base = {
        "management": {
            "evidence": "observed", "observed_state": "operational",
            "endpoint_ip": HOSTILE_CANARIES[0],
            "profile_name": HOSTILE_CANARIES[2],
            "raw_log": HOSTILE_CANARIES[7],
        },
        "routing_ingress": {
            "evidence": "observed", "observed_state": "operational",
            "client_ips": [HOSTILE_CANARIES[1]],
            "credentials": HOSTILE_CANARIES[6],
        },
        "routing_egress": {
            "evidence": "observed", "observed_state": "operational",
            "hostname": HOSTILE_CANARIES[3],
            "traffic": HOSTILE_CANARIES[9],
            "stack_trace": HOSTILE_CANARIES[8],
        },
        "dns_configured": True,
        "dns": {
            "evidence": "observed", "observed_state": "operational",
            "internal_service": HOSTILE_CANARIES[4],
            "user_identifier": HOSTILE_CANARIES[5],
            "config": HOSTILE_CANARIES[10],
            "traffic_detail": HOSTILE_CANARIES[11],
        },
        "incident": {
            "summary": HOSTILE_CANARIES[7],
            "previous": HOSTILE_CANARIES[8],
        },
    }
    base.update(overrides)
    return base


def serialized(projection):
    return json.dumps(projection, sort_keys=True)


# --- Area 1: five-state deterministic aggregation -------------------------

def test_healthy_projects_operational():
    result = project_status(hostile())
    assert result["overall"] == "operational"
    assert result["contract"] == CONTRACT


def test_degraded_component_projects_degraded():
    observations = hostile()
    observations["routing_ingress"]["observed_state"] = "degraded"
    assert project_status(observations)["overall"] == "degraded"


def test_observed_outage_dominates_degraded():
    observations = hostile()
    observations["routing_ingress"]["observed_state"] = "degraded"
    observations["routing_egress"]["observed_state"] = "outage"
    assert project_status(observations)["overall"] == "outage"


def test_observed_outage_beats_unknown_evidence():
    observations = hostile()
    observations["routing_egress"]["observed_state"] = "outage"
    observations["dns"] = {"evidence": "unavailable"}
    assert project_status(observations)["overall"] == "outage"


def test_stale_probe_blocks_green_and_yields_unknown():
    observations = hostile()
    observations["routing_egress"]["evidence"] = "stale"
    result = project_status(observations)
    assert result["overall"] == "unknown"
    egress = next(c for c in result["components"] if c["component"] == "routing_egress")
    assert egress["state"] == "unknown"
    assert egress["evidence"] == "stale"


def test_missing_probe_never_green():
    observations = hostile()
    observations["dns"]["evidence"] = "unavailable"
    assert project_status(observations)["overall"] == "unknown"


def test_maintenance_only_when_no_failure_or_missing_evidence():
    observations = hostile()
    observations["management"]["observed_state"] = "maintenance"
    assert project_status(observations)["overall"] == "maintenance"


def test_degraded_beats_maintenance():
    observations = hostile()
    observations["management"]["observed_state"] = "maintenance"
    observations["dns"]["observed_state"] = "degraded"
    assert project_status(observations)["overall"] == "degraded"


def test_overall_always_in_five_state_vocabulary():
    for name, observations in seeded_faults().items():
        result = project_status(observations)
        assert result["overall"] in STATES, name


# --- Area 2: component set, conditional DNS -------------------------------

def test_dns_present_only_when_configured():
    configured = project_status(hostile())
    assert DNS_COMPONENT in [c["component"] for c in configured["components"]]
    unconfigured = project_status(hostile(dns_configured=False))
    dns = next(c for c in unconfigured["components"] if c["component"] == DNS_COMPONENT)
    assert dns["state"] == "unconfigured"
    assert dns["state"] != "operational"


def test_missing_dns_configured_fails_closed():
    with pytest.raises(StatusProjectionRefusal) as refusal:
        project_status(hostile(dns_configured=None))
    assert refusal.value.reason == "invalid_observation"


def test_missing_required_component_fails_closed():
    observations = hostile()
    del observations["routing_ingress"]
    with pytest.raises(StatusProjectionRefusal) as refusal:
        project_status(observations)
    assert refusal.value.reason == "missing_component"


def test_non_dict_input_fails_closed():
    with pytest.raises(StatusProjectionRefusal) as refusal:
        project_status(None)
    assert refusal.value.reason == "invalid_input"


def test_invalid_observed_state_fails_closed():
    observations = hostile()
    observations["management"]["observed_state"] = "green"
    with pytest.raises(StatusProjectionRefusal) as refusal:
        project_status(observations)
    assert refusal.value.reason == "invalid_observation"


def test_core_components_always_present():
    result = project_status(hostile())
    assert [c["component"] for c in result["components"]][:3] == list(CORE_COMPONENTS)


# --- Area 4: sanitization against hostile observations --------------------

def test_no_hostile_canary_appears_in_projection():
    text = serialized(project_status(hostile()))
    for canary in HOSTILE_CANARIES:
        assert canary not in text


def test_projection_contains_only_fixed_vocabulary():
    result = project_status(hostile())
    assert result["overall"] in STATES
    for component in result["components"]:
        assert component["state"] in (*STATES, "unconfigured")
        assert set(component) == {"component", "state", "evidence"}


def test_all_authority_flags_false():
    result = project_status(hostile())
    assert result["flags"] == {flag: False for flag in FLAGS}
    assert result["fixture_only"] is True


# --- Area 5: read-only / idempotent / no state writes ---------------------

def test_projection_is_idempotent_and_does_not_mutate_input():
    observations = hostile()
    snapshot = json.dumps(observations, sort_keys=True)
    first = project_status(observations)
    second = project_status(observations)
    assert first == second
    assert json.dumps(observations, sort_keys=True) == snapshot


def test_unknown_design_refused():
    with pytest.raises(StatusProjectionRefusal) as refusal:
        project_status(hostile(), design="external_saaS")
    assert refusal.value.reason == "unknown_design"


# --- Area 6: design comparison across seven seeded faults -----------------

def test_comparison_covers_exactly_seven_seeded_faults():
    comparison = compare_delivery_designs()["comparison"]
    assert set(comparison) == set(seeded_faults())
    assert len(comparison) == 7


def test_healthy_fault_same_for_both_designs():
    row = compare_delivery_designs()["comparison"]["healthy"]
    assert row[DESIGN_SAME_PROCESS]["overall"] == "operational"
    assert row[DESIGN_SEPARATE_RESPONDER]["overall"] == "operational"


def test_same_process_cannot_answer_management_down():
    row = compare_delivery_designs()["comparison"]["management_down"]
    assert row[DESIGN_SAME_PROCESS]["answerable"] is False
    assert row[DESIGN_SAME_PROCESS]["overall"] == "unknown"


def test_separate_responder_survives_management_failure():
    row = compare_delivery_designs()["comparison"]["management_down"]
    assert row[DESIGN_SEPARATE_RESPONDER]["answerable"] is True
    assert row[DESIGN_SEPARATE_RESPONDER]["overall"] == "outage"


def test_same_process_cannot_explain_total_failure():
    row = compare_delivery_designs()["comparison"]["total_outage"]
    assert row[DESIGN_SAME_PROCESS]["answerable"] is False
    row_separate = row[DESIGN_SEPARATE_RESPONDER]
    assert row_separate["answerable"] is True
    assert row_separate["overall"] == "outage"


def test_egress_and_dns_faults_report_outage_under_both_designs():
    comparison = compare_delivery_designs()["comparison"]
    for fault in ("egress_outage", "dns_failure"):
        for design in DESIGNS:
            assert comparison[fault][design]["overall"] == "outage"
            assert comparison[fault][design]["answerable"] is True


def test_stale_fault_yields_unknown_not_green():
    comparison = compare_delivery_designs()["comparison"]
    for design in DESIGNS:
        assert comparison["stale_observation"][design]["overall"] == "unknown"


def test_independent_monitor_considered_but_deferred():
    comparison = compare_delivery_designs()
    assert DESIGN_INDEPENDENT_MONITOR in DEFERRED_DESIGNS
    assert comparison["deferred"][DESIGN_INDEPENDENT_MONITOR]
    deferred = project_status(hostile(), design=DESIGN_INDEPENDENT_MONITOR)
    assert deferred["deferred"] is True
    assert deferred["overall"] == "unknown"
    assert deferred["flags"]["independent_monitor_deployed"] is False


def test_same_process_projection_flags_all_false():
    result = project_status(seeded_faults()["healthy"], design=DESIGN_SAME_PROCESS)
    assert all(flag is False for flag in result["flags"].values())


# --- Area 7: sanitized bounded summary only -------------------------------

def test_projection_has_no_free_text_or_incident_payload():
    result = project_status(hostile())
    assert set(result) <= {
        "contract", "overall", "design", "answerable", "components",
        "fixture_only", "flags", "deferred", "authority",
    }
    assert "incident" not in serialized(result) and "summary" not in serialized(result)


def test_observed_states_vocabulary_is_closed():
    assert set(OBSERVED_STATES) == {
        "operational", "degraded", "outage", "maintenance", "unconfigured",
    }