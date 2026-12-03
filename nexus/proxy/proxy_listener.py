"""Async proxy listener handling inbound client requests."""
from __future__ import annotations

import asyncio
import contextlib
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from http import HTTPStatus
from typing import Any, Dict, Iterable, Optional, Tuple
from uuid import uuid4

from aiohttp import web
from multidict import CIMultiDict

from nexus.logger import get_logger
from nexus.proxy.proxy_controller import ProxyController
from nexus.utils.async_tools import (
    AsyncQueue, BackpressureRetry, QueueClosed, QueuePolicy,
    cancel_queued_call, serve_queued_calls,
)
from nexus.utils.structured_error import StructuredError, build_structured_error


RAW_HEALTHCHECK_PATHS = {"/healthcheck", "/healthz", "/status"}


def _normalize_path(path: str) -> str:
    if not path:
        return "/"
    lowered = path.lower()
    if lowered != "/" and lowered.endswith("/"):
        lowered = lowered.rstrip("/")
    return lowered or "/"


HEALTHCHECK_PATHS = {_normalize_path(path) for path in RAW_HEALTHCHECK_PATHS}

HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-connection",
    "transfer-encoding",
    "upgrade",
    "te",
    "trailer",
}


@dataclass(frozen=True)
class RetryDefaults:
    transaction_retries: int = 3
    connection_retries: int = 2


