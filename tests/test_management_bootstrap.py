"""Private local bootstrap tests: no sockets, subprocesses or VPN."""
import json
import os
import stat
from pathlib import Path
from unittest.mock import patch

import pytest

from nexus.management import bootstrap as bootstrap_module
from nexus.management.bootstrap import BootstrapError, instance_lock, main, prepare_state


def _canonical_posix_mode(path: Path, mode: int) -> None:
    """POSIX canonical mode only; nt has no mode-bit proof and chmod(0o600)
    would set the read-only attribute and break later O_RDWR opens."""
    if os.name != "nt":
        path.chmod(mode)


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


def test_existing_only_missing_sources_fail_without_creation(tmp_path):
    """Borrow preflight fails closed; nothing is created or mutated."""
    missing = tmp_path / "absent"
    with pytest.raises(BootstrapError, match="does not exist"):
        with instance_lock(missing, existing_only=True):
            pass
    assert not missing.exists()

    not_a_directory = tmp_path / "plain-file"
    not_a_directory.write_bytes(b"keep me")
    with pytest.raises(BootstrapError, match="does not exist"):
        with instance_lock(not_a_directory, existing_only=True):
            pass
    assert not_a_directory.read_bytes() == b"keep me"
    assert not (not_a_directory / ".management.lock").exists()

    directory = tmp_path / "no-lock"
    directory.mkdir()
    _canonical_posix_mode(directory, 0o700)
    with pytest.raises(BootstrapError, match="lock does not exist"):
        with instance_lock(directory, existing_only=True):
            pass
    assert not (directory / ".management.lock").exists()
    assert sorted(p.name for p in directory.iterdir()) == []


def test_existing_only_zero_byte_lock_stays_absent_or_untouched(tmp_path):
    directory = tmp_path / "empty-lock"
    directory.mkdir()
    _canonical_posix_mode(directory, 0o700)
    lock = directory / ".management.lock"
    lock.touch()
    _canonical_posix_mode(lock, 0o600)
    with pytest.raises(BootstrapError, match="nonempty"):
        with instance_lock(directory, existing_only=True):
            pass
    assert lock.stat().st_size == 0  # No zero-byte initialization write happened.
    if os.name != "nt":
        assert stat.S_IMODE(lock.stat().st_mode) == 0o600
    # contextmanager bodies run at enter, so the malformed flag must be entered.
    with pytest.raises(BootstrapError, match="must be a bool"):
        with instance_lock(directory, existing_only="yes"):
            pass
    with pytest.raises(BootstrapError, match="must be a bool"):
        with instance_lock(directory, existing_only=1):
            pass


def test_existing_only_busy_lock_refuses_without_permission_mutation(tmp_path):
    """A busy canonical lock fails with no _private_permissions call and no
    byte/mode change: borrowed mode never chmods/chowns/sets DACLs. On Windows
    the held byte-range lock also blocks foreign reads, so in-hold checks use
    stat metadata and the full byte comparison runs after release."""
    with instance_lock(tmp_path):  # Canonical creation stays the default path.
        pass
    lock = tmp_path / ".management.lock"
    before_bytes = lock.read_bytes()
    before_mode = stat.S_IMODE(lock.stat().st_mode)
    before_stat = lock.stat()

    with instance_lock(tmp_path):  # Hold the canonical lock busy.
        with patch.object(
            bootstrap_module,
            "_private_permissions",
            side_effect=AssertionError("_private_permissions must not run for borrowed locks"),
        ) as permissions:
            with pytest.raises(BootstrapError, match="already using this state directory"):
                with instance_lock(tmp_path, existing_only=True):
                    pass
        assert not permissions.called
        held = lock.stat()
        assert held.st_size == before_stat.st_size
        assert held.st_mtime_ns == before_stat.st_mtime_ns
        assert stat.S_IMODE(held.st_mode) == before_mode
        assert (held.st_ino, held.st_dev) == (before_stat.st_ino, before_stat.st_dev)
    assert lock.read_bytes() == before_bytes
    assert stat.S_IMODE(lock.stat().st_mode) == before_mode
    assert (lock.stat().st_ino, lock.stat().st_dev) == (before_stat.st_ino, before_stat.st_dev)


