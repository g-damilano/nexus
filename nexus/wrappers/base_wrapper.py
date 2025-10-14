"""Base wrapper definition for Nexus transaction schemas."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from nexus.logger import get_logger


class BaseWrapper:
    """Define the canonical mapping from raw request to transaction schema."""

    validation_policy = {"validate_wrapped": True, "validate_raw": False}

    def __init__(self, *, dry_run: bool = True) -> None:
        self.dry_run = dry_run
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)

    def wrap(self, raw_request: Dict[str, Any], *, port: Optional[int] = None) -> Dict[str, Any]:
        """Wrap a raw request into the internal transaction schema."""

        transaction = self._build_transaction(raw_request, port=port)
        self._inject_defaults(transaction, port=port)
        if self.validation_policy.get("validate_wrapped", False):
            self._validate_wrapped(transaction)
        return transaction

    def unwrap(self, result: Dict[str, Any]) -> bytes:
        """Convert execution result into raw protocol bytes."""

        if self.validation_policy.get("validate_wrapped", False):
            self._validate_result(result)
        return self._build_raw_response(result)

    def set_dry_run(self, value: bool) -> None:
        """Toggle dry-run behaviour for wrappers and child classes."""

        self.dry_run = value
        self.logger.set_dry_run(value)

    def _build_transaction(self, raw_request: Dict[str, Any], *, port: Optional[int]) -> Dict[str, Any]:
        raise NotImplementedError

    def _build_raw_response(self, result: Dict[str, Any]) -> bytes:
        raise NotImplementedError

    def _inject_defaults(self, transaction: Dict[str, Any], *, port: Optional[int]) -> None:
        transaction.setdefault("transaction_id", str(uuid4()))
        transaction.setdefault(
            "timestamp",
            datetime.now(timezone.utc).isoformat(),
        )
        if port is not None:
            transaction.setdefault("proxy_port_route", port)
        transaction.setdefault("history", [])
        metadata = transaction.setdefault("wrap_metadata", {})
        metadata.setdefault("max_retries", 3)
        metadata.setdefault("per_vpn_retry", 2)
        metadata.setdefault("idempotency", True)
        metadata.setdefault("timeout_ms", None)
        transaction.setdefault("dry_run", self.dry_run)

    def _validate_wrapped(self, transaction: Dict[str, Any]) -> None:
        required_fields = ["transaction_id", "request", "wrap_metadata", "history"]
        missing = [field for field in required_fields if field not in transaction]
        if missing:
            raise ValueError(f"Wrapped transaction missing fields: {missing}")

    def _validate_result(self, result: Dict[str, Any]) -> None:
        required = ["status", "headers", "body"]
        missing = [field for field in required if field not in result]
        if missing:
            raise ValueError(f"Result missing fields: {missing}")
