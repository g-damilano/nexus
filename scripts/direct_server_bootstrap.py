"""DIRECT-SERVER native-install bootstrap entry — fixture-verified seam only.

Direct-server analogue of scripts/local_docker_bootstrap.py for the
DIRECT-SERVER deployment route named by the 2026-12-06 author delta
(DEPLOYMENT-SPECIFICATION.md §0 and docs/web-control-centre/direct-server-command-v1.md):
a single ordered entry that composes the documented native command shape
(``sudo apt install ./nexus-server_<ver>_all.deb`` on Debian 12 amd64 with a
running systemd manager; readiness = service active + owned loopback listener +
``/health``) into preflight -> deb_probe -> install_probe -> service_probe ->
first-access handoff.

Consumes, never duplicates:
- the frozen lifecycle contract nexus.deployment-lifecycle/1
  (scripts/management_deployment_lifecycle.lifecycle_contract) for the
  profile/invocation resolution and the OK/CONFLICT/UNKNOWN/BLOCKED taxonomy;
- the ND-06 native transaction seam
  (scripts/management_deployment_native_transaction.evaluate_native_transaction)
  as the preflight native-target gate: container-shaped targets are rejected
  there (``container_target_not_native``), never substituted by a Docker
  replay;
- the native bootstrap producer seam
  (scripts/management_bootstrap_native_producer.generate_unit_assets /
  project_access_handoff) for unit-asset production and the install→first-access
  handoff projection; obligations-map §2 gap (c) stays OPEN and is never
  closable here.

Thin subprocess seam: every host interaction is a fixed PLAN command passed to
an injected ``runner`` callable (command tuple -> dict with returncode/
stdout/stderr). Tests replace the runner with a recording fake; the module
NEVER constructs a real subprocess, and no apt/dpkg/systemd/host/network/Docker
access is attempted or qualified here. The real runner is not constructed by
this module: ``apt_executed`` and ``systemd_invoked`` are hardcoded False in
every result, matching the established authority-flag shape of
scripts/management_deployment_native_transaction.py.

Candidate artifact custody: the pinned candidate deb filename
``nexus-server_0.1.0+candidate.0a57c6885660_all.deb`` references the HELD
local artifact (custody G:/NexusQualification/direct-server-native-v1/
artifact-v3/ per direct-server-command-v1.md). Its isolated-container replay
previously failed at the package phase; it is NOT a supported artifact, no
release/publication is implied, and nothing here claims it installed, is
installable, or is enabled/started on any host. The candidate name/hash
constants are NOT imported from scripts/package_linux_server.py (that builder
mutates sys.path and imports packaged modules at import time); the filename is
pinned here as a documented constant referencing the held artifact.

Hard boundaries: no credential/key literal is read, sourced, echoed or
packaged; the legacy expert paths (nexus/ root mirror, docker/run-runtime.sh,
scripts/start_docker.sh) are never invoked and the preflight guard blocks any
fixture claim that they were referenced; the no-login profile is never enabled
or simulated (ND-01 target, not a switch); routing is never started; no
password is created; no credential is reset or displayed. The handoff prints
the loopback URL and points at the existing protected first-access behavior
(src/nexus/management/bootstrap.py) only, with the access-handoff gap declared
OPEN.

All execution qualification stays PENDING AUTHORIZATION: real APT/systemd
install on a Debian 12 amd64 host, direct-SSH invocation, remote browser
access, client routing and reboot remain ND-06 live gates NOT_RUN. This module
is source+fixture evidence only.
"""
from __future__ import annotations

from scripts.management_bootstrap_native_producer import (
    CONTRACT as PRODUCER_CONTRACT,
    MISSING_PIECES,
    generate_unit_assets,
    project_access_handoff,
)
from scripts.management_deployment_lifecycle import (
    CONTRACT as LIFECYCLE_CONTRACT,
    lifecycle_contract,
)
from scripts.management_deployment_native_transaction import (
    CONTRACT as NATIVE_TRANSACTION_CONTRACT,
    TARGET_FORM,
    evaluate_native_transaction,
)


CONTRACT = "nexus.direct-server-bootstrap/1"

PROFILE = "DIRECT-SERVER"
INVOCATION = "direct"
ADAPTER = "native_systemd"

# Ordered fixture-verifiable phases (fixed vocabulary; never caller-supplied).
PHASES = ("preflight", "deb_probe", "install_probe", "service_probe", "handoff")

LOOPBACK_HOST = "127.0.0.1"
MANAGEMENT_PORT = 8765
HEALTH_PATH = "/health"

