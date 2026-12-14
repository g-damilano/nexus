"""Private namespace worker for LinuxNamespaceProbe, not a management entrypoint.

Reuses the canonical ConnectionExecutor for OpenVPN. DNS/TLS checks ONLY use
numeric destinations and SO_BINDTODEVICE; there is no ambient/default-route or
proxy fallback. Its installed Linux execution remains unqualified until an
explicitly authorized isolated-platform replay.
"""
from __future__ import annotations

import asyncio
from contextlib import chdir
from dataclasses import replace
from hashlib import sha256
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import time


def _identity(path):
    info = os.stat(path)
    return info.st_dev, info.st_ino


def _isolated(expected):
    return (sys.platform == "linux"
            and tuple(expected) == _identity("/proc/self/ns/net")
            and _identity("/proc/self/ns/net") != _identity(f"/proc/{os.getppid()}/ns/net"))


def _json_ip(*args):
    result = subprocess.run(
        ["/usr/sbin/ip", "-j", *args], capture_output=True, timeout=5, check=True)
    if len(result.stdout) > 65536:
        raise ValueError("probe_inspection_failed")
    return json.loads(result.stdout)


def _interface(connection):
    name = connection.interface_name
    if (connection.process.returncode is not None or not connection.ready.done()
            or connection.ready.cancelled() or connection.ready.exception() is not None
            or not isinstance(name, str) or name == "lo"
            or not re.fullmatch(r"[A-Za-z0-9_.-]{1,15}", name)):
        raise ValueError("probe_tunnel_unavailable")
    rows = _json_ip("address", "show", "dev", name)
    if (len(rows) != 1 or rows[0].get("ifname") != name
            or "UP" not in rows[0].get("flags", [])
            or "POINTOPOINT" not in rows[0].get("flags", [])
            or not any(a.get("family") == "inet" and a.get("scope") == "global"
                       for a in rows[0].get("addr_info", []))):
        raise ValueError("probe_tunnel_unavailable")
    return name


def _route(interface, address):
    rows = _json_ip("route", "get", address)
    if (len(rows) != 1 or rows[0].get("dev") != interface
            or rows[0].get("type", "unicast") != "unicast"):
        raise ValueError("probe_route_unbound")


def _bound_socket(interface, address, port):
    _route(interface, address)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.settimeout(5)
        # Failure is fatal. Do not retry without device binding.
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, interface.encode() + b"\0")
        sock.connect((str(ipaddress.IPv4Address(address)), port))
        return sock
    except BaseException:
        sock.close()
        raise


def _receive(sock, count):
    result = bytearray()
    while len(result) < count:
        block = sock.recv(count - len(result))
        if not block:
            raise ValueError("probe_short_response")
        result.extend(block)
    return bytes(result)


def _dns_name(packet, offset):
    labels, seen, end = [], set(), None
    while True:
        if offset in seen or offset >= len(packet) or len(seen) > 128:
            raise ValueError("probe_dns_rejected")
        seen.add(offset)
        length = packet[offset]
        if length & 0xC0 == 0xC0:
            if offset + 1 >= len(packet):
                raise ValueError("probe_dns_rejected")
            end = end if end is not None else offset + 2
            offset = ((length & 0x3F) << 8) | packet[offset + 1]
            continue
        if length & 0xC0 or offset + length + 1 > len(packet):
            raise ValueError("probe_dns_rejected")
        offset += 1
        if not length:
            return ".".join(labels).lower(), end if end is not None else offset
        labels.append(packet[offset:offset + length].decode("ascii"))
        offset += length


