"""Pydantic schemas for user profiles and account management."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.security import validate_password_strength

SUPPORTED_PREFERRED_LANGUAGES = (
    "auto",
    "en",
    "ta",
    "hi",
    "te",
    "ml",
    "kn",
    "bn",
    "mr",
    "gu",
)


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    role: Literal["USER", "ADMIN"]
    is_active: bool
    is_email_verified: bool
    preferred_language: str
    created_at: datetime
    updated_at: datetime


class UpdateProfileRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    preferred_language: str = Field(default="auto", max_length=32)

    @model_validator(mode="after")
    def validate_fields(self) -> "UpdateProfileRequest":
        cleaned_name = " ".join(self.full_name.split())
        if len(cleaned_name) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        self.full_name = cleaned_name
        lang = self.preferred_language.strip().lower()
        if lang not in SUPPORTED_PREFERRED_LANGUAGES:
            raise ValueError("Unsupported preferred language code.")
        self.preferred_language = lang
        return self


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_passwords(self) -> "ChangePasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirmation do not match.")
        if self.current_password == self.new_password:
            raise ValueError("New password must be different from the current password.")
        errors = validate_password_strength(self.new_password)
        if errors:
            raise ValueError(" ".join(errors))
        return self


class DeleteAccountRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)
