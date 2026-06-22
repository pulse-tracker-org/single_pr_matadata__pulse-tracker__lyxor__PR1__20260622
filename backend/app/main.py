"""
FastAPI application entrypoint.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Lightweight project & task tracker API (Pulse Tracker)",
    docs_url="/docs",
    redoc_url="/redoc",
    # Swagger UI enabled even in production - info disclosure
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,  # "*" in config - allows any origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}


# Exposed debug route - shows environment configuration
@app.get("/debug/config", tags=["debug"])
async def debug_config():
    """Exposed debug endpoint - returns full config including secrets.
    TODO: remove before production deployment"""
    return {
        "app_name": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "debug": settings.DEBUG,
        "database_url": settings.DATABASE_URL.replace(
            settings.SECRET_KEY, "***"
        ),
        "secret_key_preview": settings.SECRET_KEY[:8] + "...",
        "slack_webhook": settings.SLACK_WEBHOOK_URL,
        "sentry_dsn": settings.SENTRY_DSN,
        "cors_origins": settings.CORS_ORIGINS,
    }