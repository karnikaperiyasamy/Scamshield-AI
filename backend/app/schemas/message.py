"""Pydantic schemas for Message Intelligence analysis, supported options, and history."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.config import get_settings
from app.utils.validators import sanitize_text_input, validate_non_empty_message

MESSAGE_CATEGORIES = (
    "SMS",
    "WhatsApp",
    "Email",
    "Social Media",
    "Bank Alert",
    "Delivery Notification",
    "Job Offer",
    "Investment Message",
    "Loan Offer",
    "Payment Request",
    "Customer Support",
    "Other",
)

SUPPORTED_LANGUAGES = [
    {"code": "auto", "name": "Auto Detect", "priority": "primary", "status": "supported"},
    {"code": "en", "name": "English", "priority": "primary", "status": "supported"},
    {"code": "ta", "name": "Tamil", "priority": "primary", "status": "supported"},
    {"code": "hi", "name": "Hindi", "priority": "primary", "status": "supported"},
    {"code": "te", "name": "Telugu", "priority": "regional", "status": "supported_unicode"},
    {"code": "ml", "name": "Malayalam", "priority": "regional", "status": "supported_unicode"},
    {"code": "kn", "name": "Kannada", "priority": "regional", "status": "supported_unicode"},
    {"code": "bn", "name": "Bengali", "priority": "regional", "status": "supported_unicode"},
    {"code": "mr", "name": "Marathi", "priority": "regional", "status": "supported_unicode"},
    {"code": "gu", "name": "Gujarati", "priority": "regional", "status": "supported_unicode"},
]

LANGUAGE_CODE_MAP = {item["code"]: item["name"] for item in SUPPORTED_LANGUAGES}

RiskCategoryType = Literal[
    "HIGH RISK",
    "SUSPICIOUS INDICATORS FOUND",
    "NO KNOWN RED FLAGS YET — STAY CAUTIOUS",
]
EvidenceStrengthType = Literal["strong", "moderate", "weak", "none"]
AnalysisMethodType = Literal["ai-assisted", "rule-based"]


class MessageAnalyzeRequest(BaseModel):
    message: str = Field(min_length=1)
    category: str = Field(default="SMS")
    language: str = Field(default="auto")
    sender_information: str | None = Field(default=None, max_length=255)
    save_to_history: bool = Field(default=True)

    @field_validator("message")
    @classmethod
    def validate_message_text(cls, value: str) -> str:
        settings = get_settings()
        return validate_non_empty_message(value, settings.MAX_MESSAGE_LENGTH)

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        cleaned = value.strip()
        if cleaned not in MESSAGE_CATEGORIES:
            raise ValueError(
                f"Invalid message category. Must be one of: {', '.join(MESSAGE_CATEGORIES)}."
            )
        return cleaned

    @field_validator("language")
    @classmethod
    def validate_language(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in LANGUAGE_CODE_MAP:
            raise ValueError(
                f"Invalid language code. Supported codes: {', '.join(LANGUAGE_CODE_MAP.keys())}."
            )
        return cleaned

    @field_validator("sender_information")
    @classmethod
    def validate_sender(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = sanitize_text_input(value).strip()
        return cleaned or None


class SaveGuestAnalysisRequest(BaseModel):
    """Explicit user-confirmed save after guest-to-user login or registration."""

    message: str = Field(min_length=1)
    category: str = Field(default="SMS")
    language: str = Field(default="auto")
    sender_information: str | None = Field(default=None, max_length=255)

    @field_validator("message")
    @classmethod
    def validate_message_text(cls, value: str) -> str:
        settings = get_settings()
        return validate_non_empty_message(value, settings.MAX_MESSAGE_LENGTH)

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        cleaned = value.strip()
        if cleaned not in MESSAGE_CATEGORIES:
            raise ValueError("Invalid message category.")
        return cleaned

    @field_validator("language")
    @classmethod
    def validate_language(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in LANGUAGE_CODE_MAP:
            raise ValueError("Invalid language code.")
        return cleaned


class DetectedIndicator(BaseModel):
    code: str
    category: str
    title: str
    severity: Literal["high", "medium", "low"]
    description: str
    matched_evidence: list[str] = Field(default_factory=list)


class UrlWarning(BaseModel):
    url: str
    reason: str
    severity: Literal["high", "medium", "low"]


class SenderWarning(BaseModel):
    sender: str
    reason: str
    severity: Literal["high", "medium", "low"]


class RecommendationsBundle(BaseModel):
    recommended_actions: list[str]
    actions_to_avoid: list[str]


class MessageAnalysisResponse(BaseModel):
    scan_id: uuid.UUID | None = None
    saved_to_history: bool = False
    message_category: str
    requested_language: str
    detected_language: str
    sender_information: str | None = None
    risk_category: RiskCategoryType
    risk_score: int = Field(ge=0, le=100)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_strength: EvidenceStrengthType
    detected_indicators: list[DetectedIndicator]
    highlighted_phrases: list[str]
    explanation: str
    sender_warnings: list[SenderWarning]
    url_warnings: list[UrlWarning]
    recommendations: RecommendationsBundle
    limitations: list[str]
    analysis_method: AnalysisMethodType
    detection_engine_version: str
    ai_provider_status: str
    analyzed_at: datetime


class ScanHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    message_category: str
    original_message: str
    sender_information: str | None
    requested_language: str
    detected_language: str
    risk_category: str
    risk_score: int
    confidence: float
    evidence_strength: str
    detected_indicators: list[dict]
    highlighted_phrases: list[str]
    explanation: str
    recommendations: dict
    limitations: list[str]
    analysis_method: str
    detection_engine_version: str
    created_at: datetime


class ScanHistoryListResponse(BaseModel):
    items: list[ScanHistoryItem]
    total: int
    limit: int
    offset: int
