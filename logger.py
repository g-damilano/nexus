# nexus/utils/logger.py
from loguru import logger

# Basic loguru configuration
logger.add("nexus_debug.log", rotation="10 MB", retention="7 days", level="DEBUG", enqueue=True)
logger.add("nexus_info.log", rotation="50 MB", retention="30 days", level="INFO", enqueue=True)
logger.add(lambda msg: print(msg, end=""), level="DEBUG")  # console output

logger.debug("Logger initialized")
log = logger
