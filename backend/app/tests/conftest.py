"""Shared Pytest fixtures using real PostgreSQL test database."""

from collections.abc import Generator
import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.database import get_db
from app.main import create_app


@pytest.fixture(scope="session")
def test_engine():
    settings = get_settings()
    test_db_url = os.environ.get("TEST_DATABASE_URL") or settings.TEST_DATABASE_URL
    engine = create_engine(test_db_url, pool_pre_ping=True, future=True)

    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", test_db_url.replace("%", "%%"))
    command.upgrade(alembic_cfg, "head")
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(test_engine) -> Generator[Session, None, None]:
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    session = TestingSessionLocal()
    try:
        # Clean all tables in dependency order before each test
        session.execute(
            text(
                "TRUNCATE TABLE user_privacy_preferences, detection_evaluations, "
                "threat_indicators, scam_campaigns, guardian_confirmation_requests, "
                "evidence_vault_items, admin_audit_logs, notifications, security_health_checklist, "
                "education_progress, community_reports, trusted_contacts, "
                "recovery_tasks, emergency_cases, audio_analyses, loan_analyses, "
                "job_analyses, apk_analyses, payment_screenshot_analyses, qr_scans, "
                "incident_timeline_events, threat_relationships, incident_evidence, "
                "security_incidents, url_scans, before_you_act_assessments, message_feedback, "
                "message_scans, email_verifications, password_resets, refresh_sessions, users "
                "RESTART IDENTITY CASCADE"
            )
        )
        session.commit()
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(autouse=True)
def isolate_external_providers():
    """Keep tests deterministic offline unless a specific test opts into mocked/live calls."""
    settings = get_settings()
    orig_email_mode = settings.EMAIL_MODE
    orig_ai_provider = settings.AI_PROVIDER
    orig_ai_key = settings.AI_API_KEY
    settings.EMAIL_MODE = "dev_outbox"
    settings.AI_PROVIDER = "disabled"
    settings.AI_API_KEY = ""
    try:
        yield
    finally:
        settings.EMAIL_MODE = orig_email_mode
        settings.AI_PROVIDER = orig_ai_provider
        settings.AI_API_KEY = orig_ai_key


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
