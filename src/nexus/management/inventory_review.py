"""Bounded review-session orchestration for the protected inventory consumer.

Management-owned, process-local and single-instance (contract v3.1 §2.3, §5,
§7):

- eight digest-keyed slots (sha256 of the presented session token — the same
  digest server.py already uses); raw tokens are never retained;
- explicit purge of invalid slots (expired / revoked / bootstrap-cleared) at
  every session-invalidating site and lazily on access; live slots of other
  owners are never evicted; capacity refusal is fixed 409
  ``inventory_baseline_slots_full``;
- the canonical login expiry is the ONLY session clock: review slots inherit
  it, every recheck consults the injected digest-keyed authority callback
  (which covers external admin revoke/expiry without raw-token retention),
  and any loss mid-flight is the canonical 401 — never a consumer reason
  code, never 409 baseline state;
- CAS expected-id protocol: compared BEFORE the scan and again under the
  per-slot lock at publication (§2.2); a final serialize OR final handler-
  authority failure rolls back ONLY the just-published baseline (exact
  token+publication identity) and preserves any newer one;
- changes use the canonical core comparison (``report_changes``: policy gate,
  bounded walk, diff) — the stored baseline is never advanced or rewritten;
  the ORIGINAL slot+session identity is bound at entry and rechecked after
  the expensive scan/config against the ACTUAL canonical sequence (C2): a
  purge/re-ensure/replacement under a live session is a fixed 409 conflict,
  authority loss is the canonical 401; the same baseline identity is
  rechecked before delivery, so a concurrent in-place replace is a fixed
  conflict with no diff;
- saved impact from the canonical configuration snapshot, read-only: explicit
  membership only; legacy rows / absent config / unreadable config yield an
  explicit ``"unknown"`` state (§7) — never an empty exact result; runtime
  impact is never presented (``recorded_applied_revision`` stays a saved
  claim, not proof); per-changed-class counts and per-row ``previous_status``
  are consumer-layer additions (pending contract-owner ratification);
- 64 impact rows + truthful total/truncation and a 64 KiB cap measured
  against the ACTUAL encoded response (aiohttp default json.dumps + UTF-8)
  with a bounded counts-only fallback (§5).

The session authority is rechecked after EVERY await and after every expensive
scan/config I/O before publication/response — synchronous I/O must not imply
frozen time. No routes, schema broadening or runtime routing live here; the
management server imports this module only.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import secrets
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from .configuration import ConfigurationStore
from .service_control import ControlError
from .inventory_report import (
    BASELINE_ID_MAX_LEN,
    CLASSIFICATION_CHANGED_DEPENDENCIES,
    CLASSIFICATION_CHANGED_PROFILE,
    CLASSIFICATION_CHANGED_REASONS,
    CLASSIFICATION_CHANGED_STATUS,
    InventoryBaseline,
    bounded_scan,
    current_scanner_policy,
    report_changes,
)

# Contract §2.3 / §5 constants.
MAX_REVIEW_SLOTS = 8
SESSION_TTL_SECONDS = 8 * 60 * 60  # fallback only; canonical login expiry governs
MAX_IMPACT_ROWS = 64
MAX_RESPONSE_BYTES = 64 * 1024

# Fixed reason codes (privacy-safe; never paths, contents or exception text).
# The unjustified consumer codes (inventory_review_session_expired,
# inventory_session_invalid, inventory_baseline_missing) are REMOVED:
# session loss is the canonical 401, and an absent baseline is
# ``inventory_baseline_required`` (consumer addition, pending ratification).
REASON_SLOTS_FULL = "inventory_baseline_slots_full"
REASON_BASELINE_REQUIRED = "inventory_baseline_required"
REASON_BASELINE_CONFLICT = "inventory_baseline_conflict"
REASON_SCAN_INCOMPLETE = "inventory_scan_incomplete"


class SessionAuthorityLost(Exception):
    """Canonical session authority lost mid-flight (revoked / expired /
    externally revoked / unknown digest). The handler maps this to the
    canonical 401; it never becomes a consumer reason code or 409 state."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class ReviewSession:
    """Server-side review state keyed by the sha256 digest of the token.

    Mutable by design: the baseline is swapped atomically under the slot lock
    at publication (§2.2). The raw token is never stored — only its digest.
    ``expires_at`` is the canonical login expiry (never an independent TTL).
    """

    session_id: str  # opaque server-side id; never the raw token
    digest: str      # sha256 of the presented token; the only storage key
    created_at: datetime
    expires_at: datetime
    revoked: bool = False
    baseline: InventoryBaseline | None = None
    baseline_id: str | None = None


