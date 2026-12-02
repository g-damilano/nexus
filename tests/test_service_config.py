"""Synthetic service-intent configuration tests: no VPN or live inventory."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import json

import pytest

from nexus.runtime_config import RuntimeConfig, ServiceConfig, validate_services


def test_legacy_configuration_has_no_service_side_effects(tmp_path):
    path = tmp_path / "legacy.json"
    path.write_text(json.dumps({"port_map": {"8080": "Synthetic"}}), encoding="utf-8")
    config = RuntimeConfig.load(path)
    assert config.services == {}
    assert config.service_for_port(8080) is None
    assert "services" not in config.to_dict()
    assert config.dry_run is True


def test_membership_absent_and_empty_remain_distinct(tmp_path):
    config = RuntimeConfig(
        port_map={8080: "Synthetic", 8081: "Synthetic"},
        services={8080: ServiceConfig("legacy"), 8081: ServiceConfig("empty", ())},
    )
    path = tmp_path / "services.json"
    config.save(path)
    restored = RuntimeConfig.load(path)
    assert restored.services == config.services
    assert "endpoint_ids" not in restored.services[8080].to_dict()
    assert restored.services[8081].to_dict()["endpoint_ids"] == []
    restored.services[8080].validate_activation()
    with pytest.raises(ValueError, match="empty"):
        restored.services[8081].validate_activation()


def test_roundtrip_preserves_identity_revisions_and_membership_without_mutation(tmp_path):
    endpoints = ["Synthetic:a", "Other:b", "Synthetic:a"]
    raw = {
        "8080": {
            "service_id": "stable",
            "endpoint_ids": endpoints,
            "desired_revision": 4,
            "applied_revision": 2,
        }
    }
    config = RuntimeConfig(port_map={8080: "Synthetic"}, services=raw)
    assert endpoints == ["Synthetic:a", "Other:b", "Synthetic:a"]
    assert config.services[8080].endpoint_ids == ("Synthetic:a", "Other:b")
    payload = config.to_dict()
    payload["services"]["8080"]["endpoint_ids"].append("Unexpected:c")
    assert config.services[8080].endpoint_ids == ("Synthetic:a", "Other:b")
    path = tmp_path / "intent.json"
    config.save(path)
    assert RuntimeConfig.load(path).services == config.services
    with pytest.raises(FrozenInstanceError):
        config.services[8080].service_id = "changed"


@pytest.mark.parametrize("service_id", ["", " ", None, 12])
def test_invalid_service_identity_rejected(service_id):
    with pytest.raises(ValueError):
        ServiceConfig(service_id)


@pytest.mark.parametrize("endpoint_ids", ["Synthetic:a", 7, {}, [""], [" "], [None], [1]])
def test_invalid_membership_rejected(endpoint_ids):
    with pytest.raises(ValueError):
        ServiceConfig("service", endpoint_ids)


@pytest.mark.parametrize(
    "desired,applied",
    [(0, None), (-1, None), (True, None), (1.5, None), ("2", None),
     (None, None), (1, 0), (1, -1), (1, True), (1, 1.5), (1, 2)],
)
def test_invalid_revision_rejected(desired, applied):
    with pytest.raises(ValueError):
        ServiceConfig("service", desired_revision=desired, applied_revision=applied)


def test_service_ports_and_ids_are_unique_and_configured():
    with pytest.raises(ValueError, match="unique"):
        validate_services(
            {8080: ServiceConfig("same"), 8081: ServiceConfig("same")},
            {8080: "Synthetic", 8081: "Synthetic"}, {},
        )
    with pytest.raises(ValueError, match="port_map"):
        validate_services({8082: ServiceConfig("missing")}, {8080: "Synthetic"}, {})
    with pytest.raises(ValueError, match="duplicate"):
        validate_services(
            {8080: ServiceConfig("first"), "8080": ServiceConfig("second")},
            {8080: "Synthetic"}, {},
        )


@pytest.mark.parametrize("port", [True, 8080.5, "not-a-port", 0, 65536])
def test_invalid_service_ports_rejected(port):
    with pytest.raises(ValueError):
        validate_services({port: ServiceConfig("bad")}, {port: "Synthetic"}, {})


@pytest.mark.parametrize("services", [None, [], "legacy"])
def test_malformed_service_section_fails_closed(tmp_path, services):
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps({"services": services}), encoding="utf-8")
    with pytest.raises(ValueError):
        RuntimeConfig.load(path)


def test_unknown_service_fields_fail_closed():
    with pytest.raises(ValueError, match="unknown"):
        ServiceConfig.from_config({"service_id": "s", "endpont_ids": ["Synthetic:a"]})


@pytest.mark.parametrize("target_members", [("Synthetic:a",), ("Synthetic:a", "Other:b"), ()])
def test_redistribution_accepts_only_explicit_subsets(target_members):
    services = {
        8080: ServiceConfig("ingress", ("Synthetic:a", "Other:b")),
        8081: ServiceConfig("destination", target_members),
    }
    result = validate_services(services, {8080: "Synthetic", 8081: "Other"}, {8080: [8081]})
    assert result == services
    assert result is not services


@pytest.mark.parametrize("destination", [None, ServiceConfig("target"), ServiceConfig("target", ("Synthetic:z",))])
def test_redistribution_rejects_unprovable_or_wider_destination(destination):
    services = {8080: ServiceConfig("ingress", ("Synthetic:a",))}
    if destination is not None:
        services[8081] = destination
    with pytest.raises(ValueError):
        validate_services(services, {8080: "Synthetic", 8081: "Synthetic"}, {8080: [8081]})


def test_redistribution_destination_must_exist():
    with pytest.raises(ValueError, match="destination must exist"):
        validate_services(
            {8080: ServiceConfig("ingress", ("Synthetic:a",))},
            {8080: "Synthetic"}, {8080: [8081]},
        )


def test_absent_services_leave_legacy_redistribution_unchanged():
    assert validate_services({}, {8080: "Synthetic"}, {8080: [9999]}) == {}


def test_credentials_persistence_behavior_unchanged(tmp_path):
    path = tmp_path / "credential-input.json"
    path.write_text(json.dumps({
        "port_map": {"8080": "Synthetic"},
        "services": {"8080": {"service_id": "s", "endpoint_ids": ["Synthetic:a"]}},
        "credentials": {"entries": [
            {"endpoint": "Synthetic:a", "username": "synthetic", "password": "synthetic"}
        ]},
    }), encoding="utf-8")
    config = RuntimeConfig.load(path)
    assert config.credentials == {"Synthetic:a": ("synthetic", "synthetic")}
    assert "credentials" not in config.to_dict()
    assert config.credentials == {"Synthetic:a": ("synthetic", "synthetic")}
