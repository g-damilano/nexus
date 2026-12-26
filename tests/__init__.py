# tests/__init__.py

class _DummyLoguruLogger:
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


import types
import sys as _sys
try:
    # Prefer the real installed package. The dummy below is a non-package
    # stand-in; registering it over a real loguru shadows the private
    # submodules (loguru._datetime, loguru._handler, ...) that
    # nexus.observability.runtime_logs imports.
    import loguru  # noqa: F401
except ModuleNotFoundError as exc:
    if exc.name != "loguru":
        # A real-but-broken loguru install: surface it, never mask it.
        raise
    # loguru is genuinely absent: keep the legacy dummy surface and never
    # clobber an existing sys.modules entry.
    _dummy_module = types.ModuleType("loguru")
    _dummy_module.logger = _DummyLoguruLogger()
    _sys.modules.setdefault("loguru", _dummy_module)
