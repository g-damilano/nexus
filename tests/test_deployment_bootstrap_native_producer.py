"""Frozen oracle: deployment bootstrap native producer (lane L39, slice R4,
ledger remaining-slice-ledger-20261209.md §3/§5 item R4).

Counterexamples only. Fixture data in, sanitized pure-source declarations out.
No filesystem, process, network, systemd, Docker or host access anywhere; the
producer emits text and ordered plans that a consumer MAY later use, and this
oracle never exercises any consumer. Consumer HOLD (actual install on a host)
remains; nothing here qualifies a host or closes a map gap.
"""
import json

import pytest

from scripts.management_bootstrap_native_producer import (
    CONTRACT, FLAGS, HOST_QUALIFICATION, PRODUCED_PATHS, PROBE_ENABLED,
    RELEASE_TOKEN, STATE_MANIFEST, UNINSTALL_STEPS, UNITS,
    evaluate_rollback, evaluate_uninstall, generate_unit_assets,
    project_access_handoff, producer_contract,
)

RELEASE = "r20261210-01"


def native(**overrides):
    base = {"target_form": "native_systemd_host"}
    base.update(overrides)
    return base


def read_only_flags(result):
    for field in FLAGS:
        assert result[field] is False


def serialized(result):
    return json.dumps(result, sort_keys=True, default=str)


# ---------------------------------------------------------------------------
# Contract declaration
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("invocation", ["direct", "ssh"])
def test_producer_contract_declares_native_surface_without_authority(
        invocation):
    result = producer_contract(invocation=invocation)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "CONTRACT_ONLY"
    assert result["profile"] == "DIRECT-SERVER"
    assert result["invocation"] == invocation
    assert result["adapter"] == "native_systemd"
    assert result["target_form"] == "native_systemd_host"
    # The consumer HOLD stays declared, not implied.
    assert result["host_qualification"] == HOST_QUALIFICATION
    assert result["fixture_only"] is True
    assert tuple(result["units"]) == UNITS
    # Probe helper stays disabled by default; the producer never enables it.
    assert result["probe_enabled"] is PROBE_ENABLED
    assert PROBE_ENABLED is False
    read_only_flags(result)


def test_producer_contract_blocks_unsupported_profile_invocation():
    result = producer_contract(profile="LOCAL-DOCKER", invocation="ssh")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    read_only_flags(result)


# ---------------------------------------------------------------------------
# Systemd unit / state generation (pure source, no writes)
# ---------------------------------------------------------------------------

def test_generate_unit_assets_emits_full_native_source_set():
    result = generate_unit_assets(RELEASE)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "OK"
    assert result["code"] == "unit_assets_generated_fixture_only"
    assert result["fixture_only"] is True
    assert result["host_qualification"] == HOST_QUALIFICATION
    assert result["probe_enabled"] is False
    assert tuple(result["produced_paths"]) == PRODUCED_PATHS
    assert set(result["assets"]) == set(PRODUCED_PATHS)
    assert set(result["asset_modes"]) == set(PRODUCED_PATHS)
    read_only_flags(result)


def test_generate_unit_assets_substitutes_release_and_keeps_hardening():
    result = generate_unit_assets(RELEASE)
    management = result["assets"]["/etc/systemd/system/nexus-management.service"]
    assert "@RELEASE@" not in management
    assert RELEASE in management
    # Directives mirrored from the committed service assets, not invented.
    assert "User=nexus-management" in management
    assert "StateDirectory=nexus-management" in management
    assert "UMask=0077" in management
    assert "NoNewPrivileges=yes" in management
    assert "ProtectSystem=strict" in management
    assert "nexus.management.bootstrap" in management
    probe = result["assets"]["/etc/systemd/system/nexus-probe.service"]
    assert RELEASE in probe
    assert "nexus.management.probe_service" in probe
    socket = result["assets"]["/etc/systemd/system/nexus-probe.socket"]
    assert "ListenStream=/run/nexus-probe/probe.sock" in socket
    sysusers = result["assets"]["/etc/sysusers.d/nexus.conf"]
    assert sysusers.strip().startswith("u nexus-management ")
    # Unit files and the sysusers fragment are world-readable config (0644).
    assert set(result["asset_modes"].values()) == {0o644}
    # State directories are owned private state (0700), never world-open.
    assert STATE_MANIFEST == (("/var/lib/nexus-management", "0700"),
                              ("/var/lib/nexus-probe", "0700"),
                              ("/var/log/nexus-probe", "0700"))


