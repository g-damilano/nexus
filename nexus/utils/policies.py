"""Common policy dataclasses shared across Nexus modules."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class RetryPolicy:
    """Simple retry policy container used across controllers/executors."""

    attempts: int = 1
    delay_seconds: float = 0.0
    backoff_factor: float = 2.0
    max_delay: float = 30.0
