#!/usr/bin/env python3
"""Exercise the connection executor pipeline with synthetic or real OpenVPN flows.

The helper mirrors the production wiring by instantiating a ``NexusRuntime`` and
``ConnectionExecutor`` backed by a fabricated ``.ovpn`` profile. Credentials are
loaded into the in-memory store, ``_warm_initial_connections`` is executed, and a
dummy ``perform_connection`` call is issued so operators can validate credential
and configuration plumbing end-to-end. When ``--real-openvpn`` is provided the
script will hand the supplied ``.ovpn`` profile to the actual ``openvpn``
binary. Pair it with ``--target-url`` to drive the same HTTP request flow that
the runtime executes; otherwise outbound requests are short-circuited with a
synthetic response so the helper remains safe to run on any workstation.
"""

from __future__ import annotations

import argparse
import asyncio
import asyncio.subprocess
import contextlib
import ipaddress
import socket
import shutil
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
import types
from typing import Any, Iterable, Iterator

try:
    import aiodns  # type: ignore[import]
except Exception:  # pragma: no cover - optional dependency
    aiodns = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from nexus.controllers.connection_controller import ConnectionController
from nexus.debug.connection_flow_tracer import ConnectionFlowTracer
from nexus.runtime import NexusRuntime
from nexus.runtime_config import RoleCounts
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.proxy.proxy_controller import ProxyController
from nexus.wrappers.http_wrapper import HTTPWrapper
from yarl import URL

# ``tests.test_connection_executor`` already ships compact helpers that
# fabricate EndpointInfo objects and fake ``_VPNConnection`` instances. Reuse
# them so the behaviour matches our unit tests.
from tests.test_connection_executor import _create_endpoint, _stub_connection


