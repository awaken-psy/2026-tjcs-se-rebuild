"""Authentication request/response schemas."""

import re

from pydantic import BaseModel, EmailStr, field_validator


class UserCreateEmail(BaseModel):
    """Schema for email registration request."""

    email: EmailStr
    password: str
    display_name: str | None = None

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class UserCreatePhone(BaseModel):
    """Schema for phone registration request."""

    phone: str
    verification_code: str
    password: str
    display_name: str | None = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        if not re.match(r"^1[3-9]\d{9}$", v):
            raise ValueError("Invalid phone number format")
        return v

    @field_validator("verification_code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        if not re.match(r"^\d{4}$", v):
            raise ValueError("Verification code must be 4 digits")
        return v

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class SMSCodeRequest(BaseModel):
    """Schema for SMS code request."""

    phone: str

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        if not re.match(r"^1[3-9]\d{9}$", v):
            raise ValueError("Invalid phone number format")
        return v


class UserLogin(BaseModel):
    """Schema for login request supporting multiple methods."""

    email: EmailStr | None = None
    phone: str | None = None
    password: str | None = None
    verification_code: str | None = None


class TokenPair(BaseModel):
    """Schema for JWT token pair response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthResponse(BaseModel):
    """Schema for login/register response with user and tokens."""

    id: int
    email: str
    phone: str | None = None
    display_name: str | None = None
    role: str
    created_at: str
    access_token: str
    refresh_token: str


class PasswordResetRequest(BaseModel):
    """Schema for password reset request."""

    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """Schema for password reset confirmation."""

    token: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v
