"""ND-10 bounded log-access seam (D02 implementation lane, source-only).

Deliberate placement: this module lives under ``scripts/`` — outside the
packaged source tree ``src/nexus`` and outside the historical root mirror
``nexus/`` — so it carries no mirror-equality obligations and installs no
runtime behaviour. It is fixture-only support for future authenticated
log query wiring; it does not deliver full D02 logging/filter/export, and
D02 remains HOLD until backend wiring is qualified.

Design contract:

* Pure and side-effect free at import time: no loguru import, no global
  handler attachment, no network, no files, no processes, no host state.
* Explicit source injection: callers construct a :class:`LogWindow` and
  push fixture or qualified-backend records into it; this module never
  attaches to any global sink and never configures a backend.
* Grant gate is a pure boolean predicate over an explicit
  :class:`AccessGrant`; it is not HTTP auth and performs no session
  handling. Queries without a valid, unexpired, capability-bearing grant
  are refused (:class:`AccessDenied`).
* Fixed primitive projection only: ``timestamp`` (ISO-8601 UTC string),
  ``severity``, ``service``, bounded sanitized ``message`` and
  ``correlation_id``. No raw exceptions, attached exception objects,
  credentials, tokens or profile contents are ever projected.
* Redaction scrubs credentials, bearer/JWT/PEM material, attached
  exception text and raw IPv4/IPv6 addresses by default.
* Bounded retention and windowing per the LOG-R precedent
  (``src/nexus/observability/runtime_logs.py``): retention cap 256 rows,
  per-query cap 64 rows, honest ``evicted``/``omitted_by_cap`` counters;
  snapshots return copied rows only and never fabricate completeness.
* Export custody: a sha256 digest over canonical serialized rows, row
  count and window metadata. The digest never asserts durable save.
* Fail-closed validation: malformed or naive-timestamp records raise
  :class:`InvalidQuery` without echoing record content.

This seam references only ``RETENTION_CAP``/``QUERY_ROW_CAP`` values that
mirror the LOG-R constants (256 / 64). LOG-R's constants are module-private
runtime state; the seam re-declares the same bounded values as explicit
named constants rather than importing the runtime module (importing it
would drag global sink behaviour into a pure module). Deviation reason is
recorded in the ND-10 receipt.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone

__all__ = [
    "RETENTION_CAP",
    "QUERY_ROW_CAP",
    "MESSAGE_CAP",
    "SEVERITIES",
    "CAN_LOG_READ",
    "CAN_LOG_EXPORT",
    "AccessDenied",
    "AccessGrant",
    "InvalidQuery",
    "LogWindow",
    "authorized",
    "require_authorized",
    "query",
    "export_digest",
    "export_receipt",
]

# Bounded constants mirroring the LOG-R precedent (runtime_logs.py):
# deque(maxlen=256) retention and snapshot(limit) capped at 64.
RETENTION_CAP = 256
QUERY_ROW_CAP = 64
MESSAGE_CAP = 400

SEVERITIES = ("debug", "info", "warning", "error")

CAN_LOG_READ = "logs.read"
CAN_LOG_EXPORT = "logs.export"

_REQUIRED_FIELDS = ("timestamp", "severity", "service", "correlation_id")
# Keys that must never be projected or echoed (attached exception material).
_DROPPED_KEYS = frozenset({
    "exception", "exc_info", "traceback", "stack", "stack_info", "extra",
})

# --- redaction ---------------------------------------------------------------

_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(password|passwd|token|secret|api[_-]?key|credential)"
    r"\s*[=:]\s*\S+"
)
_BEARER = re.compile(r"(?i)\bbearer\s+\S+")
_PEM_BLOCK = re.compile(
    r"-----BEGIN [A-Z0-9 ]*-----.*?(?:-----END [A-Z0-9 ]*-----|$)",
    re.DOTALL,
)
_JWT_LIKE = re.compile(r"\beyJ[A-Za-z0-9_-]*\.[A-Za-z0-9._-]+")
_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_IPV6_TOKEN = re.compile(r"^[0-9A-Fa-f:.]{2,}$")


def _redact(message: str) -> str:
    """Scrub credentials, token/PEM material and raw IP addresses.

    Over-redaction is intentional: anything that could carry a secret or a
    private address is replaced rather than trusted.
    """
    message = _PEM_BLOCK.sub("[redacted-key-material]", message)
    message = _BEARER.sub("Bearer [redacted]", message)
    message = _JWT_LIKE.sub("[redacted-token]", message)
    message = _SECRET_ASSIGNMENT.sub(r"\1=[redacted]", message)
    # Token-level IPv6 scrub (covers compressed and IPv4-mapped forms);
    # a token with >= 2 colons and only hex/colon/dot characters.
    if ":" in message:
        rebuilt = []
        for token in message.split(" "):
            if (token.count(":") >= 2 and _IPV6_TOKEN.match(token)):
                rebuilt.append("[redacted-address]")
            else:
                rebuilt.append(token)
        message = " ".join(rebuilt)
    return _IPV4.sub("[redacted-address]", message)


def _safe_text(value: object, cap: int) -> str:
    """Coerce to bounded text without ever echoing unrenderable content."""
    try:
        text = value if isinstance(value, str) else str(value)
    except Exception:  # hostile __str__ must not explode or echo
        return "[unrenderable]"
    text = _redact(text)
    if len(text) > cap:
        text = text[:cap]
    return text


def _aware_utc(value: object) -> datetime:
    """Return an aware UTC datetime, or raise InvalidQuery (fail closed)."""
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise InvalidQuery("invalid record: naive or non-datetime timestamp")
    return value.astimezone(timezone.utc)


def _iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


# --- grant gate (pure predicate, not HTTP auth) ------------------------------

class SeamError(Exception):
    """Base error for the seam."""


class InvalidQuery(SeamError):
    """Raised for malformed records or invalid query parameters."""


class AccessDenied(SeamError):
    """Raised when a query lacks a valid grant."""


@dataclass(frozen=True)
class AccessGrant:
    """Explicit access grant object; the seam performs no session handling."""

    subject: str
    capabilities: frozenset[str]
    expires_at: datetime


def authorized(grant: AccessGrant | None, capability: str,
               now: datetime) -> bool:
    """Pure boolean predicate: is ``capability`` granted and unexpired?

    Fails closed on missing grant, naive datetimes and boundary expiry
    (``now >= expires_at`` is expired).
    """
    if grant is None:
        return False
    if not isinstance(now, datetime) or now.tzinfo is None:
        return False
    expires = grant.expires_at
    if not isinstance(expires, datetime) or expires.tzinfo is None:
        return False
    if capability not in grant.capabilities:
        return False
    return now < expires


def require_authorized(grant: AccessGrant | None, capability: str,
                       now: datetime) -> None:
    if not authorized(grant, capability, now):
        raise AccessDenied("access denied")


# --- bounded window -----------------------------------------------------------

class LogWindow:
    """Bounded, retention-capped log window fed by explicit injection only."""

    def __init__(self, cap: int = RETENTION_CAP) -> None:
        if not isinstance(cap, int) or isinstance(cap, bool) or cap < 1:
            raise InvalidQuery("invalid retention cap")
        self._rows: deque[dict] = deque(maxlen=cap)
        self._evicted = 0
        self._rejected = 0

    @property
    def evicted(self) -> int:
        return self._evicted

    @property
    def rejected(self) -> int:
        return self._rejected

    def ingest(self, record: dict) -> None:
        """Validate, project and store one record; raise on malformed input.

        Validation is strict and happens before storage. Attached exception
        material is dropped, never projected or echoed. Malformed records
        raise InvalidQuery with generic text only.
        """
        if not isinstance(record, dict):
            self._rejected += 1
            raise InvalidQuery("invalid log record: not a mapping")
        for field in _REQUIRED_FIELDS:
            if field not in record:
                self._rejected += 1
                raise InvalidQuery("invalid log record: missing required field")
        severity = record["severity"]
        if severity not in SEVERITIES:
            self._rejected += 1
            raise InvalidQuery("invalid log record: unknown severity")
        timestamp = _aware_utc(record["timestamp"])
        service = _safe_text(record["service"], 64)
        correlation_id = _safe_text(record["correlation_id"], 128)
        message = _safe_text(record.get("message", ""), MESSAGE_CAP)
        row = {
            "timestamp": _iso_utc(timestamp),
            "severity": severity,
            "service": service,
            "message": message,
            "correlation_id": correlation_id,
        }
        if len(self._rows) == self._rows.maxlen:
            self._evicted += 1
        self._rows.append(row)

    def snapshot(self) -> dict:
        """Copied rows only, with honest eviction/rejection counters."""
        return {
            "rows": [dict(row) for row in self._rows],
            "evicted": self._evicted,
            "rejected": self._rejected,
        }


# --- bounded query ------------------------------------------------------------

def query(window: LogWindow, *, grant: AccessGrant | None, now: datetime,
          severity: str | None = None, service: str | None = None,
          since: datetime | None = None, until: datetime | None = None,
          limit: int = QUERY_ROW_CAP) -> dict:
    """Authenticated, bounded, redacted log query over an explicit window.

    Filters are strictly conjunctive and can only narrow, never widen.
    ``limit`` must be an explicit int in ``1..QUERY_ROW_CAP``; ``None`` or
    out-of-range limits are rejected (None never means "everything").
    Returns copied projected rows plus honest metadata. Volatile state only:
    the result makes no liveness, uptime or readiness claim (INV04).
    """
    require_authorized(grant, CAN_LOG_READ, now)

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise InvalidQuery("invalid limit: must be an explicit int")
    if limit < 1 or limit > QUERY_ROW_CAP:
        raise InvalidQuery("invalid limit: outside bounded query range")

    if severity is not None and severity not in SEVERITIES:
        raise InvalidQuery("invalid severity filter")
    if service is not None and not isinstance(service, str):
        raise InvalidQuery("invalid service filter")

    for name, bound in (("since", since), ("until", until)):
        if bound is not None:
            if not isinstance(bound, datetime) or bound.tzinfo is None:
                raise InvalidQuery(f"invalid {name}: naive or non-datetime bound")
    if since is not None and until is not None and since > until:
        raise InvalidQuery("invalid window: since is after until")

    snapshot = window.snapshot()
    rows = snapshot["rows"]
    if since is not None:
        rows = [r for r in rows
                if datetime.fromisoformat(r["timestamp"]) >= since]
    if until is not None:
        rows = [r for r in rows
                if datetime.fromisoformat(r["timestamp"]) <= until]
    if severity is not None:
        rows = [r for r in rows if r["severity"] == severity]
    if service is not None:
        rows = [r for r in rows if r["service"] == service]

    matched = len(rows)
    truncated = matched > limit
    returned_rows = [dict(row) for row in rows[-limit:]][::-1]  # newest first

    metadata = {
        "matched": matched,
        "returned": len(returned_rows),
        "omitted_by_cap": matched - len(returned_rows),
        "truncated": truncated,
        "complete": (not truncated) and snapshot["evicted"] == 0,
        "evicted": snapshot["evicted"],
        "rejected": snapshot["rejected"],
        "durable": False,
        "volatile": True,
        "not_health": True,
    }
    return {"rows": returned_rows, "metadata": metadata}


# --- export custody -----------------------------------------------------------

def export_digest(rows: list[dict], window_meta: dict) -> str:
    """sha256 over canonical bytes of rows + row count + window metadata.

    Deterministic for identical content; changes on any content change.
    This digest proves content identity only — never durable save.
    """
    canonical = json.dumps(
        {"rows": rows, "row_count": len(rows), "window": window_meta},
        sort_keys=True, ensure_ascii=True, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def export_receipt(result: dict) -> dict:
    """Custody receipt for a query result: digest, counts, volatility flags.

    Explicitly records that the export is volatile and not durably saved;
    no text here may claim persistence.
    """
    rows = result["rows"]
    metadata = result["metadata"]
    return {
        "digest": export_digest(rows, window_meta=metadata),
        "row_count": len(rows),
        "window": metadata,
        "durable": False,
        "durable_note": "not_durable: volatile in-memory export; no save asserted",
        "health_claim": "not_health: volatile evidence is not live readiness",
    }