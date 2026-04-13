"""Media request/response schemas for image upload flow."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator


class PresignRequest(BaseModel):
    """Request schema for obtaining a presigned PUT URL."""

    filename: str
    content_type: Literal["image/jpeg", "image/png"]

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, v: str) -> str:
        """Reject path traversal attempts (security - T-04-01)."""
        if "/" in v or "\\" in v or ".." in v:
            raise ValueError("Invalid filename")
        return v


class PresignResponse(BaseModel):
    """Response schema containing presigned upload URL and metadata."""

    upload_url: str
    object_key: str
    expires_at: datetime


class ConfirmUploadRequest(BaseModel):
    """Request schema to confirm an upload completed successfully."""

    object_key: str


class MediaResponse(BaseModel):
    """Response schema for a media reference."""

    id: int
    capsule_id: int
    object_key: str
    content_type: str | None = None
    size: int | None = None
    order: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class MediaListResponse(BaseModel):
    """Response schema for paginated media list."""

    items: list[MediaResponse]
    total: int


class ReorderRequest(BaseModel):
    """Request schema for batch reordering media items."""

    media_ids: list[int]

    @field_validator("media_ids")
    @classmethod
    def validate_not_empty(cls, v: list[int]) -> list[int]:
        """media_ids must not be empty."""
        if len(v) == 0:
            raise ValueError("media_ids cannot be empty")
        return v

    @field_validator("media_ids")
    @classmethod
    def validate_unique(cls, v: list[int]) -> list[int]:
        """media_ids must not contain duplicates."""
        if len(v) != len(set(v)):
            raise ValueError("media_ids must not contain duplicates")
        return v


class AvatarPresignRequest(BaseModel):
    """Request schema for obtaining a presigned URL for avatar upload."""

    filename: str
    content_type: Literal["image/jpeg", "image/png"]

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, v: str) -> str:
        """Reject path traversal attempts (security - defense in depth)."""
        if "/" in v or "\\" in v or ".." in v:
            raise ValueError("Invalid filename")
        return v


class AvatarConfirmRequest(BaseModel):
    """Request schema to confirm avatar upload."""

    object_key: str
