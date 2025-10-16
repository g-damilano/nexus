"""Centralised logger implementation matching the Nexus specification."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from loguru import logger as _logger
except ModuleNotFoundError:
    class _FallbackLoguru:
        def add(self, *args, **kwargs):
            return 0

        def remove(self, *args, **kwargs):
            return None

        def bind(self, **kwargs):
            return self

        def log(self, *args, **kwargs):
            return None

        def debug(self, *args, **kwargs):
            return None

        def info(self, *args, **kwargs):
            return None

        def warning(self, *args, **kwargs):
            return None

        def error(self, *args, **kwargs):
            return None

    _logger = _FallbackLoguru()

DEFAULT_LOG_LEVEL = os.getenv("NEXUS_LOG_LEVEL", "TRACE").upper()
DEFAULT_LOG_DIR = Path(os.getenv("NEXUS_LOG_DIR", Path.cwd()))
DEFAULT_LOG_DIR.mkdir(parents=True, exist_ok=True)

_LOGGER_CONFIGURED = False

LOG_FORMAT = (
    "{time:YYYY-MM-DDTHH:mm:ss.SSS!UTC} | {level:<8} | {extra[module]:<24} | "
    "tx={extra[transaction_id]!s:<36} | endpoint={extra[endpoint]!s:<16} | "
    "dry_run={extra[dry_run]!s:<5} | {message}"
)


def _ensure_configured() -> None:
    global _LOGGER_CONFIGURED
    if _LOGGER_CONFIGURED:
        return

    _logger.remove()
    # Console sink for local development
    _logger.add(
        sys.stdout,
        level=DEFAULT_LOG_LEVEL,
        format=LOG_FORMAT,
        colorize=True,
        enqueue=True,
    )

    # Persistent sinks for debug/info diagnostics
    debug_path = DEFAULT_LOG_DIR / "nexus_debug.log"
    info_path = DEFAULT_LOG_DIR / "nexus_info.log"
    _logger.add(
        debug_path,
        level="DEBUG",
        format=LOG_FORMAT,
        rotation="10 MB",
        retention="7 days",
        enqueue=True,
    )
    _logger.add(
        info_path,
        level="INFO",
        format=LOG_FORMAT,
        rotation="50 MB",
        retention="30 days",
        enqueue=True,
    )
    _LOGGER_CONFIGURED = True


class Logger:
    """Lightweight facade around Loguru with spec-compliant fields."""

    def __init__(self, module: str, *, dry_run: bool = True) -> None:
        _ensure_configured()
        self.module = module
        self.dry_run = dry_run
        self._base = _logger.bind(
            module=module,
            transaction_id="-",
            endpoint="-",
            dry_run=dry_run,
        )

    def bind(self, *, transaction_id: Optional[str] = None, endpoint: Optional[str] = None, **extra: Any) -> "Logger":
        """Return a child logger with extra context bound."""

        context: Dict[str, Any] = {
            "module": self.module,
            "dry_run": self.dry_run,
            "transaction_id": transaction_id or "-",
            "endpoint": endpoint or "-",
        }
        if extra:
            context.update(extra)
        child = Logger(self.module, dry_run=self.dry_run)
        child._base = self._base.bind(**context)
        return child

    def set_dry_run(self, value: bool) -> None:
        """Toggle dry-run mode for downstream log records."""

        self.dry_run = value
        self._base = self._base.bind(dry_run=value)

    def _log(self, level: str, message: str, **fields: Any) -> None:
        context = {
            "module": self.module,
            "dry_run": self.dry_run,
            "transaction_id": fields.pop("transaction_id", "-"),
            "endpoint": fields.pop("endpoint", "-"),
        }
        exception_obj = fields.pop("exception", None)
        if fields:
            context.update(fields)
        logger = self._base.bind(**context)
        if exception_obj is not None:
            if hasattr(logger, "opt"):
                logger = logger.opt(
                    exception=exception_obj if isinstance(exception_obj, BaseException) else True
                )
            else:
                logger = logger.bind(exception=repr(exception_obj))
        logger.log(level.upper(), message)

    def debug(self, message: str, **fields: Any) -> None:
        self._log("DEBUG", message, **fields)

    def info(self, message: str, **fields: Any) -> None:
        self._log("INFO", message, **fields)

    def warning(self, message: str, **fields: Any) -> None:
        self._log("WARNING", message, **fields)

    def error(self, message: str, **fields: Any) -> None:
        self._log("ERROR", message, **fields)


def get_logger(module: str, *, dry_run: bool = True) -> Logger:
    return Logger(module, dry_run=dry_run)


# Default logger instance for simple modules.
default_logger = get_logger("Nexus", dry_run=os.getenv("NEXUS_DRY_RUN", "true").lower() == "true")
