"""
TradeVision AI - FastAPI Backend Entrypoint

Wires together: CORS, rate limiting (default + a separate per-user limiter
on the OpenAI-backed /analyze endpoint), centralized error handling,
optional Sentry error tracking (active only if SENTRY_DSN is set), static
file serving for locally-stored chart images, and all API routers.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from app.config import settings
from app.routes import analysis, auth, history
from app.services.storage_service import UPLOAD_DIR
from app.utils.error_handlers import register_error_handlers
from app.utils.rate_limit import limiter

if settings.SENTRY_DSN:
    import sentry_sdk

    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.ENVIRONMENT,
        traces_sample_rate=0.1,
        send_default_pii=False,
    )

app = FastAPI(
    title="TradeVision AI API",
    description="Backend for AI-powered trading chart analysis",
    version="0.1.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
register_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check() -> dict:
    """Basic liveness check used by Railway and uptime monitors."""
    return {"status": "ok", "service": "tradevision-ai-backend"}


app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])
app.include_router(history.router, prefix="/api/history", tags=["history"])
