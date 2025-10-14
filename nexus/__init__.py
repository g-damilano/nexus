"""Top-level package exports for Nexus.

The runtime implementation lives in :mod:`nexus.runtime`, but importing it
eagerly when the package is initialised causes ``python -m nexus.runtime`` to
emit a ``RuntimeWarning`` because the module is already present in
``sys.modules``.  To keep ``from nexus import NexusRuntime`` working without
triggering that warning, we expose the attribute lazily via ``__getattr__``.
"""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

__all__ = ["NexusRuntime", "Infrastructure"]


def __getattr__(name: str) -> Any:
    if name in {"NexusRuntime", "Infrastructure"}:
        runtime_module = import_module(".runtime", package=__name__)
        runtime = runtime_module.NexusRuntime
        return runtime
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


if TYPE_CHECKING:  # pragma: no cover - mypy/pyright only
    from .runtime import NexusRuntime as NexusRuntime
    Infrastructure = NexusRuntime
