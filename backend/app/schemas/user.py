"""User response schemas."""

from datetime import datetime

from pydantic import BaseModel, field_validator

from app.models.user import UserRole


class UserResponse(BaseModel):
    """Schema for user response after registration/login."""

    id: int
    email: str | None = None
    phone: str | None = None
    display_name: str | None = None
    avatar_url: str | None = None
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserPrivate(BaseModel):
    """Schema for private user profile (own view)."""

    id: int
    email: str | None = None
    phone: str | None = None
    display_name: str | None = None
    avatar_url: str | None = None
    bio: str | None = None
    role: UserRole
    is_active: bool
    created_at: datetime
    capsules_created: int = 0
    capsules_unlocked: int = 0
    capsules_collected: int = 0

    model_config = {"from_attributes": True}


class UserPublic(BaseModel):
    """Schema for public user profile (visible to other users). Per D-15."""

    id: int
    display_name: str | None = None
    avatar_url: str | None = None
    capsules_created: int = 0
    capsules_unlocked: int = 0
    capsules_collected: int = 0

    model_config = {"from_attributes": True}


class ProfileUpdate(BaseModel):
    """Schema for editing own profile. Per D-12."""

    display_name: str | None = None
    bio: str | None = None

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, v: str | None) -> str | None:
        if v is not None and len(v) > 100:
            raise ValueError("Display name must not exceed 100 characters")
        return v

    @field_validator("bio")
    @classmethod
    def validate_bio(cls, v: str | None) -> str | None:
        if v is not None and len(v) > 500:
            raise ValueError("Bio must not exceed 500 characters")
        return v


class ErrorResponse(BaseModel):
    """Unified error response format per D-17."""

    detail: str
    code: str
    field: str | None = None
