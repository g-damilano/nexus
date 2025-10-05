"""Legacy utilities package awaiting full spec compliance."""

from .async_tools import AsyncQueue, BackpressureRetry, QueuePolicy
from .policies import RetryPolicy
from .structured_error import StructuredError, build_structured_error

__all__ = [
    "AsyncQueue",
    "BackpressureRetry",
    "QueuePolicy",
    "RetryPolicy",
    "StructuredError",
    "build_structured_error",
]
