"""Scoped tests for explicit inventory membership (no network access)."""
from dataclasses import dataclass

import pytest

from nexus.utilities.endpoint_selection import resolve_explicit_endpoints


@dataclass
class Candidate:
    endpoint_id: str
    current_score: float


@pytest.fixture
def inventory():
    return {
        key: Candidate(key, score)
        for key, score in [("UK:a", 1), ("UK:b", 99), ("DE:c", 2)]
    }


def test_cross_region_selection_never_uses_unselected_high_score(inventory):
    result = resolve_explicit_endpoints(inventory, ["UK:a", "DE:c"])
    assert [e.endpoint_id for e in result.endpoints] == ["DE:c", "UK:a"]
    assert result.requested_ids == ("UK:a", "DE:c")
    assert result.missing_ids == ()


def test_duplicate_ids_and_unordered_selection(inventory):
    result = resolve_explicit_endpoints(
        inventory, ["UK:a", "DE:c", "UK:a"], ordered=False
    )
    assert [e.endpoint_id for e in result.endpoints] == ["UK:a", "DE:c"]
    assert result.requested_ids == ("UK:a", "DE:c")


def test_empty_selection_does_not_fall_back(inventory):
    result = resolve_explicit_endpoints(inventory, [])
    assert result.endpoints == result.missing_ids == result.requested_ids == ()


def test_missing_member_is_not_replaced(inventory):
    result = resolve_explicit_endpoints(inventory, ["UK:removed", "UK:a"])
    assert [e.endpoint_id for e in result.endpoints] == ["UK:a"]
    assert result.missing_ids == ("UK:removed",)


def test_all_selected_members_missing(inventory):
    result = resolve_explicit_endpoints(inventory, ["UK:removed"])
    assert result.endpoints == ()
    assert result.missing_ids == ("UK:removed",)


def test_inventory_changes_do_not_expand_membership(inventory):
    selection = ("UK:a", "DE:c")
    del inventory["UK:a"]
    inventory["UK:new"] = Candidate("UK:new", 100)
    result = resolve_explicit_endpoints(inventory, selection)
    assert [e.endpoint_id for e in result.endpoints] == ["DE:c"]
    assert result.missing_ids == ("UK:a",)


def test_disjoint_services_within_same_region(inventory):
    a = resolve_explicit_endpoints(inventory, ["UK:a"])
    b = resolve_explicit_endpoints(inventory, ["UK:b"])
    assert a.endpoints == (inventory["UK:a"],)
    assert b.endpoints == (inventory["UK:b"],)


@pytest.mark.parametrize("invalid", [[""], ["  "], [None], [1]])
def test_invalid_id_rejected(inventory, invalid):
    with pytest.raises(ValueError):
        resolve_explicit_endpoints(inventory, invalid)


@pytest.mark.parametrize("invalid", ["UK:a", b"UK:a"])
def test_single_string_is_not_interpreted_as_collection(inventory, invalid):
    with pytest.raises(TypeError):
        resolve_explicit_endpoints(inventory, invalid)


def test_inconsistent_inventory_identity_rejected(inventory):
    inventory["UK:a"] = inventory["UK:b"]
    with pytest.raises(ValueError):
        resolve_explicit_endpoints(inventory, ["UK:a"])
