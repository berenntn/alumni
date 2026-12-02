"""SQLAlchemy models for single-use, expiring email verification and password reset tokens.

Security guarantees:
- Only the SHA-256 hex digest (`token_hash`) is persisted; raw tokens are never stored.
- Separate tables guarantee domain isolation between verification and password reset flows.
- `used_at` enforces strict single-use consumption; `expires_at` enforces expiration.
"""

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class EmailVerificationTokenDB(Base):
    """Single-use expiring token for verifying a user's email address."""

    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash = Column(String(64), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime, nullable=False, index=True)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    user = relationship("UserDB", back_populates="email_verification_tokens")


class PasswordResetTokenDB(Base):
    """Single-use expiring token for resetting a user's password."""

    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash = Column(String(64), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime, nullable=False, index=True)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    user = relationship("UserDB", back_populates="password_reset_tokens")
