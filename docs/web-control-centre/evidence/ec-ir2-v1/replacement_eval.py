"""Strict followup evidence only; no auth/lifecycle simulation."""
REQUIRED = (
    "A_active_read_export_before_renewal",
    "A_active_read_export_after_renewal_before_B",
    "B_actual_login_same_app",
    "B_read_export_200",
    "A_headers_read_export_401",
    "old_CSRF_with_B_session_403_before_body",
    "cookie_does_not_restore_A",
    "B_still_valid_after_rejections",
    "no_GET_feedback_or_control_replay",
    "config_key_instance_profiles_equal",
    "generation_unchanged",
    "no_private_session_or_consume_login_patch",
)


def qualify(facts):
    if type(facts) is not dict or set(facts) != set(REQUIRED):
        raise ValueError("missing replacement evidence")
    if any(type(v) is not bool for v in facts.values()):
        raise ValueError("nonboolean replacement evidence")
    return all(v is True for v in facts.values())
