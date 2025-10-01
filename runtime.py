"""Runtime orchestrator that wires all Nexus components together."""
from __future__ import annotations

import asyncio
import contextlib
from typing import Dict, Iterable, Optional

from nexus.config import LISTENER_HOST, PROXY_PORTS
from nexus.logger import get_logger
from nexus.proxy.proxy_controller import ProxyController
from nexus.proxy.proxy_listener import ProxyListener
from nexus.tracers.connection_tracer import ConnectionTracer
from nexus.tracers.transaction_tracer import TransactionTracer
from nexus.utilities.credentials_store import CredentialsStore
from nexus.utilities.vpn_registry import VPNRegistry
from nexus.utilities.logger import Logger
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.database.db_handler import DBHandler, DBMapper
from nexus.wrappers.http_wrapper import HTTPWrapper


class NexusRuntime:
    """Compose and manage the full Nexus stack.

    The runtime is responsible for instantiating shared infrastructure (registry,
    tracers, executors), spinning up proxy listeners per configured port, and
    coordinating graceful shutdown. It also provides a metrics loop that polls
    controller/tracer aggregates at a configurable cadence so higher-level
    orchestrators can plug in observability or adaptive behaviour.
    """

    def __init__(
        self,
        *,
        host: str = LISTENER_HOST,
        port_map: Optional[Dict[int, str]] = None,
        dry_run: bool = True,
        metrics_interval: float = 30.0,
        db_handler: Optional[DBHandler] = None,
        credentials_store: Optional[CredentialsStore] = None,
        logger: Optional[Logger] = None,
    ) -> None:
        self.host = host
        self.port_map = dict(port_map or PROXY_PORTS)
        self.dry_run = dry_run
        self.metrics_interval = metrics_interval
        self.logger = logger or get_logger("NexusRuntime", dry_run=dry_run)

        self.db_handler = db_handler or DBHandler()
        self.db_mapper = DBMapper()
        self.credentials_store = credentials_store or CredentialsStore(dry_run=dry_run)

        self.vpn_registry = VPNRegistry(dry_run=dry_run)
        self.transaction_tracer = TransactionTracer(
            dry_run=dry_run,
            db_handler=self.db_handler,
            db_mapper=self.db_mapper,
        )
        self.connection_executor = ConnectionExecutor(
            credentials_store=self.credentials_store,
            dry_run=dry_run,
        )

        self._connection_tracers: Dict[str, ConnectionTracer] = {}
        self._controllers: Dict[int, ProxyController] = {}
        self._listeners: Dict[int, ProxyListener] = {}
        self._metrics_task: Optional[asyncio.Task[None]] = None
        self._shutdown_event = asyncio.Event()
        self._started = False

    # ------------------------------------------------------------------
    # Lifecycle helpers
    async def start(self) -> None:
        if self._started:
            return

        for port, region in self.port_map.items():
            controller = ProxyController(
                wrapper_registry={"http": HTTPWrapper(dry_run=self.dry_run)},
                vpn_registry=self.vpn_registry,
                connection_executor=self.connection_executor,
                transaction_tracer=self.transaction_tracer,
                connection_tracer_factory=self._connection_tracer_for_region,
                dry_run=self.dry_run,
            )
            listener = ProxyListener(
                host=self.host,
                port=port,
                controller=controller,
                dry_run=self.dry_run,
            )
            self._controllers[port] = controller
            self._listeners[port] = listener

        await asyncio.gather(*(listener.start() for listener in self._listeners.values()))
        self._metrics_task = asyncio.create_task(self._metrics_loop(), name="nexus-metrics-loop")
        self._started = True
        self.logger.info("Nexus runtime started", host=self.host, ports=list(self.port_map.keys()), dry_run=self.dry_run)

    async def run_forever(self) -> None:
        await self.start()
        await self._shutdown_event.wait()

    async def stop(self) -> None:
        if not self._started:
            return
        self._shutdown_event.set()
        if self._metrics_task:
            self._metrics_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._metrics_task

        await asyncio.gather(*(listener.stop() for listener in self._listeners.values()), return_exceptions=True)

        # Shutdown controllers and any spawned connection controllers
        for controller in self._controllers.values():
            await controller.transaction_controller.shutdown()
            for connection_controller in controller.connection_controllers.values():
                await connection_controller.shutdown()

        self._controllers.clear()
        self._listeners.clear()
        self._connection_tracers.clear()
        self._started = False
        self.logger.info("Nexus runtime stopped")

    # ------------------------------------------------------------------
    # Internal helpers
    def _connection_tracer_for_region(self, region: str) -> ConnectionTracer:
        tracer = self._connection_tracers.get(region)
        if tracer is None:
            tracer = ConnectionTracer(
                dry_run=self.dry_run,
                db_handler=self.db_handler,
                db_mapper=self.db_mapper,
            )
            self._connection_tracers[region] = tracer
        return tracer

    async def _metrics_loop(self) -> None:
        try:
            while not self._shutdown_event.is_set():
                await asyncio.sleep(self.metrics_interval)
                await self._emit_metrics_snapshot()
        except asyncio.CancelledError:  # pragma: no cover - shutdown path
            return

    async def _emit_metrics_snapshot(self) -> None:
        controller_metrics = {}
        for port, controller in self._controllers.items():
            metrics = await controller.transaction_controller.transaction_metrics()
            controller_metrics[port] = metrics

        connection_metrics = {}
        for region, tracer in self._connection_tracers.items():
            connection_metrics[region] = await tracer.aggregate_connection_metrics()

        self.logger.debug(
            "Runtime metrics snapshot",
            transaction_metrics=controller_metrics,
            connection_metrics=connection_metrics,
        )

    # ------------------------------------------------------------------
    # Introspection helpers
    @property
    def controllers(self) -> Iterable[ProxyController]:
        return self._controllers.values()

    @property
    def listeners(self) -> Iterable[ProxyListener]:
        return self._listeners.values()
