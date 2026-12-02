"""Phase 4 & 5 authentication, RBAC, email verification, password reset, and account lifecycle tests."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.core.security import create_access_token, hash_token
from app.models.email_verification import EmailVerification
from app.models.password_reset import PasswordReset
from app.models.user import User, UserRole


def _extract_latest_dev_token(kind: str, recipient: str) -> str:
    outbox = Path("dev_outbox")
    safe_recipient = recipient.replace("@", "_at_").replace(".", "_")
    matches = sorted(outbox.glob(f"*_{kind}_{safe_recipient}.json"))
    assert matches, f"No dev_outbox file found for {kind} -> {recipient}"
    payload = json.loads(matches[-1].read_text(encoding="utf-8"))
    for line in payload["body"].splitlines():
        if "token=" in line:
            parsed = urlparse(line.strip())
            return parse_qs(parsed.query)["token"][0]
    raise AssertionError("Token URL not found in dev_outbox message body")


def _register_sample_user(client, email="alice@example.com", password="StrongPassword!123"):
    rate_limiter.reset()
    return client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice Security",
            "email": email,
            "password": password,
            "confirm_password": password,
            "accept_terms": True,
        },
    )


def test_register_login_refresh_logout_and_reuse_protection(client, db_session) -> None:
    reg_res = _register_sample_user(client)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["user"]["email"] == "alice@example.com"
    assert reg_data["user"]["role"] == "USER"
    assert reg_data["user"]["is_email_verified"] is False
    assert reg_data["email_delivery"]["mode"] == "dev_outbox"
    assert reg_data["email_delivery"]["delivered"] is False

    # Password is Argon2 hashed, never plaintext
    db_user = db_session.query(User).filter_by(email="alice@example.com").one()
    assert db_user.hashed_password.startswith("$argon2")
    assert "StrongPassword!123" not in db_user.hashed_password

    # Access /auth/me with access token
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {reg_data['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "alice@example.com"

    # Refresh token rotation requires CSRF header matching cookie
    csrf_missing = client.post("/api/v1/auth/refresh")
    assert csrf_missing.status_code == 403

    settings = get_settings()
    old_refresh_cookie = client.cookies.get(settings.REFRESH_COOKIE_NAME)
    refresh_res = client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": reg_data["csrf_token"]},
    )
    assert refresh_res.status_code == 200
    refreshed = refresh_res.json()
    assert refreshed["access_token"]

    # Presenting the rotated (revoked) refresh token triggers family revocation
    client.cookies.delete(settings.REFRESH_COOKIE_NAME)
    client.cookies.set(
        settings.REFRESH_COOKIE_NAME,
        old_refresh_cookie,
        domain="testserver.local",
        path=f"{settings.API_V1_PREFIX}/auth",
    )
    reuse_res = client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": refreshed["csrf_token"]},
    )
    assert reuse_res.status_code == 401

    # Fresh login works, then logout revokes session
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "StrongPassword!123", "remember_me": True},
    )
    assert login_res.status_code == 200
    login_data = login_res.json()
    pre_logout_refresh = client.cookies.get(
        settings.REFRESH_COOKIE_NAME,
        path=f"{settings.API_V1_PREFIX}/auth",
    )

    logout_res = client.post(
        "/api/v1/auth/logout",
        headers={"X-CSRF-Token": login_data["csrf_token"]},
    )
    assert logout_res.status_code == 200
    assert (
        client.cookies.get(
            settings.REFRESH_COOKIE_NAME,
            path=f"{settings.API_V1_PREFIX}/auth",
        )
        is None
    )

    # Replaying the revoked refresh cookie + CSRF token after logout is rejected (401)
    client.cookies.set(
        settings.REFRESH_COOKIE_NAME,
        pre_logout_refresh,
        domain="testserver.local",
        path=f"{settings.API_V1_PREFIX}/auth",
    )
    client.cookies.set(settings.CSRF_COOKIE_NAME, login_data["csrf_token"], domain="testserver.local", path="/")
    post_logout_refresh = client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": login_data["csrf_token"]},
    )
    assert post_logout_refresh.status_code == 401


def test_email_verification_and_resend_cooldown(client, db_session) -> None:
    reg_res = _register_sample_user(client, email="verify.me@example.com")
    assert reg_res.status_code == 201
    token = _extract_latest_dev_token("verification", "verify.me@example.com")

    verify_res = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verify_res.status_code == 200

    db_user = db_session.query(User).filter_by(email="verify.me@example.com").one()
    assert db_user.is_email_verified is True

    # Reusing verification token fails
    reuse_res = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert reuse_res.status_code == 400

    # Expired verification token fails
    expired_raw = "expired_verify_token_123456"
    db_session.add(
        EmailVerification(
            user_id=db_user.id,
            hashed_token=hash_token(expired_raw),
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        )
    )
    db_session.commit()
    exp_res = client.post("/api/v1/auth/verify-email", json={"token": expired_raw})
    assert exp_res.status_code == 400

    # Resend verification respects cooldown
    reg2 = _register_sample_user(client, email="cooldown@example.com")
    assert reg2.status_code == 201
    resend_1 = client.post(
        "/api/v1/auth/resend-verification",
        headers={"Authorization": f"Bearer {reg2.json()['access_token']}"},
    )
    assert resend_1.status_code == 200
    resend_2 = client.post(
        "/api/v1/auth/resend-verification",
        headers={"Authorization": f"Bearer {reg2.json()['access_token']}"},
    )
    assert resend_2.status_code == 429

    # Also verify 6-digit OTP code from email works for verification
    outbox = Path("dev_outbox")
    safe_rec = "cooldown@example.com".replace("@", "_at_").replace(".", "_")
    latest_mail = sorted(outbox.glob(f"*_verification_{safe_rec}.json"))[-1]
    mail_body = json.loads(latest_mail.read_text(encoding="utf-8"))["body"]
    import re
    otp_match = re.search(r"Verification OTP Code:\s*(\d{6})", mail_body)
    assert otp_match is not None
    otp_verify = client.post("/api/v1/auth/verify-email", json={"token": otp_match.group(1)})
    assert otp_verify.status_code == 200
    assert db_session.query(User).filter_by(email="cooldown@example.com").one().is_email_verified is True


def test_forgot_and_reset_password_revokes_sessions_and_hides_account_existence(
    client, db_session
) -> None:
    reg_res = _register_sample_user(client, email="reset.user@example.com")
    assert reg_res.status_code == 201
    settings = get_settings()
    csrf_token = reg_res.json()["csrf_token"]
    saved_refresh = client.cookies.get(settings.REFRESH_COOKIE_NAME)

    # Unknown email returns identical neutral 200 response
    unknown_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "does.not.exist@example.com"},
    )
    known_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "reset.user@example.com"},
    )
    assert unknown_res.status_code == 200
    assert known_res.status_code == 200
    assert unknown_res.json()["message"] == known_res.json()["message"]

    reset_token = _extract_latest_dev_token("password_reset", "reset.user@example.com")
    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": reset_token,
            "new_password": "NewStrongPassword!456",
            "confirm_password": "NewStrongPassword!456",
        },
    )
    assert reset_res.status_code == 200

    # Reusing reset token fails
    reuse_reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": reset_token,
            "new_password": "AnotherStrongPassword!789",
            "confirm_password": "AnotherStrongPassword!789",
        },
    )
    assert reuse_reset.status_code == 400

    # Expired reset token fails
    db_user = db_session.query(User).filter_by(email="reset.user@example.com").one()
    expired_reset = "expired_reset_token_123456"
    db_session.add(
        PasswordReset(
            user_id=db_user.id,
            hashed_token=hash_token(expired_reset),
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        )
    )
    db_session.commit()
    exp_res = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": expired_reset,
            "new_password": "AnotherStrongPassword!789",
            "confirm_password": "AnotherStrongPassword!789",
        },
    )
    assert exp_res.status_code == 400

    # Prior refresh session was revoked even if old cookies are replayed
    client.cookies.set(settings.REFRESH_COOKIE_NAME, saved_refresh)
    client.cookies.set(settings.CSRF_COOKIE_NAME, csrf_token)
    refresh_after_reset = client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert refresh_after_reset.status_code == 401

    # Old password fails, new password succeeds
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset.user@example.com", "password": "StrongPassword!123"},
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset.user@example.com", "password": "NewStrongPassword!456"},
    )
    assert new_login.status_code == 200


def test_negative_auth_validation_jwt_brute_force_and_rbac(client, db_session) -> None:
    _register_sample_user(client, email="dup@example.com")

    # Duplicate email
    dup_res = _register_sample_user(client, email="DUP@example.com")
    assert dup_res.status_code == 409

    # Invalid email, weak password, mismatch
    bad_email = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bob",
            "email": "not-an-email",
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
            "accept_terms": True,
        },
    )
    assert bad_email.status_code == 422

    weak_pw = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bob",
            "email": "bob@example.com",
            "password": "weak",
            "confirm_password": "weak",
            "accept_terms": True,
        },
    )
    assert weak_pw.status_code == 422

    mismatch_pw = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bob",
            "email": "bob@example.com",
            "password": "StrongPassword!123",
            "confirm_password": "DifferentPassword!123",
            "accept_terms": True,
        },
    )
    assert mismatch_pw.status_code == 422

    # Unauthenticated profile access
    assert client.get("/api/v1/users/me").status_code == 401

    # Invalid JWT and expired JWT
    assert (
        client.get("/api/v1/users/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code
        == 401
    )
    user = db_session.query(User).filter_by(email="dup@example.com").one()
    expired_jwt = create_access_token(
        user_id=user.id,
        role=user.role.value,
        is_email_verified=False,
        expires_delta=timedelta(minutes=-5),
    )
    assert (
        client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {expired_jwt}"}).status_code
        == 401
    )

    # RBAC: normal USER denied ADMIN route, ADMIN allowed
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "dup@example.com", "password": "StrongPassword!123"},
    )
    user_token = login_res.json()["access_token"]
    assert (
        client.get(
            "/api/v1/auth/admin-check",
            headers={"Authorization": f"Bearer {user_token}"},
        ).status_code
        == 403
    )

    user.role = UserRole.ADMIN
    db_session.commit()
    assert (
        client.get(
            "/api/v1/auth/admin-check",
            headers={"Authorization": f"Bearer {user_token}"},
        ).status_code
        == 200
    )

    # Brute-force login rate limit
    rate_limiter.reset()
    settings = get_settings()
    for _ in range(settings.AUTH_LOGIN_RATE_LIMIT_PER_MINUTE):
        res = client.post(
            "/api/v1/auth/login",
            json={"email": "dup@example.com", "password": "WrongPassword!1"},
        )
        assert res.status_code == 401
    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "dup@example.com", "password": "WrongPassword!1"},
    )
    assert blocked.status_code == 429


def test_profile_update_change_password_and_account_deletion(client, db_session) -> None:
    reg_res = _register_sample_user(client, email="owner@example.com")
    assert reg_res.status_code == 201
    token = reg_res.json()["access_token"]

    patch_res = client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Owner Updated", "preferred_language": "ta"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["full_name"] == "Owner Updated"
    assert patch_res.json()["preferred_language"] == "ta"

    # Change password
    chg_res = client.post(
        "/api/v1/users/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": "StrongPassword!123",
            "new_password": "ChangedStrong!999",
            "confirm_password": "ChangedStrong!999",
        },
    )
    assert chg_res.status_code == 200

    # Login with new password and delete account
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "ChangedStrong!999"},
    )
    assert new_login.status_code == 200
    new_token = new_login.json()["access_token"]

    del_res = client.request(
        "DELETE",
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {new_token}"},
        json={"password": "ChangedStrong!999"},
    )
    assert del_res.status_code == 200
    assert db_session.query(User).filter_by(email="owner@example.com").one_or_none() is None
