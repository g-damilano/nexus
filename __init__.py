"""Top-level package exports for Nexus."""

from .runtime import NexusRuntime

# Backwards compatibility alias for legacy infrastructure integration.
Infrastructure = NexusRuntime

__all__ = ["NexusRuntime", "Infrastructure"]
