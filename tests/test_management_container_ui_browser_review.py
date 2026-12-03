"""Independent mutation-trace negatives; pure data, no browser/process/network."""
from copy import deepcopy

import pytest

from scripts.management_container_ui_browser import qualify_editor_http


RESULT = {
    "service_id": "synthetic-service",
    "selected_members": ["north:a", "south:b"],
    "port": 8001,
    "created_revision": 1,
    "edited_revision": 2,
    "runtime_applied": False,
}
TRACE = [
    {"method": "POST", "path": "/api/services", "status": 200, "body": {
        "service_id": "synthetic-service", "expected_revision": "before-create",
        "endpoint_ids": ["north:a", "south:b"], "port": 8000}},
    {"method": "PUT", "path": "/api/services", "status": 200, "body": {
        "service_id": "synthetic-service", "expected_revision": "after-create",
        "endpoint_ids": ["north:a", "south:b"], "port": 8001}},
]


def test_canonical_create_and_port_edit_fixture_is_accepted():
    assert qualify_editor_http(RESULT, TRACE) is True


def test_create_and_edit_cannot_reuse_the_same_configuration_revision():
    trace = deepcopy(TRACE)
    trace[1]["body"]["expected_revision"] = trace[0]["body"]["expected_revision"]
    with pytest.raises(ValueError):
        qualify_editor_http(RESULT, trace)


def test_port_edit_evidence_must_show_an_actual_port_change():
    trace = deepcopy(TRACE)
    original_port = trace[0]["body"]["port"]
    trace[1]["body"]["port"] = original_port
    result = dict(RESULT, port=original_port)
    with pytest.raises(ValueError):
        qualify_editor_http(result, trace)