def _dns_answer(packet, transaction, hostname, address):
    if len(packet) < 12:
        return False
    tx, flags, questions, answers, authority, additional = struct.unpack("!6H", packet[:12])
    if tx != transaction or flags & 0xFA0F != 0x8000 or questions != 1 or not 0 < answers <= 64:
        return False
    question, offset = _dns_name(packet, 12)
    if question != hostname.lower() or packet[offset:offset + 4] != b"\0\1\0\1":
        return False
    offset += 4
    if answers + authority + additional > 128:
        return False
    matched = False
    try:
        for index in range(answers + authority + additional):
            name, offset = _dns_name(packet, offset)
            kind, klass, _, size = struct.unpack("!HHIH", packet[offset:offset + 10])
            offset += 10
            if offset + size > len(packet):
                return False
            if (index < answers and name == hostname.lower() and kind == klass == 1 and size == 4
                    and packet[offset:offset + 4] == ipaddress.IPv4Address(address).packed):
                matched = True
            offset += size
    except (ValueError, struct.error, UnicodeError):
        return False
    return matched and offset == len(packet)


def _dns(interface, destination):
    transaction = secrets.randbelow(65536)
    name = b"".join(bytes([len(part)]) + part.encode("ascii")
                    for part in destination.hostname.split(".")) + b"\0"
    query = struct.pack("!6H", transaction, 0x100, 1, 0, 0, 0) + name + b"\0\1\0\1"
    with _bound_socket(interface, destination.dns_server, 53) as sock:
        sock.sendall(struct.pack("!H", len(query)) + query)
        size = struct.unpack("!H", _receive(sock, 2))[0]
        if size > 8192:
            raise ValueError("probe_dns_rejected")
        if not _dns_answer(_receive(sock, size), transaction, destination.hostname, destination.address):
            raise ValueError("probe_dns_rejected")


def _traffic(interface, destination):
    context = ssl.create_default_context()
    with _bound_socket(interface, destination.address, destination.port) as raw:
        with context.wrap_socket(raw, server_hostname=destination.hostname) as sock:
            request = (f"GET {destination.path} HTTP/1.1\r\n"
                       f"Host: {destination.hostname}:{destination.port}\r\nConnection: close\r\n\r\n")
            sock.sendall(request.encode("ascii"))
            response = http.client.HTTPResponse(sock)
            response.begin()
            if not 200 <= response.status < 300:
                raise ValueError("probe_https_rejected")
            response.read(4096)


def _read():
    raw = sys.stdin.buffer.readline(16385)
    if not raw or len(raw) > 16384 or not raw.endswith(b"\n"):
        raise ValueError("probe_protocol_rejected")
    return json.loads(raw)


def _freeze_profile(inventory, endpoint, record, directory):
    """Copy approved profile/dependency bytes; execute only that private bundle."""
    from nexus.utilities.profile_inventory import ProfileInventory
    from nexus.utilities.vpn_registry import VPNRegistry
    root = inventory.registry.regions_dir.absolute()
    relative = endpoint.ovpn_path.absolute().relative_to(root)
    files = [(relative, record.profile_sha256)]
    files.extend((Path(dep.relative_path), dep.sha256) for dep in record.dependencies)
    destination = Path(directory)
    for name, expected in files:
        data = inventory._read(root / name)
        if sha256(data).hexdigest() != expected:
            raise ValueError("probe_profile_changed")
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
        path.chmod(0o400)
    selected = replace(endpoint, ovpn_path=destination / relative)
    copied = ProfileInventory(VPNRegistry(regions_dir=destination, dry_run=True),
                              allow_managed_auth=True).inspect(selected)
    if copied.status != "static_valid" or copied.evidence_sha256 != record.evidence_sha256:
        raise ValueError("probe_profile_changed")
    return selected


