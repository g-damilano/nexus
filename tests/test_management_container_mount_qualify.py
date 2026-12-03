"""Pure Docker-created state-lineage counterexamples, never actual Docker."""
from copy import deepcopy

import pytest

from scripts.management_container_mount_qualify import (
    STATE, WRONG, anonymous_volume_metadata, fresh_anonymous_state,
)


def test_current_engine_anonymous_volume_marker_is_not_a_foreign_lab_label():
    assert anonymous_volume_metadata({
        "Name": "new", "Labels": {"com.docker.volume.anonymous": ""}}, "new") is None


@pytest.mark.parametrize("value", [
    {"Name": "foreign", "Labels": {"com.docker.volume.anonymous": ""}},
    {"Name": "new", "Labels": {"nexus.qualification.session": "foreign"}},
    {"Name": "new", "Labels": None},
    {"Name": "new", "Labels": {"com.docker.volume.anonymous": "unqualified"}},
])
def test_unknown_or_foreign_volume_metadata_rejected(value):
    with pytest.raises(ValueError):
        anonymous_volume_metadata(value, "new")


def info():
    return {"Mounts": [{"Destination": STATE, "Type": "volume", "Name": "new-anonymous", "RW": True}]}


def test_fresh_docker_injected_state_positive():
    assert fresh_anonymous_state(info(), {"existing-operator-volume"}) == "new-anonymous"


def test_wrong_destination_cannot_be_confused_with_actual_state():
    value = info()
    value["Mounts"].append({"Destination": WRONG, "Type": "volume", "Name": "new-wrong", "RW": True})
    assert fresh_anonymous_state(value, {"new-wrong"}, wrong_volume="new-wrong") == "new-anonymous"


@pytest.mark.parametrize("field,value", [
    ("Destination", WRONG), ("Type", "bind"), ("Name", ""),
    ("Name", "preexisting"), ("RW", False), ("RW", 1),
])
def test_untrusted_or_prior_volume_is_never_adopted(field, value):
    candidate = info()
    candidate["Mounts"][0][field] = value
    with pytest.raises(ValueError):
        fresh_anonymous_state(candidate, {"preexisting"})


def test_unknown_extra_mount_rejected():
    candidate = info()
    candidate["Mounts"].append(deepcopy(candidate["Mounts"][0]))
    with pytest.raises(ValueError):
        fresh_anonymous_state(candidate, set())


@pytest.mark.parametrize("field,value", [
    ("Name", "foreign"), ("Destination", STATE), ("Type", "bind"), ("RW", False),
])
def test_wrong_target_case_must_use_exact_new_named_volume(field, value):
    candidate = info()
    wrong = {"Destination": WRONG, "Type": "volume", "Name": "new-wrong", "RW": True}
    wrong[field] = value
    candidate["Mounts"].append(wrong)
    with pytest.raises(ValueError):
        fresh_anonymous_state(candidate, set(), wrong_volume="new-wrong")
