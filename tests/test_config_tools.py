from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import instance_lock, prepare_state
from nexus.utilities import config_tools
from nexus.utilities.secrets import decrypt_secret, generate_key


def _load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_init_writes_configuration(tmp_path):
    target = tmp_path / "nexus_config.json"
    key_file = tmp_path / "fernet.key"
    key_file.write_text("placeholder", encoding="utf-8")
    result = config_tools.main(
        [
            "init",
            str(target),
            "--host",
            "0.0.0.0",
            "--no-dry-run",
            "--metrics-enabled",
            "--metrics-host",
            "0.0.0.0",
            "--metrics-port",
            "9100",
            "--port",
            "9000=US Denver",
            "--port",
            "9001=US Seattle",
            "--fernet-key-env",
            "MY_KEY",
            "--fernet-key-file",
            str(key_file),
        ]
    )

    assert result == 0
    config = _load_config(target)
    assert config["host"] == "0.0.0.0"
    assert config["dry_run"] is False
    assert config["metrics_interval"] == pytest.approx(30.0)
    assert config["metrics_server"] == {"enabled": True, "host": "0.0.0.0", "port": 9100}
    assert config["port_map"] == {"9000": "US Denver", "9001": "US Seattle"}
    assert config["credentials"]["fernet_key_env"] == "MY_KEY"
    assert config["credentials"]["fernet_key_file"] == str(key_file)


def test_add_encrypted_credentials(tmp_path, monkeypatch):
    target = tmp_path / "config.json"
    config_tools.main(["init", str(target)])

    key = generate_key()
    monkeypatch.setenv("NEXUS_KEY", key)

    result = config_tools.main(
        [
            "add-credential",
            str(target),
            "us-east",
            "--username",
            "user",
            "--password",
            "pass",
            "--encrypt",
            "--fernet-key-env",
            "NEXUS_KEY",
        ]
    )

    assert result == 0
    config = _load_config(target)
    entries = config["credentials"]["entries"]
    assert len(entries) == 1
    entry = entries[0]
    assert "username_encrypted" in entry and "password_encrypted" in entry
    assert decrypt_secret(entry["username_encrypted"], key) == "user"
    assert decrypt_secret(entry["password_encrypted"], key) == "pass"
    assert config["credentials"]["fernet_key_env"] == "NEXUS_KEY"


def test_add_encrypted_credentials_with_key_file(tmp_path):
    target = tmp_path / "config.json"
    config_tools.main(["init", str(target)])

    key = generate_key()
    key_file = tmp_path / "stored.key"
    key_file.write_text(key, encoding="utf-8")

    result = config_tools.main(
        [
            "add-credential",
            str(target),
            "us-east",
            "--username",
            "user",
            "--password",
            "pass",
            "--encrypt",
            "--fernet-key-file",
            str(key_file),
            "--remember-key-file",
        ]
    )

    assert result == 0
    config = _load_config(target)
    entries = config["credentials"]["entries"]
    entry = entries[0]
    assert "username_encrypted" in entry and "password_encrypted" in entry
    assert decrypt_secret(entry["username_encrypted"], key) == "user"
    assert decrypt_secret(entry["password_encrypted"], key) == "pass"
    assert config["credentials"].get("fernet_key") is None
    assert config["credentials"]["fernet_key_file"] == str(key_file)


def test_set_and_remove_port(tmp_path):
    target = tmp_path / "config.json"
    config_tools.main(["init", str(target)])

    assert config_tools.main(["set-port", str(target), "9500", "US Denver"]) == 0
    config = _load_config(target)
    assert config["port_map"]["9500"] == "US Denver"

    assert config_tools.main(["remove-port", str(target), "9500"]) == 0
    config = _load_config(target)
    assert "9500" not in config["port_map"]


def test_replace_credential_entry(tmp_path):
    target = tmp_path / "config.json"
    config_tools.main(["init", str(target)])

    config_tools.main(
        [
            "add-credential",
            str(target),
            "endpoint-1",
            "--username",
            "user1",
            "--password",
            "pass1",
        ]
    )

    result = config_tools.main(
        [
            "add-credential",
            str(target),
            "endpoint-1",
            "--username",
            "user2",
            "--password",
            "pass2",
            "--replace",
        ]
    )

    assert result == 0
    config = _load_config(target)
    entry = config["credentials"]["entries"][0]
    assert entry["username"] == "user2"
    assert entry["password"] == "pass2"


def _canonical_state(root: Path) -> Path:
    state_dir = root / "state"
    prepare_state(state_dir)
    with instance_lock(state_dir):
        pass
    AdminAuthentication(state_dir).set_password("synthetic administrator test password")
    return state_dir


def test_backup_state_cli_round_trip(tmp_path, capsys):
    state_dir = _canonical_state(tmp_path)
    destination = tmp_path / "backup"
    result = config_tools.main(
        ["backup-state", "--state-dir", str(state_dir), "--destination", str(destination)]
    )
    assert result == 0
    output = capsys.readouterr().out
    match = re.search(r"manifest_sha256=([0-9a-f]{64}) files=(\d+) profiles=(\d+)", output)
    assert match is not None
    assert config_tools.main(
        [
            "verify-state-backup",
            "--backup-dir", str(destination),
            "--expected-manifest-sha256", match.group(1),
        ]
    ) == 0
    assert capsys.readouterr().out.strip() == "verify-complete"


def test_backup_state_cli_requires_every_flag():
    with pytest.raises(SystemExit) as exit_info:
        config_tools.main(["backup-state"])
    assert exit_info.value.code == 2
    with pytest.raises(SystemExit) as exit_info:
        config_tools.main(["verify-state-backup", "--backup-dir", "x"])
    assert exit_info.value.code == 2


def test_backup_state_cli_failure_uses_fixed_codes_only(tmp_path, capsys, monkeypatch):
    state_dir = _canonical_state(tmp_path)
    destination = tmp_path / "backup"
    destination.mkdir()  # Existing destination: a fixed-code BackupError.
    assert config_tools.main(
        ["backup-state", "--state-dir", str(state_dir), "--destination", str(destination)]
    ) == 1
    captured = capsys.readouterr()
    assert str(tmp_path) not in captured.err
    assert captured.out == ""

    # Unexpected exceptions must never reach the legacy parser.error text path.
    def exploding(*_args, **_kwargs):
        raise RuntimeError("synthetic secret-ish detail")

    monkeypatch.setattr("nexus.management.state_backup.create_backup", exploding)
    assert config_tools.main(
        ["backup-state", "--state-dir", str(state_dir), "--destination", str(tmp_path / "b2")]
    ) == 1
    captured = capsys.readouterr()
    assert captured.err.strip() == "backup-failed"
    assert "secret-ish" not in captured.err + captured.out


def test_verify_state_backup_cli_rejects_wrong_pin(tmp_path, capsys):
    state_dir = _canonical_state(tmp_path)
    destination = tmp_path / "backup"
    config_tools.main(
        ["backup-state", "--state-dir", str(state_dir), "--destination", str(destination)]
    )
    capsys.readouterr()  # Discard the backup success output.
    assert config_tools.main(
        [
            "verify-state-backup",
            "--backup-dir", str(destination),
            "--expected-manifest-sha256", "0" * 64,
        ]
    ) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() != ""
