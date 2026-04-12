"""User response schemas."""

from datetime import datetime

from pydantic import BaseModel

from app.models.user import UserRole


class UserResponse(BaseModel):
    """Schema for user response after registration/login."""

    id: int
    email: str
    phone: str | None = None
    display_name: str | None = None
    avatar_url: str | None = None
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserPublic(BaseModel):
    """Schema for public user profile (visible to other users)."""

    id: int
    display_name: str | None = None
    avatar_url: str | None = None
    capsules_created: int = 0
    capsules_unlocked: int = 0
    capsules_collected: int = 0


class ErrorResponse(BaseModel):
    """Unified error response format per D-17."""

    detail: str
    code: str
    field: str | None = None
