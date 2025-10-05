"""Configuration loader for :mod:`nexus.runtime`."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional, Tuple

from nexus.config import LISTENER_HOST, PROXY_PORTS
from nexus.utilities.secrets import SecretDecryptionError, decrypt_secret


@dataclass(slots=True)
class MetricsServerConfig:
    enabled: bool = False
    host: str = "127.0.0.1"
    port: int = 8001


@dataclass(slots=True)
class RuntimeConfig:
    """Strongly-typed representation of runtime settings."""

    host: str = LISTENER_HOST
    dry_run: bool = True
    metrics_interval: float = 30.0
    port_map: Dict[int, str] = field(default_factory=lambda: dict(PROXY_PORTS))
    metrics_server: MetricsServerConfig = field(default_factory=MetricsServerConfig)
    credentials: Dict[str, Tuple[str, str]] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path | str) -> "RuntimeConfig":
        path = Path(path)
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)

        raw_port_map = data.get("port_map") or data.get("ports") or {}
        port_map: Dict[int, str] = {}
        for key, value in raw_port_map.items():
            port_map[int(key)] = str(value)

        metrics_data = data.get("metrics_server", {})
        metrics_config = MetricsServerConfig(
            enabled=bool(metrics_data.get("enabled", False)),
            host=str(metrics_data.get("host", "127.0.0.1")),
            port=int(metrics_data.get("port", 8001)),
        )

        credentials_section = data.get("credentials") or {}
        credential_entries = credentials_section.get("entries") or []
        credentials: Dict[str, Tuple[str, str]] = {}
        if credential_entries:
            decrypt_key: Optional[str] = None
            requires_decryption = any(
                "username_encrypted" in entry or "password_encrypted" in entry
                for entry in credential_entries
            )
            if requires_decryption:
                decrypt_key = credentials_section.get("fernet_key")
                if decrypt_key is None:
                    key_path_value = credentials_section.get("fernet_key_file")
                    if key_path_value:
                        key_path = Path(str(key_path_value))
                        try:
                            decrypt_key = key_path.read_text(encoding="utf-8").strip()
                        except OSError as exc:  # pragma: no cover - configuration error path
                            raise ValueError(
                                f"Unable to read Fernet key from '{key_path}'."
                            ) from exc
                if decrypt_key is None:
                    env_name = credentials_section.get("fernet_key_env", "NEXUS_CREDENTIAL_KEY")
                    decrypt_key = os.getenv(env_name)
                    if decrypt_key is None:
                        raise ValueError(
                            "Encrypted credentials provided but Fernet key was not found. "
                            "Set 'fernet_key' or expose the environment variable configured via "
                            "'fernet_key_env'."
                        )

            for entry in credential_entries:
                endpoint = entry.get("endpoint") or entry.get("vpn_endpoint") or entry.get("id")
                if not endpoint:
                    raise ValueError("Each credential entry must define an 'endpoint' identifier")

                username = entry.get("username")
                password = entry.get("password")

                encrypted_username = entry.get("username_encrypted")
                encrypted_password = entry.get("password_encrypted")

                if encrypted_username:
                    if decrypt_key is None:
                        raise ValueError("Encrypted username provided without configuring a Fernet key")
                    try:
                        username = decrypt_secret(str(encrypted_username), decrypt_key)
                    except SecretDecryptionError as exc:
                        raise ValueError("Failed to decrypt username for endpoint '%s'" % endpoint) from exc

                if encrypted_password:
                    if decrypt_key is None:
                        raise ValueError("Encrypted password provided without configuring a Fernet key")
                    try:
                        password = decrypt_secret(str(encrypted_password), decrypt_key)
                    except SecretDecryptionError as exc:
                        raise ValueError("Failed to decrypt password for endpoint '%s'" % endpoint) from exc

                if username is None or password is None:
                    raise ValueError(
                        "Credential entry for endpoint '%s' must define a username and password" % endpoint
                    )

                credentials[str(endpoint)] = (str(username), str(password))

        return cls(
            host=str(data.get("host", LISTENER_HOST)),
            dry_run=bool(data.get("dry_run", True)),
            metrics_interval=float(data.get("metrics_interval", 30.0)),
            port_map=port_map or dict(PROXY_PORTS),
            metrics_server=metrics_config,
            credentials=credentials,
        )

