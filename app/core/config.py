import logging
import os
import sys
from typing import Any, Optional
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_config_logger = logging.getLogger("app.core.config")


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Project Information
    APP_NAME: str = "Alumni Tracking System"
    APP_TITLE_TR: str = "İstanbul Üniversitesi Mezun Takip Sistemi"
    APP_DESCRIPTION: str = (
        "İstanbul Üniversitesi Mezun Takip Sistemi - Web Programlama dersi "
        "kapsamında geliştirilen, mezunlar ve üniversite arasındaki bağı güçlendiren modern web platformu."
    )
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True

    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Security & Session Configuration
    SECRET_KEY: str = "alumni-tracking-system-dev-secret-key-change-in-production-2026"
    SESSION_COOKIE_NAME: str = "session_id"
    SESSION_MAX_AGE: int = 604800  # 7 days in seconds
    SESSION_COOKIE_SECURE: Optional[bool] = None

    # PostgreSQL Database Configuration
    POSTGRES_USER: str = "alumni_user"
    POSTGRES_PASSWORD: str = "alumni_password"
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "alumni_db"
    DATABASE_URL: Optional[str] = None

    # Outbound Mailing / SMTP Configuration (compatible with Mailtrap Sandbox and standard SMTP)
    MAIL_ENABLED: bool = True
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: Optional[int] = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: Optional[str] = None
    SMTP_FROM_NAME: str = "İstanbul Üniversitesi Mezun Takip Sistemi"
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False
    SMTP_TIMEOUT: int = 10
    EMAIL_TEST_COOLDOWN_SECONDS: int = 10

    # Public Base URL & Security Token Lifetimes (Email Verification / Password Reset)
    APP_BASE_URL: str = "http://localhost:8000"
    EMAIL_VERIFICATION_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 30  # 30 minutes
    AUTH_EMAIL_COOLDOWN_SECONDS: int = 60

    # Optional Sentry Error Monitoring Configuration (disabled when SENTRY_DSN is empty)
    SENTRY_DSN: Optional[str] = None
    SENTRY_ENVIRONMENT: Optional[str] = None
    SENTRY_TRACES_SAMPLE_RATE: float = 0.0
    SENTRY_RELEASE: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @field_validator("APP_BASE_URL", mode="before")
    @classmethod
    def _parse_app_base_url(cls, value: Any) -> str:
        """Normalizes APP_BASE_URL and falls back safely when blank."""
        if not value or not isinstance(value, str) or not value.strip():
            return "http://localhost:8000"
        cleaned = value.strip().rstrip("/")
        if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
            _config_logger.warning("Invalid APP_BASE_URL provided; falling back to http://localhost:8000.")
            return "http://localhost:8000"
        return cleaned

    @field_validator(
        "EMAIL_VERIFICATION_TOKEN_EXPIRE_MINUTES",
        "PASSWORD_RESET_TOKEN_EXPIRE_MINUTES",
        mode="before",
    )
    @classmethod
    def _parse_token_expiry_minutes(cls, value: Any, info) -> int:
        """Safely parses token expiration minutes with secure positive fallbacks."""
        defaults = {
            "EMAIL_VERIFICATION_TOKEN_EXPIRE_MINUTES": 1440,
            "PASSWORD_RESET_TOKEN_EXPIRE_MINUTES": 30,
        }
        default_val = defaults.get(info.field_name, 30)
        if value is None or (isinstance(value, str) and not value.strip()):
            return default_val
        try:
            minutes = int(value)
            if minutes > 0:
                return minutes
        except (TypeError, ValueError):
            pass
        _config_logger.warning("Invalid %s value provided; falling back to %d.", info.field_name, default_val)
        return default_val

    @field_validator("AUTH_EMAIL_COOLDOWN_SECONDS", mode="before")
    @classmethod
    def _parse_auth_email_cooldown(cls, value: Any) -> int:
        """Safely parses cooldown seconds for verification resend / password reset requests."""
        if value is None or (isinstance(value, str) and not value.strip()):
            return 60
        try:
            seconds = int(value)
            if seconds >= 0:
                return seconds
        except (TypeError, ValueError):
            pass
        return 60

    @field_validator("SENTRY_DSN", "SENTRY_ENVIRONMENT", "SENTRY_RELEASE", mode="before")
    @classmethod
    def _parse_optional_sentry_strings(cls, value: Any) -> Optional[str]:
        """Normalizes optional Sentry string settings; blank strings become None."""
        if value is None:
            return None
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return str(value).strip() or None

    @field_validator("SENTRY_TRACES_SAMPLE_RATE", mode="before")
    @classmethod
    def _parse_sentry_traces_sample_rate(cls, value: Any) -> float:
        """Safely parses SENTRY_TRACES_SAMPLE_RATE clamped to [0.0, 1.0]."""
        if value is None or (isinstance(value, str) and not value.strip()):
            return 0.0
        try:
            rate = float(value)
            if 0.0 <= rate <= 1.0:
                return rate
        except (TypeError, ValueError):
            pass
        _config_logger.warning("Invalid SENTRY_TRACES_SAMPLE_RATE provided; falling back to 0.0.")
        return 0.0

    @field_validator("SMTP_PORT", mode="before")
    @classmethod
    def _parse_smtp_port(cls, value: Any) -> Optional[int]:
        """Safely parses SMTP_PORT without crashing startup on blank or malformed values."""
        if value is None or (isinstance(value, str) and not value.strip()):
            return 587
        try:
            port = int(value)
        except (TypeError, ValueError):
            _config_logger.warning(
                "Invalid SMTP_PORT value provided; outbound mail will be skipped until fixed."
            )
            return None
        if not (1 <= port <= 65535):
            _config_logger.warning(
                "SMTP_PORT out of valid range (1-65535); outbound mail will be skipped until fixed."
            )
            return None
        return port

    @field_validator("SMTP_TIMEOUT", mode="before")
    @classmethod
    def _parse_smtp_timeout(cls, value: Any) -> int:
        """Safely parses SMTP_TIMEOUT with fallback to 10 seconds."""
        if value is None or (isinstance(value, str) and not value.strip()):
            return 10
        try:
            timeout = int(value)
            if timeout > 0:
                return timeout
        except (TypeError, ValueError):
            pass
        _config_logger.warning("Invalid SMTP_TIMEOUT value provided; falling back to 10s.")
        return 10

    @field_validator("EMAIL_TEST_COOLDOWN_SECONDS", mode="before")
    @classmethod
    def _parse_email_test_cooldown(cls, value: Any) -> int:
        """Safely parses EMAIL_TEST_COOLDOWN_SECONDS with fallback to 10 seconds."""
        if value is None or (isinstance(value, str) and not value.strip()):
            return 10
        try:
            cooldown = int(value)
            if cooldown >= 0:
                return cooldown
        except (TypeError, ValueError):
            pass
        return 10

    @field_validator("MAIL_ENABLED", "SMTP_USE_TLS", "SMTP_USE_SSL", mode="before")
    @classmethod
    def _parse_smtp_bools(cls, value: Any, info) -> bool:
        """Safely parses SMTP boolean flags without crashing startup on blank/invalid values."""
        defaults = {
            "MAIL_ENABLED": True,
            "SMTP_USE_TLS": True,
            "SMTP_USE_SSL": False,
        }
        default_val = defaults.get(info.field_name, False)
        if value is None:
            return default_val
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            norm = value.strip().lower()
            if not norm:
                return default_val
            if norm in ("1", "true", "yes", "on"):
                return True
            if norm in ("0", "false", "no", "off"):
                return False
        _config_logger.warning(
            "Invalid boolean value for %s; falling back to %s.",
            info.field_name,
            default_val,
        )
        return default_val

    @property
    def is_production(self) -> bool:
        """Returns True if the application environment is configured as production."""
        return (self.APP_ENV or "").lower().strip() in ("production", "prod")

    @property
    def is_testing(self) -> bool:
        """Returns True when running in an automated test environment."""
        return (
            (self.APP_ENV or "").lower().strip() == "test"
            or os.environ.get("TESTING", "").lower() in ("true", "1")
            or "unittest" in sys.modules
        )

    @property
    def is_mail_configured(self) -> bool:
        """Returns True if outbound mailing is enabled and required SMTP settings are valid."""
        return bool(
            self.MAIL_ENABLED
            and (self.SMTP_HOST or "").strip()
            and self.SMTP_PORT is not None
            and 1 <= self.SMTP_PORT <= 65535
            and (self.SMTP_FROM_EMAIL or "").strip()
        )

    @property
    def session_cookie_secure(self) -> bool:
        """Returns True if session cookies must strictly be sent over HTTPS.

        Defaults to True in production environments, and False in development/test
        unless explicitly overridden by the SESSION_COOKIE_SECURE environment variable.
        """
        if self.SESSION_COOKIE_SECURE is not None:
            return self.SESSION_COOKIE_SECURE
        return self.is_production

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Enforces security requirements in production.

        In production:
        - SECRET_KEY must be explicitly set from an environment variable.
        - Must not use any hardcoded, development, or predictable fallback values.
        - Must be at least 32 characters in length for cryptographic strength.
        """
        if self.is_production:
            insecure_fallbacks = {
                "alumni-tracking-system-dev-secret-key-change-in-production-2026",
                "alumni-tracking-system-super-secret-key-2026",
                "secret",
                "changeme",
                "password",
                "12345678",
                "",
            }
            key = (self.SECRET_KEY or "").strip()
            if not key or key in insecure_fallbacks:
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: In production, SECRET_KEY must be set "
                    "via an environment variable and cannot use a hardcoded or predictable fallback. "
                    "Set SECRET_KEY=<strong_random_secret_at_least_32_characters>."
                )
            if len(key) < 32:
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: In production, SECRET_KEY must be at least "
                    f"32 characters long for cryptographic security (got {len(key)} characters)."
                )
        return self

    def get_database_url(self) -> str:
        """Returns the configured database URL or generates one from Postgres params."""
        if self.DATABASE_URL:
            return self.DATABASE_URL
        if self.is_testing:
            return "sqlite:///:memory:"
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
