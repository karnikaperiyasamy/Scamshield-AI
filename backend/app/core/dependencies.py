"""FastAPI dependencies for authentication, optional authentication, RBAC, and CSRF."""

import uuid

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_access_token, verify_csrf_tokens
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.utils.exceptions import AuthenticationError, AuthorizationError

bearer_scheme = HTTPBearer(auto_error=False)


def get_client_ip(request: Request) -> str:
    """Extract client IP safely for rate limiting and session audit fields."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Return authenticated User if valid Bearer JWT is supplied; otherwise None."""
    if credentials is None or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(str(payload["sub"]))
    except (InvalidTokenError, ValueError, KeyError) as exc:
        raise AuthenticationError("Invalid or expired access token") from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("Account not found or inactive")
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Require an authenticated active User via Bearer JWT."""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Authentication required")
    user = get_optional_current_user(credentials=credentials, db=db)
    if user is None:
        raise AuthenticationError("Authentication required")
    return user


def require_verified_user(current_user: User = Depends(get_current_user)) -> User:
    """Require the authenticated user's email address to be verified."""
    if not current_user.is_email_verified:
        raise AuthorizationError("Email verification is required to access this feature.")
    return current_user


def require_role(*allowed_roles: UserRole):
    """Role-based access control dependency factory."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise AuthorizationError("You do not have permission to perform this action.")
        return current_user

    return _checker


def verify_csrf_double_submit(
    request: Request,
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> None:
    """Enforce double-submit CSRF verification for cookie-authenticated state-changing endpoints."""
    settings = get_settings()
    csrf_cookie = request.cookies.get(settings.CSRF_COOKIE_NAME)
    if not verify_csrf_tokens(csrf_cookie, x_csrf_token):
        raise AuthorizationError("CSRF validation failed.")
