"""Cross-Channel Correlation, Incident Follow-Up & Integration Transparency routes."""

import uuid

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_user, get_optional_current_user
from app.core.rate_limiter import rate_limiter
from app.models.user import User
from app.schemas.safety import BeforeYouActRequest
from app.schemas.scam_journey import EvidenceCreateRequest, IncidentCreateRequest, IncidentDetailResponse
from app.services.ai_service import ai_service
from app.services.before_you_act_service import BeforeYouActService
from app.services.cross_channel_service import (
    CrossChannelCorrelationResponse,
    CrossChannelService,
)
from app.services.integration_status_service import (
    IntegrationStatusItem,
    get_integration_statuses,
)
from app.services.scam_journey_service import ScamJourneyService
from app.utils.exceptions import RateLimitError
from app.utils.validators import sanitize_text_input

intelligence_router = APIRouter(prefix="/intelligence", tags=["Cross-Channel Intelligence"])
system_router = APIRouter(prefix="/system", tags=["Integration Transparency"])


class AssistantAskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    language: str = Field(default="en", max_length=12)
    context: str | None = Field(default=None, max_length=2000)


class AssistantAskResponse(BaseModel):
    answer: str
    key_takeaways: list[str]
    suggested_actions: list[str]
    uncertainty_note: str
    analysis_method: str
    ai_provider_status: str


class CorrelateRequest(BaseModel):
    text: str = Field(min_length=2, max_length=12000)
    exclude_record_id: uuid.UUID | None = None


class AttachToIncidentRequest(BaseModel):
    incident_id: uuid.UUID | None = None
    new_incident_title: str | None = Field(default=None, min_length=3, max_length=160)
    suspected_category: str = Field(default="Suspected Scam", max_length=64)
    evidence_type: str = Field(default="observation")
    label: str = Field(min_length=2, max_length=160)
    raw_value: str = Field(min_length=2, max_length=10000)
    linked_scan_id: uuid.UUID | None = None


@intelligence_router.post("/correlate", response_model=CrossChannelCorrelationResponse)
def correlate_cross_channel(
    payload: CorrelateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CrossChannelCorrelationResponse:
    return CrossChannelService(db).correlate_for_user(
        user=current_user,
        text=payload.text,
        exclude_record_id=payload.exclude_record_id,
    )


@intelligence_router.post(
    "/attach-to-incident",
    response_model=IncidentDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def attach_result_to_incident(
    payload: AttachToIncidentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentDetailResponse:
    journey = ScamJourneyService(db)
    target_incident_id = payload.incident_id
    if target_incident_id is None:
        created = journey.create_incident(
            IncidentCreateRequest(
                title=payload.new_incident_title or f"Incident: {payload.label[:80]}",
                description=f"Escalated from {payload.evidence_type} analysis.",
                suspected_category=payload.suspected_category,
            ),
            user=current_user,
        )
        target_incident_id = created.incident.id

    return journey.add_evidence(
        incident_id=target_incident_id,
        payload=EvidenceCreateRequest(
            evidence_type=payload.evidence_type,  # type: ignore[arg-type]
            label=payload.label,
            raw_value=payload.raw_value,
            source="module_scan",
            linked_scan_id=payload.linked_scan_id,
        ),
        user=current_user,
    )


@system_router.get("/integrations", response_model=list[IntegrationStatusItem])
def integration_transparency_status(
    db: Session = Depends(get_db),
) -> list[IntegrationStatusItem]:
    """Return honest runtime configuration and connectivity statuses without exposing secrets."""
    return get_integration_statuses(db)


assistant_router = APIRouter(prefix="/assistant", tags=["AI Cybersecurity Assistant"])


@assistant_router.post("/ask", response_model=AssistantAskResponse)
def ask_cybersecurity_assistant(
    payload: AssistantAskRequest,
    request: Request,
    current_user: User | None = Depends(get_optional_current_user),
) -> AssistantAskResponse:
    """Answer user cybersecurity & scam-situation questions with live AI and safe deterministic fallback."""
    settings = get_settings()
    if current_user is None:
        client_ip = request.client.host if request.client else "unknown"
        allowed, retry_after = rate_limiter.check_and_consume(
            f"assistant_guest:{client_ip}",
            settings.GUEST_RATE_LIMIT_PER_MINUTE,
            60,
        )
        if not allowed:
            raise RateLimitError(
                "Guest assistant rate limit reached. Please wait briefly or sign in.",
                retry_after=retry_after,
            )

    clean_question = sanitize_text_input(payload.question).strip()
    clean_context = sanitize_text_input(payload.context).strip() if payload.context else None

    ai_out, ai_status = ai_service.ask_assistant(
        question=clean_question,
        language=payload.language,
        context=clean_context,
    )
    if ai_out is not None:
        return AssistantAskResponse(
            answer=ai_out.answer,
            key_takeaways=ai_out.key_takeaways,
            suggested_actions=ai_out.suggested_actions,
            uncertainty_note=ai_out.uncertainty_note,
            analysis_method="ai-assisted",
            ai_provider_status=ai_status,
        )

    # Contextual deterministic safety fallback grounded in scenario matching
    bya = BeforeYouActService(db=None)._evaluate(
        BeforeYouActRequest(
            scenario_type="other",
            situation=f"{clean_question} {clean_context or ''}".strip(),
        )
    )
    return AssistantAskResponse(
        answer=bya.explanation,
        key_takeaways=bya.identified_risks[:4],
        suggested_actions=(bya.immediate_safety_advice + bya.safer_verification_steps)[:5],
        uncertainty_note=bya.limitations[0],
        analysis_method="rule-based",
        ai_provider_status=ai_status,
    )