@contextlib.contextmanager
def _temporary_method(
    obj: object, name: str, func: types.FunctionType | types.MethodType
) -> Iterator[None]:
    """Temporarily replace ``obj.name`` with ``func`` and restore afterwards."""

    sentinel = object()
    original = getattr(obj, name, sentinel)
    setattr(obj, name, types.MethodType(func, obj))
    try:
        yield
    finally:
        if original is sentinel:
            delattr(obj, name)
        else:
            setattr(obj, name, original)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Create a synthetic VPN endpoint and validate credential plumbing "
            "without launching a real OpenVPN daemon."
        )
    )
    parser.add_argument(
        "--region",
        default="debug-region",
        help="Logical region name to attach the fabricated endpoint to.",
    )
    parser.add_argument(
        "--endpoint-id",
        default="debug-endpoint",
        help="Endpoint identifier suffix (combined with the region for the full ID).",
    )
    parser.add_argument(
        "--hostname",
        default="debug.example.internal",
        help="Hostname associated with the synthetic endpoint.",
    )
    parser.add_argument(
        "--username",
        required=True,
        help="Username to store in the in-memory CredentialsStore.",
    )
    parser.add_argument(
        "--password",
        required=True,
        help="Password to store in the in-memory CredentialsStore.",
    )
    parser.add_argument(
        "--transaction-id",
        default="debug-tx",
        help="Identifier used for the dummy perform_connection call.",
    )
    parser.add_argument(
        "--attempts",
        type=int,
        default=1,
        help="Number of perform_connection attempts to execute in sequence.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=1080,
        help="Synthetic listener port used to seed the runtime's port map.",
    )
    parser.add_argument(
        "--ovpn-file",
        type=Path,
        help="Path to an existing .ovpn profile that should be exercised.",
    )
    parser.add_argument(
        "--real-openvpn",
        action="store_true",
        help=(
            "Invoke the real openvpn binary instead of the synthetic stub. "
            "Requires --ovpn-file to point at a valid configuration."
        ),
    )
    parser.add_argument(
        "--retain-tmp",
        action="store_true",
        help="Keep the temporary working directory for later inspection.",
    )
    parser.add_argument(
        "--via-controller",
        action="store_true",
        help=(
            "Route transactions through ConnectionController to mirror the runtime "
            "queueing and endpoint selection logic."
        ),
    )
    parser.add_argument(
        "--via-proxy",
        action="store_true",
        help=(
            "Exercise the full ProxyController pipeline (wrap -> transaction -> "
            "connection controllers) so the flow matches NexusRuntime end-to-end."
        ),
    )
    parser.add_argument(
        "--trace-flow",
        action="store_true",
        help=(
            "Emit a chronological trace of ConnectionExecutor activity so the "
            "sequence can be compared with runtime execution."
        ),
    )
    parser.add_argument(
        "--target-url",
        help=(
            "Issue a real HTTP transaction through the VPN using this absolute URL. "
            "When omitted the script returns synthetic results."
        ),
    )
    parser.add_argument(
        "--request-method",
        default="GET",
        help="HTTP method to use when --target-url is provided (default: GET).",
    )
    parser.add_argument(
        "--request-header",
        action="append",
        default=[],
        metavar="HEADER:VALUE",
        help=(
            "Custom request header applied when --target-url is provided. Repeat "
            "for multiple headers."
        ),
    )
    parser.add_argument(
        "--request-body",
        help="Literal body payload sent with the real transaction (UTF-8 encoded).",
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        help="Total timeout (in ms) applied to the real transaction.",
    )
    parser.add_argument(
        "--connect-timeout-ms",
        type=int,
        help="Connect timeout (in ms) applied to the real transaction.",
    )
    parser.add_argument(
        "--latency-threshold-ms",
        type=float,
        default=None,
        help=(
            "Override the latency viability threshold (in ms) enforced by the "
            "runtime. When omitted no latency limit is applied."
        ),
    )
    parser.add_argument(
        "--disable-verify-ssl",
        action="store_true",
        help="Disable TLS certificate verification for the real transaction.",
    )
    parser.add_argument(
        "--ping-host",
        action="append",
        default=[],
        metavar="HOST",
        help=(
            "Host or IP to ping once the VPN connection reports readiness. Repeat "
            "for multiple hosts."
        ),
    )
    parser.add_argument(
        "--ping-count",
        type=int,
        default=4,
        help="Number of ICMP echo requests per --ping-host (default: 4).",
    )
    parser.add_argument(
        "--disable-default-ping",
        action="store_true",
        help="Skip the default 8.8.8.8 latency check when --target-url is used.",
    )
    parser.add_argument(
        "--dns-test-host",
        help=(
            "Hostname to resolve for VPN diagnostics. Defaults to the --target-url "
            "host when available."
        ),
    )
    parser.add_argument(
        "--dns-timeout",
        type=float,
        default=5.0,
        help="Seconds to wait for DNS diagnostic lookups (default: 5.0).",
    )
    parser.add_argument(
        "--skip-dns-diagnostics",
        action="store_true",
        help="Do not perform resolver checks after warm-up succeeds.",
    )
    parser.add_argument(
        "--vpn-dns",
        action="append",
        default=[],
        metavar="IP",
        help=(
            "Manually inject one or more DNS servers into the active VPN session. "
            "Useful when the tunnel does not advertise resolvers but you know "
            "which addresses should be reachable (repeat for multiple entries)."
        ),
    )
    parser.add_argument(
        "--force-system-resolver",
        action="store_true",
        help="Clear captured VPN DNS servers so HTTP requests use the system resolver.",
    )
    parser.add_argument(
        "--require-vpn-dns",
        action="store_true",
        help="Abort if the VPN session does not report DNS servers in its logs.",
    )
    return parser.parse_args(argv)


def _apply_latency_threshold(metadata: dict[str, Any], threshold: float | None) -> None:
    """Update ``metadata`` with the optional latency viability threshold."""

    if threshold is None:
        metadata.pop("max_latency_ms", None)
    else:
        metadata["max_latency_ms"] = threshold


def _fabricate_endpoint(
    tmp_path: Path,
    region: str,
    endpoint_id: str,
    hostname: str,
    ovpn_source: Path | None,
) -> EndpointInfo:
    endpoint = _create_endpoint(tmp_path, hostname)
    if ovpn_source is not None:
        ovpn_contents = ovpn_source.read_text(encoding="utf-8")
        endpoint.ovpn_path.write_text(ovpn_contents, encoding="utf-8")
    full_id = f"{region}:{endpoint_id}"
    return replace(endpoint, endpoint_id=full_id, region=region, hostname=hostname)


