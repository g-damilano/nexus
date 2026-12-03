"""Pure failure-oracle and resource custody tests. No Docker/network/process."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from scripts import management_container_failure_qualify as runner


def info():
    return {"Name": "/secondary", "Id": "secondary-id", "Image": "image",
            "Config": {"Labels": {runner.LABEL: "nonce"}},
            "State": {"Running": False},
            "Mounts": [{"Type": "volume", "Name": "state", "Destination": runner.STATE, "RW": True}]}


def test_container_and_volume_names_cannot_alias_generic_docker_inspection():
    assert len({runner.resource_name("nonce", "primary", kind)
                for kind in ("container", "state", "network")}) == 3
    with pytest.raises(ValueError):
        runner.resource_name("nonce", "primary", "foreign")


def test_plaintext_unauthorized_is_not_json_or_ready():
    assert runner.response_json(b"Local login required.") is None
    assert runner.response_json(b'{"management":"available"}') == {"management": "available"}


def test_root_guard_case_has_no_publication_collision_with_primary():
    assert runner.publication_args(18769, True) == []
    assert runner.publication_args(18769, False) == ["--publish", "127.0.0.1:18769:8766"]


def test_owned_exact_positive():
    value = info()
    assert runner.owned(value, name="secondary", nonce="nonce", image="image", volume="state") is value


@pytest.mark.parametrize("field,value", [
    ("Name", "/primary"), ("Id", ""), ("Image", "foreign"),
    ("Config", {"Labels": {runner.LABEL: "foreign"}}), ("Mounts", []),
    ("Mounts", [{"Type": "bind", "Name": "state", "Destination": runner.STATE, "RW": True}]),
    ("Mounts", [{"Type": "volume", "Name": "other", "Destination": runner.STATE, "RW": True}]),
    ("Mounts", [{"Type": "volume", "Name": "state", "Destination": "/elsewhere", "RW": True}]),
    ("Mounts", [{"Type": "volume", "Name": "state", "Destination": runner.STATE, "RW": False}]),
])
def test_identity_and_state_boundary_fail_closed(field, value):
    candidate = info()
    candidate[field] = value
    with pytest.raises(ValueError):
        runner.owned(candidate, name="secondary", nonce="nonce", image="image", volume="state")


def test_absent_not_owned():
    with pytest.raises(ValueError):
        runner.owned(None, name="secondary", nonce="nonce")


def test_readonly_boundary_positive():
    value = info()
    value["Mounts"][0]["RW"] = False
    assert runner.owned(value, name="secondary", nonce="nonce", volume="state", readonly=True)


def test_failed_start_positive():
    assert runner.failed_start(125, info(), "port is already allocated", "port")


@pytest.mark.parametrize("root", [False, True])
def test_bounded_startup_diagnostic_positive(root):
    text = runner.ROOT_MESSAGE if root else runner.RECOVERY_MESSAGE
    assert runner.startup_diagnostic(1, info(), text + "\n", root=root) == "PASS"


@pytest.mark.parametrize("text", [
    "", "Try again", "Read-only file system", "Permission denied",
    "Traceback (most recent call last):\n" + runner.RECOVERY_MESSAGE,
    runner.RECOVERY_MESSAGE + "\n[Errno 30] /secret/state",
    runner.RECOVERY_MESSAGE + "\nLocal management: ready",
    runner.RECOVERY_MESSAGE + "\nContainer listener ready",
    runner.ROOT_MESSAGE,
])
def test_unknown_unsafe_missing_or_wrong_diagnostic_rejected(text):
    with pytest.raises(ValueError):
        runner.startup_diagnostic(1, info(), text)


def test_success_exit_cannot_pass_bounded_diagnostic():
    with pytest.raises(ValueError):
        runner.startup_diagnostic(0, info(), runner.RECOVERY_MESSAGE)
    with pytest.raises(ValueError):
        runner.startup_diagnostic(1, info(), runner.RECOVERY_MESSAGE, root=True)


@pytest.mark.parametrize("root,error", [
    (False, "OSError: [Errno 30] Read-only file system"),
    (True, "PermissionError: [Errno 13] Permission denied"),
])
def test_frozen_logger_failure_is_hold_never_pass(root, error):
    text = "Traceback (most recent call last):\nnexus/utilities/logger.py\n" + error
    assert runner.startup_diagnostic(1, info(), text, root=root) == "HOLD_OLD_LOGGER_TRACEBACK"


def test_occupied_port_exact_bind_failure_positive():
    assert runner.occupied_port_failure(125, info(),
        "Bind for 127.0.0.1:18769 failed: port is already allocated", 18769)


@pytest.mark.parametrize("text", [
    "invalid port 18769",
    "Bind for 127.0.0.1:18770 failed: port is already allocated",
    "Bind for 0.0.0.0:18769 failed: port is already allocated",
    "port is already allocated",
])
def test_unrelated_port_error_cannot_satisfy_collision_oracle(text):
    with pytest.raises(ValueError):
        runner.occupied_port_failure(125, info(), text, 18769)


@pytest.mark.parametrize("code,running,text,absent", [
    (0, False, "port", False), (125, True, "port", False),
    (125, False, "unknown error", False),
    (125, False, "port\nLocal management: http://127.0.0.1:18769", False),
    (125, False, "port\nContainer listener ready; requires host publication", False),
    (125, False, "port", True),
])
def test_no_false_ready_from_primary_or_unknown_failure(code, running, text, absent):
    value = info()
    value["State"]["Running"] = running
    # Even a healthy primary HTTP response is irrelevant to this secondary.
    with pytest.raises(ValueError):
        runner.failed_start(code, None if absent else value, text, "port")


@pytest.mark.parametrize("running", [False, True])
def test_cleanup_preserves_primary_and_all_volumes(running):
    value = info()
    value["State"]["Running"] = running
    calls = []
    def inspect(name):
        assert name == "secondary"
        return deepcopy(value)
    def call(argv):
        calls.append(argv)
        value["State"]["Running"] = False
    docker = SimpleNamespace(inspect_optional=inspect, call=call)
    assert runner.cleanup_container(docker, "secondary", "nonce", "image") == "stopped-retained"
    assert calls == ([["stop", "--time", "10", "secondary-id"]] if running else [])


@pytest.mark.parametrize("failure", ["label", "name", "image", "unreachable"])
def test_cleanup_never_modifies_unowned_or_unknown(failure):
    value = info()
    value["State"]["Running"] = True
    if failure == "label":
        value["Config"]["Labels"][runner.LABEL] = "foreign"
    if failure == "name":
        value["Name"] = "/primary"
    if failure == "image":
        value["Image"] = "foreign"
    calls = []
    def inspect(_):
        if failure == "unreachable":
            raise RuntimeError("engine unreachable")
        return value
    with pytest.raises((ValueError, RuntimeError)):
        runner.cleanup_container(SimpleNamespace(inspect_optional=inspect, call=calls.append),
                                 "secondary", "nonce", "image")
    assert calls == []


def test_cleanup_absent_is_not_unknown():
    assert runner.cleanup_container(SimpleNamespace(inspect_optional=lambda _: None),
                                    "secondary", "nonce", "image") == "absent"
