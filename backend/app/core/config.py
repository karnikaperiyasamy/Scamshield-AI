"""Application settings loaded strictly from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized configuration for ScamShield AI Module 01."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "ScamShield AI"
    APP_ENV: Literal["development", "testing", "staging", "production"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Security & JWT
    JWT_SECRET_KEY: str = Field(
        default="dev-only-insecure-secret-change-before-production-32chars",
        min_length=32,
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, ge=1, le=120)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=90)
    REFRESH_TOKEN_REMEMBER_ME_DAYS: int = Field(default=30, ge=1, le=180)
    REFRESH_COOKIE_NAME: str = "scamshield_refresh_token"
    CSRF_COOKIE_NAME: str = "scamshield_csrf_token"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"

    # CORS & Frontend
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # PostgreSQL Database
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/scamshield"
    TEST_DATABASE_URL: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/scamshield_test"
    )

    # External AI Provider
    AI_PROVIDER: Literal["disabled", "gemini", "openai", "anthropic", "groq"] = "disabled"
    AI_API_KEY: str = ""
    AI_MODEL: str = "gemini-2.5-flash"
    AI_API_BASE_URL: str = ""
    AI_TIMEOUT_SECONDS: float = Field(default=12.0, ge=1.0, le=60.0)

    # Email Delivery
    EMAIL_MODE: Literal["dev_outbox", "smtp"] = "dev_outbox"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "no-reply@scamshield.local"
    SMTP_USE_TLS: bool = True

    # Rate Limiting & Retention
    GUEST_RATE_LIMIT_PER_MINUTE: int = Field(default=15, ge=1, le=1000)
    AUTH_LOGIN_RATE_LIMIT_PER_MINUTE: int = Field(default=10, ge=1, le=1000)
    RESEND_VERIFICATION_COOLDOWN_SECONDS: int = Field(default=60, ge=5, le=3600)
    SCAN_RETENTION_DAYS: int = Field(default=90, ge=1, le=3650)
    EMAIL_VERIFICATION_EXPIRE_HOURS: int = Field(default=24, ge=1, le=168)
    PASSWORD_RESET_EXPIRE_MINUTES: int = Field(default=30, ge=5, le=240)
    MAX_MESSAGE_LENGTH: int = Field(default=10000, ge=100, le=50000)

    # Safe Feature Expansion Flags (independently toggleable)
    FEATURE_HYBRID_AI_PII_REDACTION: bool = True
    FEATURE_CAMPAIGN_CLUSTERING: bool = True
    FEATURE_GOLDEN_HOUR_DRAFTS: bool = True
    FEATURE_EVIDENCE_VAULT: bool = True
    FEATURE_GUARDIAN_ALERTS: bool = True
    FEATURE_THREAT_FEED: bool = True
    FEATURE_WHATSAPP_INTEGRATION: bool = False
    FEATURE_TELEGRAM_INTEGRATION: bool = False
    FEATURE_ANDROID_INTEGRATION: bool = True
    FEATURE_BROWSER_EXTENSION: bool = True
    FEATURE_VOICE_INTERFACE: bool = True
    FEATURE_IVR_ASSISTANCE: bool = False
    FEATURE_EVALUATION_DASHBOARD: bool = True

    # Optional External Channel Credentials
    WHATSAPP_WEBHOOK_VERIFY_TOKEN: str = ""
    WHATSAPP_ACCESS_TOKEN: str = ""
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = ""
    IVR_PROVIDER_TOKEN: str = ""

    @field_validator("CORS_ORIGINS")
    @classmethod
    def validate_cors_origins(cls, value: str) -> str:
        return value.strip()

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        if self.FRONTEND_ORIGIN and self.FRONTEND_ORIGIN not in origins:
            origins.append(self.FRONTEND_ORIGIN)
        return origins


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
