"""Resolve explicit endpoint membership without widening the selected set.

This module resolves inventory membership only; it does not qualify tunnels.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterable, Mapping, Protocol, TypeVar


class EndpointCandidate(Protocol):
    endpoint_id: str
    current_score: float


EndpointT = TypeVar("EndpointT", bound=EndpointCandidate)


@dataclass(frozen=True, slots=True)
class EndpointSelection(Generic[EndpointT]):
    requested_ids: tuple[str, ...]
    endpoints: tuple[EndpointT, ...]
    missing_ids: tuple[str, ...]


def resolve_explicit_endpoints(
    inventory: Mapping[str, EndpointT],
    endpoint_ids: Iterable[str],
    *,
    ordered: bool = True,
) -> EndpointSelection[EndpointT]:
    """Return only selected inventory members, ranked within that set.

    An empty selection remains empty. Missing members are reported, never
    replaced. The caller must separately check endpoint qualification.
    """
    if isinstance(endpoint_ids, (str, bytes)):
        raise TypeError("endpoint_ids must be a collection of endpoint IDs")
    requested: dict[str, None] = {}
    for endpoint_id in endpoint_ids:
        if not isinstance(endpoint_id, str) or not endpoint_id.strip():
            raise ValueError("each endpoint ID must be a non-empty string")
        requested[endpoint_id] = None

    found: list[EndpointT] = []
    missing: list[str] = []
    for endpoint_id in requested:
        endpoint = inventory.get(endpoint_id)
        if endpoint is None:
            missing.append(endpoint_id)
            continue
        if endpoint.endpoint_id != endpoint_id:
            raise ValueError("inventory key does not match endpoint identity")
        found.append(endpoint)
    if ordered:
        found.sort(key=lambda endpoint: endpoint.current_score, reverse=True)
    return EndpointSelection(tuple(requested), tuple(found), tuple(missing))
