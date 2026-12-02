"""Isolated API router (/api/v1/extensions/*) for all Safe Feature Expansion capabilities."""

import uuid

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_client_ip, get_current_user, require_role
from app.models.user import User, UserRole
from app.schemas.auth import MessageResponse
from app.services.extensions.campaign_clustering_service import CampaignClusteringService
from app.services.extensions.evaluation_and_reach_service import (
    PrivacyAndEvaluationService,
    ReachChannelService,
)
from app.services.extensions.evidence_vault_service import EvidenceVaultService
from app.services.extensions.golden_hour_service import GoldenHourService
from app.services.extensions.guardian_service import (
    DIGITAL_ARREST_FLOW,
    PAUSE_BEFORE_PAYING_CHECKLIST,
    GuardianAndSafetyFlowService,
)
from app.services.extensions.threat_intel_service import ThreatIntelService
from app.utils.exceptions import AppError, ValidationAppError

router = APIRouter(prefix="/extensions", tags=["Safe Feature Extensions"])


class GoldenHourRequest(BaseModel):
    incident_time_iso: str | None = Field(default=None, max_length=64)
    bank_key: str = Field(default="upi_other", max_length=32)
    amount_lost: str = Field(default="", max_length=64)
    payment_channel: str = Field(default="UPI", max_length=64)
    transaction_ref: str = Field(default="", max_length=128)
    scam_summary: str = Field(min_length=5, max_length=3000)
    accused_contact: str | None = Field(default=None, max_length=255)
    victim_city: str | None = Field(default=None, max_length=120)


class VaultCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    evidence_type: str = Field(default="message", max_length=48)
    content_excerpt: str = Field(min_length=3, max_length=10000)
    case_id: uuid.UUID | None = None
    file_name: str | None = Field(default=None, max_length=255)
    file_size_bytes: int | None = Field(default=None, ge=0)


class GuardianConfirmCreateRequest(BaseModel):
    contact_id: uuid.UUID
    scenario_title: str = Field(min_length=3, max_length=160)
    risk_level: str = Field(default="HIGH RISK", max_length=48)
    amount_at_risk: str | None = Field(default=None, max_length=64)


class GuardianRespondRequest(BaseModel):
    decision: str
    note: str | None = Field(default=None, max_length=500)


class CallerCheckRequest(BaseModel):
    phone_number: str = Field(min_length=4, max_length=40)


class ThreatIngestRequest(BaseModel):
    indicator_value: str = Field(min_length=3, max_length=255)
    indicator_type: str = Field(default="domain", max_length=48)
    base_score: int = Field(default=55, ge=1, le=100)
    verified: bool = False


class PrivacyUpdateRequest(BaseModel):
    redact_pii_before_ai: bool = True
    auto_delete_scans_days: int = Field(default=90, ge=1, le=3650)
    consent_offline_cache: bool = True
    consent_guardian_alerts: bool = True


class WhatsAppWebhookRequest(BaseModel):
    sender_id: str = Field(min_length=2, max_length=64)
    text: str = Field(min_length=1, max_length=6000)


class TelegramWebhookRequest(BaseModel):
    chat_id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=6000)


class BrowserCheckRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2048)
    page_title: str | None = Field(default=None, max_length=255)


class AndroidShareRequest(BaseModel):
    shared_text: str = Field(min_length=3, max_length=10000)
    source_app: str | None = Field(default=None, max_length=120)


class IVRAssistRequest(BaseModel):
    language: str = Field(default="en", max_length=8)
    caller_topic: str = Field(min_length=2, max_length=200)


