"""BeforeYouActAssessment ORM model (Module 03)."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class BeforeYouActAssessment(Base):
    """Persisted Before-You-Act contextual safety evaluation for an authenticated user."""

    __tablename__ = "before_you_act_assessments"
    __table_args__ = (
        Index("ix_before_you_act_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scenario_type: Mapped[str] = mapped_column(String(64), nullable=False)
    user_situation: Mapped[str] = mapped_column(Text, nullable=False)
    channel: Mapped[str | None] = mapped_column(String(64), nullable=True)
    amount_involved: Mapped[str | None] = mapped_column(String(64), nullable=True)
    risk_category: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_strength: Mapped[str] = mapped_column(String(32), nullable=False)
    identified_risks: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    immediate_safety_advice: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    what_not_to_do: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    safer_verification_steps: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    official_resources: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    analysis_method: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    user = relationship("User", back_populates="before_you_act_assessments")
