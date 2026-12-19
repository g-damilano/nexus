"""LOCAL-DOCKER ordinary-install bootstrap entry — fixture-verified seam only.

Closes the repo-local install-stage composition gap (obligations map 2026-12-09
§3 item (b) "ordinary_install_procedure_composition") for the LOCAL-DOCKER
route named by the 2026-12-06 author delta (DEPLOYMENT-SPECIFICATION.md §0:
"one simple local installation script"): a single ordered entry that composes
the already-landed compose artifacts (docker/management.Dockerfile,
docker/compose.management.yaml) into preflight -> build/pull -> compose up ->
health/readiness wait -> first-access handoff.

Consumes, never duplicates:
- the frozen lifecycle contract nexus.deployment-lifecycle/1
  (scripts/management_deployment_lifecycle.lifecycle_contract) for the
  profile/invocation resolution and the OK/CONFLICT/UNKNOWN/BLOCKED taxonomy;
- the canonical compose publish parser
  (scripts/management_legacy_path_separation.parse_compose_service) for the
  loopback-only publish declaration; the landed compose file declares the
  host port via ``${NEXUS_MANAGEMENT_PORT:-8765}`` to container port 8766 —
  this module binds that declaration, it never re-declares or edits it.

Thin subprocess seam: every docker interaction is a fixed PLAN command passed
to an injected ``runner`` callable (command tuple -> dict with returncode/
stdout/stderr). Tests replace the runner with a recording fake; no docker
engine is ever contacted here. The real subprocess runner is not constructed
by this module: ``docker_executed`` and ``live_operation_authorized`` are
hardcoded False in every result, matching the established authority-flag
shape of scripts/management_deployment_native_transaction.py and
scripts/management_legacy_path_separation.py.

Hard boundaries: no credential/key literal is read, sourced, echoed or
packaged (the fixed credential key material in historical expert files is
never referenced by value; NEXUS_CREDENTIAL_KEY appears, if at all, only as a
named placeholder concept); the legacy expert paths (scripts/start_docker.sh,
docker/run-runtime.sh) are never invoked and the preflight guard blocks any
fixture claim that they were touched; the no-login profile is never enabled
or simulated (ND-01 target, not a switch); routing is never started; no
password is created; no credential is reset or displayed. The handoff prints
the loopback URL and points at the existing protected first-access behavior
(src/nexus/management/bootstrap.py) only.

All execution qualification stays PENDING AUTHORIZATION: image-level docker
build/run, live deployment, no-login enablement and the G06/G08/G09/G14 gates
remain held. This module is source+fixture evidence only.
"""
from __future__ import annotations

import re

from scripts.management_deployment_lifecycle import lifecycle_contract
from scripts.management_legacy_path_separation import parse_compose_service


CONTRACT = "nexus.local-docker-bootstrap/1"

PROFILE = "LOCAL-DOCKER"
INVOCATION = "local"
ADAPTER = "local_docker"

# Ordered fixture-verifiable phases (fixed vocabulary; never caller-supplied).
PHASES = ("preflight", "build_or_pull", "compose_up", "health_wait", "handoff")

LOOPBACK_HOST = "127.0.0.1"
CONTAINER_PORT = 8766
DEFAULT_HOST_PORT = 8765

COMPOSE_FILE = "docker/compose.management.yaml"
DOCKERFILE = "docker/management.Dockerfile"

# Authority flags: every result carries each flag, always False. No result may
# claim docker execution, deployment, image-gate qualification, live
# operation, no-login enablement, routing start or credential handling.
FLAGS = (
    "docker_executed",
    "deployment_authorized",
    "image_gate_qualified",
    "live_operation_authorized",
    "no_login_enabled",
    "routing_started",
    "credentials_created",
    "credentials_displayed",
)

FIXTURE_ONLY = True
HOST_QUALIFICATION = "PENDING_AUTHORIZATION"

# The fixed command vocabulary. Legacy expert scripts and credential-bearing
# commands never appear here; the runner only ever receives PLAN commands.
PLAN = (
    ("docker", "version", "--format", "{{.Server.Version}}"),
    ("docker", "compose", "version"),
    ("docker", "compose", "-f", COMPOSE_FILE, "build"),
    ("docker", "compose", "-f", COMPOSE_FILE, "up", "-d"),
    ("docker", "compose", "-f", COMPOSE_FILE, "ps"),
)

