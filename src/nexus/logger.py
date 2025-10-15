"""Compatibility facade exposing the structured Logger implementation."""
from __future__ import annotations

from .utilities.logger import Logger, default_logger, get_logger

logger: Logger = default_logger
log = logger

__all__ = ["Logger", "logger", "log", "get_logger"]
