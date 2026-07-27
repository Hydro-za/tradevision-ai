"""
Centralized settings. All secrets come from environment variables — never
hardcoded, never logged, never returned in any API response.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Core
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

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
