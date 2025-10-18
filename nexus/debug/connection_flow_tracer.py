"""Helpers for tracing :class:`ConnectionExecutor` method invocations."""
from __future__ import annotations

import inspect
import sys
import types
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, Iterator, List, Mapping, Optional

TRACE_ENV_VAR = "NEXUS_TRACE_CONNECTION_FLOW"

_Extractor = Callable[..., Any]


@dataclass(slots=True)
class TraceEvent:
    """Capture a single ConnectionExecutor hook invocation."""

    index: int
    name: str
    stage: str
    endpoint: Any


class ConnectionFlowTracer:
    """Monkeypatch ``ConnectionExecutor`` methods to capture call order."""

    DEFAULT_METHODS: Mapping[str, _Extractor] = {
        "perform_connection": lambda transaction, endpoint: getattr(endpoint, "endpoint_id", "-"),
        "_ensure_connection": lambda endpoint: getattr(endpoint, "endpoint_id", "-"),
        "connect": lambda endpoint: getattr(endpoint, "endpoint_id", "-"),
        "_spawn_openvpn": lambda endpoint, _credentials: getattr(endpoint, "endpoint_id", "-"),
        "_execute_connection": lambda transaction, endpoint: getattr(endpoint, "endpoint_id", "-"),
        "disconnect": lambda endpoint: getattr(endpoint, "endpoint_id", "-"),
    }

    def __init__(
        self,
        executor: Any,
        *,
        methods: Optional[Mapping[str, _Extractor] | Iterable[tuple[str, _Extractor]]] = None,
    ) -> None:
        self._executor = executor
        self._events: List[TraceEvent] = []
        self._counter = 0
        self._attached = False
        self._originals: Dict[str, types.FunctionType] = {}
        if methods is None:
            self._methods = list(self.DEFAULT_METHODS.items())
        elif isinstance(methods, Mapping):
            self._methods = list(methods.items())
        else:
            self._methods = list(methods)

    # ------------------------------------------------------------------
    def __enter__(self) -> "ConnectionFlowTracer":
        self.attach()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:  # type: ignore[override]
        self.detach()

    # ------------------------------------------------------------------
    def attach(self) -> None:
        if self._attached:
            return
        for name, extractor in self._methods:
            if not hasattr(self._executor, name):
                continue
            original = getattr(self._executor, name)
            func = getattr(original, "__func__", original)
            if not callable(func):  # pragma: no cover - defensive
                continue
            is_coro = inspect.iscoroutinefunction(func)

            def _record(event_name: str, stage: str, endpoint_value: Any) -> None:
                self._counter += 1
                self._events.append(
                    TraceEvent(
                        index=self._counter,
                        name=event_name,
                        stage=stage,
                        endpoint=endpoint_value,
                    )
                )

            if is_coro:

                async def wrapper(self_exec, *args, __func=func, __extractor=extractor, __name=name, **kwargs):
                    endpoint_value = __extractor(*args, **kwargs)
                    _record(__name, "start", endpoint_value)
                    try:
                        return await __func(self_exec, *args, **kwargs)
                    finally:
                        _record(__name, "end", endpoint_value)

            else:

                def wrapper(self_exec, *args, __func=func, __extractor=extractor, __name=name, **kwargs):
                    endpoint_value = __extractor(*args, **kwargs)
                    _record(__name, "start", endpoint_value)
                    try:
                        return __func(self_exec, *args, **kwargs)
                    finally:
                        _record(__name, "end", endpoint_value)

            setattr(self._executor, name, types.MethodType(wrapper, self._executor))
            self._originals[name] = func
        self._attached = True

    def detach(self) -> None:
        if not self._attached:
            return
        for name, func in self._originals.items():
            setattr(self._executor, name, types.MethodType(func, self._executor))
        self._originals.clear()
        self._attached = False

    # ------------------------------------------------------------------
    def events(self) -> List[TraceEvent]:
        return list(self._events)

    def report(self, stream=None) -> None:
        output = stream or sys.stdout
        if not self._events:
            print("[trace] No ConnectionExecutor activity captured.", file=output)
            return
        print("[trace] ConnectionExecutor invocation trace:", file=output)
        for event in self._events:
            print(
                f"    [{event.index:02d}] {event.name:<18} {event.stage:<5} endpoint={event.endpoint}",
                file=output,
            )

    def clear(self) -> None:
        self._events.clear()
        self._counter = 0

    # ------------------------------------------------------------------
    def __iter__(self) -> Iterator[TraceEvent]:  # pragma: no cover - convenience
        return iter(self._events)
