"""URLScan ORM model (Module 04 — URL & Website Threat Intelligence)."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class URLScan(Base):
    """Persisted SSRF-safe URL threat assessment for an authenticated user."""

    __tablename__ = "url_scans"
    __table_args__ = (
        Index("ix_url_scans_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    submitted_url: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_url: Mapped[str] = mapped_column(Text, nullable=False)
    scheme: Mapped[str] = mapped_column(String(16), nullable=False)
    hostname: Mapped[str] = mapped_column(String(255), nullable=False)
    is_https: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_shortener: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_ip_host: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_homograph_risk: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ssrf_blocked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    risk_category: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_strength: Mapped[str] = mapped_column(String(32), nullable=False)
    detected_indicators: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    recommendations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    limitations: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    analysis_method: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    user = relationship("User", back_populates="url_scans")
