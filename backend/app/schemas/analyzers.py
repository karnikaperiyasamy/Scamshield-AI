"""Pydantic schemas for Modules 05–11, 15–17, 24, 26."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field


class QRAnalyzePayloadRequest(BaseModel):
    payload: str = Field(min_length=3, max_length=2048)
    context_note: str | None = Field(default=None, max_length=500)
    save_to_history: bool = True


class QRAnalysisResponse(BaseModel):
    scan_id: uuid.UUID | None = None
    saved_to_history: bool = False
    decoded_payload: str
    payload_type: Literal["upi_payment", "url", "text"]
    parsed_fields: dict
    risk_category: str
    risk_score: int
    confidence: float
    evidence_strength: str
    indicators: list[dict]
    explanation: str
    recommended_actions: list[str]
    actions_to_avoid: list[str]
    limitations: list[str]
    analyzed_at: datetime


class PaymentScreenshotResponse(BaseModel):
    analysis_id: uuid.UUID | None = None
    saved_to_history: bool = False
    filename: str
    file_sha256: str
    image_metadata: dict
    extracted_details: dict
    risk_category: str
    risk_score: int
    confidence: float
    indicators: list[dict]
    explanation: str
    recommended_actions: list[str]
    limitations: list[str]
    analyzed_at: datetime


class APKAnalysisResponse(BaseModel):
    analysis_id: uuid.UUID | None = None
    saved_to_history: bool = False
    filename: str
    file_size_bytes: int
    file_sha256: str
    package_name: str | None = None
    permissions_found: list[str]
    risk_category: str
    risk_score: int
    indicators: list[dict]
    explanation: str
    recommended_actions: list[str]
    limitations: list[str]
    analyzed_at: datetime


class JobAnalyzeRequest(BaseModel):
    company_name: str | None = Field(default=None, max_length=160)
    recruiter_email: str | None = Field(default=None, max_length=255)
    website: str | None = Field(default=None, max_length=255)
    offer_text: str = Field(min_length=10, max_length=6000)
    save_to_history: bool = True


class JobLoanAnalysisResponse(BaseModel):
    analysis_id: uuid.UUID | None = None
    saved_to_history: bool = False
    risk_category: str
    risk_score: int
    indicators: list[dict]
    explanation: str
    verification_checklist: list[str]
    limitations: list[str]
    analyzed_at: datetime


class LoanAnalyzeRequest(BaseModel):
    lender_name: str | None = Field(default=None, max_length=160)
    app_or_website: str | None = Field(default=None, max_length=255)
    offer_text: str = Field(min_length=10, max_length=6000)
    save_to_history: bool = True


class AudioTranscriptResponse(BaseModel):
    analysis_id: uuid.UUID | None = None
    saved_to_history: bool = False
    filename: str | None = None
    file_sha256: str | None = None
    transcript_used: str
    scenario_detected: str
    risk_category: str
    risk_score: int
    indicators: list[dict]
    explanation: str
    immediate_safety_guidance: list[str]
    limitations: list[str]
    analyzed_at: datetime


class EmergencyCaseCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    scenario: Literal[
        "money_transferred",
        "otp_shared",
        "password_shared",
        "remote_access_installed",
        "suspicious_apk_installed",
        "screen_sharing",
        "identity_document_shared",
        "suspicious_bank_call",
        "account_compromised",
        "other",
    ]
    summary: str = Field(min_length=5, max_length=4000)
    amount_lost: str | None = Field(default=None, max_length=64)


class EmergencyCaseUpdateRequest(BaseModel):
    status: Literal["NEW", "ACTION_REQUIRED", "REPORTED", "FOLLOW_UP", "RESOLVED", "CLOSED"] | None = None
    notes: str | None = Field(default=None, max_length=4000)


class RecoveryTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_id: uuid.UUID
    title: str
    category: str
    is_completed: bool
    completed_at: datetime | None


class EmergencyCaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    scenario: str
    status: str
    summary: str
    amount_lost: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    tasks: list[RecoveryTaskResponse] = Field(default_factory=list)