# HELD local candidate artifact filename (documented constant, not imported
# from the builder): custody and prior failure facts live in
# docs/web-control-centre/direct-server-command-v1.md. Not a supported
# artifact; no release or publication is implied by naming it.
CANDIDATE_DEB = "nexus-server_0.1.0+candidate.0a57c6885660_all.deb"
CANDIDATE_CUSTODY = "G:/NexusQualification/direct-server-native-v1/artifact-v3/"
CANDIDATE_REPLAY_STATUS = "HELD_PACKAGE_PHASE_FAILURE_NOT_REACHED"

# Authority flags: every result carries each flag, always False. No result may
# claim apt execution, systemd invocation, deployment, native-host
# qualification, no-login enablement, routing start or credential handling.
FLAGS = (
    "apt_executed",
    "systemd_invoked",
    "deployment_authorized",
    "native_host_qualified",
    "no_login_enabled",
    "routing_started",
    "credentials_created",
    "credentials_displayed",
)

FIXTURE_ONLY = True
HOST_QUALIFICATION = "PENDING_AUTHORIZATION"

# The fixed PLANNED command vocabulary for the documented direct-server
# command shape. These are planned probes only: this module never constructs a
# real subprocess, and the injected runner is the only possible execution path
# (tests replace it with a recording fake). Read-only probes only — no unit is
# ever enabled, started, restarted, disabled or removed by this vocabulary.
PLAN = (
    ("sudo", "apt", "--version"),
    ("systemctl", "is-system-running"),
    ("sudo", "apt", "install", "-y", "./" + CANDIDATE_DEB),
    ("systemctl", "is-active", "nexus-management"),
    ("curl", "--fail", "--silent", "--max-time", "5",
     f"http://{LOOPBACK_HOST}:{MANAGEMENT_PORT}{HEALTH_PATH}"),
)

# Observation fields every preflight consumes; all must be bool.
_OBSERVATION_FIELDS = (
    "systemd_manager_present",
    "apt_available",
    "candidate_deb_present",
    "legacy_paths_referenced",
    "bind_intent_loopback",
    "unit_collisions_absent",
    "service_active",
    "listener_loopback",
    "health_ok",
)

# Gate codes emitted by the consumed ND-06 native transaction seam before any
# lifecycle phase logic; each maps to a fail-closed BLOCKED preflight result.
_NATIVE_GATE_CODES = frozenset({
    "invalid_observation",
    "unsupported_profile_or_invocation",
    "container_target_not_native",
    "native_target_unconfirmed",
    "systemd_manager_absent",
})

# First-access handoff vocabulary: the protected bootstrap behavior lives in
# the packaged source; this seam never issues, stores, resets or displays any
# credential or password of its own.
_FIRST_ACCESS_NOTE = (
    "First access is the protected management bootstrap flow defined in "
    "src/nexus/management/bootstrap.py: a fresh unconfigured instance "
    "receives no bootstrap secret of any kind, and this script never issues, "
    "displays, resets or stores any secret material or passwords. Follow the "
    "guided first-run flow in the management UI at the loopback URL."
)


def _flags() -> dict:
    return {flag: False for flag in FLAGS}


def _fail(code: str) -> dict:
    return {"contract": CONTRACT, "outcome": "BLOCKED", "code": code, **_flags()}


def _result(outcome: str, code: str, **extra) -> dict:
    return {"contract": CONTRACT, "outcome": outcome, "code": code, **_flags(),
            **extra}


def _contract_result(profile: str, invocation: str) -> dict:
    resolved = lifecycle_contract(profile, invocation)
    if resolved["outcome"] != "CONTRACT_ONLY":
        return _fail("unsupported_profile_or_invocation")
    result = _result("CONTRACT_ONLY", "explicit_profile_resolved")
    result.update(
        lifecycle_contract=LIFECYCLE_CONTRACT,
        native_transaction_contract=NATIVE_TRANSACTION_CONTRACT,
        producer_contract=PRODUCER_CONTRACT,
        profile=PROFILE,
        invocation=INVOCATION,
        adapter=ADAPTER,
        target_form=TARGET_FORM,
        phases=PHASES,
        candidate_deb=CANDIDATE_DEB,
        fixture_only=FIXTURE_ONLY,
        host_qualification=HOST_QUALIFICATION,
        access_handoff_gap="OPEN",
        access_handoff_gap_closed=False,
        missing_pieces=MISSING_PIECES,
    )
    return result


