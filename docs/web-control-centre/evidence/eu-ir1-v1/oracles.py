"""Eight user-task fact contracts; no viewer/API implementation or DOM model."""
FAMILIES = {
    "V01": {
        "purpose": "Explicit Advanced entry and truthful useful management history",
        "facts": ("no_event_reads_before_explicit_Advanced_opt_in",
                  "actual_HTTP_management_result_rows_rendered",
                  "management_only_process_memory_512_page128_scope_truthful",
                  "authenticated_GET_no_URL_query_or_runtime_probe",
                  "native_readonly_history_and_explicit_exit"),
    },
    "V02": {
        "purpose": "Native service/severity/local-time filtering, exact actual rows",
        "facts": ("service_severity_select_exact_actual_subset",
                  "native_local_time_converts_to_exact_UTC6_headers",
                  "invalid_time_or_service_never_silently_widens",
                  "scope_change_resets_cursor_without_mixing_results",
                  "filters_use_only_allowed_headers_not_URL_or_body"),
    },
    "V03": {
        "purpose": "Bounded local search with honest scope and safe text handling",
        "facts": ("search_declares_loaded_bounded_scope_not_global_history",
                  "search_selects_exact_loaded_rows_without_network",
                  "search_value_not_copied_to_export_records_headers_or_logs",
                  "text_rendering_inert_no_HTML_or_secret_canary_echo",
                  "clear_search_preserves_server_filter_cursor_scope"),
    },
    "V04": {
        "purpose": "Real pagination/loss/restart/empty/error/context failure",
        "facts": ("actual_cursor_pages_have_exact_membership_no_duplicates",
                  "eviction_gap_and_delivery_loss_remain_visible_truthful",
                  "empty_is_not_healthy_or_whole_history_claim",
                  "error_or_context503_never_claims_empty_success_or_widens_scope",
                  "restart_uses_real_auth_reset_new_initial_read_not_state_injection"),
    },
    "V05": {
        "purpose": "Pause/resume/refresh and hidden/off lifecycle, no side effects",
        "facts": ("pause_pending_freezes_visible_data_and_committed_cursor",
                  "resume_refresh_read_counts_match_explicit_current_scope",
                  "hidden_document_or_AdvancedOff_do_not_poll",
                  "GET_reads_have_no_feedback_control_writer_or_probe_calls",
                  "no_obsolete_response_or_timer_revives_stopped_viewer"),
    },
    "V06": {
        "purpose": "Readable redacted export of exactly the reviewed declared scope",
        "facts": ("export_rows_equal_exact_declared_reviewed_scope",
                  "bounded_export_not_claimed_all_saved_or_whole_history",
                  "only_explicit_known_safe_fields_no_unknown_future_dump",
                  "no_search_error_headers_auth_caps_credentials_or_private_hash_output",
                  "actual_authorized_export_delivery_and_scope_labels_readable"),
    },
    "V07": {
        "purpose": "Control/Status/draft/retained Stop remain usable; native layout",
        "facts": ("viewer_busy_poll_or_failure_not_block_Control_Status",
                  "retained_Stop_native_cancel_confirm_exact_target_once",
                  "draft_peer_and_CAS_recovery_contract_preserved",
                  "A01_actions_full_reasons_and_scope_composition_preserved",
                  "native_focus_scroll_44px_overflow_and_genuine200_scope_qualified"),
    },
    "V08": {
        "purpose": "Current-session authorization and late-response ownership",
        "facts": ("current401_clears_draft_events_secrets_and_timers",
                  "late_A200_cannot_repopulate_after_logout_or_B",
                  "late_A401_cannot_revoke_B",
                  "current_B401_still_signs_out",
                  "actual_auth_requests_no_replay_or_private_auth_generation_injection"),
    },
}


def assess(family, facts):
    if family not in FAMILIES or type(facts) is not dict:
        raise ValueError("unknown family or non-fact object")
    if set(facts) != set(FAMILIES[family]["facts"]):
        raise ValueError("missing or invented critical facts")
    if any(type(value) is not bool for value in facts.values()):
        raise ValueError("nonboolean critical evidence")
    return all(value is True for value in facts.values())


def qualify(results):
    if type(results) is not dict or set(results) != set(FAMILIES):
        raise ValueError("incomplete task-family population")
    return all(assess(family, results[family]) for family in FAMILIES)