@router.get("/feature-flags")
def list_feature_flags() -> dict:
    s = get_settings()
    return {
        "flags": {
            "hybrid_ai_pii_redaction": s.FEATURE_HYBRID_AI_PII_REDACTION,
            "campaign_clustering": s.FEATURE_CAMPAIGN_CLUSTERING,
            "golden_hour_drafts": s.FEATURE_GOLDEN_HOUR_DRAFTS,
            "evidence_vault": s.FEATURE_EVIDENCE_VAULT,
            "guardian_alerts": s.FEATURE_GUARDIAN_ALERTS,
            "threat_feed": s.FEATURE_THREAT_FEED,
            "whatsapp_integration": s.FEATURE_WHATSAPP_INTEGRATION,
            "telegram_integration": s.FEATURE_TELEGRAM_INTEGRATION,
            "android_integration": s.FEATURE_ANDROID_INTEGRATION,
            "browser_extension": s.FEATURE_BROWSER_EXTENSION,
            "voice_interface": s.FEATURE_VOICE_INTERFACE,
            "ivr_assistance": s.FEATURE_IVR_ASSISTANCE,
            "evaluation_dashboard": s.FEATURE_EVALUATION_DASHBOARD,
        },
        "external_channel_status": {
            "whatsapp": "configured" if (s.FEATURE_WHATSAPP_INTEGRATION and s.WHATSAPP_ACCESS_TOKEN) else "disabled_or_missing_token",
            "telegram": "configured" if (s.FEATURE_TELEGRAM_INTEGRATION and s.TELEGRAM_BOT_TOKEN) else "disabled_or_missing_token",
            "ivr": "configured" if (s.FEATURE_IVR_ASSISTANCE and s.IVR_PROVIDER_TOKEN) else "disabled_or_missing_token",
        },
    }


