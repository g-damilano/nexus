"""Private local bootstrap tests: no sockets, subprocesses or VPN."""
import hashlib
import json
import os
from pathlib import Path
import stat
from unittest.mock import patch

import pytest

from nexus.management.bootstrap import BootstrapError, instance_lock, main, prepare_state


def test_empty_start_and_restart_preserve_identity_key_configuration(tmp_path):
    state = prepare_state(tmp_path / "state")
    key = state.key_path.read_bytes()
    identity = state.identity_path.read_bytes()
    config = state.config_path.read_bytes()
    token = state.token_path.read_text().strip()
    auth = json.loads(state.auth_path.read_bytes())
    assert auth["verifier"] == hashlib.sha256(token.encode()).hexdigest()
    assert token not in state.auth_path.read_text()
    assert key.strip().decode() not in repr(state)
    assert json.loads(config) == {"host": "127.0.0.1", "port_map": {}, "services": {}}
    again = prepare_state(state.directory)
    assert again.key_path.read_bytes() == key
    assert again.identity_path.read_bytes() == identity
    assert again.config_path.read_bytes() == config
    assert again.token_path.read_text().strip() != token
    assert not again.consume_login(token)


def test_per_instance_keys_are_not_fixed(tmp_path):
    first = prepare_state(tmp_path / "first")
    second = prepare_state(tmp_path / "second")
    assert first.key_path.read_bytes() != second.key_path.read_bytes()
    assert first.identity_path.read_bytes() != second.identity_path.read_bytes()


def test_login_one_time_expiry_and_constant_time_verifier(tmp_path):
    state = prepare_state(tmp_path)
    token = state.token_path.read_text().strip()
    auth = json.loads(state.auth_path.read_bytes())
    with patch("hmac.compare_digest", wraps=__import__("hmac").compare_digest) as compare:
        assert not state.consume_login("wrong")
        assert compare.called
    assert not state.consume_login(token, now=auth["expires_at"])
    assert state.consume_login(token, now=auth["expires_at"] - 1)
    assert not state.auth_path.exists()
    assert not state.token_path.exists()
    assert not state.consume_login(token)


def test_lost_instance_key_fails_without_rotation(tmp_path):
    state = prepare_state(tmp_path)
    identity = state.identity_path.read_bytes()
    state.key_path.unlink()
    with pytest.raises(BootstrapError, match="Incomplete"):
        prepare_state(tmp_path)
    assert state.identity_path.read_bytes() == identity
    assert not state.key_path.exists()


def test_existing_configuration_is_never_overwritten(tmp_path):
    state = prepare_state(tmp_path)
    content = b'{"port_map": {"9010":"eu"}, "password": "must-preserve"}\n'
    state.config_path.write_bytes(content)
    prepare_state(tmp_path)
    assert state.config_path.read_bytes() == content


def test_posix_private_modes(tmp_path):
    if os.name == "nt":
        pytest.skip("POSIX mode bits do not prove Windows DACL protection")
    state = prepare_state(tmp_path / "private")
    assert stat.S_IMODE(state.directory.stat().st_mode) == 0o700
    for path in (state.key_path, state.token_path, state.auth_path, state.config_path):
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_windows_private_dacl(tmp_path):
    if os.name != "nt":
        pytest.skip("Windows-only DACL metadata test")
    import ctypes
    from ctypes import wintypes
    state = prepare_state(tmp_path / "private")
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi.GetFileSecurityW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = [
        ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
        ctypes.POINTER(wintypes.LPWSTR), ctypes.c_void_p,
    ]
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    for path in (state.directory, state.key_path, state.token_path, state.auth_path):
        needed = wintypes.DWORD()
        advapi.GetFileSecurityW(str(path), 4, None, 0, ctypes.byref(needed))
        data = ctypes.create_string_buffer(needed.value)
        assert advapi.GetFileSecurityW(str(path), 4, data, needed, ctypes.byref(needed))
        sddl = wintypes.LPWSTR()
        assert advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW(
            data, 1, 4, ctypes.byref(sddl), None,
        )
        try:
            descriptor = sddl.value
            assert descriptor.startswith("D:P"), descriptor
            assert descriptor.count("(A;") == 2, descriptor
            assert ";;;SY)" in descriptor, descriptor
            assert all(f";;;{group})" not in descriptor for group in ("WD", "BU", "AU"))
        finally:
            kernel.LocalFree(ctypes.cast(sddl, ctypes.c_void_p))


