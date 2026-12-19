"""Frozen oracle: DIRECT-SERVER composition seam (2026-12-19).

Oracle-first unit: this file pins the behavior of
scripts/direct_server_bootstrap.py before the module exists, per the
2026-12-06 author delta (DEPLOYMENT-SPECIFICATION.md §0: DIRECT-SERVER route
= native Debian package via ``sudo apt install ./nexus-server_<ver>_all.deb``
on Debian 12 amd64 + systemd; readiness = service active + loopback listener +
``/health``; docs/web-control-centre/direct-server-command-v1.md) and the
obligations-map install-stage composition gap mirrored from the LOCAL-DOCKER
bootstrap entry (tests/test_local_docker_bootstrap.py): a single
fixture-verifiable entry that composes the documented direct-server command
shape into an ordered preflight -> deb_probe -> install_probe ->
service_probe -> first-access-handoff sequence.

Style follows tests/test_local_docker_bootstrap.py and
tests/test_management_deployment_lifecycle.py: in-process only via
scripts/safe_pytest.py (subprocess/os.system/socket events blocked), every
planned host interaction goes through an injected runner seam that tests
replace with a recording fake, fail-closed outcomes
(OK/CONFLICT/UNKNOWN/BLOCKED per the frozen nexus.deployment-lifecycle/1
taxonomy), authority flags hardcoded False. The module NEVER constructs a real
subprocess; unexpected runner commands are test errors. No apt, dpkg,
systemd, host, network or Docker access is attempted or qualified here; the
candidate .deb is a HELD artifact and this seam makes no installation,
release or publication claim. The fixed credential key literal never appears
in this file or in any module output; credential references are variable names
only.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

from scripts.direct_server_bootstrap import (  # noqa: E402
    ADAPTER,
    CANDIDATE_DEB,
    CONTRACT,
    FLAGS,
    FIXTURE_ONLY,
    HEALTH_PATH,
    HOST_QUALIFICATION,
    INVOCATION,
    LOOPBACK_HOST,
    MANAGEMENT_PORT,
    PHASES,
    PLAN,
    PROFILE,
    TARGET_FORM,
    bootstrap_contract,
    candidate_provenance,
    run_bootstrap,
    run_phase,
)
from scripts.management_bootstrap_native_producer import (  # noqa: E402
    CONTRACT as PRODUCER_CONTRACT,
    MISSING_PIECES,
    producer_contract,
)
from scripts.management_deployment_lifecycle import (  # noqa: E402
    CONTRACT as LIFECYCLE_CONTRACT,
)
from scripts.management_deployment_native_transaction import (  # noqa: E402
    CONTRACT as NATIVE_CONTRACT,
)


# --- Synthetic fixtures (no real credential material anywhere) ---------------

NATIVE_OBSERVATIONS = {
    "target_form": "native_systemd_host",
    "systemd_manager_present": True,
}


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
            raise AssertionError(f"unexpected direct-server command: {key!r}")
        return self._results[key]


def ok(stdout=""):
    return {"returncode": 0, "stdout": stdout, "stderr": ""}


def fail(stderr="failure"):
    return {"returncode": 1, "stdout": "", "stderr": stderr}


def observations(**overrides):
    base = {
        "target_form": "native_systemd_host",
        "systemd_manager_present": True,
        "apt_available": True,
        "candidate_deb_present": True,
        "legacy_paths_referenced": False,
        "bind_intent_loopback": True,
        "unit_collisions_absent": True,
        "service_active": True,
        "listener_loopback": True,
        "health_ok": True,
    }
    base.update(overrides)
    return base


def runner_with_all_ok():
    return FakeRunner({
        ("sudo", "apt", "--version"): ok("apt 2.6.1 (amd64)"),
        ("systemctl", "is-system-running"): ok("running"),
        ("sudo", "apt", "install", "-y", "./" + CANDIDATE_DEB): ok(),
        ("systemctl", "is-active", "nexus-management"): ok("active"),
        ("curl", "--fail", "--silent", "--max-time", "5",
         "http://127.0.0.1:8765/health"): ok("ok"),
    })


def read_only_flags(result):
    for flag in FLAGS:
        assert result[flag] is False, f"{flag} must never be True"


# --- Contract identity and vocabulary -----------------------------------------


def test_contract_identity_and_vocabulary() -> None:
    assert CONTRACT == "nexus.direct-server-bootstrap/1"
    assert PROFILE == "DIRECT-SERVER"
    assert INVOCATION == "direct"
    assert ADAPTER == "native_systemd"
    assert PHASES == ("preflight", "deb_probe", "install_probe",
                      "service_probe", "handoff")
    assert LOOPBACK_HOST == "127.0.0.1"
    assert MANAGEMENT_PORT == 8765
    assert HEALTH_PATH == "/health"
    assert TARGET_FORM == "native_systemd_host"
    assert FIXTURE_ONLY is True
    assert HOST_QUALIFICATION == "PENDING_AUTHORIZATION"
    assert set(FLAGS) == {
        "apt_executed", "systemd_invoked", "deployment_authorized",
        "native_host_qualified", "no_login_enabled", "routing_started",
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
    assert result["target_form"] == TARGET_FORM
    assert result["phases"] == PHASES
    assert result["fixture_only"] is True
    assert result["host_qualification"] == HOST_QUALIFICATION
    read_only_flags(result)


def test_bootstrap_contract_rejects_unsupported_invocation() -> None:
    """Negative control: unsupported invocation is BLOCKED, never resolved."""
    from scripts.direct_server_bootstrap import bootstrap_contract_for
    result = bootstrap_contract_for(PROFILE, "container")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    read_only_flags(result)
    result = bootstrap_contract_for("LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    read_only_flags(result)


def test_authority_flags_are_always_false_in_every_result() -> None:
    """No result may claim apt execution, systemd invocation, deployment,
    native-host qualification, no-login enablement, routing or credential
    handling authority — in any outcome class, including failures."""
    results = [
        bootstrap_contract(),
        run_bootstrap(runner=runner_with_all_ok(),
                      observations=observations()),
        run_bootstrap(runner=FakeRunner(), observations=None),
        run_bootstrap(runner=runner_with_all_ok(),
                      observations=observations(systemd_manager_present=False)),
        run_bootstrap(runner=runner_with_all_ok(),
                      observations=observations(target_form="container")),
        run_bootstrap(runner=runner_with_all_ok(),
                      observations=observations(bind_intent_loopback=False)),
        run_bootstrap(runner=runner_with_all_ok(),
                      observations=observations(legacy_paths_referenced=True)),
        run_phase("preflight", runner=runner_with_all_ok(),
                  observations=observations()),
    ]
    for result in results:
        read_only_flags(result)


def test_plan_pins_exact_planned_commands_without_authority_verbs() -> None:
    """The fixed plan is the only command vocabulary, in the documented
    direct-server command shape. Planned probes never enable, start, restart,
    disable or remove anything; legacy expert paths never appear; no command
    carries credential material; the candidate .deb filename is the pinned
    held artifact, never a release URL."""
    assert PLAN == (
        ("sudo", "apt", "--version"),
        ("systemctl", "is-system-running"),
        ("sudo", "apt", "install", "-y", "./" + CANDIDATE_DEB),
        ("systemctl", "is-active", "nexus-management"),
        ("curl", "--fail", "--silent", "--max-time", "5",
         "http://127.0.0.1:8765/health"),
    )
    for command in PLAN:
        joined = " ".join(command)
        assert "start_docker.sh" not in joined
        assert "run-runtime.sh" not in joined
        assert "nexus/" not in joined
        assert "CREDENTIAL" not in joined.upper()
        assert "http://" not in joined or "127.0.0.1" in joined
    verbs = [verb for command in PLAN for verb in command[1:]]
    assert "enable" not in verbs
    assert "start" not in verbs
    assert "restart" not in verbs
    assert "disable" not in verbs
    assert "remove" not in verbs
    assert "purge" not in verbs


def test_candidate_deb_is_the_pinned_held_artifact_constant() -> None:
    assert CANDIDATE_DEB == "nexus-server_0.1.0+candidate.0a57c6885660_all.deb"
    provenance = candidate_provenance()
    assert provenance["artifact_status"] == "HELD_NOT_SUPPORTED"
    assert provenance["release_published"] is False
    assert provenance["deployment_authorized"] is False
    read_only_flags(provenance)


# --- Consumed producer seams (never re-declared) ------------------------------


def test_bootstrap_contract_consumes_native_producer_contract() -> None:
    result = bootstrap_contract()
    assert result["producer_contract"] == PRODUCER_CONTRACT
    assert result["native_transaction_contract"] == NATIVE_CONTRACT
    assert result["access_handoff_gap"] == "OPEN"
    assert result["missing_pieces"] == MISSING_PIECES
    assert result["access_handoff_gap_closed"] is False
    # The producer seam itself is consumable and unchanged by this slice.
    declared = producer_contract()
    assert declared["outcome"] == "CONTRACT_ONLY"
    assert declared["target_form"] == TARGET_FORM


# --- Negative control (a): container target_form -> BLOCKED -------------------


def test_container_target_form_is_blocked_not_substituted() -> None:
    """A Docker replay does not qualify a native host target; the consumed
    ND-06 native transaction seam rejects it and this seam never substitutes."""
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner,
                           observations=observations(target_form="container"))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "container_target_not_native"
    assert result["failed_phase"] == "preflight"
    # The native gate refuses before any planned command is issued.
    assert runner.calls == []
    read_only_flags(result)


def test_unconfirmed_native_target_is_blocked() -> None:
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner,
                           observations=observations(target_form="unknown"))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "native_target_unconfirmed"
    assert result["failed_phase"] == "preflight"
    assert runner.calls == []
    read_only_flags(result)


def test_absent_systemd_manager_is_blocked() -> None:
    runner = runner_with_all_ok()
    result = run_bootstrap(
        runner=runner, observations=observations(systemd_manager_present=False))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "systemd_manager_absent"
    assert result["failed_phase"] == "preflight"
    assert runner.calls == []
    read_only_flags(result)


# --- Negative control (b): non-loopback bind intent -> CONFLICT ---------------


def test_non_loopback_bind_intent_is_conflict_not_success() -> None:
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner,
                           observations=observations(bind_intent_loopback=False))
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "bind_intent_not_loopback"
    assert result["failed_phase"] == "preflight"
    assert runner.calls == []
    read_only_flags(result)


def test_legacy_path_reference_is_blocked() -> None:
    """References to the nexus/ root mirror, docker/run-runtime.sh or
    scripts/start_docker.sh are a guard violation, never a pass."""
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner,
                           observations=observations(legacy_paths_referenced=True))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "legacy_path_guard_violation"
    assert result["failed_phase"] == "preflight"
    assert runner.calls == []
    read_only_flags(result)


def test_unit_collisions_are_conflict_not_success() -> None:
    result = run_bootstrap(runner=runner_with_all_ok(),
                           observations=observations(unit_collisions_absent=False))
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "unit_collisions_present"
    assert result["failed_phase"] == "preflight"


def test_missing_observation_field_is_unknown_fail_closed() -> None:
    partial = observations()
    del partial["bind_intent_loopback"]
    result = run_bootstrap(runner=runner_with_all_ok(), observations=partial)
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_observation"
    assert result["failed_phase"] == "preflight"


def test_invalid_observations_are_blocked_fail_closed() -> None:
    result = run_bootstrap(runner=runner_with_all_ok(), observations=None)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_observation"
    assert result["failed_phase"] == "preflight"


# --- Negative control (c): phase-order violation -> refused ------------------


def test_phase_order_violation_install_before_preflight_pass_is_refused() -> None:
    runner = runner_with_all_ok()
    # Attempt to run install_probe with no completed phases: refused, no command.
    result = run_phase("install_probe", runner=runner,
                       observations=observations(), completed=())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "phase_order_violation"
    assert runner.calls == []
    read_only_flags(result)


def test_phase_order_handoff_before_service_probe_is_refused() -> None:
    runner = runner_with_all_ok()
    result = run_phase("handoff", runner=runner, observations=observations(),
                       completed=("preflight", "deb_probe", "install_probe"))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "phase_order_violation"
    assert runner.calls == []


def test_phase_order_sequential_completion_is_allowed() -> None:
    runner = runner_with_all_ok()
    result = run_phase("deb_probe", runner=runner, observations=observations(),
                       completed=("preflight",))
    assert result["outcome"] == "OK"
    assert result["phase"] == "deb_probe"
    assert runner.calls == []  # deb_probe consumes observation only


def test_run_phase_rejects_unknown_phase_name() -> None:
    result = run_phase("rm_rf", runner=runner_with_all_ok(),
                       observations=observations(), completed=PHASES)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_bootstrap_phase"


# --- deb_probe and install_probe failure classes ------------------------------


def test_absent_candidate_deb_is_blocked_without_install_probe() -> None:
    runner = FakeRunner({
        ("sudo", "apt", "--version"): ok("apt 2.6.1 (amd64)"),
        ("systemctl", "is-system-running"): ok("running"),
    })
    result = run_bootstrap(runner=runner,
                           observations=observations(candidate_deb_present=False))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "candidate_deb_absent"
    assert result["failed_phase"] == "deb_probe"
    # The held candidate was never "present": no install probe command runs.
    assert ("sudo", "apt", "install", "-y", "./" + CANDIDATE_DEB) not in runner.calls
    read_only_flags(result)


def test_install_probe_failure_is_conflict_without_service_or_handoff() -> None:
    runner = FakeRunner({
        ("sudo", "apt", "--version"): ok("apt 2.6.1 (amd64)"),
        ("systemctl", "is-system-running"): ok("running"),
        ("sudo", "apt", "install", "-y", "./" + CANDIDATE_DEB):
            fail("dpkg returned an error"),
    })
    result = run_bootstrap(runner=runner, observations=observations())
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "candidate_install_probe_failed"
    assert result["failed_phase"] == "install_probe"
    assert ("systemctl", "is-active", "nexus-management") not in runner.calls
    assert "handoff" not in result.get("phases_completed", ())


def test_apt_availability_observation_absent_is_blocked_before_probes() -> None:
    runner = FakeRunner()
    result = run_bootstrap(runner=runner,
                           observations=observations(apt_available=False))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "apt_unavailable"
    assert result["failed_phase"] == "preflight"
    assert runner.calls == []


def test_apt_probe_command_failure_is_blocked() -> None:
    runner = FakeRunner({
        ("sudo", "apt", "--version"): fail("apt not found"),
    })
    result = run_bootstrap(runner=runner, observations=observations())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "apt_probe_failed"
    assert result["failed_phase"] == "preflight"


def test_systemd_probe_command_failure_is_blocked() -> None:
    runner = FakeRunner({
        ("sudo", "apt", "--version"): ok("apt 2.6.1 (amd64)"),
        ("systemctl", "is-system-running"): fail("Failed to connect to bus"),
    })
    result = run_bootstrap(runner=runner, observations=observations())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "systemd_probe_failed"
    assert result["failed_phase"] == "preflight"


# --- service_probe failure classes --------------------------------------------


def test_service_not_active_is_unknown_not_success() -> None:
    runner = FakeRunner({
        ("sudo", "apt", "--version"): ok("apt 2.6.1 (amd64)"),
        ("systemctl", "is-system-running"): ok("running"),
        ("sudo", "apt", "install", "-y", "./" + CANDIDATE_DEB): ok(),
        ("systemctl", "is-active", "nexus-management"): fail("inactive"),
    })
    result = run_bootstrap(runner=runner, observations=observations())
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "service_active_not_observed"
    assert result["failed_phase"] == "service_probe"
    assert ("curl", "--fail", "--silent", "--max-time", "5",
            "http://127.0.0.1:8765/health") not in runner.calls


def test_non_loopback_listener_is_conflict_not_success() -> None:
    """Readiness requires the OWNED loopback listener; an unrelated public
    bind can never establish readiness (direct-server command-v1 clause)."""
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner,
                           observations=observations(listener_loopback=False))
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "listener_not_loopback"
    assert result["failed_phase"] == "service_probe"


def test_health_probe_failure_is_unknown_not_success() -> None:
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner, observations=observations(health_ok=False))
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "health_readiness_not_observed"
    assert result["failed_phase"] == "service_probe"


# --- First-access handoff ------------------------------------------------------


def test_full_fixture_passes_with_loopback_handoff_and_open_gap() -> None:
    runner = runner_with_all_ok()
    result = run_bootstrap(runner=runner, observations=observations())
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
    assert handoff["access_handoff_gap"] == "OPEN"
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
                           observations=observations())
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
    source = (REPO_ROOT / "scripts" / "direct_server_bootstrap.py").read_text(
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
    first = run_bootstrap(runner=runner_with_all_ok(),
                          observations=observations())
    second = run_bootstrap(runner=runner_with_all_ok(),
                           observations=observations())
    assert first == second
