"""Additive ORM models for Safe Feature Expansion (Vault, Guardian Confirmations, Campaigns, Threat Intel, Evaluation, DPDP Privacy)."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EvidenceVaultItem(Base):
    """Tamper-evident user evidence snapshot with SHA-256 hash and UTC timestamp."""

    __tablename__ = "evidence_vault_items"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    case_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("emergency_cases.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(48), nullable=False)
    content_excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    verified_intact: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class GuardianConfirmationRequest(Base):
    """Consent-based family guardian confirmation request for high-risk actions."""

    __tablename__ = "guardian_confirmation_requests"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contact_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trusted_contacts.id", ondelete="CASCADE"), nullable=False
    )
    scenario_title: Mapped[str] = mapped_column(String(160), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(48), nullable=False)
    amount_at_risk: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confirmation_code: Mapped[str] = mapped_column(String(12), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PENDING")
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ScamCampaign(Base):
    """Clustered scam campaign patterns derived from validated or user-correlated indicators."""

    __tablename__ = "scam_campaigns"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    primary_indicator: Mapped[str] = mapped_column(String(255), nullable=False)
    indicator_type: Mapped[str] = mapped_column(String(48), nullable=False)
    report_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.7)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="EMERGING")
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ThreatIndicator(Base):
    """Threat intelligence indicator with reputation scoring and time-based decay."""

    __tablename__ = "threat_indicators"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    indicator_value: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    indicator_type: Mapped[str] = mapped_column(String(48), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="community_weighted")
    base_score: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    decayed_score: Mapped[float] = mapped_column(Float, nullable=False, default=50.0)
    report_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DetectionEvaluation(Base):
    """Privacy-safe detection evaluation & calibration metrics (never stores raw sensitive text)."""

    __tablename__ = "detection_evaluations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    message_category: Mapped[str] = mapped_column(String(64), nullable=False)
    expected_label: Mapped[str | None] = mapped_column(String(48), nullable=True)
    predicted_risk_category: Mapped[str] = mapped_column(String(64), nullable=False)
    predicted_score: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    analysis_method: Mapped[str] = mapped_column(String(32), nullable=False)
    ai_provider_status: Mapped[str] = mapped_column(String(48), nullable=False)
    is_false_positive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_false_negative: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    pii_redacted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class UserPrivacyPreference(Base):
    """Per-user DPDP privacy, redaction, consent, and retention preferences."""

    __tablename__ = "user_privacy_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, nullable=False
    )
    redact_pii_before_ai: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    auto_delete_scans_days: Mapped[int] = mapped_column(Integer, nullable=False, default=90)
    consent_offline_cache: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    consent_guardian_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
