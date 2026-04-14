"""Schemas for checkin (location trigger) and unlock operations.

Per D-08 to D-13, D-21 to D-24: location-triggered unlock APIs.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator

from app.models.capsule import CapsuleStatus, UnlockType, Visibility


class CheckinRequest(BaseModel):
    """Request schema for user location check-in (D-08, D-09).

    Per D-09: GPS coordinates in GCJ-02 coordinate system.
    """

    latitude: float
    longitude: float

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


class UnlockableCapsulePreview(BaseModel):
    """Preview of an unlockable capsule for nearby check-in response (D-24).

    Per D-24: Only title + tags + distance returned, content hidden until unlocked.
    """

    id: int
    title: str
    tags: list[str] | None = None
    unlock_type: UnlockType
    distance_meters: float
    geofence_radius: float

    model_config = {"from_attributes": True}


class CheckinResponse(BaseModel):
    """Response schema for check-in (D-22, D-23, D-24).

    Returns list of capsules the user can unlock at current location.
    """

    nearby_unlockable: list[UnlockableCapsulePreview]


class BatchUnlockRequest(BaseModel):
    """Request schema for batch unlock operation (D-11, D-13).

    User submits capsule IDs they want to unlock and their current location.
    """

    capsule_ids: list[int]
    latitude: float
    longitude: float

    @field_validator("capsule_ids")
    @classmethod
    def validate_not_empty(cls, v: list[int]) -> list[int]:
        if len(v) == 0:
            raise ValueError("capsule_ids cannot be empty")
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


class MediaRefResponse(BaseModel):
    """Simplified media reference for unlocked capsule content."""

    id: int
    object_key: str
    content_type: str | None = None
    order: int = 0

    model_config = {"from_attributes": True}


class UnlockedCapsuleContent(BaseModel):
    """Full content of an unlocked capsule (D-11, D-12).

    Returned after successful unlock, includes all content.
    """

    id: int
    title: str
    content: str | None = None
    latitude: float
    longitude: float
    tags: list[str] | None = None
    visibility: Visibility
    unlock_type: UnlockType
    creator_id: int | None = None
    views_count: int = 0
    likes_count: int = 0
    unlocks_count: int = 0
    created_at: datetime
    updated_at: datetime | None = None
    media_refs: list[MediaRefResponse] | None = None

    model_config = {"from_attributes": True}


class FailedUnlock(BaseModel):
    """Record of a failed unlock attempt."""

    capsule_id: int
    reason: str


class BatchUnlockResponse(BaseModel):
    """Response schema for batch unlock operation (D-11, D-13).

    Returns list of successfully unlocked capsules and failed ones.
    """

    unlocked: list[UnlockedCapsuleContent]
    failed: list[FailedUnlock]
