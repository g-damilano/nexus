"""HTTP-specific wrapper implementation."""
from __future__ import annotations

from http import HTTPStatus
from typing import Any, Dict, Optional

from .base_wrapper import BaseWrapper


class HTTPWrapper(BaseWrapper):
    protocol = "http"

    def wrap_http(self, raw_request: Dict[str, Any], *, port: Optional[int]) -> Dict[str, Any]:
        method = raw_request.get("method", "GET").upper()
        path = raw_request.get("path", "/")
        headers = {k: v for k, v in raw_request.get("headers", {}).items()}
        if "Host" not in headers and "host" in headers:
            headers["Host"] = headers["host"]
        body = raw_request.get("body", b"")
        if isinstance(body, str):
            body = body.encode("utf-8")
        request = {
            "method": method,
            "path": path,
            "headers": headers,
            "body": body,
        }
        return {
            "request": request,
            "protocol": self.protocol,
            "proxy_port_route": port,
        }

    def _build_transaction(self, raw_request: Dict[str, Any], *, port: Optional[int]) -> Dict[str, Any]:
        transaction = self.wrap_http(raw_request, port=port)
        transaction.setdefault("wrap_metadata", {}).setdefault("follow_redirect", True)
        return transaction

    def unwrap_http(self, result: Dict[str, Any]) -> bytes:
        status_value = result.get("status_code", result.get("status", 200))
        try:
            status = int(status_value)
        except (TypeError, ValueError):
            status = 200
        headers = {k: v for k, v in result.get("headers", {}).items()}
        body = result.get("body", b"")
        if isinstance(body, str):
            body_bytes = body.encode(headers.get("content-encoding", "utf-8"))
        else:
            body_bytes = body or b""
        headers.setdefault("Content-Length", str(len(body_bytes)))
        reason = HTTPStatus(status).phrase if status in HTTPStatus._value2member_map_ else "OK"
        response_lines = [f"HTTP/1.1 {status} {reason}"]
        for key, value in headers.items():
            response_lines.append(f"{key}: {value}")
        response_lines.append("")
        header_bytes = "\r\n".join(response_lines).encode("utf-8") + b"\r\n"
        return header_bytes + body_bytes

    def _build_raw_response(self, result: Dict[str, Any]) -> bytes:
        return self.unwrap_http(result)
