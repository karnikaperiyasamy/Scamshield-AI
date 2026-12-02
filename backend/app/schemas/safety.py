"""Pydantic schemas for Module 03 (Before-You-Act AI) and Module 04 (URL Threat Intelligence)."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.validators import sanitize_text_input, validate_non_empty_message

SCENARIO_TYPES = (
    "payment_request",
    "otp_or_pin",
    "digital_arrest",
    "screen_share_or_app",
    "qr_code",
    "job_offer",
    "investment_or_loan",
    "link_or_kyc",
    "identity_document",
    "other",
)

RiskCategoryExtended = Literal[
    "HIGH RISK",
    "SUSPICIOUS INDICATORS FOUND",
    "NO KNOWN RED FLAGS YET — STAY CAUTIOUS",
    "ANALYSIS INCOMPLETE",
]


class BeforeYouActRequest(BaseModel):
    scenario_type: str = Field(default="other")
    situation: str = Field(min_length=5, max_length=4000)
    channel: str | None = Field(default=None, max_length=64)
    amount_involved: str | None = Field(default=None, max_length=64)
    save_to_history: bool = Field(default=True)

    @field_validator("scenario_type")
    @classmethod
    def check_scenario_type(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in SCENARIO_TYPES:
            raise ValueError(f"Unsupported scenario_type. Must be one of: {', '.join(SCENARIO_TYPES)}")
        return cleaned

    @field_validator("situation")
    @classmethod
    def check_situation(cls, value: str) -> str:
        return validate_non_empty_message(value, 4000)

    @field_validator("channel", "amount_involved")
    @classmethod
    def clean_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = sanitize_text_input(value).strip()
        return cleaned or None


class OfficialResource(BaseModel):
    name: str
    contact: str
    url: str | None = None
    purpose: str


class BeforeYouActResponse(BaseModel):
    assessment_id: uuid.UUID | None = None
    saved_to_history: bool = False
    scenario_type: str
    situation_summary: str
    risk_category: RiskCategoryExtended
    risk_score: int = Field(ge=0, le=100)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_strength: Literal["strong", "moderate", "weak", "none"]
    identified_risks: list[str]
    immediate_safety_advice: list[str]
    what_not_to_do: list[str]
    safer_verification_steps: list[str]
    official_resources: list[OfficialResource]
    explanation: str
    limitations: list[str]
    analysis_method: Literal["ai-assisted", "rule-based"]
    evaluated_at: datetime


class BeforeYouActHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scenario_type: str
    user_situation: str
    channel: str | None
    amount_involved: str | None
    risk_category: str
    risk_score: int
    confidence: float
    evidence_strength: str
    identified_risks: list[str]
    immediate_safety_advice: list[str]
    what_not_to_do: list[str]
    safer_verification_steps: list[str]
    official_resources: list[dict]
    explanation: str
    limitations: list[str]
    analysis_method: str
    created_at: datetime


class URLAnalyzeRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2048)
    context_note: str | None = Field(default=None, max_length=500)
    save_to_history: bool = Field(default=True)

    @field_validator("url")
    @classmethod
    def clean_url(cls, value: str) -> str:
        cleaned = sanitize_text_input(value).strip()
        if not cleaned or any(ch.isspace() for ch in cleaned):
            raise ValueError("Enter a single valid URL without spaces.")
        return cleaned

    @field_validator("context_note")
    @classmethod
    def clean_context(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = sanitize_text_input(value).strip()
        return cleaned or None


class URLIndicator(BaseModel):
    code: str
    title: str
    severity: Literal["high", "medium", "low"]
    detail: str


class URLAnalysisResponse(BaseModel):
    scan_id: uuid.UUID | None = None
    saved_to_history: bool = False
    submitted_url: str
    normalized_url: str
    scheme: str
    hostname: str
    is_https: bool
    is_shortener: bool
    is_ip_host: bool
    has_homograph_risk: bool
    ssrf_blocked: bool
    ssrf_reason: str | None = None
    risk_category: RiskCategoryExtended
    risk_score: int = Field(ge=0, le=100)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_strength: Literal["strong", "moderate", "weak", "none"]
    detected_indicators: list[URLIndicator]
    explanation: str
    recommended_actions: list[str]
    actions_to_avoid: list[str]
    limitations: list[str]
    analysis_method: Literal["static-safe", "rule-based"]
    analyzed_at: datetime


class URLHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    submitted_url: str
    normalized_url: str
    scheme: str
    hostname: str
    is_https: bool
    is_shortener: bool
    is_ip_host: bool
    has_homograph_risk: bool
    ssrf_blocked: bool
    risk_category: str
    risk_score: int
    confidence: float
    evidence_strength: str
    detected_indicators: list[dict]
    explanation: str
    recommendations: dict
    limitations: list[str]
    analysis_method: str
    created_at: datetime