def test_symlink_rejected_without_touching_target(tmp_path):
    target = tmp_path / "outside"
    target.mkdir()
    linked = tmp_path / "linked"
    try:
        linked.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink permission is unavailable")
    with pytest.raises(BootstrapError, match="Linked"):
        prepare_state(linked)
    assert not list(target.iterdir())


def test_cli_contract_loopback_environment_and_no_secrets(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NEXUS_STATE_DIR", str(tmp_path))
    def started(_app, **kwargs):
        assert capsys.readouterr().out == ""
        kwargs["print"]("listening")
    with patch("aiohttp.web.run_app", side_effect=started) as run:
        assert main(["--port", "8877"]) == 0
    assert run.call_args.kwargs["host"] == "127.0.0.1"
    assert run.call_args.kwargs["port"] == 8877
    assert run.call_args.kwargs["access_log"] is None
    assert callable(run.call_args.kwargs["print"])
    out = capsys.readouterr().out
    assert "http://127.0.0.1:8877/" in out
    assert "bootstrap-token" in out
    assert (tmp_path / "bootstrap-token").read_text().strip() not in out
    assert (tmp_path / "credential.key").read_text().strip() not in out


def test_cli_port_conflict_is_friendly_no_socket_opened(tmp_path, capsys):
    with patch("aiohttp.web.run_app", side_effect=OSError("secret internal path")):
        assert main(["--state-dir", str(tmp_path), "--port", "8877"]) == 1
    captured = capsys.readouterr()
    error = captured.err
    assert "--port <unused-port>" in error
    assert "secret internal path" not in error
    assert "Local management:" not in captured.out


def test_running_instance_lock_prevents_token_rotation(tmp_path, capsys):
    with instance_lock(tmp_path):
        state = prepare_state(tmp_path)
        token = state.token_path.read_bytes()
        with patch("aiohttp.web.run_app") as run:
            assert main(["--state-dir", str(tmp_path)]) == 1
            assert not run.called
        assert state.token_path.read_bytes() == token
    assert "already using this state directory" in capsys.readouterr().err
    with instance_lock(tmp_path):
        pass  # OS lock released, lock file need not be deleted to restart.


def test_candidate_workspace_derived_and_never_adopted(tmp_path):
    """Packaging workspace path is derived from state.directory; bootstrap never
    adopts or validates an existing workspace — creation/validation belongs to the
    service_packaging workflow."""
    state = prepare_state(tmp_path / "state")
    assert state.workspace_path == state.directory / "candidate"
    assert state.workspace_path.is_relative_to(state.directory)
    again = prepare_state(state.directory)
    assert again.workspace_path == state.directory / "candidate"
    assert again.workspace_path.is_relative_to(again.directory)
    assert not again.workspace_path.exists()  # bootstrap exposes path only; create_workspace is separate


def test_recreation_never_overwrites_existing_instance(tmp_path, capsys):
    """Spec L151: an existing instance is detected and offered explicit
    repair/upgrade/migration, not overwritten. Recovery must not run on a
    destination that already hosts a live instance."""
    source = prepare_state(tmp_path / "source")
    destination = prepare_state(tmp_path / "destination")
    config = destination.config_path.read_bytes()
    key = destination.key_path.read_bytes()
    token = destination.token_path.read_text().strip()
    assert main(["--recreate-from", str(source.directory),
                 "--state-dir", str(destination.directory)]) == 1
    err = capsys.readouterr().err
    assert "Recovery never overwrites" in err
    assert "repair/upgrade/migration" in err
    assert "absent --state-dir" in err
    assert "Recovery destination must not exist" not in err
    assert destination.config_path.read_bytes() == config
    assert destination.key_path.read_bytes() == key
    assert destination.token_path.read_text().strip() == token
