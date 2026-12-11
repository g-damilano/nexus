"""ND-08 login-free status projection seam (fixture-only).

Pure sanitized projection of structured status observations into the bounded
public status contract under DEPLOYMENT-SPECIFICATION.md §0.6, with the
ND-08 mandated comparison of delivery designs (same-process status endpoint
vs separate minimal responder) under identical seeded faults.

Scope boundaries:
- Pure: no process, filesystem, network, HTTP or state mutation. Every
  observation is caller-supplied fixture data. This seam does NOT qualify
  any live status page, browser journey, detection time or exposure scope.
- Sanitized by construction: only fixed vocabulary and bounded counters are
  projected. Unknown observation fields, free-text and hostile payloads are
  never echoed, so endpoint IPs, internal hostnames, VPN profile names, user
  identifiers, client IPs, credentials, traffic details, raw logs, stack
  traces and sensitive configuration cannot appear in output.
- Fail-closed: missing/invalid inputs yield UNKNOWN or an explicit refusal,
  never a green result. An unavailable or stale probe never becomes green;
  a running container or management HTTP 200 alone is never healthy.
- Fixture evidence only. Logged-out browser access, real seeded faults,
  configured reachability, detection/recovery measurement and the
  independent-monitor option remain PENDING AUTHORIZATION (G06/G07/G08/G09/
  G13/G14 unqualified).
"""
from __future__ import annotations

CONTRACT = "nexus.status-projection/1"

# The five overall states permitted by §0.6, fixed vocabulary.
STATES = ("operational", "degraded", "outage", "maintenance", "unknown")

# Coarse components: three always present, DNS only when configured.
CORE_COMPONENTS = ("management", "routing_ingress", "routing_egress")
DNS_COMPONENT = "dns"

# Per-component evidence states. "unavailable" = probe absent, "stale" =
# observation older than the freshness window; neither may be green.
EVIDENCE_STATES = ("observed", "unavailable", "stale")

# Observed component outcomes; fixed vocabulary only.
OBSERVED_STATES = ("operational", "degraded", "outage", "maintenance", "unconfigured")

# Delivery designs compared for ND-08 (specification §0.8 comparison
# directive). INDEPENDENT_MONITOR is a considered candidate that stays
# deferred: it needs separate deployment authority.
DESIGN_SAME_PROCESS = "same_process_status_endpoint"
DESIGN_SEPARATE_RESPONDER = "separate_minimal_responder"
DESIGN_INDEPENDENT_MONITOR = "independent_monitor"
DESIGNS = (DESIGN_SAME_PROCESS, DESIGN_SEPARATE_RESPONDER)
DEFERRED_DESIGNS = (DESIGN_INDEPENDENT_MONITOR,)

# All authority flags; False in every result (fixture-only declaration).
FLAGS = (
    "qualified_live_status_page",
    "logged_out_browser_qualified",
    "seeded_fault_qualified",
    "configured_reachability_qualified",
    "detection_time_measured",
    "independent_monitor_deployed",
    "independent_agent_reviewed",
)

REFUSALS = {
    "invalid_input": "observations must be a dict of structured fixture data",
    "missing_component": "required component observation is absent",
    "invalid_observation": "component observation is malformed or invalid",
    "unknown_design": "delivery design not part of the compared set",
}


class StatusProjectionRefusal(Exception):
    """Fail-closed refusal; carries a bounded reason code only."""

    def __init__(self, reason: str) -> None:
        self.reason = reason if reason in REFUSALS else "invalid_observation"
        super().__init__(REFUSALS[self.reason])


def _project_component(name: str, observation: object) -> dict:
    if not isinstance(observation, dict):
        raise _StatusInputError("missing_component")
    evidence = observation.get("evidence")
    if evidence == "unavailable":
        return {"component": name, "state": "unknown", "evidence": "unavailable"}
    if evidence == "stale":
        return {"component": name, "state": "unknown", "evidence": "stale"}
    if evidence != "observed":
        raise _StatusInputError("invalid_observation")
    observed = observation.get("observed_state")
    if observed not in OBSERVED_STATES:
        raise _StatusInputError("invalid_observation")
    return {"component": name, "state": observed, "evidence": "observed"}