def _parse_headers(values: Iterable[str]) -> dict[str, str]:
    headers: dict[str, str] = {}
    for raw in values:
        if ":" not in raw:
            raise SystemExit(f"Invalid header format (expected 'Key: Value'): {raw}")
        key, value = raw.split(":", 1)
        headers[key.strip()] = value.strip()
    return headers


async def _ping_host(host: str, count: int, *, interface: str | None = None) -> bool:
    host_display = host
    if interface:
        print(
            f"[+] Pinging {host_display} ({count} packets) via interface {interface}..."
        )
    else:
        print(f"[+] Pinging {host_display} ({count} packets)...")

    try:
        ip = ipaddress.ip_address(host)
        is_ipv6 = ip.version == 6
    except ValueError:
        is_ipv6 = False

    try:
        binary: list[str]
        if is_ipv6 and shutil.which("ping6"):
            binary = ["ping6"]
        else:
            binary = ["ping"]
            if is_ipv6:
                binary.append("-6")

        command = [*binary, "-c", str(max(count, 1))]
        if interface:
            command.extend(["-I", interface])
        command.append(host)

        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError:
        print("[!] ping utility is not available on this system.")
        return False

    stdout, stderr = await process.communicate()
    if stdout:
        print(stdout.decode("utf-8", errors="ignore"))
    if stderr:
        print(stderr.decode("utf-8", errors="ignore"))
    if process.returncode == 0:
        print(f"[+] ping {host_display} succeeded.")
        return True
    print(
        f"[!] ping {host_display} failed with exit code {process.returncode}."
    )
    return False


def _dump_resolv_conf() -> None:
    resolv_path = Path("/etc/resolv.conf")
    if not resolv_path.exists():
        print("[!] /etc/resolv.conf not found; skipping resolver dump.")
        return
    try:
        contents = resolv_path.read_text(encoding="utf-8")
    except Exception as exc:  # pragma: no cover - filesystem issues
        print(f"[!] Unable to read /etc/resolv.conf: {exc}")
        return
    print("[+] /etc/resolv.conf contents:")
    for line in contents.splitlines():
        print(f"    {line}")


