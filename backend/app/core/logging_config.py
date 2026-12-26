import structlog
import logging
from app.core.config import get_settings

def setup_logging():
    settings = get_settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(message)s")
    
    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer()
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
    )
