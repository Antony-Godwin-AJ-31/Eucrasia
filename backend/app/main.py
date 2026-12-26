from contextlib import asynccontextmanager
import asyncio
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
import structlog
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import (
    EucrasiaException,
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    ValidationError,
    AIServiceError
)
from app.core.logging_config import setup_logging
from app.db.session import AsyncSessionLocal, engine
from app.db.schema_sync import ensure_schema
from app.services.rhm.rhm_escalation_service import RHMEscalationService
from app.core.rate_limit import RateLimitMiddleware
from app.core.sanitization import SecuritySanitizationMiddleware

settings = get_settings()
setup_logging()
logger = structlog.get_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up", app=settings.APP_NAME, version=settings.APP_VERSION, env=settings.ENVIRONMENT)
    await ensure_schema(engine)
    async def escalation_worker():
        while True:
            try:
                async with AsyncSessionLocal() as db:
                    await RHMEscalationService.sweep_due_events(db)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("RHM escalation sweep failed")
            await asyncio.sleep(60)

    worker = asyncio.create_task(escalation_worker())
    yield
    worker.cancel()
    try:
        await worker
    except asyncio.CancelledError:
        pass
    logger.info("Shutting down")

app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, lifespan=lifespan)

# Performance & Security Middleware Stack
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(SecuritySanitizationMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def performance_and_security_headers(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000

    response.headers["X-Process-Time"] = f"{duration_ms:.2f}ms"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"

    if duration_ms > 300:
        logger.warning(
            "slow_request_detected",
            path=request.url.path,
            method=request.method,
            duration_ms=round(duration_ms, 2)
        )

    return response

def create_exception_handler(status_code: int):
    async def handler(request: Request, exc: EucrasiaException):
        return JSONResponse(
            status_code=status_code,
            content={"error": exc.__class__.__name__, "detail": str(exc), "code": getattr(exc, "code", "error")}
        )
    return handler

app.add_exception_handler(AuthenticationError, create_exception_handler(401))
app.add_exception_handler(AuthorizationError, create_exception_handler(403))
app.add_exception_handler(NotFoundError, create_exception_handler(404))
app.add_exception_handler(ValidationError, create_exception_handler(422))
app.add_exception_handler(AIServiceError, create_exception_handler(503))

@app.exception_handler(EucrasiaException)
async def default_eucrasia_exception_handler(request: Request, exc: EucrasiaException):
    return JSONResponse(
        status_code=500,
        content={"error": "InternalServerError", "detail": "An internal server error occurred", "code": "internal_error"}
    )

@app.exception_handler(Exception)
async def default_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"error": "InternalServerError", "detail": "An internal server error occurred", "code": "internal_error"}
    )

@app.get("/health", tags=["system"])
async def root_health():
    return {"status": "healthy", "service": "Eucrasia API"}

app.include_router(api_router, prefix="/api/v1")
