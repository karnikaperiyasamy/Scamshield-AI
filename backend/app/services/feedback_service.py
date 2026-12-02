"""Service layer for authenticated user feedback on saved message scans."""

from sqlalchemy.orm import Session

from app.models.extensions import DetectionEvaluation
from app.models.user import User
from app.repositories.message_repository import MessageRepository
from app.schemas.feedback import MessageFeedbackRequest, MessageFeedbackResponse
from app.utils.exceptions import NotFoundError


class FeedbackService:
    """Validates scan ownership and records user classification feedback."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = MessageRepository(db)

    def submit_feedback(
        self, payload: MessageFeedbackRequest, user: User
    ) -> MessageFeedbackResponse:
        scan = self.repo.get_user_scan(scan_id=payload.scan_id, user_id=user.id)
        if scan is None:
            raise NotFoundError("Saved scan not found for your account.")

        entry = self.repo.create_feedback(
            scan_id=scan.id,
            user_id=user.id,
            feedback_type=payload.feedback_type,
            comment=payload.comment,
        )
        if payload.feedback_type in {"false_positive", "false_negative"}:
            self.db.add(
                DetectionEvaluation(
                    user_id=user.id,
                    message_category=scan.message_category,
                    expected_label="legitimate" if payload.feedback_type == "false_positive" else "scam",
                    predicted_risk_category=scan.risk_category,
                    predicted_score=scan.risk_score,
                    confidence=scan.confidence,
                    analysis_method=scan.analysis_method,
                    ai_provider_status="user_feedback",
                    is_false_positive=payload.feedback_type == "false_positive",
                    is_false_negative=payload.feedback_type == "false_negative",
                )
            )
        self.db.commit()
        self.db.refresh(entry)
        return MessageFeedbackResponse.model_validate(entry)
