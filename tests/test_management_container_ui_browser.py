"""Mutation trace oracle counterexamples; no browser/process/network."""
import copy
from types import SimpleNamespace

import pytest
from scripts.management_container_ui_browser import qualify_editor_http, run


RESULT = dict(service_id="service-1", selected_members=["north:a", "south:b"],
              port=8001, created_revision=1, edited_revision=2, runtime_applied=False)
TRACE = [
    dict(method="POST", path="/api/services", status=200, body={
        "service_id": "service-1", "expected_revision": "before",
        "endpoint_ids": ["north:a", "south:b"], "port": 8000}),
    dict(method="PUT", path="/api/services", status=200, body={
        "service_id": "service-1", "expected_revision": "after-create",
        "endpoint_ids": ["south:b", "north:a"],
        "port": 8001}),
]


def test_exact_two_reviewed_desired_mutations_and_readback_pass():
    assert qualify_editor_http(RESULT, TRACE)


@pytest.mark.parametrize("extra", [
    TRACE[0], dict(method="POST", path="/api/service-control/action", status=200, body={}),
])
def test_duplicate_save_or_runtime_action_cannot_pass(extra):
    with pytest.raises(ValueError, match="extra mutation"):
        qualify_editor_http(RESULT, TRACE + [extra])


@pytest.mark.parametrize("field,value", [
    ("method", "POST"), ("path", "/api/services/other"), ("status", 409),
])
def test_wrong_mutation_identity_or_conflict_fails(field, value):
    wrong = copy.deepcopy(TRACE)
    wrong[1][field] = value
    with pytest.raises(ValueError, match="mismatch"):
        qualify_editor_http(RESULT, wrong)


@pytest.mark.parametrize("members", [
    ["north:a"], ["north:a", "south:b", "unselected:c"],
    ["north:a", "north:a", "south:b"],
])
def test_missing_widened_or_duplicate_membership_fails(members):
    wrong = copy.deepcopy(TRACE)
    wrong[1]["body"]["endpoint_ids"] = members
    with pytest.raises(ValueError, match="mismatch"):
        qualify_editor_http(RESULT, wrong)


@pytest.mark.parametrize("revision", ["", None, 1, False])
def test_missing_or_unqualified_revision_cannot_pass(revision):
    wrong = copy.deepcopy(TRACE)
    wrong[1]["body"]["expected_revision"] = revision
    with pytest.raises(ValueError, match="mismatch"):
        qualify_editor_http(RESULT, wrong)


def test_live_apply_claim_is_not_desired_configuration_success():
    with pytest.raises(ValueError, match="read back"):
        qualify_editor_http(dict(RESULT, runtime_applied=True), TRACE)


@pytest.mark.parametrize("field,value", [
    ("created_revision", True), ("created_revision", "1"), ("edited_revision", 2.0),
])
def test_truthy_or_coerced_revision_is_not_an_exact_save_readback(field, value):
    wrong = dict(RESULT)
    wrong[field] = value
    with pytest.raises(ValueError, match="read back"):
        qualify_editor_http(wrong, TRACE)


@pytest.mark.asyncio
async def test_existing_stage_is_never_overwritten_on_early_failure(tmp_path):
    stage = tmp_path / "existing"
    stage.mkdir()
    report = stage / "report.json"
    report.write_bytes(b"existing evidence")
    with pytest.raises(FileExistsError):
        await run(SimpleNamespace(stage=stage))
    assert report.read_bytes() == b"existing evidence"
    assert not (stage / "ui-report.json").exists()


@pytest.mark.parametrize("index", [0, 1])
def test_fixed_uri_still_requires_exact_body_service_identity(index):
    wrong = copy.deepcopy(TRACE)
    wrong[index]["body"]["service_id"] = "different-service"
    with pytest.raises(ValueError, match="mismatch"):
        qualify_editor_http(RESULT, wrong)