# Observation fields every preflight consumes; all must be bool.
_OBSERVATION_FIELDS = (
    "docker_engine_present",
    "compose_version_ok",
    "host_port_free",
    "legacy_expert_paths_touched",
    "image_available",
    "build_ok",
    "up_ok",
    "container_running",
    "health_probe_ok",
)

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

_PORT_PATTERN = re.compile(
    r"^(?:(?P<ip>[0-9A-Fa-f.]+):)?"
    r"(?P<host>\$\{[A-Za-z_][A-Za-z0-9_]*:-\d+\}|\d+)"
    r":(?P<container>\d+)$"
)
_DEFAULT_PATTERN = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*:-?(?P<default>\d+)\}$")


def _flags() -> dict:
    return {flag: False for flag in FLAGS}


def _fail(code: str) -> dict:
    return {"contract": CONTRACT, "outcome": "BLOCKED", "code": code, **_flags()}


def _result(outcome: str, code: str, **extra) -> dict:
    return {"contract": CONTRACT, "outcome": outcome, "code": code, **_flags(),
            **extra}


def bootstrap_contract() -> dict:
    """Declare the bootstrap obligation for the resolved LOCAL-DOCKER/local
    pair only, consuming the frozen lifecycle contract. Never authorizes a
    host; never claims qualification."""
    resolved = lifecycle_contract(PROFILE, INVOCATION)
    if resolved["outcome"] != "CONTRACT_ONLY":
        return _fail("unsupported_profile_or_invocation")
    result = _result("CONTRACT_ONLY", "explicit_profile_resolved")
    result.update(
        lifecycle_contract=resolved["contract"],
        profile=PROFILE,
        invocation=INVOCATION,
        adapter=resolved["adapter"],
        phases=PHASES,
        compose_file=COMPOSE_FILE,
        dockerfile=DOCKERFILE,
        fixture_only=FIXTURE_ONLY,
        host_qualification=HOST_QUALIFICATION,
    )
    return result


def compose_publish_declaration(compose_text):
    """Parse the landed compose publish declaration via the canonical frozen
    parser (no duplication). Returns a fixed-vocabulary declaration dict, or
    None when the text is malformed or the nexus-management service block is
    absent. Never edits or re-declares the compose file."""
    service = parse_compose_service(compose_text)
    if service is None or not service["ports"]:
        return None
    ports = []
    for raw in service["ports"]:
        match = _PORT_PATTERN.match(raw.strip())
        if match is None:
            return None
        host = match.group("host")
        default = _DEFAULT_PATTERN.match(host)
        ports.append({
            "host_ip": match.group("ip"),
            "host_port": default.group("default") if default else host,
            "container_port": match.group("container"),
        })
    first = ports[0]
    return {
        "loopback_only": all(p["host_ip"] == LOOPBACK_HOST for p in ports),
        "host_ip": first["host_ip"],
        "host_port": first["host_port"],
        "container_port": first["container_port"],
    }


def _validate_observations(observations):
    if not isinstance(observations, dict):
        return False
    return all(isinstance(observations.get(field), bool)
               for field in _OBSERVATION_FIELDS)


def _preflight(runner, observations, compose_text):
    """Ordered preflight: compose declaration first (no engine contact when
    the file is absent), then engine probe, then port/legacy guards."""
    if compose_text is None:
        return _result("BLOCKED", "compose_file_absent", phase="preflight")
    if not _validate_observations(observations):
        return _result("UNKNOWN", "insufficient_observation", phase="preflight")
    declaration = compose_publish_declaration(compose_text)
    if declaration is None:
        return _result("BLOCKED", "compose_file_unparsable", phase="preflight")
    if not declaration["loopback_only"]:
        return _result("CONFLICT", "host_publish_not_loopback_only",
                       phase="preflight")
    if observations["docker_engine_present"] is not True:
        return _result("BLOCKED", "docker_engine_absent", phase="preflight")
    probe = runner(PLAN[0])
    if not isinstance(probe, dict) or probe.get("returncode") != 0:
        return _result("BLOCKED", "docker_engine_absent", phase="preflight")
    compose_probe = runner(PLAN[1])
    if not isinstance(compose_probe, dict) or compose_probe.get("returncode") != 0:
        return _result("BLOCKED", "compose_cli_unavailable", phase="preflight")
    if observations["legacy_expert_paths_touched"] is True:
        return _result("BLOCKED", "legacy_path_guard_violation", phase="preflight")
    if observations["host_port_free"] is not True:
        return _result("CONFLICT", "management_host_port_occupied",
                       phase="preflight")
    return _result("OK", "preflight_passed", phase="preflight",
                   publish=declaration)


