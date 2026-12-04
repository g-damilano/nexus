"""Eight tiny literal-only evaluator controls, NOT a viewer/native/API model."""
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("viewer_frozen_oracles", Path(__file__).with_name("oracles.py"))
o = importlib.util.module_from_spec(spec)
spec.loader.exec_module(o)


def facts(family):
    return {key: True for key in o.FAMILIES[family]["facts"]}


def reject(family, key):
    row = facts(family)
    row[key] = False
    assert o.assess(family, row) is False


def test_complete_strict_fact_population_positive():
    assert o.qualify({family: facts(family) for family in o.FAMILIES}) is True


def test_missing_false_truthy_NOTRUN_and_metadata_only_rejected():
    with pytest.raises(ValueError):
        o.qualify({})
    with pytest.raises(ValueError):
        o.assess("V01", {"outcome": True, "controls_present": True})
    for value in (1, "PASS", "NOT_RUN", None):
        row = facts("V01")
        row["actual_HTTP_management_result_rows_rendered"] = value
        with pytest.raises(ValueError):
            o.assess("V01", row)
    reject("V01", "actual_HTTP_management_result_rows_rendered")


def test_wrong_native_time_or_silent_filter_widening_rejected():
    reject("V02", "native_local_time_converts_to_exact_UTC6_headers")
    reject("V02", "invalid_time_or_service_never_silently_widens")
    reject("V02", "scope_change_resets_cursor_without_mixing_results")


def test_global_search_claim_or_lost_cursor_gap_rejected():
    reject("V03", "search_declares_loaded_bounded_scope_not_global_history")
    reject("V04", "actual_cursor_pages_have_exact_membership_no_duplicates")
    reject("V04", "eviction_gap_and_delivery_loss_remain_visible_truthful")
    reject("V04", "error_or_context503_never_claims_empty_success_or_widens_scope")


def test_pending_pause_mutation_or_hidden_poll_or_writer_rejected():
    reject("V05", "pause_pending_freezes_visible_data_and_committed_cursor")
    reject("V05", "hidden_document_or_AdvancedOff_do_not_poll")
    reject("V05", "GET_reads_have_no_feedback_control_writer_or_probe_calls")


def test_export_scope_mismatch_or_unknown_private_field_rejected():
    reject("V06", "export_rows_equal_exact_declared_reviewed_scope")
    reject("V06", "only_explicit_known_safe_fields_no_unknown_future_dump")
    reject("V06", "no_search_error_headers_auth_caps_credentials_or_private_hash_output")


def test_disabled_Stop_lost_draft_or_fake_zoom_rejected():
    reject("V07", "retained_Stop_native_cancel_confirm_exact_target_once")
    reject("V07", "draft_peer_and_CAS_recovery_contract_preserved")
    reject("V07", "native_focus_scroll_44px_overflow_and_genuine200_scope_qualified")


def test_stale_success_stale401_and_current401_each_noncompensatory():
    for key in o.FAMILIES["V08"]["facts"]:
        reject("V08", key)
