"""Strict named D-scope evidence checks; no product/state simulation."""
RULES = {
    "status": (
        "unobserved_services_in_denominator", "four_actual_samples_bound_success_and_unknown_peer",
        "compact_three_discrete_full_four_on_demand", "full_retained_native_disclosure_reaches_revision_evidence",
        "technical_ledger_disclosed_not_removed", "honest_log_unavailability_not_delivery",
        "exact_status_Control_target_and_preserved_B_D_no_request", "dry_run_cannot_reuse_available_badge",
        "new_admitted_request_reestablishes_bound_sample", "known_generation_change_no_adoption_or_reset_outage",
        "navigation_no_UI_mutation_no_extra_request_or_payload", "no_storage_URL_console_disclosure",
    ),
    "expiry": ("fresh_bound_summary_before_timer", "timer_only_expiry_summary_and_badges_unknown",
        "timer_retains_visible_focus_key_open_detail_scroll", "timer_no_API_probe_history_mutation_or_B_D_loss",
        "no_storage_URL_console_disclosure"),
    "cleanup": ("simultaneous_status_config_inventory500_unknown", "exact_retained_Stop_focus_despite_failed_reads",
        "actual_Stop_plan_cancel_no_added_action_or_write", "explicit_fresh_recovery_and_exact_draft_resume",
        "no_storage_URL_console_disclosure"),
    "boundaries": ("installation_wide_context_overview_neither_form_visible",
        "encrypted_download_no_plain_service_or_key_export", "chosen_repair_only_and_visible_preview_focus",
        "preview_safe_Cancel_focus_readonly", "Cancel_exact_return_and_no_confirm",
        "expired_preview_actual_rejection_no_mutation_focus", "stale_configuration_preview_rejected_preserves_latest",
        "actual_confirm401_clears_context_capability_and_upload", "reauth_no_replay_and_protected_files_unchanged",
        "no_storage_URL_console_disclosure"),
    "capacity": ("installation_wide_context_overview_neither_form_visible",
        "encrypted_download_no_plain_service_or_key_export", "chosen_repair_only_and_visible_preview_focus",
        "three_explicit_canonical_repairs_create_three_preserved_archives", "capacity_hold_no_rotation_or_history_mutation",
        "capacity_to_specific_archives_only_not_repair", "encrypted_selected_export_not_durable_saved_claim",
        "missing_saved_copy_ack_never_previews", "actual_exact_selected_digest_safe_focus_and_disclosure",
        "archive_preview_expiry_consumed_no_deletion", "only_explicit_selected_archive_deleted_other_bytes_unchanged",
        "explicit_return_original_repair_focus_no_automatic_retry",
        "actual_repair_commit_lost_delivery_uncertain_no_false_success",
        "uncertain_no_blind_replay_after_hidden_negative_and_refresh",
        "recovery_Close_returns_visible_exact_status_origin", "no_storage_URL_console_disclosure"),
    "foreign-restart": ("installation_wide_context_overview_neither_form_visible",
        "encrypted_download_no_plain_service_or_key_export", "chosen_repair_only_and_visible_preview_focus",
        "actual_foreign_instance_backup_rejected_no_preview_or_mutation",
        "foreign_rejection_no_confirmation_or_activation", "actual_fresh_server_runtime_objects_show_prior_history_unknown",
        "restart_does_not_restore_current_binding_or_change_identity_config", "no_storage_URL_console_disclosure"),
    "age-gap": ("displayed_age_matches_actual_bound_HTTP_sample",
        "actual_restart_gap_disclosure_no_continuity_or_recovery_inference",
        "gap_task_no_extra_observation_or_identity_config_mutation", "no_storage_URL_console_disclosure"),
}
INDEX = {
    "status": "status-first", "expiry": "expiry-first", "cleanup": "cleanup-first",
    "boundaries": "boundaries-class-contract", "capacity": "capacity-append-only",
    "foreign-restart": "foreign-restart-startup-diagnostic",
    "age-gap": "age-gap-first",
}
D_SCOPES = {"D01": ("status", "expiry", "foreign-restart", "age-gap"), "D02": ("status",),
            "D03": ("boundaries", "foreign-restart", "capacity"), "D04": ("capacity", "cleanup")}


def valid_case(case, data):
    if data.get("status") != "PASS" or set(data.get("facts", {})) != set(RULES[case]):
        return False
    for name in RULES[case]:
        row = data["facts"][name]
        if row.get("expected") is not True or row.get("observed") is not True or row.get("status") != "PASS":
            return False
    if case == "capacity":
        events = data.get("fact_observations", {})
        if set(events) != set(RULES[case]) or any(not rows or any(v is not True for v in rows) for rows in events.values()):
            return False
        for name in ("encrypted_selected_export_not_durable_saved_claim", "missing_saved_copy_ack_never_previews",
                     "actual_exact_selected_digest_safe_focus_and_disclosure"):
            if len(events[name]) != 2:
                return False
        if data.get("actual_confirm_counts") != {"history": 4, "archive": 2}:
            return False
    return True


def qualify_scope(scope, cases):
    return all(case in cases and valid_case(case, cases[case]) for case in D_SCOPES[scope])
