"""Pydantic schemas for Family Guardian, Community Intel, Education, Health, Notifications, and Admin."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.auth import EmailDeliveryStatus


class TrustedContactCreateRequest(BaseModel):
    contact_name: str = Field(min_length=2, max_length=120)
    contact_email: EmailStr
    relationship_label: str = Field(min_length=2, max_length=64)
    share_high_risk_alerts: bool = True
    share_incident_summary: bool = False


class TrustedContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    contact_name: str
    contact_email: str
    relationship_label: str
    status: str
    share_high_risk_alerts: bool
    share_incident_summary: bool
    created_at: datetime
    email_delivery: EmailDeliveryStatus | None = None


class CommunityReportCreateRequest(BaseModel):
    scam_category: str = Field(min_length=2, max_length=64)
    region: str = Field(default="India-General", max_length=64)
    pattern_summary: str = Field(min_length=10, max_length=2000)
    indicator_value: str | None = Field(default=None, max_length=255)


class CommunityReportModerateRequest(BaseModel):
    status: Literal["VALIDATED", "REJECTED"]
    review_note: str | None = Field(default=None, max_length=1000)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)


class CommunityReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scam_category: str
    region: str
    pattern_summary: str
    indicator_value: str | None
    status: str
    confidence: float
    review_note: str | None
    created_at: datetime


class QuizSubmitRequest(BaseModel):
    module_slug: str = Field(min_length=2, max_length=64)
    answers: list[int] = Field(min_length=1, max_length=10)


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    body: str
    category: str
    is_read: bool
    created_at: datetime


class AdminAuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    admin_user_id: uuid.UUID
    action: str
    target_type: str
    target_id: str
    detail: str
    created_at: datetime
