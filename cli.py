"""Command-line interface for orchestrating the Nexus runtime."""
from __future__ import annotations

import argparse
import asyncio
import sys
import textwrap
import time
from pathlib import Path
from typing import Iterable, Dict, List, Optional

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from nexus.config import PROXY_PORT_START, PROXY_MAX_PORT
from nexus.runtime import NexusRuntime
from nexus.runtime_config import RuntimeConfig


DEFAULT_CONFIG_PATH = Path("nexus_config.json")


# ---------------------------------------------------------------------------
# Helpers
def _parse_port_map(values: Iterable[str]) -> Dict[int, str]:
    port_map: Dict[int, str] = {}
    for raw_value in values:
        if ":" not in raw_value:
            raise argparse.ArgumentTypeError(
                f"Invalid port mapping '{raw_value}'. Expected <port>:<region>."
            )
        port_str, region = raw_value.split(":", 1)
        try:
            port = int(port_str)
        except ValueError as exc:  # pragma: no cover - defensive guard
            raise argparse.ArgumentTypeError(
                f"Invalid port '{port_str}' in mapping '{raw_value}'."
            ) from exc
        region = region.strip()
        if not region:
            raise argparse.ArgumentTypeError(
                f"Missing region in mapping '{raw_value}'."
            )
        port_map[port] = region
    return port_map


def _parse_port_redistribution(values: Iterable[str]) -> Dict[int, List[int]]:
    redistribution: Dict[int, List[int]] = {}
    for raw_value in values:
        if "=" not in raw_value:
            raise argparse.ArgumentTypeError(
                f"Invalid redistribution '{raw_value}'. Expected <ingress>=<port,port>."
            )
        ingress_str, targets_str = raw_value.split("=", 1)
        try:
            ingress = int(ingress_str)
        except ValueError as exc:  # pragma: no cover - defensive guard
            raise argparse.ArgumentTypeError(
                f"Invalid ingress port '{ingress_str}'."
            ) from exc

        targets: List[int] = []
        for target_str in (value.strip() for value in targets_str.split(",")):
            if not target_str:
                continue
            try:
                targets.append(int(target_str))
            except ValueError as exc:  # pragma: no cover - defensive guard
                raise argparse.ArgumentTypeError(
                    f"Invalid target port '{target_str}' for ingress '{ingress}'."
                ) from exc
        if not targets:
            raise argparse.ArgumentTypeError(
                f"Redistribution '{raw_value}' must specify at least one target port."
            )
        redistribution[ingress] = targets
    return redistribution


def _prompt(message: str, default: str) -> str:
    prompt = f"{message} [{default}] (press Enter to accept): "
    response = input(prompt).strip()
    return response or default


def _next_available_port(ports: Iterable[int]) -> Optional[int]:
    used_ports = {int(port) for port in ports}
    port = PROXY_PORT_START
    while port in used_ports and port <= PROXY_MAX_PORT:
        port += 1
    if port > PROXY_MAX_PORT:
        return None
    return port


def _prompt_bool(message: str, default: bool) -> bool:
    suffix = "Y/n" if default else "y/N"
    default_text = "Yes" if default else "No"
    prompt = f"{message} ({suffix}, press Enter for {default_text}): "
    while True:
        response = input(prompt).strip().lower()
        if not response:
            return default
        if response in {"y", "yes"}:
            return True
        if response in {"n", "no"}:
            return False
        print("Please respond with 'y' or 'n'.")


def _interactive_edit_port_map(port_map: Dict[int, str]) -> Dict[int, str]:
    ports = dict(port_map)
    while True:
        print("\nCurrent proxy listeners (press Enter to accept suggested values):")
        if not ports:
            print("  <none configured>")
        else:
            for port, region in sorted(ports.items()):
                print(f"  - {port} -> {region}")
        choice = input("Choose action: [a]dd, [r]emove, [d]one: ").strip().lower()
        if choice in {"d", "done", ""}:
            break
        if choice in {"a", "add"}:
            suggestion = _next_available_port(ports)
            if suggestion is not None:
                port_str = _prompt("  Port number", str(suggestion))
            else:
                print(
                    f"  All ports in {PROXY_PORT_START}-{PROXY_MAX_PORT} are currently assigned. "
                    "Enter a custom port."
                )
                port_str = input("  Port number: ").strip()
            region = input("  Region tag: ").strip()
            if not port_str or not region:
                print("  Port and region are required to add a mapping.")
                continue
            try:
                port = int(port_str)
            except ValueError:
                print("  Invalid port number. Please enter an integer.")
                continue
            if not (PROXY_PORT_START <= port <= PROXY_MAX_PORT):
                print(
                    f"  Warning: {port} is outside the recommended range "
                    f"{PROXY_PORT_START}-{PROXY_MAX_PORT}."
                )
            ports[port] = region
            continue
        if choice in {"r", "remove"}:
            port_str = input("  Port to remove: ").strip()
            try:
                port = int(port_str)
            except ValueError:
                print("  Invalid port number.")
                continue
            ports.pop(port, None)
            continue
        print("  Unrecognised option. Please choose 'a', 'r', or 'd'.")
    return ports


