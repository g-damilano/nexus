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
_dummy_module = types.ModuleType("loguru")
_dummy_module.logger = _DummyLoguruLogger()
_sys.modules.setdefault("loguru", _dummy_module)
