"""Catalog increment-update evaluation seam for the bundled provider catalog.

Compares a candidate catalog directory against the bundled catalog and returns
a structured, nonsecret report: service ids, sorted dotted field paths,
version strings and distribution enum values only. Evaluation only: the
report is informational; applying an update is a custody act (a reviewed
commit), not a runtime operation. This module never applies, never writes and
never fetches anything.

Library seam only: no network, no server wiring in this slice; the bundled
catalog is read through the existing ``catalog`` reader and the tests are
mocked (tmp_path fixtures) only. There are no writes anywhere in this module.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .catalog import CatalogError, catalog


_CATALOG_FILE = "catalog.json"

# Fixed nonsecret refusal enum; CatalogError messages are never echoed and no
# candidate content, name, website, note or URL ever reaches a report field.
_CANDIDATE_UNREADABLE = "candidate_unreadable"
_CANDIDATE_INVALID = "candidate_invalid"
_VERSION_NOT_NEWER = "version_not_newer"


@dataclass(frozen=True)
class ChangedService:
    """One common service whose entry differs; fields are dotted paths."""

    service_id: str
    fields: tuple[str, ...]


@dataclass(frozen=True)
class DistributionChange:
    """One common service whose ovpn.distribution enum value changed."""

    service_id: str
    old: str
    new: str


@dataclass(frozen=True)
class CatalogUpdateReport:
    """Informational evaluation result; never an instruction to apply."""

    accepted: bool
    current_version: str
    candidate_version: str | None
    added: tuple[str, ...]
    removed: tuple[str, ...]
    changed: tuple[ChangedService, ...]
    distribution_changes: tuple[DistributionChange, ...]
    refusal_reason: str | None


def _version_tuple(value: str) -> tuple[int, int, int, int]:
    """Numeric "YYYY.MM.DD.N" compare (so .9 < .10, not lexicographic)."""
    year, month, day, revision = value.split(".")
    return int(year), int(month), int(day), int(revision)


def _changed_fields(old_entry: dict, new_entry: dict) -> list[str]:
    """Sorted dotted field paths for one common service entry."""
    fields = []
    for key in sorted(set(old_entry) - {"id"}):
        if key == "ovpn":
            for ovpn_key in sorted(old_entry["ovpn"]):
                if old_entry["ovpn"][ovpn_key] != new_entry["ovpn"][ovpn_key]:
                    fields.append(f"ovpn.{ovpn_key}")
        elif old_entry[key] != new_entry[key]:
            fields.append(key)
    return sorted(fields)


def evaluate_catalog_update(candidate_root) -> CatalogUpdateReport:
    """Evaluate a candidate catalog directory against the bundled catalog.

    The current catalog is always the bundled one (catalog.json is a sibling
    of this module in both trees). The candidate is read through the same
    strict reader; a file-level failure (missing directory or absent
    catalog.json) is ``candidate_unreadable``, a schema/grammar rejection is
    ``candidate_invalid`` (message not echoed), and a candidate that is not
    strictly newer is ``version_not_newer``. When accepted, the report
    compares both validated catalogs by service id. Informational only:
    applying an update is a custody act (reviewed commit), not a runtime
    operation. No writes, no fetches, no network.
    """
    current = catalog(Path(__file__).resolve().parent)
    current_version = current["catalog_version"]
    candidate_path = Path(candidate_root) / _CATALOG_FILE
    try:
        file_present = candidate_path.is_file()
    except OSError:
        file_present = False
    if not file_present:
        return CatalogUpdateReport(
            accepted=False, current_version=current_version, candidate_version=None,
            added=(), removed=(), changed=(), distribution_changes=(),
            refusal_reason=_CANDIDATE_UNREADABLE,
        )
    try:
        candidate = catalog(candidate_root)
    except CatalogError:
        # Fixed classification only: the reader's message is never echoed.
        return CatalogUpdateReport(
            accepted=False, current_version=current_version, candidate_version=None,
            added=(), removed=(), changed=(), distribution_changes=(),
            refusal_reason=_CANDIDATE_INVALID,
        )
    candidate_version = candidate["catalog_version"]
    if _version_tuple(candidate_version) <= _version_tuple(current_version):
        return CatalogUpdateReport(
            accepted=False, current_version=current_version,
            candidate_version=candidate_version,
            added=(), removed=(), changed=(), distribution_changes=(),
            refusal_reason=_VERSION_NOT_NEWER,
        )
    current_rows = {row["id"]: row for row in current["services"]}
    candidate_rows = {row["id"]: row for row in candidate["services"]}
    added = tuple(sorted(set(candidate_rows) - set(current_rows)))
    removed = tuple(sorted(set(current_rows) - set(candidate_rows)))
    changed = []
    distribution_changes = []
    for service_id in sorted(set(current_rows) & set(candidate_rows)):
        old_entry = current_rows[service_id]
        new_entry = candidate_rows[service_id]
        fields = _changed_fields(old_entry, new_entry)
        if fields:
            changed.append(ChangedService(service_id=service_id, fields=tuple(fields)))
            old_distribution = old_entry["ovpn"]["distribution"]
            new_distribution = new_entry["ovpn"]["distribution"]
            if old_distribution != new_distribution:
                distribution_changes.append(DistributionChange(
                    service_id=service_id, old=old_distribution, new=new_distribution,
                ))
    return CatalogUpdateReport(
        accepted=True, current_version=current_version,
        candidate_version=candidate_version, added=added, removed=removed,
        changed=tuple(changed), distribution_changes=tuple(distribution_changes),
        refusal_reason=None,
    )