def _build_or_pull(runner, observations, compose_text=None):
    if observations["image_available"] is True:
        return _result("OK", "image_already_available", phase="build_or_pull")
    outcome = runner(PLAN[2])
    if not isinstance(outcome, dict) or outcome.get("returncode") != 0:
        return _result("CONFLICT", "image_build_failed", phase="build_or_pull")
    return _result("OK", "image_build_succeeded", phase="build_or_pull")


def _compose_up(runner, observations, compose_text=None):
    outcome = runner(PLAN[3])
    if not isinstance(outcome, dict) or outcome.get("returncode") != 0:
        return _result("CONFLICT", "compose_up_failed", phase="compose_up")
    return _result("OK", "compose_up_succeeded", phase="compose_up")


def _health_wait(runner, observations, compose_text=None):
    probe = runner(PLAN[4])
    if not isinstance(probe, dict) or probe.get("returncode") != 0:
        return _result("UNKNOWN", "health_readiness_not_observed",
                       phase="health_wait")
    if observations["container_running"] is not True:
        return _result("UNKNOWN", "container_not_observed_running",
                       phase="health_wait")
    if observations["health_probe_ok"] is not True:
        return _result("UNKNOWN", "health_readiness_not_observed",
                       phase="health_wait")
    return _result("OK", "health_readiness_observed", phase="health_wait")


def _handoff(declaration):
    host_port = declaration["host_port"] if declaration else str(DEFAULT_HOST_PORT)
    return _result(
        "OK", "bootstrap_handoff_declared", phase="handoff",
        handoff={
            "url": f"http://{LOOPBACK_HOST}:{host_port}/",
            "loopback_only": True,
            "first_access_note": _FIRST_ACCESS_NOTE,
            "credentials_created": False,
            "credentials_displayed": False,
            "passwords_created": False,
        },
    )


_PHASE_RUNNERS = {
    "preflight": _preflight,
    "build_or_pull": _build_or_pull,
    "compose_up": _compose_up,
    "health_wait": _health_wait,
}


def run_phase(phase, *, runner, observations, compose_text, completed=()):
    """Run one named phase, refusing any phase-order violation: a phase may
    only run after every earlier phase completed OK. Never partial-success."""
    if not isinstance(phase, str) or phase not in PHASES:
        return _fail("invalid_bootstrap_phase")
    index = PHASES.index(phase)
    if any(prior not in completed for prior in PHASES[:index]):
        return _fail("phase_order_violation")
    if phase == "handoff":
        return _handoff(compose_publish_declaration(compose_text)
                        if compose_text is not None else None)
    return _PHASE_RUNNERS[phase](runner, observations, compose_text)


def run_bootstrap(*, runner, observations, compose_text):
    """Run the full ordered sequence through the injected runner seam; fail
    closed at the first non-OK phase with a typed result and no partial
    success claim. Every authority flag stays False."""
    completed = []
    for phase in PHASES:
        result = run_phase(phase, runner=runner, observations=observations,
                           compose_text=compose_text, completed=tuple(completed))
        if result["outcome"] != "OK":
            result["failed_phase"] = phase
            result["phases_completed"] = tuple(completed)
            result["fixture_only"] = FIXTURE_ONLY
            result["host_qualification"] = HOST_QUALIFICATION
            return result
        completed.append(phase)
    declaration = compose_publish_declaration(compose_text)
    handoff = _handoff(declaration)["handoff"]
    result = _result("OK", "bootstrap_sequence_composed",
                     failed_phase=None, phases_completed=PHASES)
    result["handoff"] = handoff
    result["fixture_only"] = FIXTURE_ONLY
    result["host_qualification"] = HOST_QUALIFICATION
    return result


__all__ = [
    "ADAPTER", "COMPOSE_FILE", "CONTAINER_PORT", "CONTRACT",
    "DEFAULT_HOST_PORT", "DOCKERFILE", "FLAGS", "FIXTURE_ONLY",
    "HOST_QUALIFICATION", "INVOCATION", "LOOPBACK_HOST", "PHASES", "PLAN",
    "PROFILE", "bootstrap_contract", "compose_publish_declaration",
    "run_bootstrap", "run_phase",
]