async def _run(request, emit):
    # Imports occur only after namespace/expiry guards in main. Logger output is
    # redirected into private disposable state, never into protocol or host logs.
    from .namespace_probe import ProbeDestination
    from nexus.executors.connection_executor import ConnectionExecutor
    from nexus.utilities.credentials_store import CredentialsStore
    from nexus.utilities.profile_inventory import ProfileInventory
    from nexus.utilities.vpn_registry import VPNRegistry

    def guard():
        expiry = request["expires_at"]
        if (type(expiry) not in (int, float) or not time.time() < expiry <= time.time() + 300
                or not _isolated(request["namespace_identity"])):
            raise ValueError("probe_authority_expired")

    guard()
    destination = ProbeDestination(**request["destination"])
    registry = VPNRegistry(regions_dir=request["profiles_path"], dry_run=True)
    endpoint = next(e for e in registry.get_endpoints("*", ordered=False)
                    if e.endpoint_id == request["endpoint_id"])
    inventory = ProfileInventory(registry, allow_managed_auth=True)
    record = inventory.inspect(endpoint)
    if record.status != "static_valid" or record.evidence_sha256 != request["profile_fingerprint"]:
        raise ValueError("probe_profile_changed")
    credentials = request["credentials"]
    if (not isinstance(credentials, list) or len(credentials) != 2
            or any(not isinstance(c, str) or not c or len(c) > 4096
                   or any(x in c for x in ("\r", "\n", "\0")) for c in credentials)):
        raise ValueError("probe_credentials_rejected")
    bundle = tempfile.TemporaryDirectory(prefix="nexus-probe-profiles-")
    executor = None
    nonce = request["nonce"]
    try:
        selected = _freeze_profile(inventory, endpoint, record, bundle.name)
        store = CredentialsStore(dry_run=False)
        store.set_credentials(endpoint.endpoint_id, *credentials)
        # Pushed defaults are permitted ONLY inside the verified child netns.
        # The canonical runtime's host-safe default is unchanged. DNS state is
        # bound to this attempt's private bundle, so an inherited
        # NEXUS_DNS_STATE or the shared global default is never read or
        # contaminated; bundle.cleanup() in the finally below removes the
        # file together with the bundle after executor shutdown.
        executor = ConnectionExecutor(credentials_store=store, dry_run=False,
                                      ignore_redirect_gateway=False,
                                      state_path=Path(bundle.name) / "dns-state.json")
        guard()
        # OpenVPN resolves relative certificate paths from its process cwd.
        # Only the short-lived worker changes cwd; the main runtime never does.
        with chdir(selected.ovpn_path.parent):
            await executor.connect(selected)
        guard()
        emit({"nonce": nonce, "state": "ready"})
        for check in ("authentication", "tunnel", "dns", "traffic"):
            command = await asyncio.to_thread(_read)
            if command == {"nonce": nonce, "close": True}:
                break
            if command != {"nonce": nonce, "check": check}:
                raise ValueError("probe_check_order_rejected")
            guard()
            current = inventory.inspect(endpoint)
            if current.status != "static_valid" or current.evidence_sha256 != record.evidence_sha256:
                raise ValueError("probe_profile_changed")
            interface = _interface(executor._connections[endpoint.endpoint_id])
            if check == "dns":
                _dns(interface, destination)
            elif check == "traffic":
                _traffic(interface, destination)
            guard()
            emit({"nonce": nonce, "check": check, "passed": True})
        else:
            if await asyncio.to_thread(_read) != {"nonce": nonce, "close": True}:
                raise ValueError("probe_protocol_rejected")
    finally:
        if executor is not None:
            await executor.shutdown()
        bundle.cleanup()
    emit({"nonce": nonce, "state": "closed"})


def main():
    # No argument can turn off namespace verification. A copied host namespace
    # identity is insufficient: the worker's parent must be outside this netns.
    request = _read()
    if not _isolated(request.get("namespace_identity", ())):
        return 2
    output = sys.stdout
    with tempfile.TemporaryDirectory(prefix="nexus-isolated-probe-") as directory:
        os.environ["NEXUS_LOG_DIR"] = directory
        with open(os.devnull, "w") as sink:
            sys.stdout = sink
            try:
                def emit(value):
                    output.write(json.dumps(value) + "\n")
                    output.flush()
                asyncio.run(_run(request, emit))
            except BaseException:
                # No raw exception, OpenVPN output or credential text escapes.
                emit({"state": "failed"})
                return 1
            finally:
                sys.stdout = output
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
