"""Phase 3 PostgreSQL schema, constraint, and cascade deletion tests."""

from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.core.database import check_database_health
from app.models import (
    EmailVerification,
    MessageFeedback,
    MessageScan,
    PasswordReset,
    RefreshSession,
    User,
    UserRole,
)


def test_postgresql_connectivity(db_session) -> None:
    assert check_database_health(db_session) is True


def test_all_expected_tables_exist(test_engine) -> None:
    inspector = inspect(test_engine)
    tables = set(inspector.get_table_names())
    expected = {
        "users",
        "refresh_sessions",
        "password_resets",
        "email_verifications",
        "message_scans",
        "message_feedback",
        "alembic_version",
    }
    assert expected.issubset(tables)


def test_unique_email_constraint_enforced(db_session) -> None:
    user1 = User(
        full_name="Test User",
        email="duplicate@example.com",
        hashed_password="hashed_value_1",
        role=UserRole.USER,
    )
    db_session.add(user1)
    db_session.commit()

    user2 = User(
        full_name="Test User 2",
        email="duplicate@example.com",
        hashed_password="hashed_value_2",
        role=UserRole.USER,
    )
    db_session.add(user2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_user_deletion_cascades_to_sessions_tokens_scans_and_feedback(db_session) -> None:
    now = datetime.now(timezone.utc)
    user = User(
        full_name="Cascade Owner",
        email="cascade@example.com",
        hashed_password="hashed_value",
        role=UserRole.USER,
    )
    db_session.add(user)
    db_session.flush()

    session_row = RefreshSession(
        user_id=user.id,
        hashed_refresh_token="hash_refresh_1",
        expires_at=now + timedelta(days=7),
    )
    reset_row = PasswordReset(
        user_id=user.id,
        hashed_token="hash_reset_1",
        expires_at=now + timedelta(minutes=30),
    )
    verify_row = EmailVerification(
        user_id=user.id,
        hashed_token="hash_verify_1",
        expires_at=now + timedelta(hours=24),
    )
    scan_row = MessageScan(
        user_id=user.id,
        message_category="SMS",
        original_message="Your KYC is blocked share OTP 123456",
        detected_language="English",
        risk_category="HIGH RISK",
        risk_score=92,
        confidence=0.95,
        evidence_strength="strong",
        detected_indicators=[{"type": "otp_theft"}],
        highlighted_phrases=["share OTP"],
        explanation="Requests OTP under urgency threat.",
        recommendations={"recommended_actions": ["Ignore"], "actions_to_avoid": ["Share OTP"]},
        limitations=["Never 100% certain"],
        analysis_method="rule-based",
        detection_engine_version="1.0.0",
    )
    db_session.add_all([session_row, reset_row, verify_row, scan_row])
    db_session.flush()

    feedback_row = MessageFeedback(
        scan_id=scan_row.id,
        user_id=user.id,
        feedback_type="accurate",
        comment="Spot on",
    )
    db_session.add(feedback_row)
    db_session.commit()

    db_session.delete(user)
    db_session.commit()

    assert db_session.query(RefreshSession).count() == 0
    assert db_session.query(PasswordReset).count() == 0
    assert db_session.query(EmailVerification).count() == 0
    assert db_session.query(MessageScan).count() == 0
    assert db_session.query(MessageFeedback).count() == 0
