"""MessageScan ORM model for authenticated user cloud scan history."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MessageScan(Base):
    """Persisted message intelligence scan owned by an authenticated user."""

    __tablename__ = "message_scans"
    __table_args__ = (
        Index("ix_message_scans_user_created", "user_id", "created_at"),
        Index("ix_message_scans_user_risk", "user_id", "risk_category"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    message_category: Mapped[str] = mapped_column(String(48), nullable=False)
    original_message: Mapped[str] = mapped_column(Text, nullable=False)
    sender_information: Mapped[str | None] = mapped_column(String(255), nullable=True)
    requested_language: Mapped[str] = mapped_column(String(32), nullable=False, default="auto")
    detected_language: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_category: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_strength: Mapped[str] = mapped_column(String(32), nullable=False)
    detected_indicators: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    highlighted_phrases: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    recommendations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    limitations: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    analysis_method: Mapped[str] = mapped_column(String(32), nullable=False)
    detection_engine_version: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    user = relationship("User", back_populates="message_scans")
    feedback_entries = relationship(
        "MessageFeedback", back_populates="scan", cascade="all, delete-orphan", passive_deletes=True
    )
