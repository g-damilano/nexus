"""CLI utilities for generating and maintaining runtime configuration files."""
from __future__ import annotations

import argparse
import json
import os
import sys
from getpass import getpass
from pathlib import Path
from typing import Any, Dict, List, MutableMapping, Optional

from nexus.config import LISTENER_HOST, PROXY_PORTS
from nexus.runtime_config import default_vpn_pool_roles
from nexus.utilities.secrets import encrypt_secret


DEFAULT_FERNET_ENV = "NEXUS_CREDENTIAL_KEY"


def _default_config() -> Dict[str, Any]:
    return {
        "host": LISTENER_HOST,
        "dry_run": True,
        "metrics_interval": 30.0,
        "port_map": {str(port): region for port, region in PROXY_PORTS.items()},
        "vpn_pool_roles": {
            region: settings.to_dict()
            for region, settings in default_vpn_pool_roles().items()
        },
        "metrics_server": {"enabled": False, "host": "127.0.0.1", "port": 8001},
        "credentials": {"fernet_key_env": DEFAULT_FERNET_ENV, "entries": []},
    }


def _load_config(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return _default_config()
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _save_config(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True, ensure_ascii=False)
        handle.write("\n")


def _parse_port_mappings(values: List[str]) -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    for value in values:
        try:
            port_part, region_part = value.split("=", 1)
        except ValueError as exc:
            raise ValueError(f"Port mapping '{value}' must be formatted as PORT=REGION") from exc
        port = int(port_part)
        region = region_part.strip()
        if not region:
            raise ValueError("Region value cannot be empty")
        mapping[str(port)] = region
    return mapping


def _load_secret_from_file(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    return Path(path).read_text(encoding="utf-8").strip()


def _resolve_secret(value: Optional[str], file_path: Optional[str], prompt_text: str) -> str:
    file_secret = _load_secret_from_file(file_path)
    if file_secret is not None:
        return file_secret
    if value is not None:
        return value
    return getpass(prompt_text)


def _resolve_fernet_key(
    args: argparse.Namespace, config: MutableMapping[str, Any], *, required: bool
) -> Optional[str]:
    credentials_section = config.setdefault("credentials", {})
    key: Optional[str] = None

    if getattr(args, "fernet_key_file", None):
        key = _load_secret_from_file(args.fernet_key_file)
    elif getattr(args, "fernet_key", None):
        key = args.fernet_key
    elif "fernet_key" in credentials_section:
        key = credentials_section.get("fernet_key")
    elif credentials_section.get("fernet_key_file"):
        key_path = credentials_section.get("fernet_key_file")
        key = _load_secret_from_file(str(key_path))

    env_name: Optional[str] = None
    if getattr(args, "fernet_key_env", None):
        env_name = args.fernet_key_env
    else:
        env_name = credentials_section.get("fernet_key_env")

    if key is None and env_name:
        key = os.getenv(env_name)

    if required and key is None:
        raise ValueError(
            "A Fernet key is required for encryption. Provide --fernet-key, "
            "--fernet-key-file, store it in the configuration, or expose the "
            "environment variable referenced by --fernet-key-env."
        )

    if env_name and credentials_section.get("fernet_key_env") != env_name:
        credentials_section["fernet_key_env"] = env_name

    if getattr(args, "remember_key_file", False) and getattr(args, "fernet_key_file", None):
        credentials_section["fernet_key_file"] = args.fernet_key_file
        credentials_section.pop("fernet_key", None)

    return key


def _write_init(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if path.exists() and not args.force:
        raise FileExistsError(f"Configuration file '{path}' already exists. Use --force to overwrite it.")

    config = _default_config()

    if args.host is not None:
        config["host"] = args.host
    if args.dry_run is not None:
        config["dry_run"] = args.dry_run
    if args.metrics_interval is not None:
        config["metrics_interval"] = args.metrics_interval
    config.setdefault("metrics_server", {})
    metrics_server = config["metrics_server"]
    if args.metrics_enabled is not None:
        metrics_server["enabled"] = args.metrics_enabled
    if args.metrics_host is not None:
        metrics_server["host"] = args.metrics_host
    if args.metrics_port is not None:
        metrics_server["port"] = args.metrics_port

    if args.port:
        config["port_map"] = _parse_port_mappings(args.port)

    if args.fernet_key_env:
        config.setdefault("credentials", {})["fernet_key_env"] = args.fernet_key_env

    if args.fernet_key:
        config.setdefault("credentials", {})["fernet_key"] = args.fernet_key

    if args.fernet_key_file:
        credentials_section = config.setdefault("credentials", {})
        credentials_section["fernet_key_file"] = args.fernet_key_file
        credentials_section.pop("fernet_key", None)

    _save_config(path, config)
    print(f"Configuration written to {path}")
    return 0


def _write_set_port(args: argparse.Namespace) -> int:
    path = Path(args.path)
    config = _load_config(path)
    port_map = config.setdefault("port_map", {})
    port_map[str(args.port)] = args.region
    _save_config(path, config)
    print(f"Mapped port {args.port} to region '{args.region}'")
    return 0


def _write_remove_port(args: argparse.Namespace) -> int:
    path = Path(args.path)
    config = _load_config(path)
    port_map = config.get("port_map", {})
    key = str(args.port)
    if key not in port_map:
        raise KeyError(f"Port {args.port} is not defined in the configuration")
    del port_map[key]
    _save_config(path, config)
    print(f"Removed port {args.port}")
    return 0


def _write_add_credential(args: argparse.Namespace) -> int:
    path = Path(args.path)
    config = _load_config(path)
    credentials_section = config.setdefault("credentials", {})
    entries: List[Dict[str, Any]] = list(credentials_section.get("entries", []))

    endpoint = args.endpoint
    existing = next((entry for entry in entries if entry.get("endpoint") == endpoint), None)
    if existing and not args.replace:
        raise ValueError(
            f"Credential entry for endpoint '{endpoint}' already exists. Use --replace to overwrite it."
        )

    if getattr(args, "remember_key_file", False) and not getattr(args, "fernet_key_file", None):
        raise ValueError("--remember-key-file requires --fernet-key-file to be provided")

    username = _resolve_secret(args.username, args.username_file, "Username: ")
    password = _resolve_secret(args.password, args.password_file, "Password: ")

    entry: Dict[str, Any] = {"endpoint": endpoint}

    encrypt = bool(args.encrypt)
    key = _resolve_fernet_key(args, config, required=encrypt)

    if encrypt:
        entry["username_encrypted"] = encrypt_secret(username, key)  # type: ignore[arg-type]
        entry["password_encrypted"] = encrypt_secret(password, key)  # type: ignore[arg-type]
    else:
        entry["username"] = username
        entry["password"] = password

    if encrypt and getattr(args, "store_key", False) and key:
        credentials_section["fernet_key"] = key

    if existing:
        entries = [entry if item.get("endpoint") == endpoint else item for item in entries]
    else:
        entries.append(entry)

    credentials_section["entries"] = entries
    _save_config(path, config)
    print(f"Stored credentials for endpoint '{endpoint}'")
    return 0


def _write_remove_credential(args: argparse.Namespace) -> int:
    path = Path(args.path)
    config = _load_config(path)
    credentials_section = config.setdefault("credentials", {})
    entries: List[Dict[str, Any]] = list(credentials_section.get("entries", []))
    filtered = [entry for entry in entries if entry.get("endpoint") != args.endpoint]
    if len(filtered) == len(entries):
        raise KeyError(f"No credential entry found for endpoint '{args.endpoint}'")
    credentials_section["entries"] = filtered
    _save_config(path, config)
    print(f"Removed credentials for endpoint '{args.endpoint}'")
    return 0


def _write_show(args: argparse.Namespace) -> int:
    path = Path(args.path)
    config = _load_config(path)
    print(json.dumps(config, indent=2, sort_keys=True, ensure_ascii=False))
    return 0


def _write_backup_state(args: argparse.Namespace) -> int:
    from nexus.management.state_backup import create_backup

    result = create_backup(Path(args.state_dir), Path(args.destination))
    print(
        f"backup-complete manifest_sha256={result['manifest_sha256']} "
        f"files={result['files']} profiles={result['profiles']}"
    )
    return 0


def _write_verify_state_backup(args: argparse.Namespace) -> int:
    from nexus.management.state_backup import verify_backup

    verify_backup(Path(args.backup_dir), args.expected_manifest_sha256)
    print("verify-complete")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage Nexus runtime configuration files")
    sub = parser.add_subparsers(dest="command", required=True)

    init_parser = sub.add_parser("init", help="Create a new configuration file with optional overrides")
    init_parser.add_argument("path", help="Destination configuration file path")
    init_parser.add_argument("--host", help="Bind address for proxy listeners")
    init_parser.add_argument(
        "--dry-run", dest="dry_run", action=argparse.BooleanOptionalAction, help="Enable or disable dry-run mode"
    )
    init_parser.add_argument(
        "--metrics-interval",
        type=float,
        help="Seconds between telemetry snapshots",
    )
    init_parser.add_argument("--metrics-enabled", dest="metrics_enabled", action=argparse.BooleanOptionalAction)
    init_parser.add_argument("--metrics-host", dest="metrics_host", help="Prometheus metrics host")
    init_parser.add_argument("--metrics-port", dest="metrics_port", type=int, help="Prometheus metrics port")
    init_parser.add_argument(
        "--port",
        action="append",
        dest="port",
        metavar="PORT=REGION",
        help="Port to region mapping (repeat for multiple entries)",
    )
    init_parser.add_argument("--fernet-key", dest="fernet_key", help="Store a Fernet key directly in the configuration")
    init_parser.add_argument(
        "--fernet-key-env",
        dest="fernet_key_env",
        help="Environment variable exposing the Fernet key",
    )
    init_parser.add_argument(
        "--fernet-key-file",
        dest="fernet_key_file",
        help="Path to a file containing the Fernet key (stored as a reference)",
    )
    init_parser.add_argument("--force", action="store_true", help="Overwrite an existing configuration file")
    init_parser.set_defaults(func=_write_init)

    set_port_parser = sub.add_parser("set-port", help="Map or update a proxy port to a region")
    set_port_parser.add_argument("path", help="Configuration file path")
    set_port_parser.add_argument("port", type=int, help="Proxy port to map")
    set_port_parser.add_argument("region", help="Region directory name")
    set_port_parser.set_defaults(func=_write_set_port)

    remove_port_parser = sub.add_parser("remove-port", help="Remove a proxy port mapping")
    remove_port_parser.add_argument("path", help="Configuration file path")
    remove_port_parser.add_argument("port", type=int, help="Proxy port to remove")
    remove_port_parser.set_defaults(func=_write_remove_port)

    add_credential_parser = sub.add_parser("add-credential", help="Add or update VPN credentials")
    add_credential_parser.add_argument("path", help="Configuration file path")
    add_credential_parser.add_argument("endpoint", help="Endpoint identifier")
    add_credential_parser.add_argument("--username", help="Username value (will prompt if omitted)")
    add_credential_parser.add_argument("--password", help="Password value (will prompt if omitted)")
    add_credential_parser.add_argument("--username-file", help="Path to a file containing the username")
    add_credential_parser.add_argument("--password-file", help="Path to a file containing the password")
    add_credential_parser.add_argument("--encrypt", action="store_true", help="Encrypt the credentials before storing")
    add_credential_parser.add_argument("--fernet-key", help="Fernet key for encryption")
    add_credential_parser.add_argument("--fernet-key-file", help="File containing the Fernet key")
    add_credential_parser.add_argument(
        "--fernet-key-env",
        help="Environment variable name exposing the Fernet key (default: value from configuration)",
    )
    add_credential_parser.add_argument(
        "--store-key",
        action="store_true",
        help="Persist the Fernet key alongside the credentials (not recommended for production)",
    )
    add_credential_parser.add_argument(
        "--remember-key-file",
        action="store_true",
        help="Store the provided --fernet-key-file path in the configuration for reuse",
    )
    add_credential_parser.add_argument(
        "--replace",
        action="store_true",
        help="Replace an existing credential entry for the endpoint",
    )
    add_credential_parser.set_defaults(func=_write_add_credential)

    remove_credential_parser = sub.add_parser("remove-credential", help="Delete stored VPN credentials")
    remove_credential_parser.add_argument("path", help="Configuration file path")
    remove_credential_parser.add_argument("endpoint", help="Endpoint identifier to remove")
    remove_credential_parser.set_defaults(func=_write_remove_credential)

    show_parser = sub.add_parser("show", help="Print the configuration contents")
    show_parser.add_argument("path", help="Configuration file path")
    show_parser.set_defaults(func=_write_show)

    backup_parser = sub.add_parser(
        "backup-state",
        help="Copy stopped canonical management state to an absent private backup destination",
    )
    backup_parser.add_argument("--state-dir", required=True, help="Canonical management state directory")
    backup_parser.add_argument(
        "--destination", required=True, help="Backup destination directory; must not exist"
    )
    backup_parser.set_defaults(func=_write_backup_state)

    verify_parser = sub.add_parser(
        "verify-state-backup",
        help="Verify a backup against an externally pinned manifest SHA-256",
    )
    verify_parser.add_argument("--backup-dir", required=True, help="Backup directory to verify")
    verify_parser.add_argument(
        "--expected-manifest-sha256", required=True,
        help="Pinned manifest SHA-256; checked before the manifest is parsed",
    )
    verify_parser.set_defaults(func=_write_verify_state_backup)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command in ("backup-state", "verify-state-backup"):
        # Backup commands fail closed with fixed codes only: exception text may
        # carry paths or credential-adjacent detail and is never echoed, and
        # the legacy parser.error path is not used here.
        from nexus.management.state_backup import BackupError

        try:
            return args.func(args)
        except BackupError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        except Exception:
            print("backup-failed", file=sys.stderr)
            return 1
    try:
        return args.func(args)
    except Exception as exc:  # pragma: no cover - CLI friendly error surface
        parser.error(str(exc))
        return 1


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
