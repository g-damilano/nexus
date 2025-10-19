"""HTTPS-specific wrapper built on top of the HTTP wrapper."""
from __future__ import annotations

from typing import Any, Dict, Optional

from .http_wrapper import HTTPWrapper


class HTTPSWrapper(HTTPWrapper):
    """Wrap HTTPS transactions while reusing HTTP behaviour."""

    protocol = "https"

    def wrap_https(self, raw_request: Dict[str, Any], *, port: Optional[int]) -> Dict[str, Any]:
        """Alias for :meth:`HTTPWrapper.wrap_http` for semantic clarity."""

        return super().wrap_http(raw_request, port=port)