def test_existing_only_valid_lock_acquires_and_releases_same_os_lock(tmp_path):
    """Borrow of a valid canonical lock really holds the OS lock, releases it,
    and leaves bytes/mode/identity untouched."""
    with instance_lock(tmp_path):
        pass
    lock = tmp_path / ".management.lock"
    before_bytes = lock.read_bytes()
    before_mode = stat.S_IMODE(lock.stat().st_mode)
    before_stat = lock.stat()

    for _ in range(2):  # Release really returns the lock for the next borrow.
        with instance_lock(tmp_path, existing_only=True):
            probe = os.open(lock, os.O_RDWR | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0))
            try:
                with pytest.raises(OSError):  # Held lock: a second handle cannot acquire it.
                    if os.name == "nt":
                        import msvcrt
                        msvcrt.locking(probe, msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally:
                os.close(probe)

    assert lock.read_bytes() == before_bytes
    assert stat.S_IMODE(lock.stat().st_mode) == before_mode
    assert (lock.stat().st_ino, lock.stat().st_dev) == (before_stat.st_ino, before_stat.st_dev)


def test_existing_only_linked_sources_refused(tmp_path):
    """Symlinked directory/lock and hardlinked lock are refused without
    touching the link target; unsupported NT junction capability fails closed."""
    target = tmp_path / "outside"
    target.mkdir()
    _canonical_posix_mode(target, 0o700)
    linked = tmp_path / "linked-dir"
    try:
        linked.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink permission is unavailable")
    with pytest.raises(BootstrapError, match="Linked"):
        with instance_lock(linked, existing_only=True):
            pass
    assert sorted(p.name for p in target.iterdir()) == []

    directory = tmp_path / "hardlink-lock"
    directory.mkdir()
    _canonical_posix_mode(directory, 0o700)
    lock = directory / ".management.lock"
    lock.write_bytes(b"\0")
    _canonical_posix_mode(lock, 0o600)
    hardlink = tmp_path / "hardlink-twin"
    try:
        os.link(lock, hardlink)
    except (OSError, AttributeError):
        pytest.skip("Hard links are unavailable here")
    with pytest.raises(BootstrapError, match="ordinary, unlinked"):
        with instance_lock(directory, existing_only=True):
            pass
    assert hardlink.read_bytes() == b"\0"

    if os.name != "nt":
        pytest.skip("NT junction-capability fail-closed branch is Windows-only")
    with pytest.MonkeyPatch.context() as mp:
        mp.delattr(Path, "is_junction")  # Simulate the Python 3.11 Windows limitation.
        with pytest.raises(BootstrapError, match="cannot be verified"):
            with instance_lock(directory, existing_only=True):
                pass
    assert lock.read_bytes() == b"\0"


def test_existing_only_nt_junction_probe_must_be_callable(tmp_path, monkeypatch):
    """A present-but-non-callable Path.is_junction must fail closed, not be
    silently tolerated by hasattr-style probing (batch A correction)."""
    if os.name != "nt":
        pytest.skip("NT junction-capability probe is Windows-only")
    with instance_lock(tmp_path):
        pass
    lock = tmp_path / ".management.lock"
    before_bytes = lock.read_bytes()
    before_mode = stat.S_IMODE(lock.stat().st_mode)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(Path, "is_junction", "not-callable")
        with pytest.raises(BootstrapError, match="cannot be verified"):
            with instance_lock(tmp_path, existing_only=True):
                pass
    assert lock.read_bytes() == before_bytes
    assert stat.S_IMODE(lock.stat().st_mode) == before_mode
    # The real callable probe still works after the patch is undone.
    with instance_lock(tmp_path, existing_only=True):
        pass


def test_existing_only_rechecks_shape_and_identity_on_opened_fd(tmp_path, monkeypatch):
    """The borrowed FD recheck rejects a post-open shape drift (nlink) and an
    identity swap, without touching bytes or the lock's real metadata."""
    with instance_lock(tmp_path):
        pass
    lock = tmp_path / ".management.lock"
    before_bytes = lock.read_bytes()
    before_stat = lock.stat()

    real_fstat = os.fstat

    def _shape(info, *, nlink=None, ino=None):
        # os.stat_result cannot be constructed positionally; mirror the
        # attributes the recheck reads.
        from types import SimpleNamespace
        return SimpleNamespace(st_mode=info.st_mode, st_ino=info.st_ino if ino is None else ino,
                              st_dev=info.st_dev, st_size=info.st_size,
                              st_nlink=info.st_nlink if nlink is None else nlink)

    def drifted(descriptor):
        return _shape(real_fstat(descriptor), nlink=real_fstat(descriptor).st_nlink + 1)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(bootstrap_module.os, "fstat", drifted)
        with pytest.raises(BootstrapError, match="ordinary, unlinked"):
            with instance_lock(tmp_path, existing_only=True):
                pass

    def swapped(descriptor):
        return _shape(real_fstat(descriptor), ino=real_fstat(descriptor).st_ino + 1)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(bootstrap_module.os, "fstat", swapped)
        with pytest.raises(BootstrapError, match="identity changed"):
            with instance_lock(tmp_path, existing_only=True):
                pass

    assert lock.read_bytes() == before_bytes
    after = lock.stat()
    assert (after.st_ino, after.st_dev, after.st_size) == (before_stat.st_ino, before_stat.st_dev, before_stat.st_size)
    with instance_lock(tmp_path, existing_only=True):
        pass  # Still borrowable: neither recheck wrote or corrupted anything.


def _privacy_view(info, *, mode=None, uid=None):
    """Synthetic POSIX privacy view of a real stat object for borrow-gate
    probes: every real stat field is carried over and only the owner/mode
    fields are replaced. Windows metadata is never modified."""
    from types import SimpleNamespace
    view = SimpleNamespace(**{
        name: getattr(info, name)
        for name in dir(info)
        if name.startswith("st_") and not callable(getattr(info, name))
    })
    if mode is not None:
        view.st_mode = (info.st_mode & ~0o7777) | mode
    if uid is not None:
        view.st_uid = uid
    return view


class _SyntheticPosixOs:
    """Module-view proxy presenting a synthetic POSIX identity to the
    bootstrap module only: overrides win, everything else forwards to the
    real os module. The real os module (and pathlib) is never patched, so
    Windows path behavior is untouched."""

    def __init__(self, real, **overrides):
        self.__dict__["_real"] = real
        self.__dict__.update(overrides)

    def __getattr__(self, name):
        return getattr(self.__dict__["_real"], name)


def test_existing_only_preflight_posix_privacy_gate_fails_before_open(tmp_path):
    """The borrow preflight enforces the shared canonical POSIX owner/0600
    gate on the lstat: a world-readable or foreign-owned lock is refused
    before the lock FD is opened, with no bytes or metadata change."""
    with instance_lock(tmp_path):
        pass
    lock = tmp_path / ".management.lock"
    before_bytes = lock.read_bytes()
    before_stat = lock.stat()
    opens: list = []
    real_uid = 4242
    real_open = os.open
    real_lstat = os.lstat

    def drifted_lstat(path):
        info = real_lstat(path)
        mode = 0o700 if stat.S_ISDIR(info.st_mode) else 0o644
        return _privacy_view(info, mode=mode, uid=real_uid)

    def probe_open(path, flags, *args, **kwargs):
        opens.append(str(path))
        return real_open(path, flags, *args, **kwargs)

    synthetic = _SyntheticPosixOs(
        os, name="posix", getuid=lambda: real_uid,
        lstat=drifted_lstat, open=probe_open,
    )
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(bootstrap_module, "os", synthetic)
        with pytest.raises(BootstrapError, match="current-user-owned 0600"):
            with instance_lock(tmp_path, existing_only=True):
                pass
    assert opens == []  # Refused before the lock FD was opened.
    assert lock.read_bytes() == before_bytes
    after = lock.stat()
    assert (after.st_ino, after.st_dev, after.st_size) == (before_stat.st_ino, before_stat.st_dev, before_stat.st_size)


def test_existing_only_borrowed_fd_rechecks_posix_privacy(tmp_path):
    """The opened-FD recheck enforces the same canonical POSIX owner/0600 gate
    as the preflight: a post-open mode drift and an owner swap each fail closed
    before any OS lock acquisition, the descriptor is closed, and the lock's
    real bytes/metadata are untouched. Simulated with synthetic stat objects;
    the Windows filesystem itself is never modified."""
    with instance_lock(tmp_path):
        pass
    lock = tmp_path / ".management.lock"
    before_bytes = lock.read_bytes()
    before_stat = lock.stat()
    real_uid = 4242
    real_fstat = os.fstat
    real_lstat = os.lstat
    real_close = os.close
    closes: list = []

    def canonical_lstat(path):
        info = real_lstat(path)
        mode = 0o700 if stat.S_ISDIR(info.st_mode) else 0o600
        return _privacy_view(info, mode=mode, uid=real_uid)

    def probe_close(fd):
        closes.append(fd)
        return real_close(fd)

    def drifted_fstat(descriptor, mode=0o600, uid=None):
        return _privacy_view(real_fstat(descriptor), mode=mode,
                             uid=real_uid if uid is None else uid)

    # Post-open mode drift: preflight passed (canonical view), FD says 0644.
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(bootstrap_module, "os", _SyntheticPosixOs(
            os, name="posix", getuid=lambda: real_uid,
            lstat=canonical_lstat, close=probe_close,
            fstat=lambda fd: drifted_fstat(fd, mode=0o644),
        ))
        with pytest.raises(BootstrapError, match="current-user-owned 0600"):
            with instance_lock(tmp_path, existing_only=True):
                pass
    assert len(closes) == 1  # The borrowed FD was closed on failure.

    # Owner swap: canonical mode, foreign UID.
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(bootstrap_module, "os", _SyntheticPosixOs(
            os, name="posix", getuid=lambda: real_uid,
            lstat=canonical_lstat, close=probe_close,
            fstat=lambda fd: drifted_fstat(fd, mode=0o600, uid=real_uid + 1),
        ))
        with pytest.raises(BootstrapError, match="current-user-owned 0600"):
            with instance_lock(tmp_path, existing_only=True):
                pass
    assert len(closes) == 2

    assert lock.read_bytes() == before_bytes
    after = lock.stat()
    assert (after.st_ino, after.st_dev, after.st_size) == (before_stat.st_ino, before_stat.st_dev, before_stat.st_size)
    with instance_lock(tmp_path, existing_only=True):
        pass  # Still borrowable: neither recheck wrote or corrupted anything.


def test_existing_only_borrowed_fd_privacy_gate_unchanged_on_nt(tmp_path):
    """NT borrows use current OS access with no ACL mutation: the shared gate
    is a no-op on Windows even for foreign-looking synthetic metadata, and a
    canonical borrow still succeeds end to end."""
    with instance_lock(tmp_path):
        pass
    lock = tmp_path / ".management.lock"
    before_bytes = lock.read_bytes()
    from types import SimpleNamespace
    foreign = SimpleNamespace(st_mode=0o100644, st_uid=999999)
    assert bootstrap_module._borrowed_lock_privacy(foreign) is None  # NT no-op.
    with instance_lock(tmp_path, existing_only=True):
        pass
    assert lock.read_bytes() == before_bytes
