from fastapi import APIRouter
from datetime import datetime, timezone
from typing import Dict, Any
from app.schemas.health import HealthResponse
from app.core.config import get_settings
from app.core.cache import app_cache
from app.db.session import engine

router = APIRouter()
settings = get_settings()

@router.get("", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        app=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(timezone.utc)
    )

@router.get("/perf")
async def performance_metrics() -> Dict[str, Any]:
    """Performance telemetry endpoint for system health, cache efficiency, and pool stats."""
    cache_stats = app_cache.get_stats()
    
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "cache": cache_stats,
        "db": {
            "driver": engine.dialect.name,
            "pool_class": engine.pool.__class__.__name__,
            "pool_size": getattr(engine.pool, "size", lambda: 5)(),
            "checked_in": getattr(engine.pool, "checkedin", lambda: 0)(),
            "checked_out": getattr(engine.pool, "checkedout", lambda: 0)(),
        },
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