class ProxyListener:
    queue_policy = QueuePolicy(max_size=100, concurrency=5, backpressure="block")

    retry_policy_defaults = RetryDefaults()

    http_status_handling = {
        "1xx": {"retry": False},
        "2xx": {"retry": False},
        "3xx": {"retry": "optional", "follow_redirect": True},
        "4xx": {"retry": False},
        "5xx": {"retry": True, "max_transaction_retries": 3, "adaptive_delay": True},
        "connection_error": {
            "retry": True,
            "transaction_retries": 3,
            "connection_retries": 2,
        },
        "timeout": {"retry": True, "adaptive_delay": True},
    }

    idempotency = {
        "non_idempotent_methods": ["POST", "PATCH"],
        "retry_configurable": True,
    }

    structured_error_template = {
        "endpoint": "<VPN IP>",
        "status_code": "<HTTP or internal error code>",
        "message": "<human readable description>",
        "retry_count": "<number of retries performed>",
        "transaction_id": "<uuid>",
        "timestamp": "<ISO8601 UTC>",
        "controller": "ProxyListener",
    }

    def __init__(
        self,
        *,
        host: str = "127.0.0.1",
        port: int = 8080,
        controller: Optional[ProxyController] = None,
        dry_run: bool = True,
        queue_policy: Optional[QueuePolicy] = None,
    ) -> None:
        self.host = host
        self.port = port
        self.controller = controller or ProxyController(dry_run=dry_run)
        self._dry_run = dry_run
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.queue_policy = queue_policy or self.__class__.queue_policy
        self._queue = AsyncQueue(self.queue_policy, name=f"listener-{port}")
        self._workers: set[asyncio.Task[Any]] = set()
        self._pending_futures: set[asyncio.Future[Any]] = set()
        self._lifecycle_lock = asyncio.Lock()
        self._stop_requests = 0
        self._app: Optional[web.Application] = None
        self._server: Optional[web.Server] = None
        self._runner: Optional[web.BaseRunner] = None
        self._site: Optional[web.TCPSite] = None

    @property
    def dry_run(self) -> bool:
        return self._dry_run

    def set_dry_run(self, value: bool) -> None:
        self._dry_run = value
        self.controller.set_dry_run(value)
        for task in self._workers:
            task.set_name(f"listener-{self.port}-dry" if value else f"listener-{self.port}")

    async def start(self) -> None:
        """Start explicitly; a pending stop wins and requires a later retry."""
        async with self._lifecycle_lock:
            if self._stop_requests:
                raise QueueClosed("Listener stop is pending; retry start after stop completes")
            if self._queue.closed:
                if self._workers or self._runner is not None:
                    raise RuntimeError("Listener workers or server cleanup have not stopped")
                self._queue.reopen()
            if not self._dry_run and self._runner is None:
                await self._start_http_server()
            await self._ensure_workers()
            self.logger.info("ProxyListener started", port=self.port, dry_run=self._dry_run)

    async def stop(self, *, graceful: bool = False, timeout: float = 5.0) -> None:
        """Close admission; drain within the budget or cancel accepted requests.

        Each drain/worker/server phase is bounded by timeout. Restart is explicit
        via start(), never an incidental request received after stop().
        Caller cancellation is deferred through cleanup; cleanup failures take
        precedence. A timeout retains workers/server state for a later stop.
        """
        if timeout <= 0:
            raise ValueError("stop timeout must be positive")
        self._stop_requests += 1
        self._queue.close()
        # The caller may abandon stop, but must not abandon its cleanup task.
        cleanup = asyncio.create_task(
            self._stop_impl(graceful=graceful, timeout=timeout),
            name=f"listener-{self.port}-stop",
        )
        cancelled = False
        try:
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError:
                    cancelled = True
                except Exception:
                    break
            cleanup.result()
            if cancelled:
                raise asyncio.CancelledError
        finally:
            self._stop_requests -= 1

    async def _stop_impl(self, *, graceful: bool, timeout: float) -> None:
        """Owned teardown; stop keeps admission closed until this task exits."""

        def cancel_pending() -> None:
            for item in self._queue.take_pending():
                cancel_queued_call(item)
            for future in tuple(self._pending_futures):
                future.cancel()

        try:
            await asyncio.wait_for(self._lifecycle_lock.acquire(), timeout)
        except BaseException:
            cancel_pending()
            for task in tuple(self._workers):
                task.cancel()
            raise
        try:
            cancelled = False
            if graceful:
                try:
                    await asyncio.wait_for(self._queue.join(), timeout)
                except asyncio.TimeoutError:
                    self.logger.warning("Listener drain timed out; cancelling", port=self.port)
                except asyncio.CancelledError:
                    cancelled = True
            cancel_pending()
            tasks = tuple(self._workers)
            for task in tasks:
                task.cancel()
            if tasks:
                done, pending = await asyncio.wait(tasks, timeout=timeout)
                await asyncio.gather(*done, return_exceptions=True)
                if pending:
                    raise asyncio.TimeoutError("Listener workers did not stop")
            self._workers.clear()
            await asyncio.wait_for(self._queue.join(), timeout)
            if self._site:
                await asyncio.wait_for(self._site.stop(), timeout)
            if self._runner:
                await asyncio.wait_for(self._runner.cleanup(), timeout)
                self._runner = None
                self._server = None
                self._app = None
                self._site = None
            self.logger.info("ProxyListener stopped", port=self.port)
            if cancelled:
                raise asyncio.CancelledError
        finally:
            self._lifecycle_lock.release()

    async def _start_http_server(self) -> None:
        # Use the low-level web.Server so that aiohttp will dispatch CONNECT
        # requests (which use authority-form request targets such as
        # "example.com:443") to our handler.  The higher-level router refuses
        # to match those requests, resulting in 404 responses.
        self._server = web.Server(self._handle_http)
        self._runner = web.ServerRunner(self._server)
        await self._runner.setup()
        self._site = web.TCPSite(self._runner, self.host, self.port)
        await self._site.start()

    async def _ensure_workers(self) -> None:
        if self._queue.closed:
            raise QueueClosed("Listener is stopped; start required")
        if self._workers:
            return

        for _ in range(self.queue_policy.concurrency):
            task = asyncio.create_task(
                serve_queued_calls(self._queue, self._process),
                name=f"listener-worker-{self.port}",
            )
            self._workers.add(task)
            task.add_done_callback(self._workers.discard)

    async def _handle_http(self, request: web.Request) -> web.Response:
        if self._is_healthcheck(request):
            return self._healthcheck_response(request)
        if request.method.upper() == "CONNECT":
            return await self._handle_connect(request)
        raw_request = {
            "method": request.method,
            "path": str(request.rel_url),
            "headers": dict(request.headers),
            "body": await request.read(),
            "port": self.port,
            "protocol": "http",
        }
        try:
            response_bytes = await self.on_request_received(raw_request)
        except Exception as exc:  # pragma: no cover - unexpected failure path
            error = self._build_error_from_exception(exc, None)
            self.logger.error(
                "Unhandled listener exception",
                path=request.path,
                method=request.method,
                error=error.to_dict(),
                exception=str(exc),
            )
            response_bytes = self._error_response(error)
        return await self.send_response(response_bytes)

    async def _handle_connect(self, request: web.Request) -> web.StreamResponse:
        if self._queue.closed:
            raise web.HTTPServiceUnavailable(reason="Proxy listener is stopped")
        if self.controller.requires_scoped_connect(self.port):
            raise web.HTTPServiceUnavailable(
                reason="VPN-bound CONNECT is not yet qualified for selected endpoints"
            )
        target = request.raw_path or request.path_qs
        try:
            host, port = self._parse_connect_target(target)
        except ValueError as exc:
            self.logger.warning(
                "Rejecting CONNECT request with invalid authority",
                port=self.port,
                target=target,
                error=str(exc),
            )
            raise web.HTTPBadRequest(reason="Invalid CONNECT target") from exc

        self.logger.debug(
            "Handling CONNECT tunnel request",
            port=self.port,
            target=target,
            host=host,
            upstream_port=port,
        )

        transaction_id = str(uuid4())
        attempt_id = f"{transaction_id}-connect-1"
        start_wall = datetime.now(timezone.utc)
        start_perf = time.perf_counter()

        try:
            upstream_reader, upstream_writer = await asyncio.open_connection(host, port)
        except Exception as exc:
            self.logger.error(
                "Failed to establish upstream tunnel",
                port=self.port,
                target=target,
                error=str(exc),
            )
            await self._record_connect_metrics(
                transaction_id=transaction_id,
                attempt_id=attempt_id,
                host=host,
                port=port,
                start_wall=start_wall,
                latency_ms=round((time.perf_counter() - start_perf) * 1000, 3),
                status="failure",
                status_code=HTTPStatus.BAD_GATEWAY.value,
                error_obj={"message": str(exc), "type": exc.__class__.__name__},
            )
            raise web.HTTPBadGateway(reason="Unable to reach upstream host") from exc

        latency_ms = round((time.perf_counter() - start_perf) * 1000, 3)
        await self._record_connect_metrics(
            transaction_id=transaction_id,
            attempt_id=attempt_id,
            host=host,
            port=port,
            start_wall=start_wall,
            latency_ms=latency_ms,
            status="success",
            status_code=HTTPStatus.OK.value,
            error_obj=None,
        )

        response = web.StreamResponse(status=200, reason="Connection Established")
        response.content_length = 0
        response.headers["Connection"] = "keep-alive"
        await response.prepare(request)

        client_transport = request.transport
        if client_transport is None:
            upstream_writer.close()
            await upstream_writer.wait_closed()
            return response

        protocol = getattr(request, "_protocol", None)
        if protocol is not None and hasattr(protocol, "pause_reading"):
            protocol.pause_reading()

        loop = asyncio.get_running_loop()
        client_socket = client_transport.get_extra_info("socket")
        if client_socket is None:
            self.logger.warning(
                "CONNECT tunnel missing client socket",
                port=self.port,
                target=target,
            )
            upstream_writer.close()
            await upstream_writer.wait_closed()
            client_transport.close()
            return response

        try:
            client_read_sock = client_socket.dup()
        except OSError as exc:
            self.logger.error(
                "Failed to duplicate client socket for CONNECT tunnel",
                port=self.port,
                target=target,
                error=str(exc),
            )
            upstream_writer.close()
            await upstream_writer.wait_closed()
            client_transport.close()
            return response

        try:
            client_read_sock.setblocking(False)
        except Exception:
            pass

        client_read_sock_closed = False

        try:
            buffered = bytearray()
            while True:
                try:
                    chunk = request.content.read_nowait()
                except asyncio.QueueEmpty:
                    break
                if not chunk:
                    break
                buffered.extend(chunk)
            if buffered:
                upstream_writer.write(buffered)
                await upstream_writer.drain()

            async def _pipe_client_to_upstream() -> None:
                nonlocal client_read_sock_closed
                try:
                    while True:
                        data = await loop.sock_recv(client_read_sock, 65536)
                        if not data:
                            break
                        upstream_writer.write(data)
                        await upstream_writer.drain()
                except (asyncio.CancelledError, ConnectionError):
                    raise
                except OSError:
                    pass
                finally:
                    with contextlib.suppress(Exception):
                        client_read_sock.close()
                    client_read_sock_closed = True

            async def _pipe_upstream_to_client() -> None:
                try:
                    while True:
                        data = await upstream_reader.read(65536)
                        if not data:
                            break
                        client_transport.write(data)
                        if hasattr(client_transport, "drain"):
                            await client_transport.drain()
                except asyncio.CancelledError:
                    raise
                except ConnectionError:
                    pass

            pump_tasks = [
                asyncio.create_task(_pipe_client_to_upstream(), name="connect-upstream-write"),
                asyncio.create_task(_pipe_upstream_to_client(), name="connect-upstream-read"),
            ]

            try:
                await asyncio.wait(pump_tasks, return_when=asyncio.FIRST_COMPLETED)
            finally:
                for task in pump_tasks:
                    task.cancel()
                await asyncio.gather(*pump_tasks, return_exceptions=True)
                upstream_writer.close()
                with contextlib.suppress(Exception):
                    await upstream_writer.wait_closed()
                client_transport.close()

            return response
        finally:
            if not client_read_sock_closed:
                with contextlib.suppress(Exception):
                    client_read_sock.close()
                client_read_sock_closed = True

    async def _record_connect_metrics(
        self,
        *,
        transaction_id: str,
        attempt_id: Optional[str],
        host: str,
        port: int,
        start_wall: datetime,
        latency_ms: float,
        status: str,
        status_code: Optional[int],
        error_obj: Optional[Dict[str, Any]],
    ) -> None:
        tracer = getattr(self.controller, "transaction_tracer", None)
        if tracer is None or attempt_id is None:
            return

        status_lower = status.lower()
        attempt_payload: Dict[str, Any] = {
            "attempt_id": attempt_id,
            "transaction_id": transaction_id,
            "vpn_endpoint": None,
            "attempt_start": start_wall.isoformat(),
            "attempt_end": datetime.now(timezone.utc).isoformat(),
            "status": "success" if status_lower == "success" else "failure",
            "http_status": status_code,
            "latency_ms": float(latency_ms),
            "error_obj": error_obj or {},
            "protocol": "https",
            "listener_port": self.port,
            "upstream_host": host,
            "upstream_port": port,
        }

        result_payload: Dict[str, Any] = {
            "status": "success" if status_lower == "success" else "error",
            "latency_ms": float(latency_ms),
            "status_code": status_code,
            "protocol": "https",
            "listener_port": self.port,
            "upstream_host": host,
            "upstream_port": port,
        }
        if error_obj:
            result_payload["error"] = error_obj

        try:
            await tracer.record_transaction_attempt(attempt_payload)
            await tracer.record_transaction_result(transaction_id, result_payload)
        except Exception as exc:  # pragma: no cover - defensive guard
            self.logger.debug(
                "Failed to record CONNECT transaction metrics",
                transaction_id=transaction_id,
                error=str(exc),
            )

    @staticmethod
    def _parse_connect_target(target: str) -> Tuple[str, int]:
        value = (target or "").strip()
        if not value:
            raise ValueError("Missing authority in CONNECT request")
        host: str
        port_str: Optional[str]
        port: int
        if value.startswith("["):
            closing = value.find("]")
            if closing == -1:
                raise ValueError("Malformed IPv6 authority")
            host = value[1:closing]
            remainder = value[closing + 1 :]
            if remainder.startswith(":"):
                port_str = remainder[1:]
            else:
                port_str = None
        else:
            host, sep, remainder = value.partition(":")
            if sep:
                port_str = remainder
            else:
                port_str = None
        host = host.strip()
        if not host:
            raise ValueError("Missing host in CONNECT authority")
        if port_str:
            try:
                port = int(port_str)
            except ValueError as exc:
                raise ValueError("Invalid port in CONNECT authority") from exc
        else:
            port = 443
        if port <= 0 or port > 65535:
            raise ValueError("CONNECT port out of range")
        return host, port

    def _is_healthcheck(self, request: web.Request) -> bool:
        if request.method not in {"GET", "HEAD"}:
            return False
        return _normalize_path(request.path) in HEALTHCHECK_PATHS

    async def on_request_received(self, raw_request: Dict[str, Any]) -> bytes:
        loop = asyncio.get_running_loop()
        future: asyncio.Future[bytes] = loop.create_future()
        self._pending_futures.add(future)
        future.add_done_callback(self._pending_futures.discard)
        try:
            try:
                accepted = await self._queue.put((raw_request, future))
                message = "Proxy queue drop"
            except (BackpressureRetry, QueueClosed) as exc:
                accepted = False
                message = "Proxy listener stopped" if isinstance(exc, QueueClosed) else "Proxy queue saturated"
            if not accepted:
                error = build_structured_error(
                    endpoint=None,
                    status_code=503,
                    message=message,
                    retry_count=0,
                    transaction_id=None,
                    origin_module=self.__class__.__name__,
                )
                self.logger.warning(message, port=self.port)
                return self._error_response(error)
            return await future
        finally:
            if not future.done():
                future.cancel()

    async def _process(self, raw_request: Dict[str, Any]) -> bytes:
        self.logger.debug(
            "Processing inbound request",
            method=raw_request.get('method'),
            path=raw_request.get('path'),
            port=raw_request.get('port'),
        )
        transaction: Optional[Dict[str, Any]] = None
        try:
            transaction = await self.controller.wrap_transaction(
                raw_request, port=raw_request.get("port")
            )
            result = await self.controller.execute_transaction(transaction)
            return await self.controller.unwrap_result(
                result, transaction=transaction
            )
        except Exception as exc:
            error = self._build_error_from_exception(exc, transaction)
            self.logger.error(
                "Failed to process inbound request",
                error=error.to_dict(),
                exception=str(exc),
            )
            return self._error_response(error)

    async def send_response(self, payload: bytes) -> web.Response:
        if payload.startswith(b"HTTP/"):
            header_blob, _, body = payload.partition(b"\r\n\r\n")
            header_lines = header_blob.decode('utf-8', errors='ignore').split('\r\n')
            status_line = header_lines[0] if header_lines else 'HTTP/1.1 200 OK'
            parts = status_line.split()
            status = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 200
            header_items: list[Tuple[str, str]] = []
            for line in header_lines[1:]:
                if not line or ":" not in line:
                    continue
                key, value = line.split(":", 1)
                header_items.append((key.strip(), value.strip()))

            body = self._maybe_decode_chunked_body(header_items, body)

            response_headers = CIMultiDict()
            for key, value in header_items:
                if key.lower() in HOP_BY_HOP_HEADERS:
                    continue
                try:
                    response_headers.add(key, value)
                except ValueError:
                    self.logger.warning(
                        "Dropping invalid upstream header",
                        port=self.port,
                        header=key,
                    )

            return web.Response(status=status, headers=response_headers, body=body)
        return web.Response(body=payload)

    def _maybe_decode_chunked_body(
        self, headers: list[Tuple[str, str]], body: bytes
    ) -> bytes:
        transfer_encodings = self._collect_header_values(headers, "transfer-encoding")
        if not transfer_encodings:
            return body

        encodings: list[str] = []
        for raw_value in transfer_encodings:
            encodings.extend(
                token.strip() for token in raw_value.split(",") if token.strip()
            )
        if not any(token.lower() == "chunked" for token in encodings):
            return body

        try:
            decoded_body = self._decode_chunked_body(body)
        except ValueError:
            self.logger.warning(
                "Failed to decode chunked body; forwarding raw payload",
                port=self.port,
            )
            return body

        headers[:] = [
            (key, value)
            for key, value in headers
            if key.lower() not in {"transfer-encoding", "content-length"}
        ]
        headers.append(("Content-Length", str(len(decoded_body))))
        return decoded_body

    @staticmethod
    def _collect_header_values(
        headers: Iterable[Tuple[str, str]],
        name: str,
    ) -> list[str]:
        target = name.lower()
        return [value for key, value in headers if key.lower() == target]

    def _healthcheck_response(self, request: web.Request) -> web.Response:
        controller_status: Dict[str, Any] = {}
        if self.controller is not None:
            try:
                controller_status = self.controller.status()
            except Exception:  # pragma: no cover - defensive guard
                controller_status = {"healthy": False, "error": "status_unavailable"}

        listener_status = {
            "port": self.port,
            "dry_run": self._dry_run,
            "queue_depth": self._queue.qsize(),
            "queue_max": self.queue_policy.max_size,
            "worker_concurrency": self.queue_policy.concurrency,
            "active_workers": len(self._workers),
        }

        healthy = bool(controller_status.get("healthy", True))
        payload = {
            "status": "ok" if healthy else "degraded",
            "listener": listener_status,
            "controller": controller_status,
        }

        status_code = 200 if healthy else 503
        response = web.json_response(payload, status=status_code)
        if request.method == "HEAD":
            head_response = web.Response(status=status_code)
            head_response.headers.update(response.headers)
            return head_response
        return response

    def _error_response(self, error) -> bytes:
        message = getattr(error, 'message', str(error)) or error.__class__.__name__
        status_code = getattr(error, 'status_code', None) or 503
        body = message.encode('utf-8')
        headers = {'Content-Type': 'text/plain', 'Content-Length': str(len(body))}
        try:
            reason = HTTPStatus(status_code).phrase
        except ValueError:
            reason = "Error"
        lines = [f'HTTP/1.1 {status_code} {reason}']
        lines.extend(f"{k}: {v}" for k, v in headers.items())
        lines.append('')
        response = '\r\n'.join(lines).encode('utf-8') + b'\r\n' + body
        return response

    def _decode_chunked_body(self, payload: bytes) -> bytes:
        position = 0
        length = len(payload)
        decoded = bytearray()

        while position < length:
            line_end = payload.find(b"\r\n", position)
            if line_end == -1:
                raise ValueError("Incomplete chunk size line")
            size_line = payload[position:line_end]
            position = line_end + 2
            if not size_line:
                continue
            size_str, _, _ = size_line.partition(b";")
            try:
                chunk_size = int(size_str.strip(), 16)
            except ValueError as exc:
                raise ValueError("Invalid chunk size") from exc

            if chunk_size == 0:
                # Consume the trailing CRLF after the zero-size chunk
                # and any optional trailer section.
                terminator = payload.find(b"\r\n\r\n", position)
                if terminator == -1:
                    position = length
                else:
                    position = terminator + 4
                break

            chunk_end = position + chunk_size
            if chunk_end > length:
                raise ValueError("Chunk extends beyond payload length")
            decoded.extend(payload[position:chunk_end])
            position = chunk_end

            # Expect CRLF after the chunk data.
            if payload[position:position + 2] != b"\r\n":
                raise ValueError("Chunk data missing terminator")
            position += 2

        return bytes(decoded)

    def _build_error_from_exception(
        self, exc: Exception, transaction: Optional[Dict[str, Any]]
    ) -> StructuredError:
        if isinstance(exc, StructuredError):
            return exc
        status_code = getattr(exc, 'status_code', None) or 503
        message = getattr(exc, 'message', str(exc)) or exc.__class__.__name__
        extra = getattr(exc, 'extra', None)
        transaction_id = None
        endpoint = None
        if transaction:
            transaction_id = transaction.get('transaction_id')
            endpoint = transaction.get('vpn_endpoint')
        return build_structured_error(
            endpoint=endpoint,
            status_code=status_code,
            message=message,
            retry_count=0,
            transaction_id=transaction_id,
            origin_module=self.__class__.__name__,
            extra=extra if isinstance(extra, dict) else None,
        )
    async def stop_gracefully(self) -> None:
        await self.stop()