def bootstrap_contract() -> dict:
    """Declare the bootstrap obligation for the pinned DIRECT-SERVER/direct
    pair only, consuming the frozen lifecycle contract. Never authorizes a
    host; never claims qualification."""
    return _contract_result(PROFILE, INVOCATION)


def bootstrap_contract_for(profile: str, invocation: str) -> dict:
    """Resolve one profile/invocation pair through the frozen lifecycle
    contract, refusing any pair other than the pinned DIRECT-SERVER/direct
    seam identity (container invocations are not a deployment route here)."""
    if profile != PROFILE or invocation != INVOCATION:
        return _fail("unsupported_profile_or_invocation")
    return _contract_result(profile, invocation)


def candidate_provenance() -> dict:
    """Fixed provenance statement for the held candidate artifact: custody
    reference, prior package-phase replay failure, and the explicit non-claims
    (not supported, not published, not authorized). Contains no credential or
    key material."""
    result = _result("OK", "candidate_provenance_declared_fixture_only")
    result.update(
        candidate_deb=CANDIDATE_DEB,
        custody=CANDIDATE_CUSTODY,
        replay_status=CANDIDATE_REPLAY_STATUS,
        artifact_status="HELD_NOT_SUPPORTED",
        release_published=False,
        deployment_authorized=False,
        fixture_only=FIXTURE_ONLY,
        host_qualification=HOST_QUALIFICATION,
    )
    return result


def native_unit_assets(release: str) -> dict:
    """Consume the frozen native producer seam for unit/state assets; the
    producer stays fixture-only and PENDING_AUTHORIZATION. Never writes,
    never invokes a unit manager."""
    return generate_unit_assets(release)


def _validate_observations(observations) -> bool:
    if not isinstance(observations, dict):
        return False
    return all(isinstance(observations.get(field), bool)
               for field in _OBSERVATION_FIELDS)


def _native_gate(observations):
    """Consume the frozen ND-06 native transaction seam as the preflight
    target gate. Container targets are rejected there, never substituted.
    Returns (passed, code): code is a gate BLOCKED code or None."""
    gate = evaluate_native_transaction(observations, PROFILE, INVOCATION,
                                       "fresh")
    code = gate.get("code")
    if code in _NATIVE_GATE_CODES:
        return False, code
    return True, None


def _preflight(runner, observations):
    """Ordered preflight: native-target gate first (consumed seam, no engine
    contact), then observation validation, loopback/legacy/collision guards,
    then the planned read-only availability probes."""
    if not isinstance(observations, dict):
        return _result("BLOCKED", "invalid_observation", phase="preflight")
    passed, gate_code = _native_gate(observations)
    if not passed:
        return _result("BLOCKED", gate_code, phase="preflight")
    if not _validate_observations(observations):
        return _result("UNKNOWN", "insufficient_observation", phase="preflight")
    if observations["bind_intent_loopback"] is not True:
        return _result("CONFLICT", "bind_intent_not_loopback",
                       phase="preflight")
    if observations["legacy_paths_referenced"] is True:
        return _result("BLOCKED", "legacy_path_guard_violation",
                       phase="preflight")
    if observations["apt_available"] is not True:
        return _result("BLOCKED", "apt_unavailable", phase="preflight")
    if observations["unit_collisions_absent"] is not True:
        return _result("CONFLICT", "unit_collisions_present",
                       phase="preflight")
    apt_probe = runner(PLAN[0])
    if not isinstance(apt_probe, dict) or apt_probe.get("returncode") != 0:
        return _result("BLOCKED", "apt_probe_failed", phase="preflight")
    systemd_probe = runner(PLAN[1])
    if not isinstance(systemd_probe, dict) or systemd_probe.get("returncode") != 0:
        return _result("BLOCKED", "systemd_probe_failed", phase="preflight")
    return _result("OK", "preflight_passed", phase="preflight")


def _deb_probe(runner, observations):
    """Confirm the held candidate deb is the declared install target via the
    caller-supplied observation; issue no command and claim nothing installed."""
    if observations["candidate_deb_present"] is not True:
        return _result("BLOCKED", "candidate_deb_absent", phase="deb_probe")
    return _result("OK", "candidate_deb_present_planned", phase="deb_probe")


def _install_probe(runner, observations):
    """Planned install step: the fixed apt command from the documented
    command-v1 shape, passed to the injected runner only and never executed by
    this module. Failure is a CONFLICT; success claims only that the probe
    returned 0 — never that installation is supported, qualified or authorized
    (apt_executed stays False; the candidate deb is HELD)."""
    outcome = runner(PLAN[2])
    if not isinstance(outcome, dict) or outcome.get("returncode") != 0:
        return _result("CONFLICT", "candidate_install_probe_failed",
                       phase="install_probe")
    return _result("OK", "install_probe_passed", phase="install_probe")