@router.get("/campaigns")
def get_scam_campaigns(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return CampaignClusteringService(db).get_campaigns_for_user(current_user)


@router.post("/golden-hour")
def generate_golden_hour_plan(payload: GoldenHourRequest) -> dict:
    return GoldenHourService().build_response_plan(
        incident_time_iso=payload.incident_time_iso,
        bank_key=payload.bank_key,
        amount_lost=payload.amount_lost,
        payment_channel=payload.payment_channel,
        transaction_ref=payload.transaction_ref,
        scam_summary=payload.scam_summary,
        accused_contact=payload.accused_contact,
        victim_city=payload.victim_city,
    )


@router.post("/vault", status_code=status.HTTP_201_CREATED)
def add_vault_item(
    payload: VaultCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return EvidenceVaultService(db).create_item(
        user=current_user,
        title=payload.title,
        evidence_type=payload.evidence_type,
        content_excerpt=payload.content_excerpt,
        case_id=payload.case_id,
        file_name=payload.file_name,
        file_size_bytes=payload.file_size_bytes,
    )


@router.get("/vault")
def list_vault_items(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    return EvidenceVaultService(db).list_items(current_user)


@router.post("/vault/{item_id}/verify")
def verify_vault_item(
    item_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return EvidenceVaultService(db).verify_integrity(item_id, current_user)


@router.delete("/vault/{item_id}", response_model=MessageResponse)
def delete_vault_item(
    item_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    EvidenceVaultService(db).delete_item(item_id, current_user)
    return MessageResponse(message="Evidence vault item deleted.")


@router.get("/safety-flows")
def get_real_time_safety_flows() -> dict:
    return {
        "pause_before_paying_checklist": PAUSE_BEFORE_PAYING_CHECKLIST,
        "digital_arrest_flow": DIGITAL_ARREST_FLOW,
    }


@router.post("/caller-check")
def check_caller_number(
    payload: CallerCheckRequest,
    db: Session = Depends(get_db),
) -> dict:
    return GuardianAndSafetyFlowService(db).check_caller_number(payload.phone_number)


@router.post("/guardian/confirmations", status_code=status.HTTP_201_CREATED)
def request_guardian_confirmation(
    payload: GuardianConfirmCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return GuardianAndSafetyFlowService(db).create_confirmation_request(
        user=current_user,
        contact_id=payload.contact_id,
        scenario_title=payload.scenario_title,
        risk_level=payload.risk_level,
        amount_at_risk=payload.amount_at_risk,
    )


@router.get("/guardian/confirmations")
def list_guardian_confirmations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    return GuardianAndSafetyFlowService(db).list_confirmations(current_user)


@router.post("/guardian/confirmations/{request_id}/respond")
def respond_guardian_confirmation(
    request_id: uuid.UUID,
    payload: GuardianRespondRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return GuardianAndSafetyFlowService(db).respond_confirmation(
        request_id=request_id,
        user=current_user,
        decision=payload.decision,
        note=payload.note,
    )


@router.get("/threat-intel/lookup")
def lookup_threat_indicator(
    value: str = Query(..., min_length=3, max_length=255),
    check_tls: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict:
    return ThreatIntelService(db).lookup(value, check_tls=check_tls)


@router.post("/threat-intel/ingest", status_code=status.HTTP_201_CREATED)
def ingest_threat_indicator(
    payload: ThreatIngestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    # Unverified users can never force verified=True
    verified_flag = bool(payload.verified and current_user.role == UserRole.ADMIN)
    return ThreatIntelService(db).ingest_indicator(
        indicator_value=payload.indicator_value,
        indicator_type=payload.indicator_type,
        source="verified_feed" if verified_flag else "community_weighted",
        base_score=payload.base_score,
        verified=verified_flag,
    )


@router.get("/privacy")
def get_privacy_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return PrivacyAndEvaluationService(db).get_privacy_preferences(current_user)


@router.put("/privacy")
def update_privacy_preferences(
    payload: PrivacyUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return PrivacyAndEvaluationService(db).update_privacy_preferences(
        user=current_user,
        redact_pii_before_ai=payload.redact_pii_before_ai,
        auto_delete_scans_days=payload.auto_delete_scans_days,
        consent_offline_cache=payload.consent_offline_cache,
        consent_guardian_alerts=payload.consent_guardian_alerts,
    )


@router.post("/privacy/purge")
def purge_expired_scans(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return PrivacyAndEvaluationService(db).purge_expired_scans(current_user)


@router.get("/admin/evaluation")
def admin_evaluation_dashboard(
    _: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    return PrivacyAndEvaluationService(db).get_evaluation_dashboard()


@router.get("/reach/whatsapp/webhook")
def verify_whatsapp_webhook(
    hub_mode: str = Query(default="", alias="hub.mode"),
    hub_verify_token: str = Query(default="", alias="hub.verify_token"),
    hub_challenge: str = Query(default="", alias="hub.challenge"),
) -> dict | int | str:
    s = get_settings()
    if not s.FEATURE_WHATSAPP_INTEGRATION:
        raise AppError("WhatsApp integration is disabled.", status_code=503)
    if hub_mode == "subscribe" and s.WHATSAPP_WEBHOOK_VERIFY_TOKEN and hub_verify_token == s.WHATSAPP_WEBHOOK_VERIFY_TOKEN:
        return hub_challenge
    raise ValidationAppError("Invalid WhatsApp webhook verification token.")


@router.post("/reach/whatsapp/webhook")
def receive_whatsapp_message(
    payload: WhatsAppWebhookRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    return ReachChannelService(db).handle_whatsapp_webhook(
        sender_id=payload.sender_id,
        text=payload.text,
        client_ip=get_client_ip(request),
    )


@router.post("/reach/telegram/webhook")
def receive_telegram_message(
    payload: TelegramWebhookRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    return ReachChannelService(db).handle_telegram_webhook(
        chat_id=payload.chat_id,
        text=payload.text,
        client_ip=get_client_ip(request),
    )


@router.post("/reach/browser-check")
def browser_extension_check(
    payload: BrowserCheckRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    return ReachChannelService(db).handle_browser_extension_check(
        url=payload.url,
        page_title=payload.page_title,
        client_ip=get_client_ip(request),
    )


@router.post("/reach/android-share")
def android_share_check(
    payload: AndroidShareRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    return ReachChannelService(db).handle_android_share(
        shared_text=payload.shared_text,
        source_app=payload.source_app,
        client_ip=get_client_ip(request),
    )


@router.post("/reach/ivr-callback")
def ivr_assistance_callback(
    payload: IVRAssistRequest,
    db: Session = Depends(get_db),
) -> dict:
    return ReachChannelService(db).handle_ivr_assist(
        language=payload.language,
        caller_topic=payload.caller_topic,
    )


@router.post("/voice/transcribe")
async def transcribe_voice_input(
    request: Request,
    file: UploadFile = File(...),
    language: str = Form(default="auto"),
    db: Session = Depends(get_db),
) -> dict:
    audio_bytes = await file.read()
    return ReachChannelService(db).transcribe_voice_audio(
        audio_bytes=audio_bytes,
        filename=file.filename or "voice-note.webm",
        content_type=file.content_type or "audio/webm",
        language=language,
        client_ip=get_client_ip(request),
    )
