"""Strict evidence gate only, not native/product lifecycle simulation."""
REQUIRED = (
    "host_exited", "stdout_EOF", "stderr_EOF", "final_JSON_parsed",
    "root7_result18_exact", "expected_population_exact",
    "all_original_booleans_true", "actual_pending_process_before_dispose",
    "emergency_visible", "emergency_Close_Escape_responsive_original_bound",
    "primary_callbacks_stopped", "actual_terminal_and_drain_release",
    "historical_UNKNOWN_preserved", "no_forbidden_authority",
)


def qualify(facts):
    if type(facts) is not dict or set(facts) != set(REQUIRED):
        raise ValueError("missing or extra critical evidence")
    if any(type(value) is not bool for value in facts.values()):
        raise ValueError("nonboolean critical evidence")
    return all(value is True for value in facts.values())
