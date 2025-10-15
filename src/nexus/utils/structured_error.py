"""Structured error utilities for Nexus components.

This module defines the canonical structured error object referenced across the
specification. Controllers and executors use :class:`StructuredError` to
propagate failure details in a consistent way. The dataclass keeps the
schema-driven fields explicit while allowing optional extra metadata for future
extension.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional

__all__ = ["StructuredError", "build_structured_error"]


@dataclass(slots=True)
class StructuredError(Exception):
    """Container for structured error information.

    The schema mirrors the JSON specification. Optional fields default to
    ``None`` to keep the payload compact when data is unavailable. ``extra``
    provides forward-compatibility for module-specific metadata.
    """

    endpoint: Optional[str]
    status_code: Optional[int]
    message: str
    retry_count: int
    transaction_id: Optional[str]
    timestamp: datetime
    origin_module: str
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        Exception.__init__(self, self.message)

    def __str__(self) -> str:  # pragma: no cover - simple helper
        return self.message

    def to_dict(self) -> Dict[str, Any]:
        """Return the error as a serialisable dictionary."""

        payload = {
            "endpoint": self.endpoint,
            "status_code": self.status_code,
            "message": self.message,
            "retry_count": self.retry_count,
            "transaction_id": self.transaction_id,
            "timestamp": self.timestamp.isoformat(),
            "origin_module": self.origin_module,
        }
        if self.extra:
            payload["extra"] = self.extra
        return payload


def build_structured_error(
    *,
    endpoint: Optional[str],
    status_code: Optional[int],
    message: str,
    retry_count: int,
    transaction_id: Optional[str],
    origin_module: str,
    extra: Optional[Dict[str, Any]] = None,
) -> StructuredError:
    """Factory helper that normalises timestamps and optional data."""

    return StructuredError(
        endpoint=endpoint,
        status_code=status_code,
        message=message,
        retry_count=retry_count,
        transaction_id=transaction_id,
        timestamp=datetime.now(timezone.utc),
        origin_module=origin_module,
        extra=extra or {},
    )
