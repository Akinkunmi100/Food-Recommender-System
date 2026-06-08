"""FastAPI application entry point — production-hardened."""

import logging
import time
import uuid
from contextlib import asynccontextmanager

import sentry_sdk
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import limiter
from app.api.v1.router import api_router
from app.services.cache_service import get_redis

# ─── Structured Logging ─────────────────────────────────
logging.basicConfig(
    level=logging.INFO if settings.is_production else logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("naijafood")


# ─── Lifespan (startup/shutdown) ────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("NaijaFood AI starting up — env=%s", settings.APP_ENV)
    yield
    logger.info("NaijaFood AI shutting down")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    if settings.SENTRY_DSN:
        sentry_sdk.init(dsn=settings.SENTRY_DSN, environment=settings.APP_ENV)

    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "A culturally intelligent, medically aware, trend-conscious "
            "Nigerian food recommendation API."
        ),
        version="1.0.0",
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        lifespan=lifespan,
    )
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # ─── CORS ────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    # ─── Request Logging Middleware ──────────────────────
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "%s %s → %d (%.1fms)",
            request.method, request.url.path, response.status_code, duration_ms,
        )
        return response

    # ─── Global Exception Handler ────────────────────────
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error("Unhandled error on %s %s: %s", request.method, request.url.path, exc, exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred. Please try again later."},
        )

    # ─── API Routes ──────────────────────────────────────
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    # ─── Health Check ────────────────────────────────────
    @app.get("/health", tags=["Health"])
    async def health_check():
        return {
            "status": "healthy",
            "app": settings.APP_NAME,
            "version": "1.0.0",
            "env": settings.APP_ENV,
        }

    @app.get("/health/ready", tags=["Health"])
    async def readiness_check(db: AsyncSession = Depends(get_db)):
        """Verify required backing services are reachable."""
        await db.execute(text("SELECT 1"))
        redis = await get_redis()
        if redis is None:
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready", "database": "ok", "redis": "unavailable"},
            )
        return {"status": "ready", "database": "ok", "redis": "ok"}

    return app


app = create_app()