async def _diagnose_dns(
    connection,
    host: str,
    timeout: float,
    *,
    attempt_vpn_resolution: bool,
    manual_dns: Iterable[str] | None = None,
) -> None:
    print(f"[+] Running DNS diagnostics for {host}")
    loop = asyncio.get_running_loop()
    system_infos: list[tuple[Any, ...]] | None = None
    system_ipv4_fallback = False
    try:
        system_infos = await asyncio.wait_for(
            loop.getaddrinfo(host, 80, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM),
            timeout=timeout,
        )
    except (asyncio.TimeoutError, socket.gaierror) as exc:
        print(
            "[!] System resolver lookup failed for "
            f"{host} using AF_UNSPEC: {exc}. Retrying with IPv4 only."
        )
        try:
            system_infos = await asyncio.wait_for(
                loop.getaddrinfo(
                    host,
                    80,
                    family=socket.AF_INET,
                    type=socket.SOCK_STREAM,
                ),
                timeout=timeout,
            )
        except Exception as retry_exc:
            print(
                "[!] System resolver IPv4-only retry failed for "
                f"{host}: {retry_exc}"
            )
        else:
            system_ipv4_fallback = True
    except Exception as exc:
        print(f"[!] System resolver lookup failed for {host}: {exc}")

    if system_infos is not None:
        resolved = sorted({info[4][0] for info in system_infos if info and info[4]})
        if system_ipv4_fallback:
            print(
                "[+] System resolver addresses (IPv4-only fallback): "
                f"{', '.join(resolved) if resolved else '(none)'}"
            )
        else:
            print(
                f"[+] System resolver addresses: "
                f"{', '.join(resolved) if resolved else '(none)'}"
            )

    nameservers = list(getattr(connection, "dns_servers", ()))
    if manual_dns:
        manual_set = ", ".join(manual_dns)
        print(f"[+] Manual VPN DNS override in effect: {manual_set}")
    if not attempt_vpn_resolution:
        if nameservers:
            print(
                "[+] Skipping VPN resolver lookup because --force-system-resolver was supplied."
            )
        return

    if not nameservers:
        print("[!] No VPN DNS servers recorded; skipping VPN resolver lookup.")
        return

    if aiodns is None:  # pragma: no cover - depends on optional dependency
        print(
            "[!] aiodns is not installed, unable to query VPN DNS servers directly."
        )
        return

    resolver = aiodns.DNSResolver(nameservers=nameservers)
    vpn_ipv4_fallback = False
    response = None

    vpn_fallback_exceptions: tuple[type[BaseException], ...]
    vpn_fallback_exceptions = (asyncio.TimeoutError, socket.gaierror)
    dns_error_cls = getattr(getattr(aiodns, "error", None), "DNSError", None)
    if isinstance(dns_error_cls, type):
        vpn_fallback_exceptions = vpn_fallback_exceptions + (dns_error_cls,)

    try:
        response = await asyncio.wait_for(
            resolver.gethostbyname(host, socket.AF_UNSPEC),
            timeout=timeout,
        )
    except vpn_fallback_exceptions as exc:
        print(
            "[!] VPN resolver lookup failed for "
            f"{host} via {', '.join(nameservers)} using AF_UNSPEC: {exc}. "
            "Retrying with IPv4 only."
        )
        try:
            response = await asyncio.wait_for(
                resolver.gethostbyname(host, socket.AF_INET),
                timeout=timeout,
            )
        except Exception as retry_exc:
            print(
                "[!] VPN resolver IPv4-only retry failed for "
                f"{host} via {', '.join(nameservers)}: {retry_exc}"
            )
        else:
            vpn_ipv4_fallback = True
    except Exception as exc:
        print(
            "[!] VPN resolver lookup failed for "
            f"{host} via {', '.join(nameservers)}: {exc}"
        )

    if response is not None:
        addresses = sorted(set(getattr(response, "addresses", []) or []))
        if vpn_ipv4_fallback:
            print(
                "[+] VPN resolver addresses via "
                f"{', '.join(nameservers)} (IPv4-only fallback): "
                f"{', '.join(addresses) if addresses else '(none)'}"
            )
        else:
            print(
                "[+] VPN resolver addresses via "
                f"{', '.join(nameservers)}: {', '.join(addresses) if addresses else '(none)'}"
            )


