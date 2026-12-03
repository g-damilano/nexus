"""Fixed management-operation evidence, not Python/runtime/process logs.

Memory only, one asyncio management owner; no I/O, sink or lifecycle authority.
"""
from collections import deque
from datetime import datetime, timezone
import re
import secrets
import time


class EventRequestError(ValueError):
    """Fixed, non-reflecting public error."""


def safe_service(value):
    return (type(value) is str and len(value) <= 48
            and re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", value) is not None)


class ManagementEvents:
    CAPACITY = 512
    MAX_PAGE = 128
    HEADERS = frozenset({"cursor", "limit", "service", "severity", "since", "until"})
    OUTCOMES = {
        "saved": ("info", "Desired configuration saved; runtime not applied."),
        "allowed": ("info", "Control plan allowed; no action executed."),
        "blocked": ("warning", "Control plan blocked; no action executed."),
        "applied": ("info", "Control action completed with runtime result evidence."),
        "uncertain": ("warning", "Management result uncertain; runtime application unverified."),
        "rejected": ("warning", "Management operation rejected."),
        "failed": ("error", "Management operation failed; runtime state not inferred."),
    }

    def __init__(self, *, clock=time.time):
        self.clock = clock
        self.generation = secrets.token_hex(16)
        self._rows = deque(maxlen=self.CAPACITY)
        self.sequence = 0
        self.delivery_failures = 0

    def append(self, operation, outcome, status, *, service_id=None, action=None):
        if (operation not in {"create", "edit", "plan", "action"}
                or outcome not in self.OUTCOMES
                or not (status is None and outcome == "uncertain"
                        or type(status) is int and 100 <= status <= 599)
                or action not in {None, "start", "stop", "reconnect"}):
            raise ValueError("Invalid internal management event.")
        # These identities must already be resolved from canonical configuration,
        # never directly from a body. This is defense in depth, not provenance.
        service_id = service_id if safe_service(service_id) else None
        timestamp = datetime.fromtimestamp(self.clock(), timezone.utc).isoformat(
            timespec="microseconds").replace("+00:00", "Z")
        severity, message = self.OUTCOMES[outcome]
        self.sequence += 1
        self._rows.append(dict(event_id=f"{self.generation}:{self.sequence}",
            sequence=self.sequence, timestamp=timestamp, severity=severity,
            kind=f"management.{operation}", outcome=outcome, message=message,
            service_id=service_id, action=action, http_status=status,
            scope="management_operation", runtime_applied=outcome == "applied"))

    def record(self, *args, **kwargs):
        """Delivery is best effort; it must never alter operation result/retry."""
        try:
            self.append(*args, **kwargs)
        except Exception:
            self.delivery_failures += 1

    @staticmethod
    def _stamp(value):
        if (type(value) is not str or len(value) != 27
                or re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z", value) is None):
            raise EventRequestError
        try:
            datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
        except ValueError:
            raise EventRequestError from None
        if not "1970" <= value[:4] <= "9998":
            raise EventRequestError
        return value

    def page(self, filters, *, services=()):
        if type(filters) is not dict or set(filters) - self.HEADERS:
            raise EventRequestError
        if any(type(v) is not str or not 1 <= len(v) <= 80 for v in filters.values()):
            raise EventRequestError
        raw_limit = filters.get("limit", "64")
        if re.fullmatch(r"[1-9][0-9]{0,2}", raw_limit) is None:
            raise EventRequestError
        limit = int(raw_limit)
        if limit > self.MAX_PAGE:
            raise EventRequestError
        service = filters.get("service")
        if service is not None and (not safe_service(service) or service not in services):
            raise EventRequestError
        severity = filters.get("severity")
        if severity is not None and severity not in {"info", "warning", "error"}:
            raise EventRequestError
        since, until = filters.get("since"), filters.get("until")
        if since is not None:
            self._stamp(since)
        if until is not None:
            self._stamp(until)
        if since is not None and until is not None and since > until:
            raise EventRequestError
        cursor = filters.get("cursor")
        after = 0
        gap = "initial_memory_window"
        if cursor is not None:
            if re.fullmatch(r"[0-9a-f]{32}:(0|[1-9][0-9]{0,18})", cursor) is None:
                raise EventRequestError
            generation, sequence = cursor.split(":")
            after = int(sequence)
            if generation != self.generation:
                after, gap = 0, "generation_changed"
            elif after > self.sequence:
                raise EventRequestError
            else:
                gap = None
        oldest = self._rows[0]["sequence"] if self._rows else self.sequence + 1
        if after < oldest - 1 and gap != "generation_changed":
            gap = "evicted"
        selected, scanned, more = [], after, False
        for row in self._rows:
            if row["sequence"] <= after:
                continue
            matches = ((service is None or row["service_id"] == service)
                       and (severity is None or row["severity"] == severity)
                       and (since is None or row["timestamp"] >= since)
                       and (until is None or row["timestamp"] <= until))
            if matches and len(selected) == limit:
                more = True
                break
            scanned = row["sequence"]
            if matches:
                selected.append(dict(row))
        if not more:
            scanned = self.sequence
        return dict(events=selected, cursor=f"{self.generation}:{scanned}",
            generation=self.generation, has_more=more, gap=gap,
            retention="process_memory_only", capacity=self.CAPACITY,
            evicted=max(0, self.sequence - self.CAPACITY),
            oldest_sequence=oldest, latest_sequence=self.sequence,
            delivery_failures=self.delivery_failures,
            coverage="management_operations_only_not_runtime_logs_or_health")
