"""Stage04 proof-counter tests and preservation of the one canonical form."""
from copy import deepcopy
from pathlib import Path

import pytest

from scripts.management_endpoint_workspace_browser import exact_members, save_proof
from scripts.management_endpoint_workspace_browser import EndpointLayoutReplay


def test_exact_mixed_case_membership_not_labels_or_order():
    assert exact_members(["UK:a", "DE:d"], ["DE:d", "UK:a"])
    assert exact_members([], [])
    assert not exact_members(["uk:a", "DE:d"], ["UK:a", "DE:d"])


@pytest.mark.parametrize("bad", [None, {}, "", False, ["UK:a", "UK:a"], ["UK:a", ""],
                               ["UK:a", None], ["UK:a"], ["UK:a", "DE:d", "UK:f"]])
def test_missing_duplicate_or_widened_members_do_not_pass(bad):
    assert not exact_members(bad, ["UK:a", "DE:d"])


PROOF = {"exact_body": True, "current_revision": True, "persisted_members": True,
         "unrelated_preserved": True, "zero_runtime": True, "write_count": 1, "status": 200}


def test_positive_actual_save_proof():
    assert save_proof(PROOF)


@pytest.mark.parametrize("key", tuple(PROOF))
def test_missing_save_proof_never_passes(key):
    proof = deepcopy(PROOF)
    proof.pop(key)
    assert not save_proof(proof)


@pytest.mark.parametrize(("key", "bad"), [
    ("exact_body", False), ("current_revision", False), ("persisted_members", False),
    ("unrelated_preserved", False), ("zero_runtime", False), ("zero_runtime", 1),
    ("write_count", 0), ("write_count", 2), ("write_count", True), ("status", 409), ("status", None),
])
def test_wrong_authority_retry_runtime_or_missing_response_rejected(key, bad):
    proof = deepcopy(PROOF)
    proof[key] = bad
    assert not save_proof(proof)


@pytest.mark.parametrize("asset", ["app.js", "index.html", "style.css"])
def test_source_root_endpoint_assets_equal(asset):
    root = Path(__file__).resolve().parents[1]
    assert (root / "src/nexus/management/static" / asset).read_bytes() == (
        root / "nexus/management/static" / asset).read_bytes()


def test_problem_review_not_inside_group_or_exact_selection_disclosure():
    from tests.test_management_workspace import structure
    _, ids = structure()
    assert ("section", "editor") in ids["selection-problems"][2]
    assert not any(tag == "details" or identity == "endpoints"
                   for tag, identity in ids["selection-problems"][2])
    assert ids["selection-problems"][1]["aria-labelledby"] == "selection-problems-title"


@pytest.mark.asyncio
async def test_layout_adapter_must_not_rescue_hidden_submit_negative():
    class Client:
        def __init__(self):
            self.calls = []

        async def evaluate(self, expression):
            self.calls.append(expression)
            return False

    client = Client()
    adapter = EndpointLayoutReplay(client, object())
    adapter.legacy_submit_navigation = False
    expression = "document.getElementById('service-form').requestSubmit()"
    assert await adapter.evaluate(expression) is False
    assert client.calls == [expression]
    assert adapter.adaptations == []
