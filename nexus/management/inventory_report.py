"""Bounded inventory scan, immutable baseline capture and change diff (core only).

Implements ``docs/web-control-centre/inventory-change-report-contract-20261212.md``
v3.1 at the core level: a single bounded walk enumerates the profile library
with errors surfaced, every enumerated ``.ovpn`` entry is inspected through the
committed ``ProfileInventory.inspect`` via a nonenumerating root adapter, and
baselines are explicit immutable references. No HTTP wiring, no session store,
no persistent state and no ``VPNRegistry`` construction live here; saved-service
impact, session slots, CAS and routes are deferred to the next bounded batch.

Fail-closed rules (contract §3.3, §4.2, §5):
- any indeterminate scan evidence (vanishing entry, unreadable directory,
  symlink/junction region, row reasons ``profile_missing``/``linked_path``/
  ``profile_unreadable``/``file_changed_during_read``/``dependency_unreadable``
  or any reason not fixed by the committed parser) rejects the ENTIRE scan;
- aggregate caps are inclusive; the first entry beyond a cap is
  ``scan_incomplete_cap_reached``, never silent truncation;
- all counting happens during the walk, before any sorting or file reads.

All failures are privacy-safe: fixed reason codes only, never paths, contents
or raw exception text.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from fnmatch import fnmatch
from pathlib import Path
import os
import stat
from typing import Iterator

from nexus.utilities import profile_inventory as _profile_inventory_module
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import EndpointInfo

from .service_control import ControlError

# Contract §5 aggregate caps (inclusive limits; overflow fails closed).
MAX_ENTRIES = 4096          # ALL entries: ignored files, empty region dirs included
MAX_REGIONS = 256           # real region directories
MAX_ENDPOINTS = 1024        # qualifying .ovpn endpoint rows

# Production scanner configuration (contract §3.5, §4.3).
DEFAULT_MAX_FILE_BYTES = 1024 * 1024  # ProfileInventory committed default
ALLOW_MANAGED_AUTH = True             # both production callers pass True

# Opaque baseline id bound (contract §2.1).
BASELINE_ID_MAX_LEN = 64

# Fixed scan verdict reason codes (contract §4.2, §5).
REASON_REGIONS_DIR_MISSING = "regions_dir_missing"
REASON_REGIONS_DIR_NOT_DIRECTORY = "regions_dir_not_directory"
REASON_REGIONS_DIR_UNREADABLE = "regions_dir_unreadable"
REASON_LINKED_REGION_ENTRY = "linked_region_entry"
REASON_REGION_UNREADABLE = "region_unreadable"
REASON_ENTRY_VANISHED = "entry_vanished"
REASON_CAP_REACHED = "scan_incomplete_cap_reached"

# Row reasons that are indeterminate scan evidence and reject the whole scan
# (contract §3.3). ``dependency_missing`` is deliberately NOT in this set: it
# retains a present, determinate ``blocked`` row.
SCAN_REJECT_ROW_REASONS = frozenset({
    "profile_missing",
    "linked_path",
    "profile_unreadable",
    "file_changed_during_read",
    "dependency_unreadable",
})

# Every reason fixed by the committed parser that is NOT indeterminate. A row
# carrying any reason outside this set (unknown to the committed parser, or in
# SCAN_REJECT_ROW_REASONS) rejects the entire scan.
DETERMINATE_ROW_REASONS = frozenset({
    # _read
    "path_outside_library",
    "path_escape",
    "not_regular_file",
    "file_too_large",
    # _dependency
    "unsafe_dependency_path",
    "dependency_missing",
    "dependency_empty",
    # _parse
    "unsupported_encoding",
    "unsupported_control_character",
    "empty_inline_block",
    "unsupported_inline_syntax",
    "unsupported_directive_encoding",
    "unsupported_escape_syntax",
    "unsupported_quoting",
    "unsafe_directive",
    "credential_prerequisite_unverified",
    "duplicate_credential_directive",
    "unsupported_dependency_syntax",
    "unsupported_arguments",
    "unsupported_device",
    "unsupported_protocol",
    "unsupported_remote",
    # Canonical fall-through reason for options the committed parser does not
    # fix (profile_inventory.py:333); determinate blocked rows, never reject.
    "unsupported_directive",
    "required_client_directive_missing",
    "certificate_key_pair_incomplete",
    "unterminated_inline_block",
})

REASON_UNKNOWN_ROW = "unknown_row_reason"

# Classification labels (contract §3.2, §3.4).
CLASSIFICATION_ADDED = "added"
CLASSIFICATION_MISSING = "missing"
CLASSIFICATION_CHANGED_PROFILE = "changed_profile"
CLASSIFICATION_CHANGED_STATUS = "changed_status"
CLASSIFICATION_CHANGED_DEPENDENCIES = "changed_dependencies"
CLASSIFICATION_CHANGED_REASONS = "changed_reasons"
CLASSIFICATION_UNCHANGED = "unchanged"

# Diff-compared fields, in precedence order (contract §3.4). ``checked_at`` and
# per-row ``evidence_sha256`` are excluded from the diff by design.
FIELD_REGION = "region"
FIELD_STATUS = "status"
FIELD_PROFILE_SHA256 = "profile_sha256"
FIELD_DEPENDENCIES = "dependencies"
FIELD_REASONS = "reasons"
FIELD_CREDENTIAL_REQUIREMENT = "credential_requirement"

CONSISTENCY_PER_FILE_ONLY = "per_file_only"  # contract §4.4 declared limitation


class InventoryRootAdapter:
    """Minimal nonenumerating root adapter (contract §4.3).

    ``ProfileInventory.__init__`` reads only ``registry.regions_dir``; this
    object exposes exactly that attribute and no registry methods, so no
    ``VPNRegistry`` construction (unbounded sort/glob enumeration) is needed.
    """

    __slots__ = ("regions_dir",)

    def __init__(self, regions_dir: Path) -> None:
        self.regions_dir = Path(regions_dir)


@dataclass(frozen=True, slots=True)
class ScannerPolicy:
    """Scanner configuration pair stored in the baseline at capture (§3.5).

    The gate compares these module policy constants, the managed-auth mode and
    the byte limit — never the per-row derived policy string, which changes by
    design when a profile gains/loses ``auth-user-pass``.
    """

    policy: str
    managed_auth_policy: str
    allow_managed_auth: bool
    max_file_bytes: int


def current_scanner_policy(
    *,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    allow_managed_auth: bool = ALLOW_MANAGED_AUTH,
) -> ScannerPolicy:
    """Snapshot the live scanner policy constants for the gate."""
    return ScannerPolicy(
        policy=_profile_inventory_module._POLICY,
        managed_auth_policy=_profile_inventory_module._MANAGED_AUTH_POLICY,
        allow_managed_auth=allow_managed_auth,
        max_file_bytes=max_file_bytes,
    )


def _check_policy_gate(baseline: "InventoryBaseline", current: ScannerPolicy) -> None:
    """§3.5: any mismatch raises the fixed privacy-safe policy error."""
    if baseline.policy != current:
        raise ControlError(409, "inventory_scan_policy_changed")


@dataclass(frozen=True, slots=True)
class EndpointRow:
    """One determinate enumeration result for an enumerated endpoint."""

    endpoint_id: str
    region: str
    status: str
    profile_sha256: str | None
    dependencies: tuple[tuple[str, str], ...]  # sorted (relative_path, sha256)
    reasons: tuple[str, ...]
    credential_requirement: str


@dataclass(frozen=True, slots=True)
class ScanCounts:
    entries: int
    regions: int
    endpoints: int


@dataclass(frozen=True, slots=True)
class ScanResult:
    """Outcome of the single bounded walk (§4.2, §5)."""

    complete: bool
    reasons: tuple[str, ...]  # fixed codes; empty when complete
    counts: ScanCounts
    rows: tuple[EndpointRow, ...]  # populated only when complete


@dataclass(frozen=True, slots=True)
class InventoryBaseline:
    """Explicit immutable reference: enumerated present profiles only (§3.1).

    No synthetic missing rows; reports never advance or rewrite it.
    """

    baseline_id: str
    captured_at: datetime
    policy: ScannerPolicy
    regions_dir: Path
    rows: tuple[EndpointRow, ...]  # sorted by endpoint_id


@dataclass(frozen=True, slots=True)
class ChangeEntry:
    """One classified endpoint id; all differing fields always listed (§3.4)."""

    endpoint_id: str
    classification: str
    changed_fields: tuple[str, ...]  # sorted, regardless of primary class
    current_status: str | None  # None for `missing`
    reasons: tuple[str, ...]
    changed_dependency_count: int


@dataclass(frozen=True, slots=True)
class ChangeReport:
    """Deterministic diff against one immutable baseline (timestamp-neutral)."""

    baseline_id: str
    changes: tuple[ChangeEntry, ...]  # sorted by endpoint_id
    added: int
    missing: int
    unchanged: int
    consistency: str = CONSISTENCY_PER_FILE_ONLY  # §4.4: no cross-file claims


def _is_link(entry: os.DirEntry) -> bool:
    """True for symlinks and Windows junctions/reparse points.

    A vanished entry re-raises FileNotFoundError so the walk maps it to the
    fixed ``entry_vanished`` code; other uninspectable entries fail closed
    as links (determinate reject evidence).
    """
    path = Path(entry.path)
    try:
        if entry.is_symlink():
            return True
        if hasattr(path, "is_junction"):
            return bool(path.is_junction())
        st = os.lstat(path)
    except FileNotFoundError:
        raise
    except OSError:
        return True
    return bool(getattr(st, "st_file_attributes", 0)) and bool(
        st.st_file_attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


def _validate_baseline_id(baseline_id: str) -> str:
    if (
        not isinstance(baseline_id, str)
        or not baseline_id
        or len(baseline_id) > BASELINE_ID_MAX_LEN
        or not baseline_id.isascii()
    ):
        raise ControlError(400, "inventory_baseline_id_invalid")
    return baseline_id


def _row_from_qualification(endpoint_id: str, region: str, qual) -> EndpointRow:
    return EndpointRow(
        endpoint_id=endpoint_id,
        region=region,
        status=qual.status,
        profile_sha256=qual.profile_sha256,
        dependencies=tuple(
            (dep.relative_path, dep.sha256) for dep in qual.dependencies
        ),
        reasons=tuple(qual.reasons),
        credential_requirement=qual.credential_requirement,
    )


def _row_rejects_scan(row: EndpointRow) -> str | None:
    """Return the fixed reject reason when a row is indeterminate evidence."""
    for reason in row.reasons:
        if reason in SCAN_REJECT_ROW_REASONS:
            return reason
        if reason not in DETERMINATE_ROW_REASONS:
            return REASON_UNKNOWN_ROW
    return None


def bounded_scan(
    regions_dir: Path,
    *,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    allow_managed_auth: bool = ALLOW_MANAGED_AUTH,
) -> ScanResult:
    """Single bounded walk (§4.2) with the committed ``inspect`` per file (§4.3).

    Counts ALL entries during ``os.scandir`` before any sorting or reading;
    caps are inclusive and overflow fails closed. Errors are surfaced, never
    swallowed: a missing/unlistable root, a symlink/junction region entry, a
    vanished entry or cap overflow yields ``complete=False`` with fixed reason
    codes and no rows.
    """
    root = Path(regions_dir)
    try:
        st = os.lstat(root)
    except FileNotFoundError:
        return ScanResult(False, (REASON_REGIONS_DIR_MISSING,), ScanCounts(0, 0, 0), ())
    except OSError:
        return ScanResult(False, (REASON_REGIONS_DIR_UNREADABLE,), ScanCounts(0, 0, 0), ())
    try:
        is_link = _is_link_path(root)
    except FileNotFoundError:
        # Root vanished between the first lstat and the link check:
        # indeterminate evidence -> fixed code, never a raw exception.
        return ScanResult(False, (REASON_ENTRY_VANISHED,), ScanCounts(0, 0, 0), ())
    except OSError:
        return ScanResult(False, (REASON_REGIONS_DIR_UNREADABLE,), ScanCounts(0, 0, 0), ())
    if not stat.S_ISDIR(st.st_mode) or is_link:
        return ScanResult(
            False, (REASON_REGIONS_DIR_NOT_DIRECTORY,), ScanCounts(0, 0, 0), (),
        )

    entries = regions = endpoints = 0
    cap_hit = False
    unreadable: str | None = None
    linked: str | None = None
    vanished: str | None = None
    candidates: list[EndpointInfo] = []
    inventory = ProfileInventory(
        InventoryRootAdapter(root),
        max_file_bytes=max_file_bytes,
        allow_managed_auth=allow_managed_auth,
    )

    def walk() -> Iterator[None]:
        nonlocal entries, regions, endpoints, cap_hit, unreadable, linked, vanished
        try:
            with os.scandir(root) as scan:
                for entry in scan:
                    entries += 1
                    if entries > MAX_ENTRIES:
                        cap_hit = True
                        return
                    if _is_link(entry):
                        linked = REASON_LINKED_REGION_ENTRY
                        return
                    if not entry.is_dir(follow_symlinks=False):
                        continue  # ignored non-directory entry, still counted
                    regions += 1
                    if regions > MAX_REGIONS:
                        cap_hit = True
                        return
                    region = entry.name
                    try:
                        with os.scandir(entry.path) as inner:
                            for inner_entry in inner:
                                entries += 1
                                if entries > MAX_ENTRIES:
                                    cap_hit = True
                                    return
                                # Canonical enumeration is Path.glob("*.ovpn")
                                # (vpn_registry.py:174); fnmatch applies
                                # os.path.normcase, matching native glob
                                # case semantics (case-insensitive on Windows,
                                # case-sensitive on POSIX). Literal suffix
                                # checks diverge on mixed-case suffixes.
                                if not fnmatch(inner_entry.name, "*.ovpn"):
                                    continue
                                endpoints += 1
                                if endpoints > MAX_ENDPOINTS:
                                    cap_hit = True
                                    return
                                candidates.append(EndpointInfo(
                                    endpoint_id=f"{region}:{Path(inner_entry.name).stem}",
                                    region=region,
                                    ovpn_path=Path(inner_entry.path),
                                    hostname=Path(inner_entry.name).stem.replace("-", "."),
                                ))
                    except FileNotFoundError:
                        # Region directory vanished mid-walk: indeterminate.
                        vanished = REASON_ENTRY_VANISHED
                        return
                    except OSError:
                        unreadable = REASON_REGION_UNREADABLE
                        return
        except FileNotFoundError:
            vanished = REASON_ENTRY_VANISHED
        except OSError:
            unreadable = REASON_REGIONS_DIR_UNREADABLE

    walk()

    if cap_hit:
        return ScanResult(False, (REASON_CAP_REACHED,), ScanCounts(entries, regions, endpoints), ())
    if unreadable is not None:
        return ScanResult(False, (unreadable,), ScanCounts(entries, regions, endpoints), ())
    if vanished is not None:
        return ScanResult(False, (vanished,), ScanCounts(entries, regions, endpoints), ())
    if linked is not None:
        return ScanResult(False, (linked,), ScanCounts(entries, regions, endpoints), ())

    rows: list[EndpointRow] = []
    reject_reasons: list[str] = []
    for endpoint in candidates:
        qual = inventory.inspect(endpoint)
        row = _row_from_qualification(endpoint.endpoint_id, endpoint.region, qual)
        reject = _row_rejects_scan(row)
        if reject is not None:
            reject_reasons.append(reject)
        rows.append(row)
    if reject_reasons:
        # Indeterminate row evidence rejects the ENTIRE scan, preserving the
        # last complete baseline (contract §3.3); no partial rows are returned.
        return ScanResult(
            False, tuple(sorted(set(reject_reasons))),
            ScanCounts(entries, regions, endpoints), (),
        )
    rows.sort(key=lambda row: row.endpoint_id)
    return ScanResult(
        True, (), ScanCounts(entries, regions, endpoints), tuple(rows),
    )


def capture_baseline(
    baseline_id: str,
    regions_dir: Path,
    *,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    allow_managed_auth: bool = ALLOW_MANAGED_AUTH,
    captured_at: datetime | None = None,
) -> InventoryBaseline:
    """Capture an explicit immutable baseline (contract §3.1).

    The id is caller-supplied and opaque (≤64 ASCII chars); this core function
    never generates, advances or rewrites ids — slot storage and CAS belong to
    the future Management-owned session store. An incomplete scan or any
    indeterminate row evidence raises the fixed
    ``inventory_scan_incomplete`` ControlError and yields no baseline.
    """
    baseline_id = _validate_baseline_id(baseline_id)
    scan = bounded_scan(
        regions_dir, max_file_bytes=max_file_bytes, allow_managed_auth=allow_managed_auth,
    )
    if not scan.complete:
        raise ControlError(409, "inventory_scan_incomplete", reasons=scan.reasons)
    return InventoryBaseline(
        baseline_id=baseline_id,
        captured_at=captured_at or datetime.now(timezone.utc),
        policy=current_scanner_policy(
            max_file_bytes=max_file_bytes, allow_managed_auth=allow_managed_auth,
        ),
        regions_dir=Path(regions_dir),
        rows=scan.rows,
    )


def _dependency_diff_count(old: EndpointRow, new: EndpointRow) -> int:
    return sum(1 for a, b in zip(old.dependencies, new.dependencies) if a != b) + abs(
        len(old.dependencies) - len(new.dependencies)
    )


def _classify(old: EndpointRow, new: EndpointRow) -> tuple[str, tuple[str, ...]]:
    """Shared-ID precedence (§3.4) plus the exhaustive sorted changed_fields."""
    changed: list[str] = []
    if old.region != new.region:
        changed.append(FIELD_REGION)
    if old.profile_sha256 != new.profile_sha256:
        changed.append(FIELD_PROFILE_SHA256)
    if old.status != new.status:
        changed.append(FIELD_STATUS)
    if old.dependencies != new.dependencies:
        changed.append(FIELD_DEPENDENCIES)
    if old.reasons != new.reasons:
        changed.append(FIELD_REASONS)
    if old.credential_requirement != new.credential_requirement:
        changed.append(FIELD_CREDENTIAL_REQUIREMENT)
    changed.sort()
    if not changed:
        return CLASSIFICATION_UNCHANGED, ()
    # First differing group in fixed precedence order decides the primary class.
    if FIELD_PROFILE_SHA256 in changed:
        primary = CLASSIFICATION_CHANGED_PROFILE
    elif FIELD_STATUS in changed:
        primary = CLASSIFICATION_CHANGED_STATUS
    elif FIELD_DEPENDENCIES in changed:
        primary = CLASSIFICATION_CHANGED_DEPENDENCIES
    else:
        primary = CLASSIFICATION_CHANGED_REASONS
    return primary, tuple(changed)


def diff_baselines(
    baseline: InventoryBaseline, current: ScanResult,
) -> ChangeReport:
    """Deterministic timestamp-neutral diff (contract §3.2, §3.4).

    Equality is over exact endpoint-id SETS, not counts: a same-count swap
    yields one ``missing`` plus one ``added``. ``missing`` is only ever yielded
    by the comparison itself (baseline id absent from the current complete
    enumeration), never by a row-level reason. A complete-empty current scan
    against a non-empty baseline classifies every baseline id as ``missing``.
    ``changes`` carries only added/missing/changed rows; ``unchanged`` ids are
    counted, never listed (§3.4 rule 5 feeds the unchanged count only).
    """
    if not current.complete:
        raise ControlError(409, "inventory_scan_incomplete", reasons=current.reasons)
    old = {row.endpoint_id: row for row in baseline.rows}
    new = {row.endpoint_id: row for row in current.rows}
    changes: list[ChangeEntry] = []
    added = missing = unchanged = 0
    for endpoint_id in sorted(set(old) | set(new)):
        if endpoint_id not in old:
            row = new[endpoint_id]
            added += 1
            # Absence-only labels carry no shared-field comparison; the
            # classification itself is the signal (§3.2).
            changes.append(ChangeEntry(
                endpoint_id, CLASSIFICATION_ADDED, (),
                row.status, row.reasons, len(row.dependencies),
            ))
        elif endpoint_id not in new:
            missing += 1
            changes.append(ChangeEntry(
                endpoint_id, CLASSIFICATION_MISSING, (), None, (), 0,
            ))
        else:
            classification, changed_fields = _classify(old[endpoint_id], new[endpoint_id])
            if classification == CLASSIFICATION_UNCHANGED:
                unchanged += 1
                continue  # change list carries only added/missing/changed rows
            changes.append(ChangeEntry(
                endpoint_id, classification, changed_fields,
                new[endpoint_id].status, new[endpoint_id].reasons,
                _dependency_diff_count(old[endpoint_id], new[endpoint_id]),
            ))
    return ChangeReport(
        baseline_id=baseline.baseline_id,
        changes=tuple(changes),
        added=added, missing=missing, unchanged=unchanged,
    )


def report_changes(
    baseline: InventoryBaseline,
    regions_dir: Path,
    *,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    allow_managed_auth: bool = ALLOW_MANAGED_AUTH,
) -> ChangeReport:
    """Rescan and diff against the immutable baseline without advancing it.

    Policy gate first (§3.5): a scanner-constant/mode/byte-limit mismatch
    raises the fixed ``inventory_scan_policy_changed`` ControlError with no
    classification. An incomplete or indeterminate scan raises the fixed
    ``inventory_scan_incomplete`` ControlError and yields no diff; the stored
    baseline is never modified by a report (contract §3.1).
    """
    _check_policy_gate(baseline, current_scanner_policy(
        max_file_bytes=max_file_bytes, allow_managed_auth=allow_managed_auth,
    ))
    scan = bounded_scan(
        regions_dir, max_file_bytes=max_file_bytes, allow_managed_auth=allow_managed_auth,
    )
    return diff_baselines(baseline, scan)


def _is_link_path(path: Path) -> bool:
    """Link check for the root; a vanish re-raises for the caller's fixed
    code mapping, other uninspectable states fail closed as links."""
    try:
        if path.is_symlink():
            return True
        if hasattr(path, "is_junction"):
            return bool(path.is_junction())
        st = os.lstat(path)
    except FileNotFoundError:
        raise
    except OSError:
        return True
    return bool(getattr(st, "st_file_attributes", 0)) and bool(
        st.st_file_attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )