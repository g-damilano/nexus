"""Async metrics server exposing Prometheus text output."""
from __future__ import annotations

import asyncio
from typing import Optional

from .prometheus import PrometheusCollector


class MetricsServer:
    """Expose Nexus metrics over HTTP for Prometheus scraping."""

    def __init__(
        self,
        collector: PrometheusCollector,
        *,
        host: str = "127.0.0.1",
        port: int = 0,
    ) -> None:
        self.collector = collector
        self.host = host
        self.port = port
        self._server: Optional[asyncio.AbstractServer] = None

    async def start_http_server(self, host: Optional[str] = None, port: Optional[int] = None) -> int:
        if self._server is not None:
            return self.port
        bind_host = host or self.host
        bind_port = port or self.port
        self._server = await asyncio.start_server(self._handle_client, bind_host, bind_port)
        sock = self._server.sockets[0]
        self.port = sock.getsockname()[1]
        return self.port

    async def stop(self) -> None:
        if self._server is None:
            return
        self._server.close()
        await self._server.wait_closed()
        self._server = None

    async def export_metrics(self) -> str:
        return self.collector.render()

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            await reader.read(65536)
            body = self.collector.render().encode("utf-8")
            headers = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/plain; version=0.0.4\r\n"
                f"Content-Length: {len(body)}\r\n"
                "Connection: close\r\n\r\n"
            ).encode("utf-8")
            writer.write(headers + body)
            await writer.drain()
        finally:
            writer.close()
            with contextlib.suppress(Exception):
                await writer.wait_closed()


import contextlib
