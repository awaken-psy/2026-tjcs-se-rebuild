"""Bookmark request/response schemas."""

from datetime import datetime

from pydantic import BaseModel


class BookmarkCreate(BaseModel):
    """Schema for creating a bookmark (collecting a capsule)."""

    capsule_id: int


class BookmarkResponse(BaseModel):
    """Schema for bookmark response."""

    id: int
    user_id: int
    capsule_id: int
    created_at: datetime

    model_config = {"from_attributes": True}
