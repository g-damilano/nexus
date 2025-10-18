import argparse
import json
from argparse import Namespace

import pytest

from nexus import cli
from nexus.runtime_config import RuntimeConfig
from scripts.debug_vpn_flow import _apply_latency_threshold, _parse_args


def test_parse_port_map_success():
    result = cli._parse_port_map(["8080:us-east", "8081:eu-west"])
    assert result == {8080: "us-east", 8081: "eu-west"}


def test_parse_port_map_invalid():
    with pytest.raises(argparse.ArgumentTypeError):
        cli._parse_port_map(["8080-us-east"])


def test_parse_port_redistribution_success():
    result = cli._parse_port_redistribution(["8080=9000,9001"])
    assert result == {8080: [9000, 9001]}


def test_parse_port_redistribution_invalid():
    with pytest.raises(argparse.ArgumentTypeError):
        cli._parse_port_redistribution(["8080-"])


def test_configure_command_non_interactive(tmp_path):
    config_path = tmp_path / "nexus_config.json"
    args = Namespace(
        config=str(config_path),
        non_interactive=True,
        host="0.0.0.0",
        dry_run=False,
        metrics_interval=15.5,
        port=["8080:us-east", "8081:eu-west"],
        redistribute=["8080=9000,9001"],
        metrics_server_enabled=True,
        metrics_server_host="0.0.0.0",
        metrics_server_port=9005,
    )

    exit_code = cli.configure_command(args)
    assert exit_code == 0

    with config_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    assert data["host"] == "0.0.0.0"
    assert data["dry_run"] is False
    assert data["metrics_interval"] == 15.5
    assert data["port_map"] == {"8080": "us-east", "8081": "eu-west"}
    assert data["port_redistribution"] == {"8080": [9000, 9001]}
    assert data["metrics_server"] == {
        "enabled": True,
        "host": "0.0.0.0",
        "port": 9005,
    }
    assert data.get("vpn_dns_fallback") == []


def test_setup_command_creates_default_config(tmp_path, monkeypatch):
    config_path = tmp_path / "nexus_config.json"
    logs_dir = tmp_path / "logs"

    monkeypatch.chdir(tmp_path)
    args = Namespace(config=str(config_path), force=False)

    exit_code = cli.setup_command(args)
    assert exit_code == 0
    assert config_path.exists()
    assert logs_dir.exists()

    with config_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    assert "host" in data


def test_run_command_invokes_runtime(tmp_path, monkeypatch):
    config_path = tmp_path / "nexus_config.json"
    RuntimeConfig().save(config_path)

    called = {}

    async def fake_runtime(config):
        called["config"] = config

    monkeypatch.setattr(cli, "_run_runtime_forever", fake_runtime)

    args = Namespace(config=str(config_path))
    exit_code = cli.run_command(args)

    assert exit_code == 0
    assert isinstance(called["config"], RuntimeConfig)


def test_autorun_command_exits_after_clean_run(tmp_path, monkeypatch):
    config_path = tmp_path / "nexus_config.json"
    RuntimeConfig().save(config_path)

    calls: list[RuntimeConfig] = []

    async def fake_runtime(config):
        calls.append(config)

    monkeypatch.setattr(cli, "_run_runtime_forever", fake_runtime)

    def fake_load(cls, path):
        return RuntimeConfig()

    monkeypatch.setattr(cli.RuntimeConfig, "load", classmethod(fake_load))

    args = Namespace(config=str(config_path), restart_delay=1, max_restarts=None)
    exit_code = cli.autorun_command(args)

    assert exit_code == 0
    assert len(calls) == 1


def test_apply_latency_threshold_sets_value():
    metadata: dict[str, float] = {}
    _apply_latency_threshold(metadata, 125.0)
    assert metadata["max_latency_ms"] == 125.0


def test_apply_latency_threshold_unsets_value():
    metadata = {"max_latency_ms": 42.0}
    _apply_latency_threshold(metadata, None)
    assert "max_latency_ms" not in metadata


def test_debug_vpn_flow_default_threshold_is_none():
    args = _parse_args(["--username", "user", "--password", "pass"])
    assert args.latency_threshold_ms is None


def test_debug_vpn_flow_explicit_threshold_override():
    args = _parse_args([
        "--username",
        "user",
        "--password",
        "pass",
        "--latency-threshold-ms",
        "275.5",
    ])
    assert args.latency_threshold_ms == pytest.approx(275.5)
