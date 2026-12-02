"""Password reset service managing single-use expiring reset tokens.

Security guarantees:
- Generates 256-bit cryptographically random tokens (`secrets.token_urlsafe(32)`).
- Stores ONLY SHA-256 hex digests in PostgreSQL; raw tokens and passwords are never logged.
- Never emails passwords; only sends a single-use expiring reset link.
- Returns generic responses on forgot-password requests to prevent account enumeration.
- Invalidates the token (and any sibling unused tokens) immediately upon successful reset.
- Revokes all active user sessions upon password reset.
"""

from datetime import datetime, timedelta
import logging
import secrets
from typing import Any, Dict, Optional
import urllib.parse

from pydantic import ValidationError
from sqlalchemy import func

from app.core.config import settings
from app.core.database import get_db_session
from app.core.rate_limiter import SlidingWindowRateLimiter
from app.core.security import hash_password
from app.models.auth_token import PasswordResetTokenDB
from app.models.user_db import UserDB
from app.schemas.password_reset_schemas import ForgotPasswordRequest, ResetPasswordRequest
from app.services.email_service import EmailService
from app.services.email_verification_service import hash_auth_token
from app.services.session_service import SessionService

logger = logging.getLogger("app.services.password_reset")

GENERIC_FORGOT_PASSWORD_MESSAGE = (
    "Eğer bu e-posta adresi sistemimizde kayıtlıysa, şifre sıfırlama bağlantısı "
    "e-posta adresinize gönderilmiştir. Lütfen gelen kutunuzu kontrol ediniz."
)