def _service_probe(runner, observations):
    """Readiness gate per direct-server-command-v1: service active, owned
    loopback listener, bounded /health response. An unrelated HTTP200 or a
    public bind can never establish readiness."""
    active = runner(PLAN[3])
    if not isinstance(active, dict) or active.get("returncode") != 0:
        return _result("UNKNOWN", "service_active_not_observed",
                       phase="service_probe")
    if observations["service_active"] is not True:
        return _result("UNKNOWN", "service_active_not_observed",
                       phase="service_probe")
    if observations["listener_loopback"] is not True:
        return _result("CONFLICT", "listener_not_loopback",
                       phase="service_probe")
    health = runner(PLAN[4])
    if not isinstance(health, dict) or health.get("returncode") != 0:
        return _result("UNKNOWN", "health_readiness_not_observed",
                       phase="service_probe")
    if observations["health_ok"] is not True:
        return _result("UNKNOWN", "health_readiness_not_observed",
                       phase="service_probe")
    return _result("OK", "health_readiness_observed", phase="service_probe")


def _handoff():
    """Project the install→first-access handoff through the consumed frozen
    producer seam; obligations-map gap (c) stays OPEN and is never closable
    here. No credential material, no token, no log content."""
    projection = project_access_handoff({
        "target_form": TARGET_FORM,
        "install_complete": True,
    })
    gap_open = True
    if projection["outcome"] == "OK":
        gap_open = any(not piece["closed"] for piece in MISSING_PIECES)
    return _result(
        "OK", "bootstrap_handoff_declared", phase="handoff",
        handoff={
            "url": f"http://{LOOPBACK_HOST}:{MANAGEMENT_PORT}/",
            "loopback_only": True,
            "first_access_note": _FIRST_ACCESS_NOTE,
            "access_handoff_gap": "OPEN" if gap_open else "CLOSED",
            "credentials_created": False,
            "credentials_displayed": False,
            "passwords_created": False,
        },
    )


_PHASE_RUNNERS = {
    "preflight": _preflight,
    "deb_probe": _deb_probe,
    "install_probe": _install_probe,
    "service_probe": _service_probe,
}


def run_phase(phase, *, runner, observations, completed=()):
    """Run one named phase, refusing any phase-order violation: a phase may
    only run after every earlier phase completed OK. Never partial-success."""
    if not isinstance(phase, str) or phase not in PHASES:
        return _fail("invalid_bootstrap_phase")
    index = PHASES.index(phase)
    if any(prior not in completed for prior in PHASES[:index]):
        return _fail("phase_order_violation")
    if phase == "handoff":
        return _handoff()
    return _PHASE_RUNNERS[phase](runner, observations)


def run_bootstrap(*, runner, observations):
    """Run the full ordered sequence through the injected runner seam; fail
    closed at the first non-OK phase with a typed result and no partial
    success claim. Every authority flag stays False."""
    completed = []
    for phase in PHASES:
        result = run_phase(phase, runner=runner, observations=observations,
                           completed=tuple(completed))
        if result["outcome"] != "OK":
            result["failed_phase"] = phase
            result["phases_completed"] = tuple(completed)
            result["fixture_only"] = FIXTURE_ONLY
            result["host_qualification"] = HOST_QUALIFICATION
            return result
        completed.append(phase)
    result = _result("OK", "bootstrap_sequence_composed",
                     failed_phase=None, phases_completed=PHASES)
    result["handoff"] = _handoff()["handoff"]
    result["fixture_only"] = FIXTURE_ONLY
    result["host_qualification"] = HOST_QUALIFICATION
    return result


__all__ = [
    "ADAPTER", "CANDIDATE_CUSTODY", "CANDIDATE_DEB", "CANDIDATE_REPLAY_STATUS",
    "CONTRACT", "FLAGS", "FIXTURE_ONLY", "HEALTH_PATH", "HOST_QUALIFICATION",
    "INVOCATION", "LOOPBACK_HOST", "MANAGEMENT_PORT", "PHASES", "PLAN",
    "PROFILE", "TARGET_FORM", "bootstrap_contract", "bootstrap_contract_for",
    "candidate_provenance", "native_unit_assets", "run_bootstrap", "run_phase",
]
