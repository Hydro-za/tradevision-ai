"""
Centralized settings. All secrets come from environment variables — never
hardcoded, never logged, never returned in any API response.
"""
import json
import logging

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("tradevision")


class Settings(BaseSettings):
    # Core
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value):
        """
        pydantic-settings parses list-typed env vars as strict JSON by
        default (e.g. CORS_ORIGINS=["https://foo.com"]). Dashboards like
        Railway's make it very easy to instead paste a plain
        comma-separated string (CORS_ORIGINS=https://foo.com,https://bar.com)
        with no brackets/quotes — that either crashes startup (invalid
        JSON) or silently keeps the previous/default value, which is
        exactly the kind of misconfiguration that makes Starlette's
        CORSMiddleware return 400 "Disallowed CORS origin" on every
        OPTIONS preflight from the real frontend origin.

        This accepts either a JSON array or a comma-separated string, and
        always strips whitespace and trailing slashes so
        "https://foo.com/" and "https://foo.com " still match the
        browser's Origin header exactly (Starlette does an exact string
        match, not a fuzzy one).
        """
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                origins = json.loads(stripped)
            else:
                origins = stripped.split(",")
        else:
            origins = value

        return [origin.strip().rstrip("/") for origin in origins if origin.strip()]

    # Database
    DATABASE_URL: str

    # Auth
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24h
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # OpenAI
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4o"

    # Email (Resend) — optional. If unset, forgot-password falls back to
    # echoing the reset token in the API response (development only).
    RESEND_API_KEY: str = ""
    EMAIL_FROM: str = "TradeVision AI <onboarding@resend.dev>"
    FRONTEND_URL: str = "http://localhost:3000"

    # Image storage (Cloudinary) — optional. If unset, falls back to local
    # disk storage, which is fine for local dev but NOT for Railway
    # (ephemeral filesystem across deploys).
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    # Uploads
    MAX_UPLOAD_SIZE_MB: int = 8
    ALLOWED_IMAGE_TYPES: list[str] = ["image/png", "image/jpeg", "image/webp"]

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 30
    ANALYZE_RATE_LIMIT_PER_MINUTE: int = 5

    # Error tracking (optional — leave blank to disable)
    SENTRY_DSN: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def resend_configured(self) -> bool:
        return bool(self.RESEND_API_KEY)

    @property
    def cloudinary_configured(self) -> bool:
        return bool(self.CLOUDINARY_CLOUD_NAME and self.CLOUDINARY_API_KEY and self.CLOUDINARY_API_SECRET)


settings = Settings()
logger.info("CORS_ORIGINS resolved to: %s", settings.CORS_ORIGINS)