class PasswordResetService:
    """Service for requesting, validating, and consuming single-use password reset tokens."""

    @classmethod
    def create_reset_token(
        cls,
        user_id: int,
        expires_minutes: Optional[int] = None,
    ) -> str:
        """Creates a new single-use expiring password reset token for `user_id`.

        Invalidates any prior unused password reset tokens for the same user.
        Returns the raw URL-safe token (caller must never log it).
        """
        minutes = expires_minutes or settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES
        raw_token = secrets.token_urlsafe(32)
        token_hash = hash_auth_token(raw_token)
        now = datetime.utcnow()
        expires_at = now + timedelta(minutes=minutes)

        with get_db_session() as db:
            (
                db.query(PasswordResetTokenDB)
                .filter(
                    PasswordResetTokenDB.user_id == user_id,
                    PasswordResetTokenDB.used_at.is_(None),
                )
                .update({"used_at": now}, synchronize_session=False)
            )
            db.add(
                PasswordResetTokenDB(
                    user_id=user_id,
                    token_hash=token_hash,
                    expires_at=expires_at,
                    created_at=now,
                )
            )

        return raw_token

    @staticmethod
    def build_reset_url(
        raw_token: str,
        base_url: Optional[str] = None,
    ) -> str:
        """Builds an absolute password reset URL using trusted APP_BASE_URL."""
        resolved_base = (base_url or settings.APP_BASE_URL).strip().rstrip("/")
        encoded_token = urllib.parse.quote(raw_token, safe="")
        return f"{resolved_base}/reset-password?token={encoded_token}"

    @classmethod
    def request_password_reset(
        cls,
        email: str,
        base_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Initiates a password reset flow with strict anti-enumeration behavior."""
        try:
            validated = ForgotPasswordRequest(email=email)
        except ValidationError as e:
            first_err = e.errors()[0]
            msg = first_err.get("msg", "Lütfen geçerli bir e-posta adresi giriniz.")
            if "Value error, " in msg:
                msg = msg.replace("Value error, ", "")
            raise ValueError(msg) from e

        normalized_email = validated.email
        user_dict: Optional[Dict[str, Any]] = None

        with get_db_session() as db:
            user = (
                db.query(UserDB)
                .filter(func.lower(UserDB.email) == normalized_email)
                .first()
            )
            if user is not None:
                user_dict = {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                }

        if user_dict is not None:
            try:
                raw_token = cls.create_reset_token(user_dict["id"])
                reset_url = cls.build_reset_url(raw_token, base_url=base_url)
                EmailService.send_password_reset_email(
                    user=user_dict,
                    reset_url=reset_url,
                    expires_minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES,
                )
                logger.info("Password reset link issued for user ID %s.", user_dict["id"])
            except Exception as exc:
                logger.error(
                    "Unexpected error issuing password reset email for user ID %s: %s",
                    user_dict["id"],
                    exc.__class__.__name__,
                )

        # Always return identical generic message to prevent account enumeration
        return {
            "status": "success",
            "message": GENERIC_FORGOT_PASSWORD_MESSAGE,
        }

    @classmethod
    def validate_reset_token(cls, raw_token: Optional[str]) -> bool:
        """Checks whether a password reset token is valid, unused, and unexpired."""
        cleaned = (raw_token or "").strip()
        if not cleaned or len(cleaned) < 16:
            return False

        token_hash = hash_auth_token(cleaned)
        now = datetime.utcnow()

        with get_db_session() as db:
            token_row = (
                db.query(PasswordResetTokenDB)
                .filter(PasswordResetTokenDB.token_hash == token_hash)
                .first()
            )
            if token_row is None or token_row.used_at is not None or token_row.expires_at < now:
                return False
            return db.get(UserDB, token_row.user_id) is not None

    @classmethod
    def reset_password(
        cls,
        raw_token: str,
        new_password: str,
        confirm_password: str,
    ) -> Dict[str, Any]:
        """Validates password policy & single-use reset token, updates password, and revokes sessions."""
        try:
            validated = ResetPasswordRequest(
                token=raw_token or "",
                new_password=new_password or "",
                confirm_password=confirm_password or "",
            )
        except ValidationError as e:
            first_err = e.errors()[0]
            loc = first_err.get("loc", ())
            field_name = loc[-1] if loc else ""
            msg = first_err.get("msg", "Geçersiz şifre sıfırlama verisi.")
            if field_name in ("new_password", "confirm_password") and "at least 8" in msg:
                msg = "Yeni şifre en az 8 karakter olmalıdır."
            elif field_name == "token" and "at least 16" in msg:
                msg = "Şifre sıfırlama bağlantısı geçersiz veya eksik."
            elif "Value error, " in msg:
                msg = msg.replace("Value error, ", "")
            raise ValueError(msg) from e

        token_hash = hash_auth_token(validated.token)
        now = datetime.utcnow()

        with get_db_session() as db:
            token_row = (
                db.query(PasswordResetTokenDB)
                .filter(PasswordResetTokenDB.token_hash == token_hash)
                .first()
            )
            if token_row is None:
                raise ValueError("Şifre sıfırlama bağlantısı geçersiz veya süresi dolmuş.")

            if token_row.used_at is not None:
                raise ValueError("Bu şifre sıfırlama bağlantısı daha önce kullanılmış.")

            if token_row.expires_at < now:
                token_row.used_at = now
                raise ValueError("Şifre sıfırlama bağlantısının süresi dolmuş. Lütfen yeni bir talep oluşturunuz.")

            user = db.get(UserDB, token_row.user_id)
            if user is None:
                token_row.used_at = now
                raise ValueError("Şifre sıfırlama bağlantısı geçersiz.")

            # Update password hash & consume token strictly once
            user.hashed_password = hash_password(validated.new_password)
            token_row.used_at = now

            # Invalidate any remaining unused reset tokens for this user
            (
                db.query(PasswordResetTokenDB)
                .filter(
                    PasswordResetTokenDB.user_id == user.id,
                    PasswordResetTokenDB.used_at.is_(None),
                )
                .update({"used_at": now}, synchronize_session=False)
            )
            user_id = user.id

        # Revoke all existing active sessions for this user
        revoked_count = SessionService.delete_sessions_for_user(user_id)
        logger.info(
            "Password reset completed for user ID %s (revoked %d active sessions).",
            user_id,
            revoked_count,
        )

        return {
            "status": "success",
            "message": "Şifreniz başarıyla güncellendi. Yeni şifrenizle giriş yapabilirsiniz.",
        }


password_reset_rate_limiter = SlidingWindowRateLimiter(
    cooldown_seconds=30,
    max_per_window=5,
    window_seconds=900,
)

__all__ = [
    "GENERIC_FORGOT_PASSWORD_MESSAGE",
    "PasswordResetService",
    "password_reset_rate_limiter",
]