def test_generate_unit_assets_is_deterministic_and_release_bound():
    first = generate_unit_assets(RELEASE)
    second = generate_unit_assets(RELEASE)
    assert serialized(first) == serialized(second)
    other = generate_unit_assets("r20261209-02")
    assert other["outcome"] == "OK"
    assert RELEASE not in other["assets"][
        "/etc/systemd/system/nexus-management.service"]


@pytest.mark.parametrize("release", [
    "", None, 7, "../etc", "/opt/nexus", "a/b", "a\\b", ".hidden",
    "with space", "a" * 64, "..",
])
def test_generate_unit_assets_fails_closed_on_invalid_release_token(release):
    result = generate_unit_assets(release)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_release_token"
    read_only_flags(result)
    assert "assets" not in result


def test_generate_unit_assets_never_echoes_arbitrary_caller_text():
    result = generate_unit_assets("x" * 200)
    assert result["outcome"] == "BLOCKED"
    assert "x" * 200 not in serialized(result)


# ---------------------------------------------------------------------------
# Uninstall transaction logic (clean reversal, no partial state)
# ---------------------------------------------------------------------------

def test_uninstall_produces_ordered_full_reversal_preserving_state():
    result = evaluate_uninstall(native(
        installed_units=list(UNITS), active_units=list(UNITS),
        state_owned=True))
    assert result["outcome"] == "OK"
    assert result["code"] == "uninstall_plan_clean_reversal"
    assert tuple(result["steps"]) == UNINSTALL_STEPS
    # Clean reversal: state is preserved by default, never silently deleted.
    assert result["state_preserved"] is True
    assert result["partial_state"] is False
    assert result["fixture_only"] is True
    assert result["host_qualification"] == HOST_QUALIFICATION
    read_only_flags(result)


def test_uninstall_with_nothing_installed_is_a_clean_no_op():
    result = evaluate_uninstall(native(
        installed_units=[], active_units=[], state_owned=True))
    assert result["outcome"] == "OK"
    assert result["code"] == "uninstall_nothing_to_reverse"
    assert tuple(result["steps"]) == ()
    assert result["state_preserved"] is True
    read_only_flags(result)


def test_uninstall_blocks_container_target():
    result = evaluate_uninstall(native(target_form="container",
                                       installed_units=[], active_units=[],
                                       state_owned=True))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "container_target_not_native"
    read_only_flags(result)


def test_uninstall_blocks_unconfirmed_native_target():
    result = evaluate_uninstall(native(target_form=None, installed_units=[],
                                       active_units=[], state_owned=True))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "native_target_unconfirmed"


def test_uninstall_blocks_unknown_unit_vocabulary():
    result = evaluate_uninstall(native(installed_units=["nexus-evil.service"],
                                       active_units=[], state_owned=True))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unknown_unit_name"
    # No echo of the caller's unit name.
    assert "nexus-evil.service" not in serialized(result)


def test_uninstall_blocks_active_unit_outside_installed_set():
    result = evaluate_uninstall(native(
        installed_units=["nexus-management.service"],
        active_units=["nexus-probe.service"], state_owned=True))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "active_unit_not_installed"


@pytest.mark.parametrize("overrides", [
    {"installed_units": None},
    {"active_units": None},
    {"state_owned": None},
    {"state_owned": "yes"},
    {"installed_units": "nexus-management.service"},
])
def test_uninstall_fails_closed_on_malformed_observation(overrides):
    result = evaluate_uninstall(native(**overrides))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_observation"
    read_only_flags(result)


def test_uninstall_blocks_when_state_ownership_unconfirmed():
    result = evaluate_uninstall(native(installed_units=list(UNITS),
                                       active_units=[], state_owned=False))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "state_ownership_unconfirmed"


def test_uninstall_blocks_unauthorized_state_removal():
    result = evaluate_uninstall(native(installed_units=list(UNITS),
                                       active_units=[], state_owned=True,
                                       state_removal_requested=True))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "data_removal_unauthorized"
    read_only_flags(result)


# ---------------------------------------------------------------------------
# Rollback transaction logic (no partial state)
# ---------------------------------------------------------------------------

ROLLBACK_FULL = {"previous_release_intact": True,
                 "current_release_recorded": True,
                 "state_preserved": True}


def test_rollback_is_clean_only_when_release_and_state_are_intact():
    result = evaluate_rollback(native(**ROLLBACK_FULL))
    assert result["outcome"] == "OK"
    assert result["code"] == "rollback_plan_clean"
    assert tuple(result["steps"]) == ("restore_previous_release",
                                      "restart_management",
                                      "preserve_state_directory")
    assert result["partial_state"] is False
    assert result["fixture_only"] is True
    read_only_flags(result)


