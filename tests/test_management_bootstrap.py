"""Private local bootstrap tests: no sockets, subprocesses or VPN."""
import json
import os
import stat
from unittest.mock import patch

import pytest

from nexus.management.bootstrap import BootstrapError, instance_lock, main, prepare_state


def test_empty_start_and_restart_preserve_identity_key_configuration(tmp_path):
    state = prepare_state(tmp_path / "state")
    key = state.key_path.read_bytes()
    identity = state.identity_path.read_bytes()
    config = state.config_path.read_bytes()
    # Password-first bootstrap: fresh state issues no bootstrap token file.
    assert not state.token_path.exists()
    assert not state.auth_path.exists()
    assert not hasattr(state, "consume_login")
    assert key.strip().decode() not in repr(state)
    assert json.loads(config) == {"host": "127.0.0.1", "port_map": {}, "services": {}}
    again = prepare_state(state.directory)
    assert again.key_path.read_bytes() == key
    assert again.identity_path.read_bytes() == identity
    assert again.config_path.read_bytes() == config
    assert not again.token_path.exists()
    assert not again.auth_path.exists()


def test_per_instance_keys_are_not_fixed(tmp_path):
    first = prepare_state(tmp_path / "first")
    second = prepare_state(tmp_path / "second")
    assert first.key_path.read_bytes() != second.key_path.read_bytes()
    assert first.identity_path.read_bytes() != second.identity_path.read_bytes()


def test_no_bootstrap_token_verifier_or_consume_api_exists(tmp_path):
    """Password-first replacement for the one-time token lifecycle test.

    Before: prepare_state issued a single-use bootstrap token with a
    sha256 verifier and 900s expiry, and consume_login verified/consumed it.
    After: no token is issued, no verifier file exists, the consume API is
    gone, and the first administrator password is created in the browser
    first-run screen instead.
    """
    state = prepare_state(tmp_path)
    assert not state.token_path.exists()
    assert not state.auth_path.exists()
    assert not hasattr(state, "consume_login")
    prepare_state(tmp_path)  # restart: still nothing issued or accepted
    assert not state.token_path.exists()
    assert not state.auth_path.exists()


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
    # Password-first state writes only key/config; token paths are inert legacy
    # references that no longer exist on fresh instances.
    for path in (state.key_path, state.config_path):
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
    for path in (state.directory, state.key_path):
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
    # Password-first banner: fresh instances are told to create the
    # administrator password in the browser. No token is printed or stored.
    assert "create your administrator password" in out
    assert "bootstrap-token" not in out
    assert not (tmp_path / "bootstrap-token").exists()
    assert not (tmp_path / "bootstrap-auth.json").exists()
    assert (tmp_path / "credential.key").read_text().strip() not in out


def test_cli_container_first_setup_requires_container_gateway(tmp_path, capsys):
    """The explicit installer first-setup flag is refused without the
    container transport; no state is touched by the refusal."""
    with pytest.raises(SystemExit) as exit_info:
        main(["--state-dir", str(tmp_path), "--container-first-setup"])
    assert exit_info.value.code == 2
    assert "--container-first-setup requires" in capsys.readouterr().err
    assert not (tmp_path / "bootstrap-token").exists()


def test_cli_port_conflict_is_friendly_no_socket_opened(tmp_path, capsys):
    with patch("aiohttp.web.run_app", side_effect=OSError("secret internal path")):
        assert main(["--state-dir", str(tmp_path), "--port", "8877"]) == 1
    captured = capsys.readouterr()
    error = captured.err
    assert "--port <unused-port>" in error
    assert "secret internal path" not in error
    assert "Local management:" not in captured.out


def test_running_instance_lock_prevents_second_start(tmp_path, capsys):
    """Lock regression, password-first semantics: a running instance blocks a
    second start; the fresh state issues no bootstrap token file before or
    after the refused start."""
    with instance_lock(tmp_path):
        state = prepare_state(tmp_path)
        assert not state.token_path.exists()
        with patch("aiohttp.web.run_app") as run:
            assert main(["--state-dir", str(tmp_path)]) == 1
            assert not run.called
        assert not state.token_path.exists()
        assert not state.auth_path.exists()
    assert "already using this state directory" in capsys.readouterr().err
    with instance_lock(tmp_path):
        pass  # OS lock released, lock file need not be deleted to restart.