def _interactive_edit_redistribution(redistribution: Dict[int, List[int]]) -> Dict[int, List[int]]:
    result = {ingress: list(targets) for ingress, targets in redistribution.items()}
    while True:
        print(
            "\nConfigure ingress redistribution rules. Each ingress port forwards to one or more"
            " proxy listener ports."
        )
        if not result:
            print(
                "  No ingress redistribution is currently configured. Press Enter at the"
                " action prompt to leave this section unchanged."
            )
        else:
            print(
                "  Current mappings (press Enter at the action prompt to keep them as"
                " suggested):"
            )
            for ingress, targets in sorted(result.items()):
                rendered = ", ".join(str(target) for target in targets)
                print(f"  - {ingress} -> {rendered}")
        choice = input("Choose action: [a]dd/[u]pdate, [r]emove, [d]one: ").strip().lower()
        if choice in {"d", "done", ""}:
            break
        if choice in {"a", "add", "u", "update"}:
            ingress_str = input("  Ingress port: ").strip()
            try:
                ingress = int(ingress_str)
            except ValueError:
                print("  Invalid ingress port.")
                continue
            targets_str = input("  Target ports (comma separated): ").strip()
            targets: List[int] = []
            for target in (value.strip() for value in targets_str.split(",")):
                if not target:
                    continue
                try:
                    targets.append(int(target))
                except ValueError:
                    print(f"  Invalid target port '{target}'.")
                    targets = []
                    break
            if not targets:
                print("  At least one valid target port is required.")
                continue
            result[ingress] = targets
            continue
        if choice in {"r", "remove"}:
            ingress_str = input("  Ingress to remove: ").strip()
            try:
                ingress = int(ingress_str)
            except ValueError:
                print("  Invalid ingress port.")
                continue
            result.pop(ingress, None)
            continue
        print("  Unrecognised option. Please choose 'a', 'r', or 'd'.")
    return result


def _load_config(path: Path) -> RuntimeConfig:
    if not path.exists():
        raise FileNotFoundError(
            f"No configuration found at {path}. Run 'nexus configure' or 'nexus setup' first."
        )
    return RuntimeConfig.load(path)


def _create_runtime(config: RuntimeConfig) -> NexusRuntime:
    return NexusRuntime(
        host=config.host,
        dry_run=config.dry_run,
        metrics_interval=config.metrics_interval,
        port_map=config.port_map,
        port_redistribution=config.port_redistribution,
        enable_metrics_server=config.metrics_server.enabled,
        metrics_server_host=config.metrics_server.host,
        metrics_server_port=config.metrics_server.port,
    )


async def _run_runtime_forever(config: RuntimeConfig) -> None:
    runtime = _create_runtime(config)
    try:
        await runtime.run_forever()
    except KeyboardInterrupt:
        print("\nShutting down Nexus runtime...")
    finally:
        await runtime.stop()


# ---------------------------------------------------------------------------
# Command handlers
def configure_command(args: argparse.Namespace) -> int:
    config_path = Path(args.config or DEFAULT_CONFIG_PATH)
    interactive = not args.non_interactive

    if config_path.exists():
        config = RuntimeConfig.load(config_path)
        print(f"Loaded configuration from {config_path}.")
    else:
        config = RuntimeConfig()
        print("Starting from Nexus defaults.")

    if args.host is not None:
        config.host = args.host
    elif interactive:
        config.host = _prompt("Listener host", config.host)

    if args.dry_run is not None:
        config.dry_run = args.dry_run
    elif interactive:
        config.dry_run = _prompt_bool("Enable dry-run mode", config.dry_run)

    if args.metrics_interval is not None:
        config.metrics_interval = args.metrics_interval
    elif interactive:
        config.metrics_interval = float(
            _prompt("Metrics poll interval (seconds)", str(config.metrics_interval))
        )

    if args.port:
        config.port_map = _parse_port_map(args.port)
    elif interactive:
        config.port_map = _interactive_edit_port_map(config.port_map)

    if args.redistribute:
        config.port_redistribution = _parse_port_redistribution(args.redistribute)
    elif interactive:
        config.port_redistribution = _interactive_edit_redistribution(config.port_redistribution)

    if args.metrics_server_enabled is not None:
        config.metrics_server.enabled = args.metrics_server_enabled
    elif interactive:
        config.metrics_server.enabled = _prompt_bool(
            "Expose Prometheus metrics server", config.metrics_server.enabled
        )

    if config.metrics_server.enabled:
        if args.metrics_server_host is not None:
            config.metrics_server.host = args.metrics_server_host
        elif interactive:
            config.metrics_server.host = _prompt(
                "Metrics server host", config.metrics_server.host
            )

        if args.metrics_server_port is not None:
            config.metrics_server.port = args.metrics_server_port
        elif interactive:
            config.metrics_server.port = int(
                _prompt("Metrics server port", str(config.metrics_server.port))
            )

    config.save(config_path)
    print(f"Configuration saved to {config_path}.")
    return 0


