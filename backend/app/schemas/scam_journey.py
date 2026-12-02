"""Pydantic schemas for Scam Journey Intelligence & Relationship Graph (Modules 02 & 23)."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.validators import sanitize_text_input

INCIDENT_STATUSES = (
    "NEW",
    "ACTION_REQUIRED",
    "REPORTED",
    "FOLLOW_UP",
    "RESOLVED",
    "CLOSED",
)

EVIDENCE_TYPES = (
    "message_scan",
    "url",
    "phone",
    "email",
    "screenshot",
    "apk",
    "audio",
    "payment",
    "observation",
)


class IncidentCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=5, max_length=4000)
    suspected_category: str = Field(min_length=2, max_length=64)
    incident_date: datetime | None = None
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator("title", "description", "suspected_category", "notes")
    @classmethod
    def sanitize(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = sanitize_text_input(value).strip()
        return cleaned


class IncidentUpdateRequest(BaseModel):
    status: Literal["NEW", "ACTION_REQUIRED", "REPORTED", "FOLLOW_UP", "RESOLVED", "CLOSED"] | None = None
    notes: str | None = Field(default=None, max_length=4000)
    actions_taken: list[str] | None = None


class EvidenceCreateRequest(BaseModel):
    evidence_type: Literal[
        "message_scan",
        "url",
        "phone",
        "email",
        "screenshot",
        "apk",
        "audio",
        "payment",
        "observation",
    ]
    label: str = Field(min_length=2, max_length=160)
    raw_value: str = Field(min_length=1, max_length=10000)
    source: Literal["user_submitted", "module_scan"] = "user_submitted"
    is_verified: bool = False
    linked_scan_id: uuid.UUID | None = None
    observed_at: datetime | None = None

    @field_validator("label", "raw_value")
    @classmethod
    def sanitize(cls, value: str) -> str:
        cleaned = sanitize_text_input(value).strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned


class RelationshipCreateRequest(BaseModel):
    source_evidence_id: uuid.UUID
    target_evidence_id: uuid.UUID
    explanation: str = Field(min_length=5, max_length=1000)


class EvidenceItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_id: uuid.UUID
    evidence_type: str
    label: str
    raw_value: str
    source: str
    is_verified: bool
    extracted_indicators: dict
    linked_scan_id: uuid.UUID | None
    observed_at: datetime
    created_at: datetime


class RelationshipItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_id: uuid.UUID
    source_evidence_id: uuid.UUID
    target_evidence_id: uuid.UUID
    relationship_type: str
    confidence: float
    explanation: str
    is_validated: bool
    created_at: datetime


class TimelineEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_id: uuid.UUID
    event_type: str
    title: str
    detail: str
    event_at: datetime


class GraphNode(BaseModel):
    id: str
    kind: str
    label: str
    source: str
    verified: bool
    indicators: dict


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    relationship_type: str
    confidence: float
    explanation: str
    validated: bool


class IncidentSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    suspected_category: str
    status: str
    incident_date: datetime
    notes: str | None
    actions_taken: list[str]
    created_at: datetime
    updated_at: datetime


class IncidentDetailResponse(BaseModel):
    incident: IncidentSummaryResponse
    evidence: list[EvidenceItemResponse]
    relationships: list[RelationshipItemResponse]
    timeline: list[TimelineEventResponse]
    graph_nodes: list[GraphNode]
    graph_edges: list[GraphEdge]
    unverified_indicators: list[str]
    disclaimer: str
