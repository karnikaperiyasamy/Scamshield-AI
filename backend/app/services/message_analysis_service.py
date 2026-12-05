"""Orchestration service for Guest and Authenticated Message Intelligence analysis."""

import logging

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.models.extensions import DetectionEvaluation, UserPrivacyPreference
from app.models.user import User
from app.repositories.message_repository import MessageRepository
from app.schemas.message import MessageAnalysisResponse, MessageAnalyzeRequest
from app.services.ai_service import ai_service
from app.services.extensions.pii_redactor import redact_sensitive_pii
from app.services.language_service import detect_message_language
from app.services.notification_dispatcher import notify_high_risk_event
from app.services.risk_engine import build_risk_assessment
from app.services.rule_engine import analyze_with_rules
from app.utils.exceptions import RateLimitError

logger = logging.getLogger("safesphere")


class MessageAnalysisService:
    """Runs hybrid language + rule + AI scam detection without persisting guest message content."""

    def __init__(self, db: Session | None = None) -> None:
        self.db = db
        self.settings = get_settings()

    def analyze_for_guest(
        self, payload: MessageAnalyzeRequest, client_ip: str
    ) -> MessageAnalysisResponse:
        allowed, retry_after = rate_limiter.check_and_consume(
            f"guest_analyze:{client_ip}",
            self.settings.GUEST_RATE_LIMIT_PER_MINUTE,
            60,
        )
        if not allowed:
            raise RateLimitError(
                "Guest analysis rate limit reached. Please wait a moment or sign in for higher limits.",
                retry_after=retry_after,
            )

        # Never persist guest message content in PostgreSQL
        return self._run_pipeline(payload)

    def analyze_for_user(
        self,
        payload: MessageAnalyzeRequest,
        user: User,
    ) -> MessageAnalysisResponse:
        analysis = self._run_pipeline(payload, user=user)
        if payload.save_to_history and self.db is not None:
            repo = MessageRepository(self.db)
            saved = repo.save_scan(
                user_id=user.id,
                original_message=payload.message,
                analysis=analysis,
            )
            self.db.commit()
            analysis.scan_id = saved.id
            analysis.saved_to_history = True
            analysis.analyzed_at = saved.created_at
            logger.info("Saved scan id=%s for user id=%s", saved.id, user.id)
            notify_high_risk_event(
                db=self.db,
                user=user,
                tool_name=f"Message Scanner ({payload.category})",
                risk_category=analysis.risk_category,
                summary=analysis.explanation,
                recommended_actions=analysis.recommendations.recommended_actions,
            )
        return analysis

    def _run_pipeline(
        self, payload: MessageAnalyzeRequest, user: User | None = None
    ) -> MessageAnalysisResponse:
        detected_language = detect_message_language(
            message=payload.message,
            requested_language=payload.language,
        )
        rule_result = analyze_with_rules(
            message=payload.message,
            category=payload.category,
            sender_information=payload.sender_information,
        )

        # Respect DPDP PII redaction toggle before external AI calls
        should_redact = self.settings.FEATURE_HYBRID_AI_PII_REDACTION
        if should_redact and user is not None and self.db is not None:
            pref = self.db.get(UserPrivacyPreference, user.id)
            if pref is not None:
                should_redact = pref.redact_pii_before_ai

        ai_input_message = payload.message
        redacted_count = 0
        if should_redact:
            redaction = redact_sensitive_pii(payload.message)
            ai_input_message = redaction.redacted_text
            redacted_count = redaction.redaction_count

        ai_attempt = ai_service.analyze_message(
            message=ai_input_message,
            category=payload.category,
            detected_language=detected_language,
            sender_information=payload.sender_information,
            requested_language=payload.language,
        )
        assessment = build_risk_assessment(
            message_category=payload.category,
            requested_language=payload.language,
            detected_language=detected_language,
            sender_information=payload.sender_information,
            rule_result=rule_result,
            ai_attempt=ai_attempt,
        )

        # Record anonymized evaluation telemetry safely without blocking scan flow
        if self.db is not None:
            try:
                self.db.add(
                    DetectionEvaluation(
                        user_id=user.id if user else None,
                        message_category=payload.category,
                        predicted_risk_category=assessment.risk_category,
                        predicted_score=assessment.risk_score,
                        confidence=assessment.confidence,
                        analysis_method=assessment.analysis_method,
                        ai_provider_status=assessment.ai_provider_status,
                        pii_redacted_count=redacted_count,
                    )
                )
                self.db.commit()
            except Exception:
                self.db.rollback()

        return assessment
