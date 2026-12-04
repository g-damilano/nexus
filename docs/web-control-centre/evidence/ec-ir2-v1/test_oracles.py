"""Tiny synthetic evaluator controls, NOT an events-core replay or model."""
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("events_core_frozen_oracles", Path(__file__).with_name("oracles.py"))
o = importlib.util.module_from_spec(spec)
spec.loader.exec_module(o)


def facts(case_id):
    return {key: True for key in o.CASES[case_id]["facts"]}


def test_complete_semantic_fact_set_positive():
    assert o.qualify({case: facts(case) for case in o.CASES}) is True


def test_false_critical_fact_strictly_rejected():
    row = facts("E02")
    row["all_event_routes_unauthorized_401"] = False
    assert o.assess("E02", row) is False


def test_truthy_nonbool_NOT_RUN_and_missing_rejected():
    for value in (1, "PASS", "NOT_RUN", None):
        row = facts("E04")
        row["bad_CSRF_403_before_body_use"] = value
        with pytest.raises(ValueError):
            o.assess("E04", row)
    with pytest.raises(ValueError):
        o.assess("E01", {"status": True, "metadata": True})
    with pytest.raises(ValueError):
        o.qualify({})


def test_actual_secret_canary_detected_even_in_otherwise_successful_export():
    marker = b"SYNTHETIC-SECRET-CANARY-NOT-A-CREDENTIAL"
    assert o.no_canaries(b'{"success":true,"raw":"' + marker + b'"}', [marker]) is False
    assert o.no_canaries(b'{"fixed":"management event"}', [marker]) is True


def test_high_limit_bypass_cannot_pass_other_metadata():
    row = facts("E07")
    row["overlimit_and_wrong_types_rejected"] = False
    assert o.assess("E07", row) is False


def test_raw_alias_and_unknown_filter_cannot_pass():
    row = facts("E12")
    row["unconfigured_alias_never_exported"] = False
    assert o.assess("E12", row) is False
    row = facts("E12")
    row["unknown_service_filter_rejected_without_echo"] = False
    assert o.assess("E12", row) is False


def test_authorized_ID_spelling_not_magically_a_secret():
    canonical_safe_ID = b"token-shaped-but-synthetic-canonical-service"
    assert o.no_canaries(canonical_safe_ID, [b"SYNTHETIC-FORBIDDEN-RAW-ALIAS"]) is True
    row = facts("E12")
    row["canonical_safe_ID_permitted_despite_secretlike_spelling"] = False
    assert o.assess("E12", row) is False


def test_stale_session_or_control_replay_is_not_masked():
    for case, key in (("E06", "stale_sessions_401"), ("E06", "repeat_read_export_no_control_replay"),
                      ("E16", "GET_reads_do_not_generate_self_events"),
                      ("E17", "no_control_write_or_automatic_retry")):
        row = facts(case)
        row[key] = False
        assert o.assess(case, row) is False


def test_misleading_empty_diagnostics_and_unreported_loss_rejected():
    for case, key in (("E13", "retained_safe_records_not_blank_or_false_healthy"),
                      ("E14", "eviction_loss_visible_and_counts_consistent"),
                      ("E15", "restart_loss_scope_truthful")):
        row = facts(case)
        row[key] = False
        assert o.assess(case, row) is False