class _StatusInputError(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason if reason in REFUSALS else "invalid_observation"
        super().__init__(REFUSALS[self.reason])


def project_status(observations: dict, *, design: str = DESIGN_SAME_PROCESS) -> dict:
    """Deterministic sanitized projection of fixture observations.

    Aggregation precedence (documented oracle, never inferred):
      observed outage > observed degraded > any unavailable/stale probe
      > observed maintenance > all observed operational.
    A configured-but-unconfigured DNS dependency projects "unconfigured",
    never healthy. The management component's own state drives whether a
    same-process endpoint can answer at all.
    """
    if not isinstance(observations, dict):
        raise StatusProjectionRefusal("invalid_input")
    if design not in DESIGNS + DEFERRED_DESIGNS:
        raise StatusProjectionRefusal("unknown_design")
    if design in DEFERRED_DESIGNS:
        # Considered-but-deferred: separate deployment authority required.
        return {
            "contract": CONTRACT,
            "overall": "unknown",
            "design": design,
            "deferred": True,
            "authority": "separate deployment authority required",
            "components": [],
            "fixture_only": True,
            "flags": {flag: False for flag in FLAGS},
        }

    components = []
    try:
        for name in CORE_COMPONENTS:
            components.append(_project_component(name, observations.get(name)))
        dns_configured = observations.get("dns_configured")
        if dns_configured is True:
            components.append(_project_component(DNS_COMPONENT, observations.get(DNS_COMPONENT)))
        elif dns_configured is False:
            components.append({
                "component": DNS_COMPONENT, "state": "unconfigured", "evidence": "unavailable",
            })
        else:
            raise _StatusInputError("invalid_observation")
    except _StatusInputError as error:
        raise StatusProjectionRefusal(error.reason) from None

    observed = [entry for entry in components if entry["evidence"] == "observed"]
    if any(entry["state"] == "outage" for entry in observed):
        overall = "outage"
    elif any(entry["state"] == "degraded" for entry in observed):
        overall = "degraded"
    elif any(entry["evidence"] in ("unavailable", "stale")
             for entry in components if entry["state"] != "unconfigured"):
        overall = "unknown"
    elif any(entry["state"] == "maintenance" for entry in observed):
        overall = "maintenance"
    else:
        overall = "operational"

    # Same-process delivery cannot answer when management itself is down;
    # a separate minimal responder can, because it does not run inside the
    # management process.
    can_answer = design == DESIGN_SEPARATE_RESPONDER or next(
        entry for entry in components if entry["component"] == "management"
    )["state"] != "outage"

    return {
        "contract": CONTRACT,
        "overall": overall if can_answer else "unknown",
        "design": design,
        "answerable": can_answer,
        "components": components,
        "fixture_only": True,
        "flags": {flag: False for flag in FLAGS},
    }


def seeded_faults() -> dict:
    """The seven seeded fault fixtures used by both designs identically."""
    def component(state, evidence="observed"):
        return {"evidence": evidence, "observed_state": state}

    healthy = {
        "management": component("operational"),
        "routing_ingress": component("operational"),
        "routing_egress": component("operational"),
        "dns_configured": True,
        "dns": component("operational"),
    }
    ingress_degraded = {**healthy, "routing_ingress": component("degraded")}
    egress_outage = {**healthy, "routing_egress": component("outage")}
    dns_failure = {**healthy, "dns": component("outage")}
    management_down = {
        **healthy,
        "management": component("outage"),
    }
    stale_probe = {
        **healthy,
        "routing_egress": component("operational", evidence="stale"),
    }
    total_outage = {
        "management": component("outage"),
        "routing_ingress": component("outage"),
        "routing_egress": component("outage"),
        "dns_configured": True,
        "dns": component("outage"),
    }
    return {
        "healthy": healthy,
        "one_component_degraded": ingress_degraded,
        "egress_outage": egress_outage,
        "dns_failure": dns_failure,
        "management_down": management_down,
        "stale_observation": stale_probe,
        "total_outage": total_outage,
    }


def compare_delivery_designs() -> dict:
    """ND-08 comparison: identical seeded faults through both designs.

    Returns the per-fault overall state and answerability for each design.
    Fixture evidence only; no live exposure or detection claim.
    """
    faults = seeded_faults()
    results = {}
    for fault_name, observations in faults.items():
        row = {}
        for design in DESIGNS:
            projection = project_status(observations, design=design)
            row[design] = {
                "overall": projection["overall"],
                "answerable": projection["answerable"],
            }
        results[fault_name] = row
    return {
        "contract": CONTRACT,
        "comparison": results,
        "deferred": {
            design: "considered; separate deployment authority required"
            for design in DEFERRED_DESIGNS
        },
        "fixture_only": True,
        "flags": {flag: False for flag in FLAGS},
    }


# The v1 fixture API above stays unchanged. V2 accepts only the closed summary
# from the canonical memory-only view, not service DTOs or health assertions.
PUBLIC_CONTRACT = "nexus.status-projection/2"
PUBLIC_SCOPE = "passive_request_history_only"


def empty_public_observation(*, unknown=False) -> dict:
    return {
        "state": "unknown", "evidence_kind": "unavailable", "last_observed_minute": None,
        "freshness": "unknown" if unknown else "unavailable", "binding": "unknown",
        "incidents": {"current": "unknown", "previous": "unknown"},
    }


def project_public_status(observation=None, *, dns_configured=None) -> dict:
    """Closed public v2 projection; passive evidence never establishes health."""
    if dns_configured is not None and type(dns_configured) is not bool:
        raise StatusProjectionRefusal("invalid_observation")
    summary = empty_public_observation(unknown=True)
    try:
        valid = (
            type(observation) is dict and set(observation) == set(summary)
            and observation["state"] == "unknown"
            and type(observation["evidence_kind"]) is str
            and observation["evidence_kind"] in {"unavailable", "passive_runtime_request"}
            and type(observation["freshness"]) is str
            and observation["freshness"] in {"unavailable", "unknown", "unverified", "stale", "historical"}
            and type(observation["binding"]) is str and observation["binding"] in {"unknown", "historical"}
            and type(observation["incidents"]) is dict
            and set(observation["incidents"]) == {"current", "previous"}
            and observation["incidents"]["current"] == "unknown"
            and type(observation["incidents"]["previous"]) is str
            and observation["incidents"]["previous"] in {"unknown", "request_issue_observed"}
        )
        if valid:
            stamp = observation["last_observed_minute"]
            valid = (
                (stamp is None or (type(stamp) is int and 0 <= stamp <= 10**12 and stamp % 60 == 0))
                and (observation["evidence_kind"] != "unavailable" or (
                    stamp is None and observation["freshness"] in {"unavailable", "unknown"}
                    and observation["binding"] == "unknown"))
                and (observation["evidence_kind"] != "passive_runtime_request" or stamp is not None)
                and (observation["binding"] != "historical" or observation["freshness"] == "historical")
            )
        if valid:
            summary = {
                "state": "unknown", "evidence_kind": observation["evidence_kind"],
                "last_observed_minute": stamp, "freshness": observation["freshness"],
                "binding": observation["binding"],
                "incidents": {"current": "unknown", "previous": observation["incidents"]["previous"]},
            }
    except Exception:
        pass  # Hostile/malformed metadata never enters the public response.
    return {
        "contract": PUBLIC_CONTRACT, "overall": "unknown",
        "design": DESIGN_SAME_PROCESS, "answerable": True,
        "components": [
            {"component": "management", "state": "operational", "evidence": "observed"},
            {"component": "routing_ingress", "state": "unknown", "evidence": "unavailable"},
            {"component": "routing_egress", "state": "unknown", "evidence": "unavailable"},
            {"component": "dns", "state": "unconfigured" if dns_configured is False else "unknown",
             "evidence": "unavailable"},
        ],
        "observation_scope": PUBLIC_SCOPE, "request_path": summary,
        "flags": {flag: False for flag in FLAGS},
    }
