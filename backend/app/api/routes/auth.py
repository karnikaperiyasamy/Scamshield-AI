"""Authentication API routes (/api/v1/auth/*)."""

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import (
    get_client_ip,
    get_current_user,
    get_optional_current_user,
    require_role,
    verify_csrf_double_submit,
)
from app.models.user import User, UserRole
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    VerifyEmailRequest,
)
from app.schemas.user import UserProfileResponse
from app.services.authentication_service import AuthenticationService, SessionCookiesBundle

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookies(response: Response, cookies: SessionCookiesBundle) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=cookies.raw_refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=cookies.max_age_seconds,
        path=f"{settings.API_V1_PREFIX}/auth",
    )
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=cookies.csrf_token,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=cookies.max_age_seconds,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path=f"{settings.API_V1_PREFIX}/auth",
    )
    response.delete_cookie(
        key=settings.CSRF_COOKIE_NAME,
        path="/",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    service = AuthenticationService(db)
    auth_resp, cookies = service.register(
        payload=payload,
        client_ip=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    _set_auth_cookies(response, cookies)
    return auth_resp


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    service = AuthenticationService(db)
    auth_resp, cookies = service.login(
        payload=payload,
        client_ip=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    _set_auth_cookies(response, cookies)
    return auth_resp


@router.post("/refresh", response_model=AuthResponse)
def refresh_tokens(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(verify_csrf_double_submit),
) -> AuthResponse:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    service = AuthenticationService(db)
    try:
        auth_resp, cookies = service.refresh(
            raw_refresh_token=raw_refresh,
            client_ip=get_client_ip(request),
            user_agent=request.headers.get("User-Agent"),
        )
    except Exception:
        _clear_auth_cookies(response)
        raise
    _set_auth_cookies(response, cookies)
    return auth_resp


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(verify_csrf_double_submit),
) -> MessageResponse:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    result = AuthenticationService(db).logout(raw_refresh)
    _clear_auth_cookies(response)
    return result


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserProfileResponse:
    return UserProfileResponse.model_validate(current_user)


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    return AuthenticationService(db).forgot_password(
        payload=payload,
        client_ip=get_client_ip(request),
    )


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> MessageResponse:
    result = AuthenticationService(db).reset_password(payload=payload)
    _clear_auth_cookies(response)
    return result


@router.post("/verify-email", response_model=MessageResponse)
def verify_email(
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    return AuthenticationService(db).verify_email(raw_token=payload.token)


@router.post("/resend-verification", response_model=MessageResponse)
def resend_verification(
    request: Request,
    payload: ResendVerificationRequest | None = None,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    return AuthenticationService(db).resend_verification(
        current_user=current_user,
        email=payload.email if payload else None,
        client_ip=get_client_ip(request),
    )


@router.get("/admin-check", response_model=MessageResponse)
def admin_rbac_foundation_check(
    admin_user: User = Depends(require_role(UserRole.ADMIN)),
) -> MessageResponse:
    """Minimal RBAC authorization foundation endpoint for ADMIN role verification."""
    return MessageResponse(message=f"Admin authorization verified for {admin_user.email}.")