def setup_command(args: argparse.Namespace) -> int:
    config_path = Path(args.config or DEFAULT_CONFIG_PATH)
    if config_path.exists() and not args.force:
        print(textwrap.dedent(
            f"""\
            A configuration already exists at {config_path}.
            Run with --force to overwrite it or use 'nexus configure' to make adjustments.
            """
        ).strip())
        return 0

    config = RuntimeConfig()
    config.save(config_path)
    print(f"Created default configuration at {config_path}.")

    sample_path = Path("nexus_config.sample.json")
    if sample_path.exists():
        print("You can reference nexus_config.sample.json for advanced options.")

    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    print(f"Ensured log directory at {logs_dir.resolve()}.")
    return 0


def run_command(args: argparse.Namespace) -> int:
    config_path = Path(args.config or DEFAULT_CONFIG_PATH)
    try:
        config = _load_config(config_path)
    except FileNotFoundError as exc:
        print(exc)
        return 1

    asyncio.run(_run_runtime_forever(config))
    return 0


def autorun_command(args: argparse.Namespace) -> int:
    config_path = Path(args.config or DEFAULT_CONFIG_PATH)
    restart_delay = args.restart_delay
    max_restarts = args.max_restarts
    restarts = 0

    if not config_path.exists():
        print(
            f"No configuration found at {config_path}. Run 'nexus setup' or 'nexus configure' first."
        )
        return 1

    print(
        textwrap.dedent(
            """
            Starting Nexus in auto-run mode. The runtime will restart automatically if it exits
            unexpectedly. Press Ctrl+C to stop the supervisor.
            """
        ).strip()
    )

    while True:
        try:
            config = RuntimeConfig.load(config_path)
            asyncio.run(_run_runtime_forever(config))
            print("Runtime exited cleanly.")
            return 0
        except KeyboardInterrupt:
            print("\nAuto-run interrupted by user. Exiting.")
            return 0
        except Exception as exc:  # pragma: no cover - runtime level error recovery
            restarts += 1
            print(f"Runtime stopped unexpectedly: {exc}")
            if max_restarts is not None and restarts > max_restarts:
                print("Maximum restart count reached. Exiting.")
                return 1
            print(f"Restarting in {restart_delay} seconds...")
            time.sleep(restart_delay)


# ---------------------------------------------------------------------------
# Parser
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nexus",
        description="Manage Nexus setup, configuration, and runtime lifecycle.",
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="Path to the Nexus runtime configuration file (default: nexus_config.json).",
    )
    subparsers = parser.add_subparsers(dest="command")

    configure = subparsers.add_parser(
        "configure", help="Interactively configure the Nexus runtime."
    )
    configure.add_argument("--host", help="Listener host for proxy ingress.")
    configure.add_argument(
        "--dry-run",
        dest="dry_run",
        action="store_true",
        help="Enable dry-run mode without prompting.",
    )
    configure.add_argument(
        "--no-dry-run",
        dest="dry_run",
        action="store_false",
        help="Disable dry-run mode without prompting.",
    )
    configure.set_defaults(dry_run=None)
    configure.add_argument(
        "--metrics-interval",
        type=float,
        help="Interval in seconds between metrics refresh cycles.",
    )
    configure.add_argument(
        "--port",
        action="append",
        metavar="PORT:REGION",
        help="Port to region mapping (can be provided multiple times).",
    )
    configure.add_argument(
        "--redistribute",
        action="append",
        metavar="INGRESS=PORT,PORT",
        help="Ingress redistribution mapping (can be provided multiple times).",
    )
    configure.add_argument(
        "--metrics-server",
        dest="metrics_server_enabled",
        action="store_true",
        help="Enable the Prometheus metrics server.",
    )
    configure.add_argument(
        "--no-metrics-server",
        dest="metrics_server_enabled",
        action="store_false",
        help="Disable the Prometheus metrics server.",
    )
    configure.set_defaults(metrics_server_enabled=None)
    configure.add_argument(
        "--metrics-server-host",
        help="Host interface for the Prometheus metrics server.",
    )
    configure.add_argument(
        "--metrics-server-port",
        type=int,
        help="Port for the Prometheus metrics server.",
    )
    configure.add_argument(
        "--non-interactive",
        action="store_true",
        help="Apply provided flags without prompting for input.",
    )
    configure.set_defaults(func=configure_command)

    setup = subparsers.add_parser(
        "setup", help="Bootstrap Nexus with a default configuration file."
    )
    setup.add_argument(
        "--force",
        action="store_true",
        help="Overwrite the configuration file if it already exists.",
    )
    setup.set_defaults(func=setup_command)

    run = subparsers.add_parser("run", help="Start the Nexus runtime using the configuration.")
    run.set_defaults(func=run_command)

    autorun = subparsers.add_parser(
        "autorun", help="Continuously supervise the runtime and restart on failure."
    )
    autorun.add_argument(
        "--restart-delay",
        type=int,
        default=5,
        help="Seconds to wait before restarting after an unexpected exit (default: 5).",
    )
    autorun.add_argument(
        "--max-restarts",
        type=int,
        help="Maximum number of restarts before giving up (default: unlimited).",
    )
    autorun.set_defaults(func=autorun_command)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
