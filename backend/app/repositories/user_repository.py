"""Database repository for user, session, email verification, and password reset records."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.email_verification import EmailVerification
from app.models.password_reset import PasswordReset
from app.models.refresh_session import RefreshSession
from app.models.user import User, UserRole


class UserRepository:
    """Encapsulates persistence operations for accounts and authentication tokens."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, normalized_email: str) -> User | None:
        stmt = select(User).where(User.email == normalized_email)
        return self.db.execute(stmt).scalar_one_or_none()

    def create_user(
        self,
        full_name: str,
        normalized_email: str,
        hashed_password: str,
        role: UserRole = UserRole.USER,
    ) -> User:
        user = User(
            full_name=full_name,
            email=normalized_email,
            hashed_password=hashed_password,
            role=role,
            is_active=True,
            is_email_verified=False,
        )
        self.db.add(user)
        self.db.flush()
        return user

    def create_refresh_session(
        self,
        user_id: uuid.UUID,
        hashed_refresh_token: str,
        expires_at: datetime,
        family_id: uuid.UUID | None = None,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> RefreshSession:
        session = RefreshSession(
            user_id=user_id,
            hashed_refresh_token=hashed_refresh_token,
            family_id=family_id or uuid.uuid4(),
            user_agent=user_agent[:255] if user_agent else None,
            ip_address=ip_address[:64] if ip_address else None,
            expires_at=expires_at,
        )
        self.db.add(session)
        self.db.flush()
        return session

    def get_refresh_session_by_hash(self, hashed_refresh_token: str) -> RefreshSession | None:
        stmt = select(RefreshSession).where(
            RefreshSession.hashed_refresh_token == hashed_refresh_token
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def revoke_refresh_session(self, session: RefreshSession) -> None:
        if session.revoked_at is None:
            session.revoked_at = datetime.now(timezone.utc)
            self.db.add(session)

    def revoke_session_family(self, family_id: uuid.UUID) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(RefreshSession)
            .where(RefreshSession.family_id == family_id, RefreshSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        self.db.execute(stmt)

    def revoke_all_user_sessions(self, user_id: uuid.UUID) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(RefreshSession)
            .where(RefreshSession.user_id == user_id, RefreshSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        self.db.execute(stmt)

    def invalidate_unused_email_verifications(self, user_id: uuid.UUID) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(EmailVerification)
            .where(EmailVerification.user_id == user_id, EmailVerification.used_at.is_(None))
            .values(used_at=now)
        )
        self.db.execute(stmt)

    def create_email_verification(
        self, user_id: uuid.UUID, hashed_token: str, expires_at: datetime
    ) -> EmailVerification:
        record = EmailVerification(
            user_id=user_id,
            hashed_token=hashed_token,
            expires_at=expires_at,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_email_verification_by_hash(self, hashed_token: str) -> EmailVerification | None:
        stmt = select(EmailVerification).where(EmailVerification.hashed_token == hashed_token)
        return self.db.execute(stmt).scalar_one_or_none()

    def invalidate_unused_password_resets(self, user_id: uuid.UUID) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(PasswordReset)
            .where(PasswordReset.user_id == user_id, PasswordReset.used_at.is_(None))
            .values(used_at=now)
        )
        self.db.execute(stmt)

    def create_password_reset(
        self, user_id: uuid.UUID, hashed_token: str, expires_at: datetime
    ) -> PasswordReset:
        record = PasswordReset(
            user_id=user_id,
            hashed_token=hashed_token,
            expires_at=expires_at,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_password_reset_by_hash(self, hashed_token: str) -> PasswordReset | None:
        stmt = select(PasswordReset).where(PasswordReset.hashed_token == hashed_token)
        return self.db.execute(stmt).scalar_one_or_none()

    def delete_user(self, user: User) -> None:
        self.db.delete(user)
        self.db.flush()
