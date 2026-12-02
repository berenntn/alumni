"""SQLAlchemy model for alumni users."""

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String, text
from sqlalchemy.orm import relationship

from app.core.database import Base


class UserDB(Base):
    """Database model representing an alumni user."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    department = Column(String(255), nullable=False)
    graduation_year = Column(Integer, nullable=False)
    hashed_password = Column(String(255), nullable=True)
    role = Column(String(50), nullable=False, default="alumnus")
    is_verified = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    announcements = relationship(
        "AnnouncementDB",
        back_populates="author",
    )
    email_verification_tokens = relationship(
        "EmailVerificationTokenDB",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    password_reset_tokens = relationship(
        "PasswordResetTokenDB",
        back_populates="user",
        cascade="all, delete-orphan",
    )
