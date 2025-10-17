#!/usr/bin/env python3
"""Exercise the connection executor pipeline with synthetic or real OpenVPN flows.

The helper mirrors the production wiring by instantiating a ``NexusRuntime`` and
``ConnectionExecutor`` backed by a fabricated ``.ovpn`` profile. Credentials are
loaded into the in-memory store, ``_warm_initial_connections`` is executed, and a
dummy ``perform_connection`` call is issued so operators can validate credential
and configuration plumbing end-to-end. When ``--real-openvpn`` is provided the
script will hand the supplied ``.ovpn`` profile to the actual ``openvpn``
binary, allowing operators to validate credential issues against real
infrastructure while still short-circuiting outbound HTTP requests.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import shutil
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
import types

ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from nexus.controllers.connection_controller import ConnectionController
from nexus.debug.connection_flow_tracer import ConnectionFlowTracer
from nexus.runtime import NexusRuntime
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.proxy.proxy_controller import ProxyController
from nexus.wrappers.http_wrapper import HTTPWrapper

# ``tests.test_connection_executor`` already ships compact helpers that
# fabricate EndpointInfo objects and fake ``_VPNConnection`` instances. Reuse
# them so the behaviour matches our unit tests.
from tests.test_connection_executor import _create_endpoint, _stub_connection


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
    return parser.parse_args(argv)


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


async def _run(argv: list[str]) -> int:
    args = _parse_args(argv)

    if args.via_proxy:
        # Proxy mode already routes through ConnectionController internally.
        args.via_controller = False

    warm_success = False
    request_success = False

    with tempfile.TemporaryDirectory(prefix="nexus-debug-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        endpoint = _fabricate_endpoint(
            tmp_path,
            args.region,
            args.endpoint_id,
            args.hostname,
            args.ovpn_file,
        )

        runtime = NexusRuntime(
            dry_run=False,
            port_map={args.port: args.region},
            enable_metrics_server=False,
        )

        runtime.vpn_registry._endpoints[args.region] = [endpoint]
        runtime.vpn_registry._endpoint_index[endpoint.endpoint_id] = endpoint

        runtime.credentials_store.set_credentials(
            endpoint.endpoint_id, args.username, args.password
        )

        if args.real_openvpn and args.ovpn_file is None:
            raise SystemExit("--real-openvpn requires --ovpn-file to be set")

        controller: ConnectionController | None = None
        proxy_controller: ProxyController | None = None
        if args.via_proxy:
            proxy_controller = ProxyController(
                wrapper_registry={"http": HTTPWrapper(dry_run=False)},
                vpn_registry=runtime.vpn_registry,
                connection_executor=runtime.connection_executor,
                transaction_tracer=runtime.transaction_tracer,
                connection_tracer_factory=runtime._connection_tracer_for_region,
                dry_run=False,
            )
        elif args.via_controller:
            controller = ConnectionController(
                region=endpoint.region,
                vpn_registry=runtime.vpn_registry,
                connection_executor=runtime.connection_executor,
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

        if not args.real_openvpn:
            runtime.connection_executor._spawn_openvpn = types.MethodType(
                _fake_spawn, runtime.connection_executor
            )  # type: ignore[attr-defined]

        async def _fake_execute(
            self, transaction: dict[str, object], endpoint_arg: EndpointInfo
        ):
            if endpoint_arg != endpoint:
                raise RuntimeError("Unexpected endpoint passed to _execute_connection")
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

        runtime.connection_executor._execute_connection = types.MethodType(
            _fake_execute, runtime.connection_executor
        )  # type: ignore[attr-defined]
        runtime.connection_executor._log_connection_result = lambda *args, **kwargs: None  # type: ignore[attr-defined]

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
                    print(f"[+] Warm-up succeeded for endpoint {endpoint.endpoint_id}")
                else:
                    print(
                        "[!] Warm-up completed but the executor did not record an active connection."
                    )

            try:
                total_attempts = max(args.attempts, 1)
                for attempt in range(1, total_attempts + 1):
                    print(
                        f"[+] Starting perform_connection attempt {attempt}/{total_attempts}"
                    )
                    payload = {
                        "transaction_id": f"{args.transaction_id}-{attempt}",
                        "request": {
                            "method": "GET",
                            "path": "/health",
                            "headers": {},
                        },
                    }
                    try:
                        if proxy_controller is not None:
                            raw_request = {
                                "protocol": "http",
                                "method": payload["request"]["method"],
                                "path": payload["request"]["path"],
                                "headers": payload["request"]["headers"],
                                "body": payload["request"].get("body", b""),
                            }
                            wrapped = await proxy_controller.wrap_transaction(
                                raw_request, port=args.port
                            )
                            wrapped["transaction_id"] = payload["transaction_id"]
                            wrapped.setdefault("request", {}).update(payload["request"])
                            metadata = wrapped.setdefault("wrap_metadata", {})
                            metadata.setdefault("transaction_retries", 1)
                            metadata.setdefault("per_vpn_retry", 1)
                            metadata.setdefault("retry_delay", 0.0)
                            wrapped.setdefault("region", endpoint.region)
                            wrapped.setdefault("vpn_endpoint", endpoint.endpoint_id)
                            wrapped.setdefault("proxy_port_route", args.port)
                            result = await proxy_controller.execute_transaction(wrapped)
                        elif controller is None:
                            result = await runtime.connection_executor.perform_connection(
                                payload,
                                endpoint,
                            )
                        else:
                            transaction = dict(payload)
                            transaction.update(
                                {
                                    "region": endpoint.region,
                                    "proxy_port_route": args.port,
                                    "wrap_metadata": {
                                        "transaction_retries": 1,
                                        "per_vpn_retry": 1,
                                        "retry_delay": 0.0,
                                    },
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
