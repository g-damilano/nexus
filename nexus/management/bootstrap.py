"""Local management bootstrap. Never constructs or starts the routing runtime.

Fresh instances open with browser-side administrator password setup. No
bootstrap token is issued, printed or stored, and no token is ever accepted.
Configured administrator passwords and device sessions persist across
management restarts. The encryption key is private instance state, not a
browser credential or an environment-wide default.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import ipaddress
import os
from pathlib import Path
import stat
import sys
import uuid

from cryptography.fernet import Fernet


class BootstrapError(ValueError):
    """An actionable startup error with no secret material."""


def _private_permissions(path: Path, *, directory: bool = False) -> None:
    if os.name != "nt":
        if path.stat().st_uid != os.getuid():
            raise BootstrapError("Management state must be owned by the current user.")
        path.chmod(0o700 if directory else 0o600)
        return
    # chmod on Windows does not restrict read access. Use a protected DACL:
    # current process user and SYSTEM only, with inheritance for directories.
    import ctypes
    from ctypes import wintypes

    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    token = wintypes.HANDLE()
    size = wintypes.DWORD()
    sid_text = wintypes.LPWSTR()
    descriptor = ctypes.c_void_p()
    advapi.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    advapi.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    advapi.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR)]
    advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
    ]
    advapi.SetFileSecurityW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_void_p]
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    try:
        if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 0x0008, ctypes.byref(token)):
            raise OSError
        advapi.GetTokenInformation(token, 1, None, 0, ctypes.byref(size))
        data = ctypes.create_string_buffer(size.value)
        if not advapi.GetTokenInformation(token, 1, data, size, ctypes.byref(size)):
            raise OSError
        sid = ctypes.cast(data, ctypes.POINTER(ctypes.c_void_p))[0]
        if not advapi.ConvertSidToStringSidW(sid, ctypes.byref(sid_text)):
            raise OSError
        inheritance = "OICI" if directory else ""
        sddl = f"D:P(A;{inheritance};FA;;;SY)(A;{inheritance};FA;;;{sid_text.value})"
        if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl, 1, ctypes.byref(descriptor), None,
        ):
            raise OSError
        if not advapi.SetFileSecurityW(str(path), 0x80000004, descriptor):
            raise OSError
    except OSError:
        raise BootstrapError("Cannot protect management state. Use private local storage with ACL support.") from None
    finally:
        if descriptor:
            kernel.LocalFree(descriptor)
        if sid_text:
            kernel.LocalFree(ctypes.cast(sid_text, ctypes.c_void_p))
        if token:
            kernel.CloseHandle(token)


def _unlinked(path: Path) -> None:
    for candidate in (path, *path.parents):
        if candidate.is_symlink() or (
            hasattr(candidate, "is_junction") and candidate.is_junction()
        ):
            raise BootstrapError("Linked management state paths are not supported.")


def private_write(path: Path, content: bytes, *, create_only: bool = False) -> None:
    """Write private state without following links; existing content is not logged."""
    _unlinked(path)
    flags = os.O_WRONLY | os.O_CREAT | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    flags |= os.O_EXCL if create_only else os.O_TRUNC
    descriptor = os.open(path, flags, 0o600)
    try:
        _private_permissions(path)
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)


def _borrowed_lock_requirements(info: os.stat_result) -> None:
    """Ordinary, single-linked, nonempty canonical lock shape."""
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise BootstrapError("Management lock must be an ordinary, unlinked file.")
    if info.st_size == 0:
        raise BootstrapError("Management state lock must be nonempty.")


def _borrowed_lock_privacy(info: os.stat_result) -> None:
    """Canonical POSIX current-user-owned 0600 gate for the borrowed lock.

    Shared by the preflight lstat check and the opened-FD recheck so both
    enforce the same gate with no duplicated drift. No-op on Windows: NT
    borrows use current OS access with no ACL mutation and no invented
    ownership proof, so no mode-bit proof is claimed there.
    """
    if os.name == "nt":
        return
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
        raise BootstrapError("Management state lock must be current-user-owned 0600.")


def _borrow_preflight(directory: Path, lock: Path) -> os.stat_result:
    """Strict preflight for an existing_only borrow; no filesystem mutation.

    Fails closed before any change when the directory is missing, not a
    directory, or linked, when the lock is missing, not ordinary, linked or
    empty, or (POSIX only) when the directory/lock deviate from the canonical
    current UID and 0700/0600 modes. Windows borrows use current OS access
    with no ACL mutation and no invented NT ownership proof. A non-callable
    Path.is_junction on Windows (the Python 3.11 limitation) refuses here
    instead of silently inheriting the weaker default capability probe.
    """
    if os.name == "nt" and not callable(getattr(Path, "is_junction", None)):
        raise BootstrapError(
            "Linked management state paths cannot be verified on this Python; "
            "borrowed locks require Python 3.12 or newer on Windows.")
    _unlinked(directory)
    try:
        directory_info = os.lstat(directory)
    except OSError:
        raise BootstrapError("Management state directory does not exist.") from None
    if not stat.S_ISDIR(directory_info.st_mode):
        raise BootstrapError("Management state directory does not exist.") from None
    _unlinked(lock)
    try:
        lock_info = os.lstat(lock)
    except OSError:
        raise BootstrapError("Management state lock does not exist.") from None
    _borrowed_lock_requirements(lock_info)
    if os.name != "nt":
        if directory_info.st_uid != os.getuid() or stat.S_IMODE(directory_info.st_mode) != 0o700:
            raise BootstrapError("Management state directory must be current-user-owned 0700.")
    _borrowed_lock_privacy(lock_info)  # Same gate as the opened-FD recheck.
    return lock_info


@contextmanager
def instance_lock(directory: Path | str, *, existing_only: bool = False):
    """Hold an OS-released lock for CLI lifetime, including first-run setup.

    existing_only=True borrows an ALREADY initialized canonical lock: no
    directory creation, lock creation, zero-byte initialization, chmod/chown/
    DACL application or other file-byte writes. The default False behavior is
    unchanged for startup, recreation and admin CLI callers. The flag is not
    a public CLI option or a permission grant; callers must complete their
    own canonical preflight before borrowing.
    """
    if not isinstance(existing_only, bool):
        raise BootstrapError("instance_lock existing_only must be a bool.")
    directory = Path(directory).absolute()
    path = directory / ".management.lock"
    borrowed_info = None
    if existing_only:
        borrowed_info = _borrow_preflight(directory, path)
        descriptor = os.open(
            path,
            os.O_RDWR | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0),
        )
    else:
        _unlinked(directory)
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        _private_permissions(directory, directory=True)
        _unlinked(path)
        descriptor = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
    locked = False
    try:
        if borrowed_info is not None:
            opened_info = os.fstat(descriptor)
            if (opened_info.st_dev, opened_info.st_ino) != (borrowed_info.st_dev, borrowed_info.st_ino):
                raise BootstrapError("Management lock identity changed while opening.")
            _borrowed_lock_requirements(opened_info)  # Recheck shape on the opened FD.
            _borrowed_lock_privacy(opened_info)  # Recheck canonical POSIX owner/0600.
        else:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode) or os.fstat(descriptor).st_nlink != 1:
                raise BootstrapError("Management lock must be an ordinary, unlinked file.")
            _private_permissions(path)
            if os.fstat(descriptor).st_size == 0:
                os.write(descriptor, b"\0")
        os.lseek(descriptor, 0, os.SEEK_SET)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            locked = True
        except OSError:
            raise BootstrapError("Management is already using this state directory. Stop that instance before restarting.") from None
        yield
    finally:
        if locked:
            os.lseek(descriptor, 0, os.SEEK_SET)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


class BootstrapState:
    """Private state paths only. No key or secret material in repr.

    token_path/auth_path are inert legacy references: older versions issued a
    one-time bootstrap token there. Current versions never write, read or
    accept them; any such file is left untouched and unusable.
    """

    def __init__(self, directory: Path):
        self.directory = directory
        self.identity_path = directory / "instance-id"
        self.key_path = directory / "credential.key"
        self.token_path = directory / "bootstrap-token"
        self.auth_path = directory / "bootstrap-auth.json"
        self.config_path = directory / "configuration.json"
        self.profiles_path = directory / "profiles"


def prepare_state(directory: Path | str, *, admin_recovery: bool = False) -> BootstrapState:
    """Initialize empty storage, preserving identity, key and existing configuration.

    Must be called once per management process, not once per request. Existing
    instance secret loss is an error, not permission to silently rotate its key.
    Fresh unconfigured instances receive no bootstrap credential of any kind;
    the first administrator password is created in the browser first-run screen.
    """
    directory = Path(directory).absolute()
    _unlinked(directory)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    _private_permissions(directory, directory=True)
    state = BootstrapState(directory)
    if os.path.lexists(directory / ".recreation-incomplete"):
        raise BootstrapError("Incomplete state recreation. Keep this directory for recovery review; do not start it.")
    for path in directory.iterdir():
        _unlinked(path)
        if path.is_file():
            if not stat.S_ISREG(path.stat().st_mode) or path.stat().st_nlink != 1:
                raise BootstrapError("Management state must contain ordinary, unlinked files.")
            _private_permissions(path)
    if state.identity_path.exists() != state.key_path.exists():
        raise BootstrapError("Incomplete instance identity/key. Restore the matching private state backup.")
    if not state.identity_path.exists():
        private_write(state.key_path, Fernet.generate_key() + b"\n", create_only=True)
        private_write(state.identity_path, (str(uuid.uuid4()) + "\n").encode(), create_only=True)
    try:
        uuid.UUID(state.identity_path.read_text().strip())
        Fernet(state.key_path.read_bytes().strip())
    except (ValueError, OSError, TypeError):
        raise BootstrapError("Invalid instance identity/key. Restore the matching private state backup.") from None
    if not state.config_path.exists():
        private_write(
            state.config_path,
            b'{"host":"127.0.0.1","port_map":{},"services":{}}\n',
            create_only=True,
        )
    state.profiles_path.mkdir(mode=0o700, exist_ok=True)
    _private_permissions(state.profiles_path, directory=True)
    from .admin_auth import AdminAuthentication
    admin = AdminAuthentication(state.directory)
    if admin.configured and not admin_recovery:
        admin.load()  # Missing/corrupt password state never falls back to any bootstrap credential.
    return state


def insecure_lan_scope(address=None, network=None):
    """Explicit RFC1918 IPv4 HTTP exception, never a wildcard/default exposure."""
    if address is None and network is None:
        return None, None
    try:
        if not isinstance(address, str) or not isinstance(network, str):
            raise ValueError()
        host = ipaddress.IPv4Address(address)
        subnet = ipaddress.IPv4Network(network, strict=True)
        private = tuple(ipaddress.IPv4Network(value) for value in (
            "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
        if (not any(subnet.subnet_of(block) for block in private)
                or host not in subnet or host in (subnet.network_address, subnet.broadcast_address)):
            raise ValueError()
    except (TypeError, ValueError):
        raise ValueError("Explicit private IPv4 LAN address and matching network are required.") from None
    return str(host), subnet


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Start protected local Nexus management (no VPN).")
    parser.add_argument(
        "--state-dir", "--data-dir", dest="state_dir", type=Path,
        default=None,
        help="Private persistent state directory (or NEXUS_STATE_DIR)",
    )
    parser.add_argument("--port", type=int, default=8765, help="Local management port (default: 8765)")
    parser.add_argument("--insecure-lan-address",
                        help="Opt in to plaintext HTTP on this exact private IPv4 address")
    parser.add_argument("--insecure-lan-network",
                        help="Required explicit allowed client IPv4 CIDR for insecure LAN HTTP")
    parser.add_argument("--container-gateway", action="store_true",
                         help="Explicit Docker-only transport; requires host-loopback-only port publication")
    parser.add_argument("--container-first-setup", action="store_true",
                        help="Installer-supplied explicit first-setup mode for container transport: asserts the "
                         "deployment publishes the gateway port on host loopback only. Not a secret; no expiry. "
                         "Requires --container-gateway.")
    parser.add_argument("--recreate-from", type=Path,
                        help="Expert offline recovery: copy stopped canonical critical state to an absent explicit --state-dir")
    args = parser.parse_args(argv)
    try:
        lan_address, lan_network = insecure_lan_scope(
            args.insecure_lan_address, args.insecure_lan_network)
    except ValueError as exc:
        parser.error(str(exc))
    if lan_address and (args.container_gateway or args.recreate_from is not None):
        parser.error("Insecure LAN HTTP cannot be combined with container transport or state recreation.")
    if args.container_first_setup and not args.container_gateway:
        parser.error("--container-first-setup requires explicit --container-gateway transport.")
    if not 1 <= args.port <= 65535:
        parser.error("--port must be from 1 to 65535")
    if args.recreate_from is not None and (args.state_dir is None or args.container_gateway):
        parser.error("--recreate-from requires explicit --state-dir and local management transport")
    if args.state_dir is None:
        args.state_dir = Path(os.environ.get("NEXUS_STATE_DIR", str(Path.home() / ".nexus-management")))
    try:
        if args.recreate_from is not None:
            from .state_recreation import recreate_state
            recreate_state(args.recreate_from, args.state_dir)
        if args.container_gateway:
            from .container_transport import serve
            return serve(args.state_dir, args.port,
                         local_owner_setup=args.container_first_setup)
        from aiohttp import web
        from .server import create_app
        from .integration import build_trusted_control_factory

        with instance_lock(args.state_dir):
            state = prepare_state(args.state_dir)
            control_factory = build_trusted_control_factory(state.identity_path, state.key_path)
            app = (create_app(state, port=args.port, control_factory=control_factory,
                              insecure_lan_address=lan_address, insecure_lan_network=str(lan_network))
                   if lan_address else create_app(state, port=args.port, control_factory=control_factory))
            def ready(_banner: str) -> None:
                # aiohttp calls this only after its listening sites have started.
                # A failed bind must not print a seemingly usable entry point.
                print(f"Local management: http://127.0.0.1:{args.port}/")
                if lan_address:
                    print(f"WARNING: plaintext LAN management: http://{lan_address}:{args.port}/")
                    print(f"Allowed LAN clients: {lan_network}. Login/session/credentials are not encrypted in transit.")
                from .admin_auth import AdminAuthentication
                if AdminAuthentication(state.directory).configured:
                    print("Administrator password sign-in. Sessions survive management restarts. No VPN is started.")
                else:
                    print("First run: open the URL above and create your administrator password. No VPN is started.")
            web.run_app(app, host=(["127.0.0.1", lan_address] if lan_address else "127.0.0.1"),
                        port=args.port, access_log=None, print=ready)
    except BootstrapError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except OSError:
        print(
            "Cannot start local management. Check private storage permissions and whether "
            "the port is occupied; retry with --port <unused-port>.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
