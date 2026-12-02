"""User ORM model with role-based access control and retention cascade."""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserRole(str, enum.Enum):
    """Supported authorization roles for Module 01."""

    USER = "USER"
    ADMIN = "ADMIN"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Registered user account."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role_enum"),
        nullable=False,
        default=UserRole.USER,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    preferred_language: Mapped[str] = mapped_column(String(32), nullable=False, default="auto")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    refresh_sessions = relationship(
        "RefreshSession", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    password_resets = relationship(
        "PasswordReset", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    email_verifications = relationship(
        "EmailVerification", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    message_scans = relationship(
        "MessageScan", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    feedback_entries = relationship(
        "MessageFeedback", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    before_you_act_assessments = relationship(
        "BeforeYouActAssessment",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    url_scans = relationship(
        "URLScan", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    security_incidents = relationship(
        "SecurityIncident", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
