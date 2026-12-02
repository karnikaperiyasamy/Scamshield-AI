"""Business logic for registration, login, session rotation, email verification, and password reset."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import logging
import secrets

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.core.security import (
    create_access_token,
    generate_csrf_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    password_needs_rehash,
    verify_password,
)
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AuthResponse,
    EmailDeliveryStatus,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.schemas.user import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    UpdateProfileRequest,
    UserProfileResponse,
)
from app.services.email_service import EmailDeliveryResult, email_service
from app.utils.exceptions import (
    AppError,
    AuthenticationError,
    ConflictError,
    RateLimitError,
)
from app.utils.validators import normalize_email

logger = logging.getLogger("scamshield")


@dataclass
class SessionCookiesBundle:
    raw_refresh_token: str
    csrf_token: str
    max_age_seconds: int


class AuthenticationService:
    """Coordinates authentication workflows, token rotation, and account lifecycle."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)
        self.settings = get_settings()

    def register(
        self, payload: RegisterRequest, client_ip: str, user_agent: str | None
    ) -> tuple[AuthResponse, SessionCookiesBundle]:
        normalized_email = normalize_email(payload.email)
        existing = self.repo.get_by_email(normalized_email)
        if existing is not None:
            raise ConflictError("An account with this email address already exists.")

        password_hash = hash_password(payload.password)
        user = self.repo.create_user(
            full_name=payload.full_name,
            normalized_email=normalized_email,
            hashed_password=password_hash,
            role=UserRole.USER,
        )

        delivery_result = self._issue_email_verification(user)
        auth_resp, cookies = self._issue_session_tokens(
            user=user,
            remember_me=False,
            client_ip=client_ip,
            user_agent=user_agent,
            delivery_result=delivery_result,
        )
        self.db.commit()
        logger.info("Registered new user account id=%s", user.id)
        return auth_resp, cookies

    def login(
        self, payload: LoginRequest, client_ip: str, user_agent: str | None
    ) -> tuple[AuthResponse, SessionCookiesBundle]:
        normalized_email = normalize_email(payload.email)
        ip_key = f"login:ip:{client_ip}"
        acct_key = f"login:acct:{normalized_email}"

        allowed_ip, retry_ip = rate_limiter.check_and_consume(
            ip_key, self.settings.AUTH_LOGIN_RATE_LIMIT_PER_MINUTE, 60
        )
        if not allowed_ip:
            raise RateLimitError(
                "Too many login attempts. Please wait before trying again.",
                retry_after=retry_ip,
            )

        allowed_acct, retry_acct = rate_limiter.check_and_consume(
            acct_key, self.settings.AUTH_LOGIN_RATE_LIMIT_PER_MINUTE, 60
        )
        if not allowed_acct:
            raise RateLimitError(
                "Too many login attempts for this account. Please try again shortly.",
                retry_after=retry_acct,
            )

        user = self.repo.get_by_email(normalized_email)
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise AuthenticationError("Invalid email or password.")

        if not user.is_active:
            raise AuthenticationError("Account is disabled.")

        if password_needs_rehash(user.hashed_password):
            user.hashed_password = hash_password(payload.password)
            self.db.add(user)

        auth_resp, cookies = self._issue_session_tokens(
            user=user,
            remember_me=payload.remember_me,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        self.db.commit()
        logger.info("User login succeeded id=%s", user.id)
        return auth_resp, cookies

    def refresh(
        self, raw_refresh_token: str | None, client_ip: str, user_agent: str | None
    ) -> tuple[AuthResponse, SessionCookiesBundle]:
        if not raw_refresh_token:
            raise AuthenticationError("Missing refresh session.")

        hashed = hash_token(raw_refresh_token)
        session = self.repo.get_refresh_session_by_hash(hashed)
        if session is None:
            raise AuthenticationError("Invalid refresh session.")

        now = datetime.now(timezone.utc)
        if session.revoked_at is not None:
            # Refresh token reuse detected -> revoke entire token family
            self.repo.revoke_session_family(session.family_id)
            self.db.commit()
            logger.warning(
                "Refresh token reuse detected; revoked session family=%s", session.family_id
            )
            raise AuthenticationError("Session has been revoked. Please log in again.")

        if session.expires_at <= now:
            self.repo.revoke_refresh_session(session)
            self.db.commit()
            raise AuthenticationError("Refresh session expired. Please log in again.")

        user = self.repo.get_by_id(session.user_id)
        if user is None or not user.is_active:
            self.repo.revoke_refresh_session(session)
            self.db.commit()
            raise AuthenticationError("Account unavailable.")

        # Rotate session: revoke old, issue new in same family
        self.repo.revoke_refresh_session(session)
        remaining_days = max(1, (session.expires_at - now).days or 1)
        remember_me = remaining_days > self.settings.REFRESH_TOKEN_EXPIRE_DAYS

        auth_resp, cookies = self._issue_session_tokens(
            user=user,
            remember_me=remember_me,
            client_ip=client_ip,
            user_agent=user_agent,
            family_id=session.family_id,
        )
        self.db.commit()
        return auth_resp, cookies

    def logout(self, raw_refresh_token: str | None) -> MessageResponse:
        if raw_refresh_token:
            hashed = hash_token(raw_refresh_token)
            session = self.repo.get_refresh_session_by_hash(hashed)
            if session is not None:
                self.repo.revoke_refresh_session(session)
                self.db.commit()
        return MessageResponse(message="Logged out successfully.")

    def forgot_password(
        self, payload: ForgotPasswordRequest, client_ip: str
    ) -> MessageResponse:
        normalized_email = normalize_email(payload.email)
        allowed, retry_after = rate_limiter.check_and_consume(
            f"forgot:{client_ip}", 5, 60
        )
        if not allowed:
            raise RateLimitError(
                "Too many password reset requests. Please try again later.",
                retry_after=retry_after,
            )

        user = self.repo.get_by_email(normalized_email)
        delivery_status: EmailDeliveryStatus | None = None
        if user is not None and user.is_active:
            self.repo.invalidate_unused_password_resets(user.id)
            raw_token = generate_opaque_token()
            expires_at = datetime.now(timezone.utc) + timedelta(
                minutes=self.settings.PASSWORD_RESET_EXPIRE_MINUTES
            )
            self.repo.create_password_reset(
                user_id=user.id,
                hashed_token=hash_token(raw_token),
                expires_at=expires_at,
            )
            delivery = email_service.send_password_reset_email(
                recipient=user.email,
                full_name=user.full_name,
                raw_token=raw_token,
            )
            delivery_status = EmailDeliveryStatus(
                delivered=delivery.delivered,
                mode=delivery.mode,
                detail=delivery.detail,
            )
            self.db.commit()

        # Neutral response regardless of whether account exists
        return MessageResponse(
            message="If an account with that email exists, password reset instructions have been prepared.",
            email_delivery=delivery_status,
        )

    def reset_password(self, payload: ResetPasswordRequest) -> MessageResponse:
        hashed = hash_token(payload.token)
        record = self.repo.get_password_reset_by_hash(hashed)
        now = datetime.now(timezone.utc)

        if record is None or record.used_at is not None or record.expires_at <= now:
            raise AppError("Invalid or expired password reset token.", status_code=400)

        user = self.repo.get_by_id(record.user_id)
        if user is None or not user.is_active:
            raise AppError("Account unavailable.", status_code=400)

        user.hashed_password = hash_password(payload.new_password)
        record.used_at = now
        self.db.add_all([user, record])
        # Revoke every active refresh session on password reset
        self.repo.revoke_all_user_sessions(user.id)
        self.db.commit()
        logger.info("Password reset completed and sessions revoked for user id=%s", user.id)
        try:
            email_service.send_security_alert_email(
                recipient=user.email,
                full_name=user.full_name,
                event_title="Password Reset Completed",
                detail="Your ScamShield AI password was reset and all previous login sessions were signed out.",
            )
        except Exception as exc:
            logger.warning("Security alert email failed after password reset: %s", type(exc).__name__)
        return MessageResponse(message="Password has been reset successfully. Please log in again.")

    def verify_email(self, raw_token: str) -> MessageResponse:
        cleaned = raw_token.strip()
        hashed = hash_token(cleaned)
        record = self.repo.get_email_verification_by_hash(hashed)
        if record is None and cleaned.isdigit():
            record = self.repo.get_email_verification_by_hash(hash_token(f"otp:{cleaned}"))
        now = datetime.now(timezone.utc)

        if record is None or record.used_at is not None or record.expires_at <= now:
            raise AppError("Invalid or expired verification token.", status_code=400)

        user = self.repo.get_by_id(record.user_id)
        if user is None:
            raise AppError("Account unavailable.", status_code=400)

        user.is_email_verified = True
        record.used_at = now
        self.repo.invalidate_unused_email_verifications(user.id)
        self.db.add_all([user, record])
        self.db.commit()
        logger.info("Email verified for user id=%s", user.id)
        return MessageResponse(message="Email address verified successfully.")

    def resend_verification(
        self,
        current_user: User | None,
        email: str | None,
        client_ip: str,
    ) -> MessageResponse:
        target_user: User | None = current_user
        if target_user is None and email:
            target_user = self.repo.get_by_email(normalize_email(email))

        rate_key = (
            f"resend_verify:user:{target_user.id}"
            if target_user is not None
            else f"resend_verify:ip:{client_ip}"
        )
        allowed, retry_after = rate_limiter.check_and_consume(
            rate_key, 1, self.settings.RESEND_VERIFICATION_COOLDOWN_SECONDS
        )
        if not allowed:
            raise RateLimitError(
                f"Please wait {retry_after} seconds before requesting another verification email.",
                retry_after=retry_after,
            )

        delivery_status: EmailDeliveryStatus | None = None
        if target_user is not None and not target_user.is_email_verified:
            delivery = self._issue_email_verification(target_user)
            delivery_status = EmailDeliveryStatus(
                delivered=delivery.delivered,
                mode=delivery.mode,
                detail=delivery.detail,
            )
            self.db.commit()

        return MessageResponse(
            message="If your account requires verification, a new verification link has been prepared.",
            email_delivery=delivery_status,
        )

    def update_profile(self, user: User, payload: UpdateProfileRequest) -> UserProfileResponse:
        user.full_name = payload.full_name
        user.preferred_language = payload.preferred_language
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return UserProfileResponse.model_validate(user)

    def change_password(self, user: User, payload: ChangePasswordRequest) -> MessageResponse:
        if not verify_password(payload.current_password, user.hashed_password):
            raise AuthenticationError("Current password is incorrect.")

        user.hashed_password = hash_password(payload.new_password)
        self.db.add(user)
        self.repo.revoke_all_user_sessions(user.id)
        self.db.commit()
        logger.info("Password changed and sessions revoked for user id=%s", user.id)
        try:
            email_service.send_security_alert_email(
                recipient=user.email,
                full_name=user.full_name,
                event_title="Password Changed",
                detail="Your account password was changed and active sessions across devices were revoked.",
            )
        except Exception as exc:
            logger.warning("Security alert email failed after password change: %s", type(exc).__name__)
        return MessageResponse(message="Password updated successfully. Please log in again.")

    def delete_account(self, user: User, payload: DeleteAccountRequest) -> MessageResponse:
        if not verify_password(payload.password, user.hashed_password):
            raise AuthenticationError("Password confirmation failed.")

        user_id = user.id
        target_email = user.email
        target_name = user.full_name
        self.repo.delete_user(user)
        self.db.commit()
        logger.info("Deleted user account and associated data id=%s", user_id)
        try:
            email_service.send_security_alert_email(
                recipient=target_email,
                full_name=target_name,
                event_title="Account Deleted",
                detail="Your ScamShield AI account and saved scan history have been permanently deleted.",
            )
        except Exception as exc:
            logger.warning("Account deletion notification email failed: %s", type(exc).__name__)
        return MessageResponse(
            message="Your account and associated personal scan history have been deleted."
        )

    def _issue_email_verification(self, user: User) -> EmailDeliveryResult:
        self.repo.invalidate_unused_email_verifications(user.id)
        raw_token = generate_opaque_token()
        otp_code = f"{secrets.randbelow(900000) + 100000}"
        expires_at = datetime.now(timezone.utc) + timedelta(
            hours=self.settings.EMAIL_VERIFICATION_EXPIRE_HOURS
        )
        self.repo.create_email_verification(
            user_id=user.id,
            hashed_token=hash_token(raw_token),
            expires_at=expires_at,
        )
        self.repo.create_email_verification(
            user_id=user.id,
            hashed_token=hash_token(f"otp:{otp_code}"),
            expires_at=expires_at,
        )
        return email_service.send_verification_email(
            recipient=user.email,
            full_name=user.full_name,
            raw_token=raw_token,
            otp_code=otp_code,
        )

    def _issue_session_tokens(
        self,
        user: User,
        remember_me: bool,
        client_ip: str,
        user_agent: str | None,
        family_id=None,
        delivery_result: EmailDeliveryResult | None = None,
    ) -> tuple[AuthResponse, SessionCookiesBundle]:
        days = (
            self.settings.REFRESH_TOKEN_REMEMBER_ME_DAYS
            if remember_me
            else self.settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
        raw_refresh = generate_opaque_token()
        expires_at = datetime.now(timezone.utc) + timedelta(days=days)
        self.repo.create_refresh_session(
            user_id=user.id,
            hashed_refresh_token=hash_token(raw_refresh),
            expires_at=expires_at,
            family_id=family_id,
            user_agent=user_agent,
            ip_address=client_ip,
        )

        access_token = create_access_token(
            user_id=user.id,
            role=user.role.value,
            is_email_verified=user.is_email_verified,
        )
        csrf_token = generate_csrf_token()

        delivery_schema = (
            EmailDeliveryStatus(
                delivered=delivery_result.delivered,
                mode=delivery_result.mode,
                detail=delivery_result.detail,
            )
            if delivery_result is not None
            else None
        )

        auth_resp = AuthResponse(
            access_token=access_token,
            expires_in=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            csrf_token=csrf_token,
            user=UserProfileResponse.model_validate(user),
            email_delivery=delivery_schema,
        )
        cookies = SessionCookiesBundle(
            raw_refresh_token=raw_refresh,
            csrf_token=csrf_token,
            max_age_seconds=days * 24 * 60 * 60,
        )
        return auth_resp, cookies
