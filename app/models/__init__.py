from app.models.application import ApplicationDB
"""Database models package.

Contains SQLAlchemy ORM models representing the database tables.
In subsequent stages, Alumni, Department, Education, and Career models will be registered here.
"""

from app.core.database import Base
from app.models.announcement import Announcement, AnnouncementDB
from app.models.auth_token import EmailVerificationTokenDB, PasswordResetTokenDB
from app.models.user import User
from app.models.user_db import UserDB
from app.models.job_posting import JobPosting, JobPostingDB

__all__ = [
    "ApplicationDB",
    "Announcement",
    "AnnouncementDB",
    "Base",
    "EmailVerificationTokenDB",
    "PasswordResetTokenDB",
    "User",
    "JobPosting",
    "JobPostingDB",
    "UserDB",
]
