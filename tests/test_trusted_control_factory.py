"""Trusted factory binds managed runtime only for managed-ready saved state.

Fixture configurations are synthetic contract fixtures; no live evidence.
"""
import json

from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.integration import build_trusted_control_factory


def _managed_document():
    return {
        "host": "127.0.0.1",
        "dry_run": True,
        "port_map": {"19080": "east"},
        "services": {
            "19080": {"service_id": "a", "desired_revision": 1,
                      "endpoint_ids": ["east:alpha"]},
        },
    }


def test_fresh_unconfigured_state_falls_back_without_exception(tmp_path):
    state = prepare_state(tmp_path / "state")
    factory = build_trusted_control_factory(state.identity_path, state.key_path)
    control = factory(ConfigurationStore(state.config_path), state.profiles_path)
    assert control.adapter is None
    snapshot = control.snapshot()
    assert snapshot["runtime_binding"] == "unavailable"
    assert snapshot["qualification_acquisition"] == "unavailable"


def test_managed_ready_configuration_binds_adapter(tmp_path):
    state = prepare_state(tmp_path / "state")
    state.config_path.write_text(json.dumps(_managed_document()))
    folder = state.profiles_path / "east"
    folder.mkdir()
    (folder / "alpha.ovpn").write_text(
        "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC CA\n</ca>\n")
    factory = build_trusted_control_factory(state.identity_path, state.key_path)
    control = factory(ConfigurationStore(state.config_path), state.profiles_path)
    assert control.adapter is not None
    snapshot = control.snapshot()
    assert snapshot["runtime_binding"] == "configured"
    assert snapshot["qualification_acquisition"] == "unavailable"


def test_malformed_configuration_falls_back(tmp_path):
    state = prepare_state(tmp_path / "state")
    state.config_path.write_text(json.dumps({**_managed_document(), "host": "0.0.0.0"}))
    factory = build_trusted_control_factory(state.identity_path, state.key_path)
    control = factory(ConfigurationStore(state.config_path), state.profiles_path)
    assert control.adapter is None
    snapshot = control.snapshot()
    assert snapshot["runtime_binding"] == "unavailable"


def test_empty_or_missing_instance_identity_falls_back(tmp_path):
    state = prepare_state(tmp_path / "state")
    state.identity_path.write_text("")
    factory = build_trusted_control_factory(state.identity_path, state.key_path)
    control = factory(ConfigurationStore(state.config_path), state.profiles_path)
    assert control.adapter is None
    missing = build_trusted_control_factory(state.directory / "absent-instance-id", state.key_path)
    control = missing(ConfigurationStore(state.config_path), state.profiles_path)
    assert control.adapter is None
    assert control.snapshot()["runtime_binding"] == "unavailable"
