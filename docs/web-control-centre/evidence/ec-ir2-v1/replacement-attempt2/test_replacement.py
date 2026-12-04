"""ONE E06 active-session replacement subcase; original HTTP/bootstrap paths."""
import asyncio
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from nexus.management.bootstrap import prepare_state
from nexus.management import server
from nexus.management.service_control import ManagedServiceControl

ROOT = Path(__file__).resolve().parent
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
protocol = load("unchanged_real_HTTP_protocol", ROOT / "protocol_requests.py")
e = load("replacement_evidence", ROOT / "replacement_eval.py")
PATHS = ("/api/events", "/api/events/export")


def test_E06_requires_A_actually_active_before_B():
    f = {k: True for k in e.REQUIRED}
    f["A_active_read_export_after_renewal_before_B"] = False
    assert e.qualify(f) is False
    f["A_active_read_export_after_renewal_before_B"] = 1
    with pytest.raises(ValueError):
        e.qualify(f)


def test_E06_rejects_A_still_valid_after_B():
    f = {k: True for k in e.REQUIRED}
    f["A_headers_read_export_401"] = False
    assert e.qualify(f) is False


def test_E06_active_session_replacement_actual_HTTP(tmp_path):
    async def scenario():
        state = prepare_state(tmp_path / "synthetic-state")
        # Nonempty synthetic profile-directory bytes, NOT an OpenVPN input.
        marker = state.profiles_path / "synthetic-not-a-profile.txt"
        marker.write_bytes(b"SYNTHETIC-OWNED-NONPROFILE-PLACEHOLDER\n")
        b = protocol.Requests(state,
            factory=lambda store, profiles: ManagedServiceControl(store, profiles))
        manager = next(cell.cell_contents for cell in b.app.middlewares[0].__closure__
                       if isinstance(cell.cell_contents, server.Management))
        app_identity = id(b.app)
        manager.events.append("plan", "blocked", 200)
        initial_sequence = manager.events.sequence
        initial_generation = manager.events.generation
        def protected():
            paths = [state.config_path, state.key_path, state.identity_path]
            paths += [p for p in state.profiles_path.rglob("*") if p.is_file()]
            return {p: p.read_bytes() for p in paths}
        protected_before = protected()
        facts = {}
        status_counts = {}
        async def reads(headers=None):
            responses = [await b.request("GET", path, headers=headers) for path in PATHS]
            return [r.status for r in responses], responses
        try:
            await b.login(state)
            A_session, A_csrf = b.session, b.csrf
            statuses, before_responses = await reads()
            status_counts["A_before_renewal"] = statuses
            facts["A_active_read_export_before_renewal"] = statuses == [200, 200]
            assert facts["A_active_read_export_before_renewal"], "A must be actively authorized"
            # ONLY public bootstrap function on same synthetic fixture directory.
            renewed = prepare_state(state.directory)
            assert protected() == protected_before, "public fixture token renewal changed protected bytes"
            statuses, _ = await reads()
            status_counts["A_after_renewal_before_B"] = statuses
            facts["A_active_read_export_after_renewal_before_B"] = statuses == [200, 200]
            assert facts["A_active_read_export_after_renewal_before_B"], "A cannot already be expired/revoked"
            # Same actual app/manager; unmodified consume_login reads new auth file.
            with patch.object(manager.control, "plan", wraps=manager.control.plan) as plan, \
                 patch.object(manager.control, "act", wraps=manager.control.act) as act:
                response = await b.request("POST", "/api/login", {
                    "token": renewed.token_path.read_text().strip()})
                assert response.status == 200, "actual B login must succeed"
                actual_login = json.loads(response.text)
                b.session = actual_login["session"]
                b.csrf = actual_login["csrf"]
                B_session, B_csrf = b.session, b.csrf
                facts["B_actual_login_same_app"] = (
                    response.status == 200 and id(b.app) == app_identity and B_session != A_session)
                statuses, B_responses = await reads()
                status_counts["B"] = statuses
                facts["B_read_export_200"] = statuses == [200, 200]
                statuses, _ = await reads({server.SESSION_HEADER: A_session, "X-Nexus-CSRF": A_csrf})
                status_counts["A_after_B"] = statuses
                facts["A_headers_read_export_401"] = statuses == [401, 401]
                csrf = await b.request("POST", "/api/logout", {},
                                       headers={"X-Nexus-CSRF": A_csrf})
                facts["old_CSRF_with_B_session_403_before_body"] = (
                    csrf.status == 403 and b.payload.readany.call_count == 0)
                statuses, _ = await reads({
                    server.SESSION_HEADER: "", "Cookie": server.COOKIE + "=" + A_session})
                status_counts["cookie_A_without_header"] = statuses
                facts["cookie_does_not_restore_A"] = statuses == [401, 401]
                statuses, after_responses = await reads()
                status_counts["B_after_rejections"] = statuses
                facts["B_still_valid_after_rejections"] = statuses == [200, 200]
                facts["no_GET_feedback_or_control_replay"] = (
                    manager.events.sequence == initial_sequence and plan.call_count == act.call_count == 0
                    and [json.loads(r.text) for r in B_responses] ==
                        [json.loads(r.text) for r in before_responses] ==
                        [json.loads(r.text) for r in after_responses])
            facts["config_key_instance_profiles_equal"] = protected() == protected_before
            facts["generation_unchanged"] = manager.events.generation == initial_generation
            facts["no_private_session_or_consume_login_patch"] = (
                manager.state is state and renewed.directory == state.directory
                and state.profiles_path.is_dir() and B_csrf != A_csrf)
            assert e.qualify(facts) is True, "active replacement critical fact failed"
        finally:
            out = ROOT / "output/replacement.json"
            assert not out.exists()
            # No state/hash/token/session/CSRF/generation/response bytes exported.
            out.write_text(json.dumps(dict(
                facts=facts, statuses=status_counts, profile_fixture_files=1,
                actual_subcases=1, private_values_exported=False), indent=2) + "\n")
    asyncio.run(scenario())
