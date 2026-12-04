"""Close only this test process's Nexus Loguru sinks before owned temp cleanup."""
import logging
import sys


def pytest_unconfigure(config):
    module = sys.modules.get("nexus.utilities.logger")
    if module is not None:
        complete = getattr(module._logger, "complete", None)
        if callable(complete):
            complete()
        module._logger.remove()
    logging.shutdown()
