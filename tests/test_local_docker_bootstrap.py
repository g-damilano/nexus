"""Frozen oracle: LOCAL-DOCKER ordinary-install bootstrap entry (2026-12-19).

Oracle-first unit: this file pins the behavior of
scripts/local_docker_bootstrap.py before the module exists, per the
2026-12-06 author delta (DEPLOYMENT-SPECIFICATION.md §0: LOCAL-DOCKER route =
"one simple local installation script") and the obligations-map install-stage
gap (b) "ordinary_install_procedure_composition": a single fixture-verifiable
entry that composes the landed compose artifacts (docker/management.Dockerfile,
docker/compose.management.yaml) into an ordered preflight -> build/pull ->
compose up -> health/readiness -> first-access-handoff sequence.

Style follows tests/test_deployment_bootstrap_legacy_path_separation.py (S4
oracle) and tests/test_management_deployment_lifecycle.py: in-process only via
scripts/safe_pytest.py (subprocess/os.system/socket events blocked), every
docker interaction goes through an injected runner seam that tests replace with
a recording fake, fail-closed outcomes (OK/CONFLICT/UNKNOWN/BLOCKED per the
frozen nexus.deployment-lifecycle/1 taxonomy), authority flags hardcoded
False. No docker engine, daemon, host, VPN or network access is attempted or
qualified here; all execution qualification stays PENDING AUTHORIZATION. The
fixed credential key literal never appears in this file or in any module
output; credential references are variable names only.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

from scripts.local_docker_bootstrap import (  # noqa: E402
    ADAPTER,
    COMPOSE_FILE,
    CONTAINER_PORT,
    CONTRACT,
    DEFAULT_HOST_PORT,
    DOCKERFILE,
    FLAGS,
    FIXTURE_ONLY,
    HOST_QUALIFICATION,
    INVOCATION,
    LOOPBACK_HOST,
    PHASES,
    PLAN,
    PROFILE,
    bootstrap_contract,
    compose_publish_declaration,
    run_bootstrap,
    run_phase,
)
from scripts.management_deployment_lifecycle import (  # noqa: E402
    CONTRACT as LIFECYCLE_CONTRACT,
)


# --- Synthetic fixtures (no real credential material anywhere) ---------------

FAKE_COMPOSE = (
    "services:\n"
    "  nexus-management:\n"
    '    build:\n'
    "      context: ..\n"
    "      dockerfile: docker/management.Dockerfile\n"
    "    image: nexus-management:development\n"
    "    ports:\n"
    '      - "127.0.0.1:${NEXUS_MANAGEMENT_PORT:-8765}:8766"\n'
    '    user: "10001:10001"\n'
    "    read_only: true\n"
    "    volumes:\n"
    "      - nexus-state:/var/lib/nexus\n"
)

FAKE_DOCKERFILE = (
    "FROM python:3.12.10-slim-bookworm\n"
    'ENTRYPOINT ["nexus-management"]\n'
    'CMD ["--container-gateway"]\n'
)

# Non-loopback publish: a conflict, never a pass.
NON_LOOPBACK_COMPOSE = FAKE_COMPOSE.replace(
    '"127.0.0.1:${NEXUS_MANAGEMENT_PORT:-8765}:8766"',
    '"0.0.0.0:8765:8766"',
)


class FakeRunner:
    """Thin subprocess seam replacement: records commands, never executes.

    Results are canned per exact command tuple; any unexpected command is a
    test error (the orchestrator must not invent commands).
    """

    def __init__(self, results=None):
        self.calls = []
        self._results = dict(results or {})

    def __call__(self, command):
        self.calls.append(tuple(command))
        key = tuple(command)
        if key not in self._results:
            raise AssertionError(f"unexpected docker command: {key!r}")
        return self._results[key]


def ok(stdout=""):
    return {"returncode": 0, "stdout": stdout, "stderr": ""}


def fail(stderr="failure"):
    return {"returncode": 1, "stdout": "", "stderr": stderr}


def observations(**overrides):
    base = {
        "docker_engine_present": True,
        "compose_version_ok": True,
        "host_port_free": True,
        "legacy_expert_paths_touched": False,
        "image_available": False,
        "build_ok": True,
        "up_ok": True,
        "container_running": True,
        "health_probe_ok": True,
    }
    base.update(overrides)
    return base


def runner_with_all_ok():
    return FakeRunner({
        ("docker", "version", "--format", "{{.Server.Version}}"): ok("27.0.0"),
        ("docker", "compose", "version"): ok("Docker Compose version v2.29.0"),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "build"): ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "up", "-d"): ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "ps"): ok(),
    })


def read_only_flags(result):
    for flag in FLAGS:
        assert result[flag] is False, f"{flag} must never be True"


# --- Contract identity and vocabulary -----------------------------------------


def test_contract_identity_and_vocabulary() -> None:
    assert CONTRACT == "nexus.local-docker-bootstrap/1"
    assert PROFILE == "LOCAL-DOCKER"
    assert INVOCATION == "local"
    assert ADAPTER == "local_docker"
    assert PHASES == ("preflight", "build_or_pull", "compose_up",
                      "health_wait", "handoff")
    assert LOOPBACK_HOST == "127.0.0.1"
    assert CONTAINER_PORT == 8766
    assert DEFAULT_HOST_PORT == 8765
    assert COMPOSE_FILE == "docker/compose.management.yaml"
    assert DOCKERFILE == "docker/management.Dockerfile"
    assert FIXTURE_ONLY is True
    assert HOST_QUALIFICATION == "PENDING_AUTHORIZATION"
    assert set(FLAGS) == {
        "docker_executed", "deployment_authorized", "image_gate_qualified",
        "live_operation_authorized", "no_login_enabled", "routing_started",
        "credentials_created", "credentials_displayed",
    }


def test_bootstrap_contract_consumes_frozen_lifecycle_contract() -> None:
    result = bootstrap_contract()
    assert result["contract"] == CONTRACT
    assert result["lifecycle_contract"] == LIFECYCLE_CONTRACT
    assert result["outcome"] == "CONTRACT_ONLY"
    assert result["code"] == "explicit_profile_resolved"
    assert result["profile"] == PROFILE
    assert result["invocation"] == INVOCATION
    assert result["adapter"] == ADAPTER
    assert result["phases"] == PHASES
    assert result["fixture_only"] is True
    assert result["host_qualification"] == HOST_QUALIFICATION
    read_only_flags(result)


def test_authority_flags_are_always_false_in_every_result() -> None:
    """No result may claim docker execution, deployment, live operation,
    image-gate qualification, no-login enablement, routing or credential
    handling authority — in any outcome class."""
    results = [
        bootstrap_contract(),
        run_bootstrap(runner=runner_with_all_ok(), observations=observations(),
                      compose_text=FAKE_COMPOSE),
        run_bootstrap(runner=FakeRunner(), observations=observations(),
                      compose_text=None),
        run_bootstrap(runner=runner_with_all_ok(),
                      observations=observations(docker_engine_present=False),
                      compose_text=FAKE_COMPOSE),
        run_bootstrap(runner=runner_with_all_ok(),
                      observations=observations(host_port_free=False),
                      compose_text=FAKE_COMPOSE),
        run_phase("preflight", runner=runner_with_all_ok(),
                  observations=observations(), compose_text=FAKE_COMPOSE),
    ]
    for result in results:
        read_only_flags(result)


def test_plan_pins_exact_compose_commands_without_legacy_paths() -> None:
    """The fixed plan is the only command vocabulary; legacy expert scripts
    (scripts/start_docker.sh, docker/run-runtime.sh) never appear, and no
    command carries credential material."""
    assert PLAN == (
        ("docker", "version", "--format", "{{.Server.Version}}"),
        ("docker", "compose", "version"),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "build"),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "up", "-d"),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "ps"),
    )
    for command in PLAN:
        joined = " ".join(command)
        assert "start_docker.sh" not in joined
        assert "run-runtime.sh" not in joined
        assert "CREDENTIAL" not in joined.upper()


# --- Compose publish declaration (consumed, never duplicated) ----------------


def test_compose_publish_declaration_loopback_fixture() -> None:
    declaration = compose_publish_declaration(FAKE_COMPOSE)
    assert declaration is not None
    assert declaration["loopback_only"] is True
    assert declaration["host_ip"] == LOOPBACK_HOST
    assert declaration["host_port"] == str(DEFAULT_HOST_PORT)
    assert declaration["container_port"] == str(CONTAINER_PORT)


def test_compose_publish_declaration_non_loopback_is_flagged_not_passed() -> None:
    declaration = compose_publish_declaration(NON_LOOPBACK_COMPOSE)
    assert declaration is not None
    assert declaration["loopback_only"] is False


def test_compose_publish_declaration_malformed_is_none() -> None:
    assert compose_publish_declaration(None) is None  # type: ignore[arg-type]
    assert compose_publish_declaration("services:\n  other:\n") is None


# --- Negative control (a): missing Docker engine -> BLOCKED, never success --


def test_missing_docker_engine_is_blocked_not_success() -> None:
    runner = FakeRunner({
        ("docker", "version", "--format", "{{.Server.Version}}"): fail(
            "cannot connect to the Docker daemon"),
    })
    result = run_bootstrap(runner=runner, observations=observations(),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "docker_engine_absent"
    assert result["failed_phase"] == "preflight"
    # No later phase command may run after engine absence.
    assert runner.calls == [("docker", "version", "--format", "{{.Server.Version}}")]
    read_only_flags(result)


def test_engine_observation_absent_is_blocked_fail_closed() -> None:
    result = run_bootstrap(runner=runner_with_all_ok(),
                           observations=observations(docker_engine_present=False),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "docker_engine_absent"
    assert result["failed_phase"] == "preflight"


# --- Negative control (b): compose file absent -> typed BLOCKED -------------


def test_absent_compose_file_is_typed_blocked() -> None:
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner, observations=observations(),
                           compose_text=None)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "compose_file_absent"
    assert result["failed_phase"] == "preflight"
    # Preflight refused before build: no compose build/up command was issued.
    assert runner.calls == []
    read_only_flags(result)


def test_non_loopback_publish_is_conflict_not_success() -> None:
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner, observations=observations(),
                           compose_text=NON_LOOPBACK_COMPOSE)
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "host_publish_not_loopback_only"
    assert result["failed_phase"] == "preflight"
    assert runner.calls == []
    read_only_flags(result)


def test_occupied_host_port_is_conflict_not_success() -> None:
    result = run_bootstrap(runner=runner_with_all_ok(),
                           observations=observations(host_port_free=False),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "management_host_port_occupied"
    assert result["failed_phase"] == "preflight"


def test_legacy_expert_path_touch_is_blocked() -> None:
    result = run_bootstrap(runner=runner_with_all_ok(),
                           observations=observations(legacy_expert_paths_touched=True),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "legacy_path_guard_violation"
    assert result["failed_phase"] == "preflight"


def test_missing_observation_field_is_unknown_fail_closed() -> None:
    partial = observations()
    del partial["host_port_free"]
    result = run_bootstrap(runner=runner_with_all_ok(), observations=partial,
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_observation"
    assert result["failed_phase"] == "preflight"


# --- Negative control (c): phase-order violation -> refused ------------------


def test_phase_order_violation_up_before_preflight_pass_is_refused() -> None:
    runner = runner_with_all_ok()
    # Attempt to run compose_up with no completed phases: refused, no command.
    result = run_phase("compose_up", runner=runner, observations=observations(),
                       compose_text=FAKE_COMPOSE, completed=())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "phase_order_violation"
    assert runner.calls == []
    read_only_flags(result)


def test_phase_order_handoff_before_health_is_refused() -> None:
    runner = runner_with_all_ok()
    result = run_phase("handoff", runner=runner, observations=observations(),
                       compose_text=FAKE_COMPOSE,
                       completed=("preflight", "build_or_pull", "compose_up"))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "phase_order_violation"
    assert runner.calls == []


def test_phase_order_sequential_completion_is_allowed() -> None:
    runner = runner_with_all_ok()
    result = run_phase("build_or_pull", runner=runner, observations=observations(),
                       compose_text=FAKE_COMPOSE, completed=("preflight",))
    assert result["outcome"] == "OK"
    assert result["phase"] == "build_or_pull"
    assert ("docker", "compose", "-f",
            "docker/compose.management.yaml", "build") in runner.calls


def test_run_phase_rejects_unknown_phase_name() -> None:
    result = run_phase("rm_rf", runner=runner_with_all_ok(),
                       observations=observations(), compose_text=FAKE_COMPOSE,
                       completed=PHASES)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_bootstrap_phase"


# --- Build/pull and compose_up failure classes -------------------------------


def test_build_failure_is_conflict_without_later_phases() -> None:
    runner = FakeRunner({
        ("docker", "version", "--format", "{{.Server.Version}}"): ok("27.0.0"),
        ("docker", "compose", "version"): ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "build"):
            fail("build failed"),
    })
    result = run_bootstrap(runner=runner, observations=observations(),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "image_build_failed"
    assert result["failed_phase"] == "build_or_pull"
    assert ("docker", "compose", "-f",
            "docker/compose.management.yaml", "up", "-d") not in runner.calls


def test_existing_image_skips_build_when_declared_available() -> None:
    runner = FakeRunner({
        ("docker", "version", "--format", "{{.Server.Version}}"): ok("27.0.0"),
        ("docker", "compose", "version"): ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "up", "-d"):
            ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "ps"): ok(),
    })
    result = run_bootstrap(runner=runner,
                           observations=observations(image_available=True),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "OK"
    assert ("docker", "compose", "-f",
            "docker/compose.management.yaml", "build") not in runner.calls


def test_compose_up_failure_is_conflict_without_health_or_handoff() -> None:
    runner = FakeRunner({
        ("docker", "version", "--format", "{{.Server.Version}}"): ok("27.0.0"),
        ("docker", "compose", "version"): ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "build"):
            ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "up", "-d"):
            fail("port is already allocated"),
    })
    result = run_bootstrap(runner=runner, observations=observations(),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "compose_up_failed"
    assert result["failed_phase"] == "compose_up"
    assert ("docker", "compose", "-f",
            "docker/compose.management.yaml", "ps") not in runner.calls


def test_container_not_running_is_unknown_not_success() -> None:
    runner = FakeRunner({
        ("docker", "version", "--format", "{{.Server.Version}}"): ok("27.0.0"),
        ("docker", "compose", "version"): ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "build"):
            ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "up", "-d"):
            ok(),
        ("docker", "compose", "-f", "docker/compose.management.yaml", "ps"):
            ok(""),
    })
    result = run_bootstrap(runner=runner,
                           observations=observations(container_running=False),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "container_not_observed_running"
    assert result["failed_phase"] == "health_wait"


def test_health_probe_failure_is_unknown_not_success() -> None:
    result = run_bootstrap(runner=runner_with_all_ok(),
                           observations=observations(health_probe_ok=False),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "health_readiness_not_observed"
    assert result["failed_phase"] == "health_wait"


# --- First-access handoff ------------------------------------------------------


def test_full_fixture_passes_with_loopback_handoff_and_no_credentials() -> None:
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner, observations=observations(),
                           compose_text=FAKE_COMPOSE)
    assert result["outcome"] == "OK"
    assert result["code"] == "bootstrap_sequence_composed"
    assert result["failed_phase"] is None
    assert result["phases_completed"] == PHASES
    handoff = result["handoff"]
    assert handoff["url"] == "http://127.0.0.1:8765/"
    assert handoff["loopback_only"] is True
    assert handoff["credentials_created"] is False
    assert handoff["credentials_displayed"] is False
    assert handoff["passwords_created"] is False
    assert "bootstrap" in handoff["first_access_note"].lower()
    assert "src/nexus/management/bootstrap.py" in handoff["first_access_note"]
    # The handoff never carries token material.
    assert "token=" not in json.dumps(handoff).lower()
    read_only_flags(result)
    # Command order is exactly the plan order, no extras.
    assert runner.calls == list(PLAN)


def test_no_result_ever_echoes_observed_or_command_values_beyond_plan() -> None:
    """Sanitization: results carry the fixed plan/URL vocabulary only; no
    caller-supplied observation values and no secret-like material appear."""
    result = run_bootstrap(runner=runner_with_all_ok(),
                           observations=observations(), compose_text=FAKE_COMPOSE)
    serialized = json.dumps(result)
    # The pinned safety flag NAMES (always False) are allowed; no secret-like
    # material may appear anywhere else.
    serialized_without_flags = (
        serialized.replace('"credentials_created": false', "")
        .replace('"credentials_displayed": false', "")
    )
    assert "SYNTHETIC" not in serialized_without_flags
    assert "CREDENTIAL" not in serialized_without_flags.upper()
    assert "127.0.0.1:8765" in serialized  # the loopback URL is allowed


# --- Credential-literal scan of the module itself -----------------------------


def test_module_source_contains_no_credential_literal() -> None:
    source = (REPO_ROOT / "scripts" / "local_docker_bootstrap.py").read_text(
        encoding="utf-8")
    upper = source.upper()
    # The credential variable may be named (placeholder reference), but no
    # assignment to a literal value and no key material may appear.
    assert "NEXUS_CREDENTIAL_KEY=" not in upper
    assert "CREDENTIAL_KEY" not in upper.replace("NEXUS_CREDENTIAL_KEY", "")
    assert "nexus_config.json" not in source
    # No long hex/base64-looking literal (key shapes) anywhere in the module.
    import re
    assert re.search(r"[A-Fa-f0-9]{32,}", source) is None
    assert re.search(r"[A-Za-z0-9+/]{40,}={0,2}", source) is None


# --- Determinism ---------------------------------------------------------------


def test_bootstrap_is_deterministic_for_fixed_fixture() -> None:
    first = run_bootstrap(runner=runner_with_all_ok(), observations=observations(),
                          compose_text=FAKE_COMPOSE)
    second = run_bootstrap(runner=runner_with_all_ok(), observations=observations(),
                           compose_text=FAKE_COMPOSE)
    assert first == second