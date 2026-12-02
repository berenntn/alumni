"""Email verification service managing single-use expiring verification tokens.

Security guarantees:
- 256-bit cryptographically random tokens (`secrets.token_urlsafe(32)`).
- Only SHA-256 hashes are stored in PostgreSQL; raw tokens are never stored or logged.
- Strict single-use consumption (`used_at`) and expiration (`expires_at`).
- Issuing a new token invalidates prior unused verification tokens for the same user.
- Resend flow returns generic responses to prevent account enumeration.
"""

from datetime import datetime, timedelta
import hashlib
import logging
import secrets
from typing import Any, Dict, Optional
import urllib.parse

from sqlalchemy import func

from app.core.config import settings
from app.core.database import get_db_session
from app.core.rate_limiter import SlidingWindowRateLimiter
from app.models.auth_token import EmailVerificationTokenDB
from app.models.user_db import UserDB
from app.services.email_service import EmailResult, EmailService

logger = logging.getLogger("app.services.email_verification")

GENERIC_RESEND_MESSAGE = (
    "Eğer bu e-posta adresi doğrulanmamış bir hesapla eşleşiyorsa, "
    "yeni bir doğrulama bağlantısı gönderilmiştir. Lütfen gelen kutunuzu kontrol ediniz."
)


def hash_auth_token(raw_token: str) -> str:
    """Computes the SHA-256 hex digest of a raw verification/reset token."""
    return hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()


