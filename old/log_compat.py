# old/log_compat.py
try:
    from loguru import logger as log
except Exception:
    import logging
    logging.basicConfig(level=logging.DEBUG, format='%(asctime)s %(levelname)s %(message)s')
    class SimpleLogger:
        def debug(self, *a, **k): logging.getLogger().debug(' '.join(map(str,a)))
        def info(self, *a, **k): logging.getLogger().info(' '.join(map(str,a)))
        def warning(self, *a, **k): logging.getLogger().warning(' '.join(map(str,a)))
        def error(self, *a, **k): logging.getLogger().error(' '.join(map(str,a)))
        def exception(self, *a, **k): logging.getLogger().exception(' '.join(map(str,a)))
    log = SimpleLogger()