def test_rollback_conflicts_when_previous_release_not_intact():
    result = evaluate_rollback(native(**{**ROLLBACK_FULL,
                                         "previous_release_intact": False}))
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "previous_release_not_intact"
    read_only_flags(result)


def test_rollback_conflicts_when_state_would_not_be_preserved():
    result = evaluate_rollback(native(**{**ROLLBACK_FULL,
                                         "state_preserved": False}))
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "state_preservation_required"
    read_only_flags(result)


def test_rollback_blocks_when_target_release_unresolved():
    result = evaluate_rollback(native(**{**ROLLBACK_FULL,
                                         "current_release_recorded": False}))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "rollback_target_unresolved"
    read_only_flags(result)


@pytest.mark.parametrize("missing", sorted(ROLLBACK_FULL))
def test_rollback_is_unknown_when_required_observation_missing(missing):
    observed = native(**ROLLBACK_FULL)
    del observed[missing]
    result = evaluate_rollback(observed)
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "rollback_observation_incomplete"
    read_only_flags(result)


def test_rollback_fails_closed_on_non_native_target():
    result = evaluate_rollback(native(target_form="container",
                                      **ROLLBACK_FULL))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "container_target_not_native"


def test_rollback_fails_closed_on_malformed_observation():
    result = evaluate_rollback(native(previous_release_intact=1,
                                      current_release_recorded=True,
                                      state_preserved=True))
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "rollback_observation_incomplete"


# ---------------------------------------------------------------------------
# Access-handoff projection (map gap (c); closure never authorized)
# ---------------------------------------------------------------------------

def test_access_handoff_projection_names_pending_items_and_open_gap():
    result = project_access_handoff(native(install_complete=True))
    assert result["outcome"] == "OK"
    assert result["code"] == "handoff_projected_pending_authorization"
    handoff = result["handoff"]
    assert handoff["endpoint"] == "loopback_pending_authorization"
    assert handoff["authentication"] == "pending_authorization"
    assert handoff["service_activation"] == "not_authorized"
    assert handoff["browser_entry"] == "pending_authorization"
    # The projection composes the handoff but the map gap stays OPEN.
    assert len(result["missing_pieces"]) == 1
    piece = result["missing_pieces"][0]
    assert piece["gap"] == "(c)"
    assert piece["name"] == "install_to_first_access_handoff_projection"
    assert piece["closed"] is False
    assert result["fixture_only"] is True
    assert result["host_qualification"] == HOST_QUALIFICATION
    read_only_flags(result)


def test_access_handoff_blocks_when_install_not_complete():
    result = project_access_handoff(native(install_complete=False))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "handoff_precondition_unmet"
    read_only_flags(result)


@pytest.mark.parametrize("install_complete", [None, "yes", 1])
def test_access_handoff_fails_closed_on_malformed_precondition(
        install_complete):
    result = project_access_handoff(native(install_complete=install_complete))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_observation"
    read_only_flags(result)


def test_access_handoff_refuses_gap_closure_claims():
    result = project_access_handoff(native(install_complete=True,
                                           gap_closed=True))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "gap_closure_unauthorized"
    read_only_flags(result)


def test_access_handoff_fails_closed_on_container_target():
    result = project_access_handoff(native(target_form="container",
                                           install_complete=True))
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "container_target_not_native"


# ---------------------------------------------------------------------------
# Cross-cutting invariants
# ---------------------------------------------------------------------------

def test_results_are_json_serializable_without_secrets():
    results = [
        producer_contract(),
        generate_unit_assets(RELEASE),
        evaluate_uninstall(native(installed_units=list(UNITS),
                                  active_units=[], state_owned=True)),
        evaluate_rollback(native(**ROLLBACK_FULL)),
        project_access_handoff(native(install_complete=True)),
        generate_unit_assets("../bad"),
    ]
    for result in results:
        json.dumps(result, sort_keys=True, default=str)
        assert "credential" not in serialized(result).lower()


def test_module_exposes_no_mutation_or_process_surface():
    import scripts.management_bootstrap_native_producer as producer
    for name in ("subprocess", "socket", "urllib", "os", "shutil",
                 "systemctl", "apt"):
        assert not hasattr(producer, name), name
    source = open(producer.__file__, encoding="utf-8").read()
    for forbidden in ("subprocess", "systemctl", "socket.connect",
                      "shutil", "os.system"):
        assert forbidden not in source, forbidden
