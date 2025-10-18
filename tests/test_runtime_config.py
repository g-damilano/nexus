from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus.runtime import NexusRuntime
from nexus.runtime_config import RuntimeConfig
from nexus.utilities.secrets import encrypt_secret, generate_key


def _write_config(tmp_path: Path, payload: dict) -> Path:
    path = tmp_path / "config.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_runtime_uses_port_map_for_vpn_registry() -> None:
    runtime = NexusRuntime(port_map={8080: "US-East"}, dry_run=True)

    assert runtime.vpn_registry.resolve_region_for_port(8080) == "US-East"


def test_runtime_config_loads_plain_credentials(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path,
        {
            "port_map": {"8081": "US East"},
            "credentials": {
                "entries": [
                    {
                        "endpoint": "US East",
                        "username": "plain-user",
                        "password": "plain-pass",
                    }
                ]
            },
        },
    )

    cfg = RuntimeConfig.load(path)
    assert cfg.credentials == {"US East": ("plain-user", "plain-pass")}


def test_runtime_config_decrypts_credentials(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    key = generate_key()
    monkeypatch.setenv("NEXUS_TEST_KEY", key)

    username_token = encrypt_secret("secret-user", key)
    password_token = encrypt_secret("secret-pass", key)

    path = _write_config(
        tmp_path,
        {
            "port_map": {"8081": "US East"},
            "credentials": {
                "fernet_key_env": "NEXUS_TEST_KEY",
                "entries": [
                    {
                        "endpoint": "US East",
                        "username_encrypted": username_token,
                        "password_encrypted": password_token,
                    }
                ],
            },
        },
    )

    cfg = RuntimeConfig.load(path)
    assert cfg.credentials == {"US East": ("secret-user", "secret-pass")}


def test_runtime_config_decrypts_credentials_from_file(tmp_path: Path) -> None:
    key = generate_key()
    key_file = tmp_path / "fernet.key"
    key_file.write_text(key, encoding="utf-8")

    username_token = encrypt_secret("file-user", key)
    password_token = encrypt_secret("file-pass", key)

    path = _write_config(
        tmp_path,
        {
            "port_map": {"8081": "US East"},
            "credentials": {
                "fernet_key_file": str(key_file),
                "entries": [
                    {
                        "endpoint": "US East",
                        "username_encrypted": username_token,
                        "password_encrypted": password_token,
                    }
                ],
            },
        },
    )

    cfg = RuntimeConfig.load(path)
    assert cfg.credentials == {"US East": ("file-user", "file-pass")}


def test_runtime_from_config_preloads_credentials(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    key = generate_key()
    monkeypatch.setenv("NEXUS_TEST_KEY", key)

    path = _write_config(
        tmp_path,
        {
            "port_map": {"8081": "US East"},
            "credentials": {
                "fernet_key_env": "NEXUS_TEST_KEY",
                "entries": [
                    {
                        "endpoint": "US East",
                        "username_encrypted": encrypt_secret("user", key),
                        "password_encrypted": encrypt_secret("pass", key),
                    }
                ],
            },
            "vpn_dns_fallback": ["8.8.8.8", "1.1.1.1", "8.8.8.8"],
        },
    )

    runtime = NexusRuntime.from_config(path)
    assert runtime.credentials_store.get_credentials("US East") == ("user", "pass")
    assert runtime.vpn_dns_fallback == ("8.8.8.8", "1.1.1.1")


def test_runtime_config_parses_vpn_dns_fallback(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path,
        {
            "vpn_dns_fallback": ["8.8.8.8", "not-an-ip", "1.1.1.1"],
        },
    )

    cfg = RuntimeConfig.load(path)
    assert cfg.vpn_dns_fallback == ("8.8.8.8", "1.1.1.1")


def test_runtime_config_role_overrides(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path,
        {
            "port_map": {"8080": "US East"},
            "vpn_pool_roles": {"US East": {"main": 5}},
            "port_roles": {"8080": {"main": 3}},
        },
    )

    cfg = RuntimeConfig.load(path)

    assert cfg.vpn_pool_roles["US East"] == {"main": 5, "backup": 1, "discovery": 1}
    assert cfg.vpn_pool_roles["*"]["backup"] == 1
    assert cfg.port_roles[8080] == {"main": 3, "backup": 1, "discovery": 1}


def test_runtime_config_rejects_invalid_backup(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path,
        {
            "vpn_pool_roles": {"US East": {"main": 3, "backup": 2}},
        },
    )

    with pytest.raises(ValueError):
        RuntimeConfig.load(path)
