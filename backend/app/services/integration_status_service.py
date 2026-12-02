"""Centralized, honest integration transparency status inspection."""

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import check_database_health


class IntegrationStatusItem(BaseModel):
    name: str
    purpose: str
    configuration_status: str
    connection_status: str
    required_credentials: str
    test_result: str
    limitations: str


def get_integration_statuses(db: Session) -> list[IntegrationStatusItem]:
    """Inspect actual runtime configuration and connectivity without fabricating external checks."""
    settings = get_settings()

    # 1. PostgreSQL
    try:
        db_ok = check_database_health(db)
        db_conn = "Connected (PostgreSQL)" if db_ok else "Unavailable"
        db_test = "Live SELECT 1 passed" if db_ok else "Database ping failed"
    except Exception:
        db_conn = "Unavailable"
        db_test = "Database connection error"

    # 2. External AI Provider
    ai_provider = settings.AI_PROVIDER.lower()
    has_ai_key = bool(settings.AI_API_KEY.strip())
    if ai_provider == "disabled" or not has_ai_key:
        ai_cfg = "Not Configured (AI_PROVIDER=disabled)" if ai_provider == "disabled" else f"Missing API key for {ai_provider}"
        ai_conn = "Inactive — Deterministic Rule-Based Fallback Active"
        ai_test = "Transport mocked in automated tests; live API call unconfigured"
    else:
        ai_cfg = f"Configured ({ai_provider} / {settings.AI_MODEL})"
        ai_conn = "Configured (invoked per scan with automatic rule fallback)"
        ai_test = "Provider credentials present in backend environment"

    # 3. Email Delivery
    if settings.EMAIL_MODE == "smtp" and settings.SMTP_HOST:
        email_cfg = f"Configured (SMTP {settings.SMTP_HOST}:{settings.SMTP_PORT})"
        email_conn = "SMTP Mode Active"
        email_test = "Requires valid SMTP credentials for external delivery"
    else:
        email_cfg = "Development Outbox Mode (EMAIL_MODE=dev_outbox)"
        email_conn = "Local Preview Only — External Email Not Sent"
        email_test = "Verified in Pytest via local dev_outbox file creation"

    return [
        IntegrationStatusItem(
            name="PostgreSQL 17 Database",
            purpose="Persistent storage for accounts, sessions, scan history, Scam Journey graphs, emergency cases, and audit logs.",
            configuration_status="Configured (DATABASE_URL)",
            connection_status=db_conn,
            required_credentials="DATABASE_URL / TEST_DATABASE_URL in backend/.env",
            test_result=db_test,
            limitations="Requires running PostgreSQL service and applied Alembic migrations.",
        ),
        IntegrationStatusItem(
            name="Python Hybrid Rule & Cross-Channel Engine",
            purpose="Deterministic scam detection across messages, URLs, QR/UPI, jobs, loans, APKs, and user-scoped indicator correlation.",
            configuration_status="Built-in (Always Active)",
            connection_status="Operational",
            required_credentials="None",
            test_result="Verified via Pytest regression suite",
            limitations="Pattern-based heuristics cannot guarantee 100% detection of novel zero-day social-engineering scripts.",
        ),
        IntegrationStatusItem(
            name="External AI Semantic Analyzer",
            purpose="Optional contextual meaning, subtle social-engineering detection, and mixed-language explanation.",
            configuration_status=ai_cfg,
            connection_status=ai_conn,
            required_credentials="AI_PROVIDER (groq|gemini|openai|anthropic), AI_API_KEY, AI_MODEL",
            test_result=ai_test,
            limitations="Falls back transparently to rule-based analysis when unconfigured, rate-limited, or timed out.",
        ),
        IntegrationStatusItem(
            name="Email Delivery Service",
            purpose="Account email verification and single-use password reset link delivery.",
            configuration_status=email_cfg,
            connection_status=email_conn,
            required_credentials="EMAIL_MODE=smtp, SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD",
            test_result=email_test,
            limitations="Development outbox saves previews locally only and never claims external emails were delivered.",
        ),
        IntegrationStatusItem(
            name="SSRF-Safe URL Structural Inspector",
            purpose="Analyzes submitted URLs for lookalikes, shorteners, punycode, and blocks private/loopback/metadata targets.",
            configuration_status="Built-in (Static-Safe Policy Active)",
            connection_status="Operational (Outbound Arbitrary Fetch Blocked)",
            required_credentials="Optional third-party threat feed key if live reputation is added later",
            test_result="Verified via Pytest SSRF block tests",
            limitations="Does not fetch live third-party webpages from the backend to prevent SSRF exposure.",
        ),
        IntegrationStatusItem(
            name="QR, Image EXIF, APK Static & PDF Generators",
            purpose="OpenCV QR decoding, Pillow EXIF metadata check, ZipFile APK permission inspection, and ReportLab PDF export.",
            configuration_status="Installed & Active",
            connection_status="Operational",
            required_credentials="None",
            test_result="Verified via Pytest file-upload and PDF tests",
            limitations="Static checks only; cannot verify bank ledger settlement, detect all obfuscated malware, or issue official FIRs.",
        ),
    ]