class EmailVerificationService:
    """Service for creating, sending, resending, and verifying email verification tokens."""

    @classmethod
    def create_verification_token(
        cls,
        user_id: int,
        expires_minutes: Optional[int] = None,
    ) -> str:
        """Creates a new single-use expiring verification token for `user_id`.

        Invalidates any prior unused verification tokens for the same user.
        Returns the raw URL-safe token (caller must never log it).
        """
        minutes = expires_minutes or settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_MINUTES
        raw_token = secrets.token_urlsafe(32)
        token_hash = hash_auth_token(raw_token)
        now = datetime.utcnow()
        expires_at = now + timedelta(minutes=minutes)

        with get_db_session() as db:
            # Invalidate prior unused verification tokens for this user
            (
                db.query(EmailVerificationTokenDB)
                .filter(
                    EmailVerificationTokenDB.user_id == user_id,
                    EmailVerificationTokenDB.used_at.is_(None),
                )
                .update({"used_at": now}, synchronize_session=False)
            )
            db.add(
                EmailVerificationTokenDB(
                    user_id=user_id,
                    token_hash=token_hash,
                    expires_at=expires_at,
                    created_at=now,
                )
            )

        return raw_token

    @staticmethod
    def build_verification_url(
        raw_token: str,
        base_url: Optional[str] = None,
    ) -> str:
        """Builds an absolute email verification link using trusted APP_BASE_URL."""
        resolved_base = (base_url or settings.APP_BASE_URL).strip().rstrip("/")
        encoded_token = urllib.parse.quote(raw_token, safe="")
        return f"{resolved_base}/verify-email?token={encoded_token}"

    @classmethod
    def send_verification_for_user(
        cls,
        user: Dict[str, Any],
        base_url: Optional[str] = None,
    ) -> EmailResult:
        """Generates a fresh verification token and dispatches the verification email."""
        user_id = user.get("id") or user.get("user_id")
        if not user_id:
            raise ValueError("Kullanıcı kimliği eksik.")

        raw_token = cls.create_verification_token(int(user_id))
        verification_url = cls.build_verification_url(raw_token, base_url=base_url)
        return EmailService.send_verification_email(
            user=user,
            verification_url=verification_url,
            expires_minutes=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_MINUTES,
        )

    @classmethod
    def verify_email_token(cls, raw_token: Optional[str]) -> Dict[str, Any]:
        """Validates and consumes a single-use email verification token.

        Returns:
            Safe user dictionary with `is_verified=True`.

        Raises:
            ValueError: If token is missing, malformed, already used, or expired.
        """
        cleaned = (raw_token or "").strip()
        if not cleaned or len(cleaned) < 16:
            raise ValueError("Doğrulama bağlantısı geçersiz veya eksik.")

        token_hash = hash_auth_token(cleaned)
        now = datetime.utcnow()

        with get_db_session() as db:
            token_row = (
                db.query(EmailVerificationTokenDB)
                .filter(EmailVerificationTokenDB.token_hash == token_hash)
                .first()
            )
            if token_row is None:
                raise ValueError("Doğrulama bağlantısı geçersiz veya süresi dolmuş.")

            if token_row.used_at is not None:
                raise ValueError("Bu doğrulama bağlantısı daha önce kullanılmış.")

            if token_row.expires_at < now:
                token_row.used_at = now
                raise ValueError("Doğrulama bağlantısının süresi dolmuş. Lütfen yeni bir bağlantı talep ediniz.")

            user = db.get(UserDB, token_row.user_id)
            if user is None:
                token_row.used_at = now
                raise ValueError("Doğrulama bağlantısı geçersiz.")

            # Mark token consumed and invalidate any other unused verification tokens
            token_row.used_at = now
            (
                db.query(EmailVerificationTokenDB)
                .filter(
                    EmailVerificationTokenDB.user_id == user.id,
                    EmailVerificationTokenDB.used_at.is_(None),
                )
                .update({"used_at": now}, synchronize_session=False)
            )

            was_already_verified = bool(user.is_verified)
            user.is_verified = True
            if user.verified_at is None:
                user.verified_at = now
            db.flush()

            user_dict = {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "department": user.department,
                "graduation_year": user.graduation_year,
                "role": user.role or "alumnus",
                "is_verified": True,
            }

        logger.info("Email address verified successfully for user ID %s.", user_dict["id"])

        # Send welcome email once upon initial verification (non-blocking / graceful on error)
        if not was_already_verified:
            try:
                login_url = f"{settings.APP_BASE_URL.rstrip('/')}/login"
                EmailService.send_welcome_email(user_dict, login_url=login_url)
            except Exception as exc:
                logger.error(
                    "Unexpected error sending post-verification welcome email for user ID %s: %s",
                    user_dict["id"],
                    exc.__class__.__name__,
                )

        return user_dict

    @classmethod
    def resend_verification_email(
        cls,
        email: str,
        base_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Re-sends a verification email if an unverified account exists for `email`.

        Always returns a generic message to prevent account enumeration.
        """
        cleaned_email = (email or "").strip().lower()
        if not EmailService.validate_recipient_email(cleaned_email):
            raise ValueError("Lütfen geçerli bir e-posta adresi giriniz.")

        user_dict: Optional[Dict[str, Any]] = None
        with get_db_session() as db:
            user = (
                db.query(UserDB)
                .filter(func.lower(UserDB.email) == cleaned_email)
                .first()
            )
            if user is not None and not user.is_verified:
                user_dict = {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "department": user.department,
                    "graduation_year": user.graduation_year,
                    "role": user.role or "alumnus",
                }

        if user_dict is not None:
            try:
                cls.send_verification_for_user(user_dict, base_url=base_url)
            except Exception as exc:
                logger.error(
                    "Unexpected error while resending verification email for user ID %s: %s",
                    user_dict["id"],
                    exc.__class__.__name__,
                )

        return {
            "status": "success",
            "message": GENERIC_RESEND_MESSAGE,
        }


resend_verification_rate_limiter = SlidingWindowRateLimiter(
    cooldown_seconds=30,
    max_per_window=5,
    window_seconds=900,
)

__all__ = [
    "EmailVerificationService",
    "GENERIC_RESEND_MESSAGE",
    "hash_auth_token",
    "resend_verification_rate_limiter",
]
