"""Requirements-first A07 core fact contracts, NOT an event store/product model.

No candidate module, route, event schema, producer policy or capability is guessed.
Actual request/store adapters must be independently source-bound after handoff.
"""
CASES = {
    "E01": {
        "purpose": "Useful actual bounded history and equivalent redacted export",
        "exercise": "Produce multiple distinct supported events through real management operations or the actual trusted core ingress; read and export their actual ordered content, not only metadata.",
        "facts": ("actual_supported_events_observed", "read_export_same_filtered_records",
                  "fixed_event_meanings_and_order_correct", "management_only_volatile_scope_truthful"),
    },
    "E02": {
        "purpose": "Read/query/export all require authorization",
        "exercise": "Unauthenticated and wrong-header requests to each core route; include cookie-only request as negative. No public event body or capability.",
        "facts": ("all_event_routes_unauthorized_401", "no_event_or_secret_disclosure",
                  "rejected_before_privileged_body_or_reader_use", "cookie_not_session_authority"),
    },
    "E03": {
        "purpose": "Exact existing transport/origin boundary, not new host authority",
        "exercise": "Wrong host, foreign/null origin, cross-site fetch and forwarded headers denied. Preserve authenticated safe GET with absent Origin if that route supports GET; missing Origin on POST denied.",
        "facts": ("host_origin_fetch_forwarding_denied", "canonical_GET_origin_policy_preserved",
                  "POST_requires_same_origin", "no_proxy_remote_or_cookie_authority_added"),
    },
    "E04": {
        "purpose": "CSRF rejection precedes query/export POST work",
        "exercise": "Missing/wrong/other-session CSRF on every POST query/export route, then genuine matching session/CSRF. Use original real-byte Requests payload read counters.",
        "facts": ("bad_CSRF_403_before_body_use", "no_rejected_query_export_work",
                  "valid_existing_session_CSRF_works", "no_capability_in_error"),
    },
    "E05": {
        "purpose": "Query-string ban includes filters, cursors and credential-looking values",
        "exercise": "Append query strings to read and export paths; use synthetic markers, not real tokens. Assert400 and no echo or handler invocation; filters belong in the supported non-URL interface.",
        "facts": ("all_query_strings_rejected_400", "no_query_value_echo",
                  "no_reader_exporter_invocation", "no_change_to_existing_query_policy"),
    },
    "E06": {
        "purpose": "Expiry/logout/replacement/restart cannot replay session authority",
        "exercise": "Actual session logout, supported controlled expiry, replacement login and fresh app manager; repeat old read/export credentials. Read replay with still-valid authority is idempotent, not a write.",
        "facts": ("stale_sessions_401", "new_authorized_session_works",
                  "no_old_CSRF_or_cookie_revival", "repeat_read_export_no_control_replay"),
    },
    "E07": {
        "purpose": "Strict bounded input, no high-limit escape or parser bypass",
        "exercise": "Finite declared hard cap; default/min/max allowed boundaries, max+1/huge/negative/bool/string limits, unknown fields, duplicate JSON keys, nonfinite numbers, invalid content/oversize. Use actual Request bytes, not mocked json().",
        "facts": ("valid_limit_boundaries_match_actual_rows", "overlimit_and_wrong_types_rejected",
                  "duplicate_unknown_nonfinite_inputs_rejected", "body_size_and_parser_policy_preserved"),
    },
    "E08": {
        "purpose": "Cursor paging is real, bounded and loss-aware",
        "exercise": "More supported records than a small page; traverse real returned cursors, check exact membership/order/no duplicates. Malformed/out-of-range cursors reject. Old process/evicted cursors cannot silently assert continuity.",
        "facts": ("exact_pages_no_missing_or_duplicate_records", "cursor_types_bounds_rejected",
                  "every_page_within_hard_limit", "expired_or_lost_cursor_truthful"),
    },
    "E09": {
        "purpose": "Severity and time filters select actual records, not just echo parameters",
        "exercise": "Distinct real supported severity events and supported controllable source times; independent exact expected subsets for single and intersected bounds. Boundary inclusion follows an explicitly source-bound documented rule, not an after-the-fact test relaxation.",
        "facts": ("severity_exact_subset", "time_exact_subset_and_boundary_rule",
                  "combined_filters_exact_intersection", "unknown_enum_bad_ranges_types_rejected"),
    },
    "E10": {
        "purpose": "Service filtering is from actual trusted canonical context",
        "exercise": "Two synthetic canonical configured service IDs plus installation-wide events. Source-bound provenance must select exact service subset; installation events never become mislabeled service events. No request/body alias becomes authority.",
        "facts": ("service_context_from_trusted_canonical_configuration", "service_filter_exact_subset",
                  "installation_and_service_scopes_not_confused", "raw_request_alias_not_trusted"),
    },
    "E11": {
        "purpose": "No secret/body/error/traffic/profile/path leakage across any event surface",
        "exercise": "Inject distinct literal synthetic canaries as unrecognized request values, error text and trusted-ingress rejected extras; inspect actual stored event representation, history/export and all rejection/error bodies/headers. No real credentials, traffic or profile files.",
        "facts": ("all_synthetic_secret_canaries_absent", "raw_body_traffic_profile_exception_path_absent",
                  "only_fixed_catalogue_fields_and_trusted_service_label", "export_name_and_errors_no_dynamic_private_text"),
    },
    "E12": {
        "purpose": "Provenance boundary and false-positive redaction control",
        "exercise": "A safe configured ID that merely resembles a token remains usable as the authorized variable label; a syntactically safe but unconfigured private alias cannot be admitted/exported and an unrecognized service filter rejects generically. Never claim semantic detection of secrets.",
        "facts": ("canonical_safe_ID_permitted_despite_secretlike_spelling", "unconfigured_alias_never_exported",
                  "unknown_service_filter_rejected_without_echo", "no_semantic_secret_classifier_claim"),
    },
    "E13": {
        "purpose": "Read-only diagnostics useful during configuration failure",
        "exercise": "Retain actual safe records, then make the real configuration snapshot unavailable via existing fixture seam. Authenticated history/export still show available management records and prior proven labels honestly, without admitting new arbitrary labels or returning false empty/healthy history.",
        "facts": ("read_export_still_useful_with_unavailable_config", "retained_safe_records_not_blank_or_false_healthy",
                  "new_unproven_labels_not_admitted", "no_config_repair_or_writer_invoked"),
    },
    "E14": {
        "purpose": "Actual memory/response bounds and explicit eviction/loss",
        "exercise": "Append through real core past its declared count/byte cap using fixed catalogue events. Check bounded retained population and output, explicit truncation/loss and old-cursor behavior. No gigantic input or unbounded source loop.",
        "facts": ("actual_retention_within_declared_hard_cap", "response_and_export_sizes_bounded",
                  "eviction_loss_visible_and_counts_consistent", "loss_never_implies_no_prior_incidents"),
    },
    "E15": {
        "purpose": "Volatile restart scope, not durable or whole-runtime logging",
        "exercise": "Fresh app/core instance in one Python host, old actual records/cursor/session. Explicit process-scope reset/loss semantics, not invented continuity or preserved durable history. No OS process/reboot proof claimed.",
        "facts": ("fresh_core_does_not_restore_old_volatile_records", "restart_loss_scope_truthful",
                  "old_cursor_not_current_continuity", "no_persistent_log_or_runtime_collection_claim"),
    },
    "E16": {
        "purpose": "Read/export do not cause GET feedback or invoke control/writers",
        "exercise": "Repeat identical authenticated read/query/export with no external event production. Compare actual retained event sequence/population, control plan/act/shutdown and history/config/account/profile writer calls and private state bytes by equality only.",
        "facts": ("GET_reads_do_not_generate_self_events", "read_export_idempotent_without_external_events",
                  "no_control_or_history_config_account_writer_calls", "protected_state_bytes_equal"),
    },
    "E17": {
        "purpose": "Cancellation/failure/lost response is bounded and non-replaying",
        "exercise": "Cancel an actual supported asynchronous reader/export task at a real seam, or document immediate synchronous completion if no awaited seam exists and exercise real response-delivery failure. Drop a completed response, then authorized read again; no automatic control retry or leaked work. Do not invent a cancel route.",
        "facts": ("actual_cancel_or_delivery_failure_boundary_observed", "no_control_write_or_automatic_retry",
                  "subsequent_authorized_read_still_works", "no_leaked_task_or_false_continuity"),
    },
    "E18": {
        "purpose": "Protected control/history and response policy unchanged",
        "exercise": "Narrow original real-byte Requests protocol cases for control exact body/generation/impact routing, authorization-before-body, generic unexpected errors and history payload boundary. Source-bind original policies; no full old205/full2534 replay.",
        "facts": ("existing_control_parameter_permission_contract_preserved",
                  "existing_history_authorization_and_body_boundary_preserved",
                  "no_store_CSP_nosniff_frame_referrer_policy_preserved",
                  "existing_response_and_writer_policy_not_changed"),
    },
}


def assess(case_id, facts):
    """No product behavior implementation: accept only complete strict facts."""
    if case_id not in CASES or type(facts) is not dict:
        raise ValueError("unknown case or non-fact object")
    if set(facts) != set(CASES[case_id]["facts"]):
        raise ValueError("missing or extra semantic facts")
    if any(type(value) is not bool for value in facts.values()):
        raise ValueError("non-boolean evidence")
    return all(value is True for value in facts.values())


def qualify(results):
    if type(results) is not dict or set(results) != set(CASES):
        raise ValueError("incomplete or invented case population")
    return all(assess(case_id, results[case_id]) for case_id in CASES)


def no_canaries(raw, markers):
    """Literal synthetic leak check only; never a semantic sanitizer."""
    if type(raw) is not bytes or not markers or any(type(m) is not bytes or len(m) < 8 for m in markers):
        raise ValueError("explicit synthetic byte canaries required")
    return all(marker not in raw for marker in markers)
