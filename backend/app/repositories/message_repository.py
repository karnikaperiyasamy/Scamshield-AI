"""Database repository for authenticated MessageScan and MessageFeedback persistence."""

import uuid

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.models.message_feedback import MessageFeedback
from app.models.message_scan import MessageScan
from app.schemas.message import MessageAnalysisResponse


class MessageRepository:
    """Owner-isolated persistence operations for message scans and feedback."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save_scan(
        self,
        user_id: uuid.UUID,
        original_message: str,
        analysis: MessageAnalysisResponse,
    ) -> MessageScan:
        scan = MessageScan(
            user_id=user_id,
            message_category=analysis.message_category,
            original_message=original_message,
            sender_information=analysis.sender_information,
            requested_language=analysis.requested_language,
            detected_language=analysis.detected_language,
            risk_category=analysis.risk_category,
            risk_score=analysis.risk_score,
            confidence=analysis.confidence,
            evidence_strength=analysis.evidence_strength,
            detected_indicators=[ind.model_dump() for ind in analysis.detected_indicators],
            highlighted_phrases=list(analysis.highlighted_phrases),
            explanation=analysis.explanation,
            recommendations=analysis.recommendations.model_dump(),
            limitations=list(analysis.limitations),
            analysis_method=analysis.analysis_method,
            detection_engine_version=analysis.detection_engine_version,
        )
        self.db.add(scan)
        self.db.flush()
        return scan

    def list_user_scans(
        self,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
        risk_category: str | None = None,
        category: str | None = None,
        search: str | None = None,
    ) -> tuple[list[MessageScan], int]:
        filters = [MessageScan.user_id == user_id]
        if risk_category:
            filters.append(MessageScan.risk_category == risk_category)
        if category:
            filters.append(MessageScan.message_category == category)
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    MessageScan.original_message.ilike(term),
                    MessageScan.explanation.ilike(term),
                    MessageScan.sender_information.ilike(term),
                )
            )

        count_stmt = select(func.count()).select_from(MessageScan).where(*filters)
        total = int(self.db.execute(count_stmt).scalar() or 0)

        items_stmt = (
            select(MessageScan)
            .where(*filters)
            .order_by(MessageScan.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        items = list(self.db.execute(items_stmt).scalars().all())
        return items, total

    def get_user_scan(self, scan_id: uuid.UUID, user_id: uuid.UUID) -> MessageScan | None:
        stmt = select(MessageScan).where(
            MessageScan.id == scan_id,
            MessageScan.user_id == user_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def delete_user_scan(self, scan_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        scan = self.get_user_scan(scan_id=scan_id, user_id=user_id)
        if scan is None:
            return False
        self.db.delete(scan)
        self.db.flush()
        return True

    def delete_all_user_scans(self, user_id: uuid.UUID) -> int:
        stmt = delete(MessageScan).where(MessageScan.user_id == user_id)
        result = self.db.execute(stmt)
        return int(result.rowcount or 0)

    def create_feedback(
        self,
        scan_id: uuid.UUID,
        user_id: uuid.UUID,
        feedback_type: str,
        comment: str | None,
    ) -> MessageFeedback:
        entry = MessageFeedback(
            scan_id=scan_id,
            user_id=user_id,
            feedback_type=feedback_type,
            comment=comment,
        )
        self.db.add(entry)
        self.db.flush()
        return entry
