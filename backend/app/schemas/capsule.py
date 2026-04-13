"""Capsule request/response schemas with cross-field validation."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator, model_validator

from app.models.capsule import CapsuleStatus, UnlockType, Visibility


class CapsuleCreate(BaseModel):
    """Schema for creating a new capsule."""

    title: str
    content: str | None = None
    latitude: float  # GCJ-02 coordinate
    longitude: float  # GCJ-02 coordinate
    elevation: float | None = None
    geofence_radius: float = 100.0
    tags: list[str] | None = None
    visibility: Visibility = Visibility.private
    unlock_type: UnlockType = UnlockType.none
    unlock_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        if len(v) > 200:
            raise ValueError("Title must not exceed 200 characters")
        if len(v) < 1:
            raise ValueError("Title is required")
        return v

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str | None) -> str | None:
        if v is not None and len(v) > 2000:
            raise ValueError("Content must not exceed 2000 characters")
        return v

    @field_validator("geofence_radius")
    @classmethod
    def validate_geofence_radius(cls, v: float) -> float:
        if v < 100 or v > 1000:
            raise ValueError("Geofence radius must be between 100m and 1000m")
        return v

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v: list[str] | None) -> list[str] | None:
        if v is not None and len(v) > 10:
            raise ValueError("Maximum 10 tags allowed")
        return v

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, v: float) -> float:
        if v < -90 or v > 90:
            raise ValueError("Latitude must be between -90 and 90")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, v: float) -> float:
        if v < -180 or v > 180:
            raise ValueError("Longitude must be between -180 and 180")
        return v

    @model_validator(mode="after")
    def validate_unlock_conditions(self) -> "CapsuleCreate":
        """
        Cross-field validation for unlock_type and unlock_at. Per D-12, D-13.

        - unlock_type="time" REQUIRES unlock_at to be set
        - unlock_type="none" or "location" should clear unlock_at (ignored)
        """
        if self.unlock_type == UnlockType.time and self.unlock_at is None:
            raise ValueError("unlock_at is required when unlock_type is 'time'")
        return self


class CapsuleUpdate(BaseModel):
    """Schema for updating a capsule. All fields optional."""

    title: str | None = None
    content: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    elevation: float | None = None
    geofence_radius: float | None = None
    tags: list[str] | None = None
    visibility: Visibility | None = None
    unlock_type: UnlockType | None = None
    unlock_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str | None) -> str | None:
        if v is not None and len(v) > 200:
            raise ValueError("Title must not exceed 200 characters")
        if v is not None and len(v) < 1:
            raise ValueError("Title is required")
        return v

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str | None) -> str | None:
        if v is not None and len(v) > 2000:
            raise ValueError("Content must not exceed 2000 characters")
        return v

    @field_validator("geofence_radius")
    @classmethod
    def validate_geofence_radius(cls, v: float | None) -> float | None:
        if v is not None and (v < 100 or v > 1000):
            raise ValueError("Geofence radius must be between 100m and 1000m")
        return v

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v: list[str] | None) -> list[str] | None:
        if v is not None and len(v) > 10:
            raise ValueError("Maximum 10 tags allowed")
        return v

    @model_validator(mode="after")
    def validate_unlock_conditions(self) -> "CapsuleUpdate":
        """Same cross-field validation for updates."""
        if self.unlock_type == UnlockType.time and self.unlock_at is None:
            raise ValueError("unlock_at is required when unlock_type is 'time'")
        return self


class CapsuleResponse(BaseModel):
    """Schema for capsule response."""

    id: int
    title: str
    content: str | None = None
    latitude: float  # Derived from location geometry
    longitude: float  # Derived from location geometry
    elevation: float | None = None
    geofence_radius: float
    tags: list[str] | None = None
    visibility: Visibility
    unlock_type: UnlockType
    unlock_at: datetime | None = None
    status: CapsuleStatus
    creator_id: int | None = None
    views_count: int = 0
    likes_count: int = 0
    unlocks_count: int = 0
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


class CapsuleListResponse(BaseModel):
    """Schema for paginated capsule list response."""

    items: list[CapsuleResponse]
    total: int
    page: int
    page_size: int