"""Pydantic schemas for registration, login, token refresh, verification, and password reset."""

from pydantic import BaseModel, EmailStr, Field, model_validator

from app.core.security import validate_password_strength
from app.schemas.user import UserProfileResponse


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)
    accept_terms: bool

    @model_validator(mode="after")
    def validate_registration(self) -> "RegisterRequest":
        cleaned_name = " ".join(self.full_name.split())
        if len(cleaned_name) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        self.full_name = cleaned_name

        if not self.accept_terms:
            raise ValueError("You must accept the terms and privacy policy to register.")
        if self.password != self.confirm_password:
            raise ValueError("Password and confirm password do not match.")
        errors = validate_password_strength(self.password)
        if errors:
            raise ValueError(" ".join(errors))
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    remember_me: bool = False


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_reset(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Password and confirm password do not match.")
        errors = validate_password_strength(self.new_password)
        if errors:
            raise ValueError(" ".join(errors))
        return self


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=6, max_length=256)


class ResendVerificationRequest(BaseModel):
    email: EmailStr | None = None


class EmailDeliveryStatus(BaseModel):
    delivered: bool
    mode: str
    detail: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    csrf_token: str
    user: UserProfileResponse
    email_delivery: EmailDeliveryStatus | None = None


class MessageResponse(BaseModel):
    message: str
    email_delivery: EmailDeliveryStatus | None = None
