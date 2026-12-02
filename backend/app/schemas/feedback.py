"""Pydantic schemas for authenticated message feedback and misclassification reporting."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.validators import sanitize_text_input

FeedbackTypeLiteral = Literal[
    "accurate",
    "false_positive",
    "false_negative",
    "unclear_explanation",
    "other",
]


class MessageFeedbackRequest(BaseModel):
    scan_id: uuid.UUID
    feedback_type: FeedbackTypeLiteral
    comment: str | None = Field(default=None, max_length=1500)

    @field_validator("comment")
    @classmethod
    def sanitize_comment(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = sanitize_text_input(value).strip()
        return cleaned or None


class MessageFeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scan_id: uuid.UUID
    user_id: uuid.UUID
    feedback_type: str
    comment: str | None
    created_at: datetime