@dataclass
class _Slot:
    """One slot plus its publication lock, live owners and rollback record.

    ``published`` is ``(published_id, previous_baseline, previous_id)`` of
    the most recent capture publication, used to roll back ONLY the
    just-published baseline when final serialization fails (§ D1 rollback).
    """

    session: ReviewSession
    lock: object = field(default_factory=asyncio.Lock)
    owners: set = field(default_factory=set)
    published: tuple | None = None


class ReviewSessionStore:
    """Eight-slot, digest-keyed, process-local store with explicit purge.

    No public eviction counter (§2.3): every purge is tied to an observable
    session-invalidating lifecycle event or lazy access; live slots of other
    owners are never evicted. Slot expiry is the canonical login expiry
    supplied by the caller; the TTL is only a fallback for callers without
    one (process-local unit use), never a second clock.
    """

    def __init__(self, ttl_seconds: int = SESSION_TTL_SECONDS):
        self._ttl = ttl_seconds
        self._slots: dict[str, _Slot] = {}

    @staticmethod
    def digest_of(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    # -- lifecycle ----------------------------------------------------------

    def ensure(self, token: str, owner=None,
               expires_at: float | None = None) -> ReviewSession:
        """Attach a live owner, creating the slot when absent.

        Invalid (revoked/expired) slots are purged first; capacity refusal is
        fixed 409 ``inventory_baseline_slots_full`` (never an eviction).
        ``expires_at`` is the canonical login expiry (epoch seconds); without
        one the fallback TTL applies.
        """
        self.purge()
        digest = self.digest_of(token)
        slot = self._slots.get(digest)
        if slot is None:
            if len(self._slots) >= MAX_REVIEW_SLOTS:
                raise ControlError(409, REASON_SLOTS_FULL)
            now = _now()
            expiry = (datetime.fromtimestamp(expires_at, timezone.utc)
                      if expires_at is not None
                      else now + timedelta(seconds=self._ttl))
            session = ReviewSession(
                session_id=secrets.token_urlsafe(32),
                digest=digest,
                created_at=now,
                expires_at=expiry,
            )
            slot = _Slot(session=session)
            self._slots[digest] = slot
        if owner is not None:
            slot.owners.add(owner)
        return slot.session

    def slot_of(self, token: str) -> _Slot | None:
        return self._slots.get(self.digest_of(token))

    def release(self, token: str, owner) -> None:
        slot = self._slots.get(self.digest_of(token))
        if slot is not None:
            slot.owners.discard(owner)

    def resolve(self, token: str) -> ReviewSession:
        """Resolve a live slot; any loss raises ``SessionAuthorityLost``.

        Never a consumer reason code: the handler maps the failure to the
        canonical 401 (401 never substitutes 409 baseline state).
        """
        slot = self._slots.get(self.digest_of(token))
        if slot is None or slot.session.revoked:
            raise SessionAuthorityLost
        if slot.session.expires_at <= _now():
            raise SessionAuthorityLost
        return slot.session

    def revoke(self, token: str) -> None:
        """Revoke this session's slot (logout / canonical-loss lazy purge);
        the purge follows immediately."""
        slot = self._slots.get(self.digest_of(token))
        if slot is not None:
            slot.session.revoked = True
        self.purge()

    def revoke_others(self, token: str) -> None:
        """Revoke every other slot (logout / revoke-others hook site)."""
        digest = self.digest_of(token)
        for key, slot in list(self._slots.items()):
            if key != digest:
                slot.session.revoked = True
        self.purge()

    def purge(self) -> None:
        """Remove invalid slots only: expired, revoked or bootstrap-cleared.

        Live slots of other owners are never evicted.
        """
        now = _now()
        for key in list(self._slots):
            session = self._slots[key].session
            if session.revoked or session.expires_at <= now:
                del self._slots[key]

    def purge_all(self) -> None:
        """Bootstrap-clear / manager-wide session reset: invalidate every slot.

        Used at the ``manager.sessions.clear()`` sites; this is a lifecycle
        event, never a capacity eviction.
        """
        for slot in self._slots.values():
            slot.session.revoked = True
        self._slots.clear()

    def capacity(self) -> int:
        self.purge()
        return len(self._slots)


@dataclass
class InventoryReviewOrchestrator:
    """Coordinates capture/compare/recheck against the canonical session
    authority.

    ``authority`` maps a slot digest to the canonical login expiry (epoch
    seconds) or None when the session is revoked/expired/unknown. The server
    supplies a digest-keyed callback reading both the in-memory and the
    persisted admin session stores, so external admin revoke/expiry is seen
    without any raw-token retention. Without a callback the slot's own
    canonical expiry clock applies.
    """

    sessions: ReviewSessionStore = field(default_factory=ReviewSessionStore)
    config_store: ConfigurationStore | None = None  # canonical config, read-only
    authority: Callable[[str], float | None] | None = None  # digest-keyed

    def ensure_slot(self, token: str, owner=None,
                    expires_at: float | None = None) -> ReviewSession:
        """Ensure a live slot bound to the canonical login expiry.

        A loss at ensure time (expired canonical expiry or authority None)
        raises ``SessionAuthorityLost`` and creates NO slot.
        """
        if expires_at is not None and expires_at <= time.time():
            raise SessionAuthorityLost
        if self.authority is not None:
            expiry = self.authority(self.sessions.digest_of(token))
            if expiry is None or expiry <= time.time():
                raise SessionAuthorityLost
        return self.sessions.ensure(token, owner=owner, expires_at=expires_at)

    def release_slot(self, token: str, owner) -> None:
        self.sessions.release(token, owner)

    def require_session(self, token: str) -> ReviewSession:
        """Recheck the canonical authority; lazily purge the slot on loss."""
        try:
            session = self.sessions.resolve(token)
        except SessionAuthorityLost:
            self.sessions.purge()
            raise
        if self.authority is not None:
            expiry = self.authority(session.digest)
            if expiry is None or expiry <= time.time():
                # External revoke/expiry: invalidate this slot (digest-only)
                # and lazily purge it; the caller sees the canonical 401.
                self.sessions.revoke(token)
                raise SessionAuthorityLost
        return session

    def _recheck_bound(self, token: str, slot: _Slot,
                       session: ReviewSession) -> ReviewSession:
        """Recheck canonical authority AND the bound slot+session identity (C2).

        Resolves the ACTUAL current canonical sequence — never compares a
        stale object to itself. Authority loss (slot purged without
        replacement, revoked, expired, external revoke) propagates
        ``SessionAuthorityLost`` -> canonical 401. If the resolved slot or
        session is NOT the bound original, the slot was purged and
        re-ensured/replaced mid-flight while the canonical session is still
        live: a fixed 409 baseline conflict carrying the current opaque id
        (§2.4). 401 never substitutes for live-session baseline state, and
        409 never substitutes for authority loss.
        """
        current_session = self.require_session(token)  # 401 path on loss
        current_slot = self.sessions.slot_of(token)
        if current_slot is not slot or current_session is not session:
            raise ControlError(
                409, REASON_BASELINE_CONFLICT,
                current_baseline_id=current_session.baseline_id)
        return current_session

    def purge_all(self) -> None:
        self.sessions.purge_all()

    def revoke(self, token: str) -> None:
        """Logout purge hook: revoke this session's review slot (digest-only)."""
        self.sessions.revoke(token)

    def revoke_others(self, token: str) -> None:
        """Revoke-others purge hook: revoke every other review slot."""
        self.sessions.revoke_others(token)

    def withdraw_if_exact(self, token: str, baseline_id: str) -> None:
        """Roll back ONLY the just-published baseline on final serialize
        failure. The previous baseline/id is restored only while the slot
        still holds exactly that publication; a newer baseline is preserved.
        """
        slot = self.sessions.slot_of(token)
        if slot is None or slot.published is None:
            return
        published_id, previous_baseline, previous_id = slot.published
        if slot.session.baseline_id != published_id or published_id != baseline_id:
            return  # a newer baseline was published meanwhile: preserve it
        slot.published = None
        slot.session.baseline = previous_baseline
        slot.session.baseline_id = previous_id

    # -- baseline capture (POST /api/inventory/baseline) ---------------------

    async def capture(
        self,
        token: str,
        expected_baseline_id: str | None,
        regions_dir: Path,
    ) -> dict:
        """Capture under the settled CAS semantics (§2.2).

        ``expected_baseline_id`` None → create-only; opaque string →
        replace-only (must equal the session's current id). Compared BEFORE
        the scan and again under the slot lock at publication; a conflict at
        either point leaves the stored baseline untouched. An incomplete scan
        fails closed (409) and preserves the baseline. A canonical authority
        loss after the scan stores NO baseline (canonical 401 upstream).
        """
        session = self.require_session(token)
        current_id = session.baseline_id
        # Pre-scan comparison: fast rejection of stale clients.
        if expected_baseline_id is None:
            if current_id is not None:
                raise ControlError(
                    409, REASON_BASELINE_CONFLICT, current_baseline_id=current_id)
        elif (not isinstance(expected_baseline_id, str)
              or not expected_baseline_id
              or len(expected_baseline_id) > BASELINE_ID_MAX_LEN
              or not expected_baseline_id.isascii()
              or expected_baseline_id != current_id):
            raise ControlError(
                409, REASON_BASELINE_CONFLICT, current_baseline_id=current_id)

        # Expensive scan I/O; the canonical authority is rechecked afterwards.
        scan = bounded_scan(regions_dir)
        session = self.require_session(token)
        if not scan.complete:
            # Fail closed: no baseline published, stored baseline preserved.
            raise ControlError(
                409, REASON_SCAN_INCOMPLETE, reasons=scan.reasons)

        slot = self.sessions.slot_of(token)
        if slot is None:  # purged between scan and publication
            raise SessionAuthorityLost
        async with slot.lock:
            # Publication under the slot lock: recheck authority and CAS.
            fresh = self.require_session(token)
            if fresh.baseline_id != current_id:
                raise ControlError(
                    409, REASON_BASELINE_CONFLICT,
                    current_baseline_id=fresh.baseline_id)
            if slot.session is not fresh:
                raise SessionAuthorityLost
            baseline = InventoryBaseline(
                baseline_id=secrets.token_urlsafe(32),  # opaque, ≤64 ASCII
                captured_at=datetime.now(timezone.utc),
                policy=current_scanner_policy(),
                regions_dir=Path(regions_dir),
                rows=scan.rows,
            )
            # Publish, then build the response; a serialize failure rolls
            # back ONLY this publication (a newer baseline is preserved).
            slot.published = (baseline.baseline_id,
                              fresh.baseline, fresh.baseline_id)
            fresh.baseline = baseline
            fresh.baseline_id = baseline.baseline_id
            try:
                return {
                    "baseline_id": baseline.baseline_id,
                    "counts": {"endpoints": len(scan.rows),
                               "regions": scan.counts.regions},
                    "consistency": "per_file_only",
                }
            except Exception:
                self.withdraw_if_exact(token, baseline.baseline_id)
                raise

    # -- change report (POST /api/inventory/changes) -------------------------

    async def changes(
        self,
        token: str,
        baseline_id: str,
        regions_dir: Path,
    ) -> dict:
        """Immutable comparison/recheck before response (§2.4, §3, §6).

        No auto-advance: the stored baseline is never rewritten by a report.
        The ORIGINAL slot+session identity is bound at entry and rechecked
        after the expensive scan/config I/O and again before delivery against
        the ACTUAL canonical sequence (C2): a purge/re-ensure/replacement
        under a canonically live session is a fixed 409 baseline conflict,
        authority loss is the canonical 401. The same baseline identity is
        rechecked before delivery, so a concurrent in-place replace is a
        fixed conflict with no diff.
        """
        session = self.require_session(token)
        slot = self.sessions.slot_of(token)
        if slot is None or slot.session is not session:
            # Defensive: require_session resolved a live session; the binding
            # anchor must exist (unreachable in practice).
            raise SessionAuthorityLost
        if session.baseline is None or session.baseline_id is None:
            # Restart / no baseline: 409 required (never 401 auth substitute).
            raise ControlError(409, REASON_BASELINE_REQUIRED)
        if (not isinstance(baseline_id, str)
                or not baseline_id
                or len(baseline_id) > BASELINE_ID_MAX_LEN
                or not baseline_id.isascii()
                or baseline_id != session.baseline_id):
            # Same-session conflict reveals the CURRENT opaque id only (§2.4).
            raise ControlError(
                409, REASON_BASELINE_CONFLICT,
                current_baseline_id=session.baseline_id)

        baseline = session.baseline
        # Canonical core comparison: policy gate, bounded walk, diff (§3.5).
        report = report_changes(baseline, regions_dir)
        session = self._recheck_bound(token, slot, session)  # after scan I/O
        if not report.changes:
            impact, total, truncated, unknown = {}, 0, False, False
            payload = _response_payload(baseline, report, impact, total,
                                        truncated, unknown)
        else:
            impact, total, truncated, unknown = self._saved_impact(report)
            session = self._recheck_bound(token, slot, session)  # after config I/O
            payload = _response_payload(baseline, report, impact, total,
                                        truncated, unknown)
        # Final authority + identity recheck before response publication:
        # the ACTUAL canonical sequence, not the stale object compared to
        # itself (C2). A purge/re-ensure/replacement under a live session is
        # a fixed conflict; authority loss is the canonical 401.
        current = self._recheck_bound(token, slot, session)
        if current.baseline is not baseline or current.baseline_id != baseline.baseline_id:
            raise ControlError(
                409, REASON_BASELINE_CONFLICT,
                current_baseline_id=current.baseline_id)
        return payload

    # -- saved-service impact (§7) -------------------------------------------

    def _saved_impact(self, report) -> tuple[dict, int, bool, bool]:
        """Explicit-membership intersection only; read-only canonical config.

        Returns ``(affected, total, truncated, unknown)``:

        - ``unknown`` True when the canonical config is absent, the snapshot
          raises, or ANY legacy row exists (``endpoint_ids is None``,
          including port-only listeners with ``service_id: None``): a legacy
          row may cover any endpoint, so every changed endpoint's impact is
          explicitly unknown — never silently skipped into an empty exact
          result (§7). No region inference is ever performed.
        - Otherwise ``affected`` maps each changed endpoint id to the exact
          sorted list of saved service ids referencing it (possibly empty).
        - ``total`` counts every exact (service, endpoint) pair; ``truncated``
          is True when the emitted list hit the 64-row cap (counted, never
          silently dropped). ``recorded_applied_revision`` is never presented
          as runtime proof; runtime impact stays unknown by omission.
        """
        if self.config_store is None:
            return {}, 0, False, True  # canonical config absent: unknown
        try:
            services = self.config_store.snapshot()["services"]
        except Exception:
            return {}, 0, False, True  # unreadable: unknown, never empty-exact
        if any(service.get("endpoint_ids") is None for service in services):
            return {}, 0, False, True  # legacy wildcard row: unknown for all
        affected: dict[str, list[str]] = {}
        total = 0
        truncated = False
        changed_ids = [entry.endpoint_id for entry in report.changes]  # sorted
        for service in services:
            service_id = service.get("service_id")
            if service_id is None:
                continue  # port-only listener without membership: no explicit pair
            id_set = set(service.get("endpoint_ids") or ())
            for endpoint_id in changed_ids:
                if endpoint_id not in id_set:
                    continue
                total += 1  # every (service, endpoint) pair is counted
                if total <= MAX_IMPACT_ROWS:
                    affected.setdefault(endpoint_id, []).append(service_id)
                else:
                    truncated = True  # counted, never silently dropped
        for endpoint_id in affected:
            affected[endpoint_id].sort()
        return affected, total, truncated, False


# Changed-class counts: every changed classification is always present (§6
# consumer addition, pending contract-owner ratification).
_CHANGED_CLASSES = (
    CLASSIFICATION_CHANGED_PROFILE,
    CLASSIFICATION_CHANGED_STATUS,
    CLASSIFICATION_CHANGED_DEPENDENCIES,
    CLASSIFICATION_CHANGED_REASONS,
)


def _response_payload(baseline, report, affected: dict, impact_total: int,
                      impact_truncated: bool, impact_unknown: bool) -> dict:
    """Contract §6 fixed-key response; §5 64 KiB cap on the ACTUAL encoding.

    Fields allowlist only: no content/secrets/paths/exceptions/caller echoes.
    Identifiers are endpoint IDs and saved service IDs only. Per-entry
    ``previous_status`` (baseline row lookup; None for ``added``) and the
    per-changed-class counts are consumer additions pending ratification.
    On overflow the response degrades to a truthful bounded counts-only
    fallback (``detail_truncated``), never silent truncation.
    """
    rows_by_id = {row.endpoint_id: row.status
                  for row in getattr(baseline, "rows", ())}
    class_counts = {name: 0 for name in _CHANGED_CLASSES}
    for entry in report.changes:
        if entry.classification in class_counts:
            class_counts[entry.classification] += 1
    payload = {
        "contract": "nexus.inventory-change-report/1",
        "baseline_id": report.baseline_id,
        "captured_at": baseline.captured_at.isoformat(),
        "scan_complete": True,
        "scan_reasons": [],
        "consistency": report.consistency,
        "changes": [
            {
                "endpoint_id": entry.endpoint_id,
                "classification": entry.classification,
                "changed_fields": list(entry.changed_fields),
                "current_status": entry.current_status,
                "previous_status": rows_by_id.get(entry.endpoint_id),
                "reasons": list(entry.reasons),
                "changed_dependency_count": entry.changed_dependency_count,
                # §7: explicit unknown state, never an empty exact result.
                "affected_services": ("unknown" if impact_unknown
                                      else affected.get(entry.endpoint_id, [])),
            }
            for entry in report.changes  # already sorted by endpoint_id (§3.4)
        ],
        "counts": {
            "added": report.added,
            "missing": report.missing,
            "unchanged": report.unchanged,
            **class_counts,
            "affected_services_total": impact_total if report.changes else 0,
        },
        "impact_truncated": impact_truncated,
        "detail_truncated": False,
    }
    # Measure the ACTUAL encoded response: aiohttp's json_response uses the
    # default json.dumps separators and UTF-8; compact separators would
    # under-measure and let the real response exceed the cap.
    encoded = len(json.dumps(payload).encode("utf-8"))
    if encoded > MAX_RESPONSE_BYTES:
        # Counts-only fallback: truthful totals, no row detail (§5). Bounded
        # by construction: only fixed keys, counts and the opaque baseline id.
        payload["changes"] = []
        payload["detail_truncated"] = True
    return payload
