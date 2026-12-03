"""Strict observed-evidence ledger; not a product model or execution substitute."""
AUTH_KEYS = (
    "real_server_session_revoked", "actual_import_submit401", "no_file_or_store_mutation",
    "auth_atom_draft", "auth_atom_context", "auth_atom_target", "auth_atom_password",
    "auth_atom_username", "auth_atom_file", "auth_atom_port", "auth_atom_workspace",
    "auth_atom_local_authorization_ended_text", "auth_atom_no_replay_notice",
    "reauth_no_restore_or_replay", "no_storage_URL_string_console_leak",
    "no_synthetic_password_in_own_logs",
)


def auth_semantic_clear(facts):
    """All actually recorded cleanup and valid authorization/no-replay notice."""
    return all(facts.get(k, {}).get("observed") is True
               and facts.get(k, {}).get("status") == "PASS" for k in AUTH_KEYS)


def qualify(ledger):
    """No NOT_RUN/missing critical branch can produce L01/L02 acceptance."""
    required = ("imports", "contextual_account_CAS", "import_refresh_vs_uncertain",
                "account_uncertain", "auth_import", "exit_secrets_hidden_tasks",
                "disappearing_target", "managed_problem_origin", "retained_cleanup",
                "Control_overview_logout")
    return set(ledger) == set(required) and all(ledger[k] == "PASS" for k in required)