async def _run(argv: list[str]) -> int:
    args = _parse_args(argv)

    manual_dns: list[str] = []
    if args.vpn_dns:
        try:
            manual_dns = [str(ipaddress.ip_address(entry.strip())) for entry in args.vpn_dns]
        except ValueError as exc:
            raise SystemExit(f"Invalid --vpn-dns value: {exc}") from exc
        # Remove duplicates while preserving the caller's order.
        seen: set[str] = set()
        manual_dns = [entry for entry in manual_dns if not (entry in seen or seen.add(entry))]

    if args.via_proxy:
        # Proxy mode already routes through ConnectionController internally.
        args.via_controller = False

    if args.force_system_resolver and args.require_vpn_dns:
        raise SystemExit("--force-system-resolver cannot be combined with --require-vpn-dns")

    if args.force_system_resolver and manual_dns:
        raise SystemExit("--force-system-resolver cannot be combined with --vpn-dns")

    target_url: URL | None = None
    real_headers: dict[str, str] = {}
    real_body: bytes = b""
    real_method = args.request_method.upper()
    ping_hosts: list[str] = list(args.ping_host)
    if args.target_url:
        try:
            target_url = URL(args.target_url)
        except ValueError as exc:  # pragma: no cover - defensive guard
            raise SystemExit(f"Unable to parse --target-url: {exc}") from exc
        if not target_url.host:
            raise SystemExit("--target-url must include a hostname (e.g. https://example.com)")
        if target_url.scheme not in {"http", "https"}:
            raise SystemExit("--target-url must use http or https")
        real_headers = _parse_headers(args.request_header)
        authority = target_url.raw_authority or target_url.host
        if authority and not any(key.lower() == "host" for key in real_headers):
            real_headers["Host"] = authority
        if args.request_body is not None:
            real_body = args.request_body.encode("utf-8")
        if real_method in {"GET", "HEAD"} and real_body:
            print(
                "[!] Ignoring --request-body because the method does not usually carry a payload."
            )
            real_body = b""
        if not ping_hosts and not args.disable_default_ping:
            ping_hosts = ["8.8.8.8"]
    else:
        real_body = b""

    warm_success = False
    request_success = False
    dns_host = args.dns_test_host

    with tempfile.TemporaryDirectory(prefix="nexus-debug-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        endpoint = _fabricate_endpoint(
            tmp_path,
            args.region,
            args.endpoint_id,
            args.hostname,
            args.ovpn_file,
        )

        http_wrapper = HTTPWrapper(dry_run=False)

        runtime = NexusRuntime(
            dry_run=False,
            port_map={args.port: args.region},
            enable_metrics_server=False,
            vpn_dns_fallback=manual_dns if manual_dns else None,
        )

        runtime.vpn_registry._endpoints[args.region] = [endpoint]
        runtime.vpn_registry._endpoint_index[endpoint.endpoint_id] = endpoint

        runtime.credentials_store.set_credentials(
            endpoint.endpoint_id, args.username, args.password
        )

        if manual_dns:
            runtime.connection_executor.set_fallback_dns_servers(manual_dns)

        if args.real_openvpn and args.ovpn_file is None:
            raise SystemExit("--real-openvpn requires --ovpn-file to be set")

        controller: ConnectionController | None = None
        proxy_controller: ProxyController | None = None
        if args.via_proxy:
            proxy_controller = ProxyController(
                wrapper_registry={"http": http_wrapper},
                vpn_registry=runtime.vpn_registry,
                connection_executor=runtime.connection_executor,
                transaction_tracer=runtime.transaction_tracer,
                connection_tracer_factory=runtime._connection_tracer_for_region,
                vpn_pool_roles=runtime.vpn_pool_roles,
                dry_run=False,
            )
        elif args.via_controller:
            controller = ConnectionController(
                region=endpoint.region,
                pool_key=f"{endpoint.region}:debug",
                vpn_registry=runtime.vpn_registry,
                connection_executor=runtime.connection_executor,
                role_counts=RoleCounts(main=1, backup=1, discovery=1),
                rotation_interval=runtime.metrics_interval,
                dry_run=False,
            )

        async def _fake_spawn(
            self, endpoint_arg: EndpointInfo, credentials: tuple[str, str]
        ):
            if endpoint_arg != endpoint:
                raise RuntimeError(
                    f"Unexpected endpoint passed to _spawn_openvpn: {endpoint_arg.endpoint_id}"
                )
            if credentials != (args.username, args.password):
                raise RuntimeError(
                    "Credentials mismatch when spawning synthetic VPN connection"
                )
            return _stub_connection(tmp_path)

        synthetic_transaction = target_url is None
        with contextlib.ExitStack() as patch_stack:
            if not args.real_openvpn:
                patch_stack.enter_context(
                    _temporary_method(
                        runtime.connection_executor,
                        "_spawn_openvpn",
                        _fake_spawn,
                    )
                )

            if synthetic_transaction:
                async def _fake_execute(
                    self,
                    transaction: dict[str, object],
                    endpoint_arg: EndpointInfo,
                ):
                    if endpoint_arg != endpoint:
                        raise RuntimeError(
                            "Unexpected endpoint passed to _execute_connection"
                        )
                    result: dict[str, object] = {
                        "transaction_id": transaction.get("transaction_id"),
                        "status": "success",
                        "status_code": 200,
                        "endpoint": endpoint_arg.endpoint_id,
                        "latency_ms": 1.0,
                        "body": "",
                        "headers": {"x-debug": "synthetic"},
                    }
                    if args.real_openvpn:
                        connection = runtime.connection_executor._connections.get(
                            endpoint_arg.endpoint_id
                        )
                        if not connection or not connection.ready.done():
                            raise RuntimeError(
                                "VPN connection did not report readiness before execute"
                            )
                    return result

                patch_stack.enter_context(
                    _temporary_method(
                        runtime.connection_executor,
                        "_execute_connection",
                        _fake_execute,
                    )
                )
                patch_stack.enter_context(
                    _temporary_method(
                        runtime.connection_executor,
                        "_log_connection_result",
                        lambda *args, **kwargs: None,
                    )
                )

            flow_tracer_cm: contextlib.AbstractContextManager
            if args.trace_flow:
                flow_tracer_cm = ConnectionFlowTracer(runtime.connection_executor)
            else:
                flow_tracer_cm = contextlib.nullcontext()

            with flow_tracer_cm:
                print("[+] Initialising synthetic environment...")
                try:
                    await runtime._warm_initial_connections()
                except Exception as exc:  # pragma: no cover - diagnostic surface
                    print(f"[!] Warm-up failed: {exc}")
                else:
                    if endpoint.endpoint_id in runtime.connection_executor._connections:
                        warm_success = True
                        print(
                            f"[+] Warm-up succeeded for endpoint {endpoint.endpoint_id}"
                        )
                        connection = runtime.connection_executor._connections.get(
                            endpoint.endpoint_id
                        )
                        if connection and connection.dns_servers:
                            dns_summary = ", ".join(connection.dns_servers)
                            print(f"[+] Captured VPN DNS servers: {dns_summary}")
                        elif connection:
                            print(
                                "[!] VPN connection did not expose DNS servers in OpenVPN output."
                            )
                            if args.require_vpn_dns:
                                print(
                                    "[!] Exiting because --require-vpn-dns was provided and no servers were captured."
                                )
                                return 1
                    else:
                        print(
                            "[!] Warm-up completed but the executor did not record an active connection."
                        )

            connection = None
            if warm_success:
                connection = runtime.connection_executor._connections.get(
                    endpoint.endpoint_id
                )
                if manual_dns and connection is not None:
                    print(
                        "[+] Injecting manual VPN DNS servers: "
                        + ", ".join(manual_dns)
                    )
                    connection.dns_servers = tuple(manual_dns)  # type: ignore[assignment]
                if args.force_system_resolver and connection is not None:
                    if connection.dns_servers:
                        print(
                            "[+] Clearing captured VPN DNS servers to force system resolver usage."
                        )
                    connection.dns_servers = tuple()  # type: ignore[assignment]

            vpn_interface: str | None = None
            if connection is not None:
                vpn_interface = getattr(connection, "interface_name", None)
                if vpn_interface:
                    print(f"[+] VPN interface: {vpn_interface}")
                elif args.real_openvpn:
                    print(
                        "[!] Unable to determine VPN interface from OpenVPN output."
                    )

            if warm_success and ping_hosts:
                for host in ping_hosts:
                    await _ping_host(host, args.ping_count, interface=vpn_interface)

            if warm_success and not args.skip_dns_diagnostics:
                if not dns_host and target_url is not None:
                    dns_host = target_url.host
                if dns_host:
                    _dump_resolv_conf()
                    await _diagnose_dns(
                        connection,
                        dns_host,
                        args.dns_timeout,
                        attempt_vpn_resolution=not args.force_system_resolver,
                        manual_dns=tuple(manual_dns) if manual_dns else None,
                    )
                else:
                    print("[!] DNS diagnostics skipped because no host was provided.")

            try:
                total_attempts = max(args.attempts, 1)
                for attempt in range(1, total_attempts + 1):
                    print(
                        f"[+] Starting perform_connection attempt {attempt}/{total_attempts}"
                    )
                    transaction_id = f"{args.transaction_id}-{attempt}"
                    if synthetic_transaction:
                        payload = {
                            "transaction_id": transaction_id,
                            "request": {
                                "method": "GET",
                                "path": "/health",
                                "headers": {},
                            },
                        }
                    else:
                        assert target_url is not None  # for type-checkers
                        path_qs = target_url.raw_path_qs or "/"
                        raw_request = {
                            "protocol": "http",
                            "method": real_method,
                            "path": path_qs,
                            "headers": dict(real_headers),
                            "body": real_body if real_body else b"",
                        }
                        if args.via_proxy:
                            wrapped = await proxy_controller.wrap_transaction(
                                raw_request, port=args.port
                            )
                            wrapped["transaction_id"] = transaction_id
                            metadata = wrapped.setdefault("wrap_metadata", {})
                        else:
                            wrapped = http_wrapper.wrap(raw_request, port=args.port)
                            wrapped["transaction_id"] = transaction_id
                            metadata = wrapped.setdefault("wrap_metadata", {})
                            wrapped.setdefault("region", endpoint.region)
                            wrapped.setdefault("vpn_endpoint", endpoint.endpoint_id)
                            wrapped.setdefault("proxy_port_route", args.port)
                        authority = target_url.raw_authority or target_url.host
                        metadata["transaction_retries"] = 1
                        metadata["per_vpn_retry"] = 1
                        metadata["retry_delay"] = 0.0
                        metadata["upstream_scheme"] = target_url.scheme or "http"
                        if authority:
                            metadata["upstream_host"] = authority
                        if target_url.port:
                            metadata["upstream_port"] = target_url.port
                        if args.timeout_ms is not None:
                            metadata["timeout_ms"] = args.timeout_ms
                        if args.connect_timeout_ms is not None:
                            metadata["connection_timeout_ms"] = args.connect_timeout_ms
                        _apply_latency_threshold(metadata, args.latency_threshold_ms)
                        if args.disable_verify_ssl:
                            metadata["verify_ssl"] = False
                        wrapped.setdefault("request", {}).setdefault("headers", {}).setdefault(
                            "Host", authority or target_url.host
                        )
                        payload = wrapped
                        print(
                            f"[+] Issuing real transaction {real_method} {target_url}"
                        )
                    try:
                        if proxy_controller is not None:
                            result = await proxy_controller.execute_transaction(payload)
                        elif controller is None:
                            result = await runtime.connection_executor.perform_connection(
                                payload,
                                endpoint,
                            )
                        else:
                            transaction = dict(payload)
                            wrap_metadata = {
                                "transaction_retries": 1,
                                "per_vpn_retry": 1,
                                "retry_delay": 0.0,
                            }
                            _apply_latency_threshold(
                                wrap_metadata, args.latency_threshold_ms
                            )
                            transaction.update(
                                {
                                    "region": endpoint.region,
                                    "proxy_port_route": args.port,
                                    "wrap_metadata": wrap_metadata,
                                }
                            )
                            result = await controller.queue_transaction(transaction)
                    except Exception as exc:  # pragma: no cover - diagnostic surface
                        print(f"[!] perform_connection attempt {attempt} failed: {exc}")
                        request_success = False
                        break
                    else:
                        request_success = result.get("status") == "success"
                        print("[+] perform_connection result:")
                        for key, value in result.items():
                            print(f"    {key}: {value}")
            finally:
                try:
                    await runtime.connection_executor.disconnect(endpoint)
                finally:
                    await runtime.connection_executor.shutdown()
                if controller is not None:
                    await controller.shutdown()
                if proxy_controller is not None:
                    await proxy_controller.transaction_controller.shutdown()
                    await proxy_controller.transaction_tracer.stop()
                    for child in proxy_controller.connection_controllers.values():
                        await child.shutdown()
                        await child.connection_tracer.stop()

        if args.trace_flow and isinstance(flow_tracer_cm, ConnectionFlowTracer):
            flow_tracer_cm.report()

        if args.retain_tmp:
            target_dir = ROOT / "debug-vpn-artifacts"
            target_dir.mkdir(exist_ok=True)
            retained = target_dir / endpoint.endpoint_id.replace(":", "_")
            if retained.exists():
                shutil.rmtree(retained)
            shutil.copytree(tmp_path, retained)
            print(f"[+] Retained temporary workspace at {retained}")

    if warm_success and request_success:
        print("[+] Synthetic VPN flow succeeded.")
        return 0

    print("[!] Synthetic VPN flow failed. Inspect the messages above for details.")
    return 1


def main() -> None:
    exit_code = asyncio.run(_run(sys.argv[1:]))
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
