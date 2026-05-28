"""Map API request/response schemas with bbox validation."""
from datetime import datetime

from pydantic import BaseModel, field_validator, model_validator

from app.models.capsule import CapsuleStatus, UnlockType


class MapCapsulesRequest(BaseModel):
    """Request schema for GET /map/capsules bounding box query."""

    sw_lat: float
    sw_lng: float
    ne_lat: float
    ne_lng: float
    zoom: int = 14
    tags: str | None = None  # Comma-separated tags
    status: CapsuleStatus | None = None

    @field_validator("sw_lat", "ne_lat")
    @classmethod
    def validate_latitude(cls, v: float) -> float:
        if v < -90 or v > 90:
            raise ValueError("Latitude must be between -90 and 90")
        return v

    @field_validator("sw_lng", "ne_lng")
    @classmethod
    def validate_longitude(cls, v: float) -> float:
        if v < -180 or v > 180:
            raise ValueError("Longitude must be between -180 and 180")
        return v

    @field_validator("zoom")
    @classmethod
    def validate_zoom(cls, v: int) -> int:
        if v < 1 or v > 20:
            raise ValueError("Zoom must be between 1 and 20")
        return v

    @model_validator(mode="after")
    def validate_bbox_order(self) -> "MapCapsulesRequest":
        if self.sw_lat >= self.ne_lat:
            raise ValueError("sw_lat must be less than ne_lat")
        if self.sw_lng >= self.ne_lng:
            raise ValueError("sw_lng must be less than ne_lng")
        return self

    @model_validator(mode="after")
    def validate_bbox_size(self) -> "MapCapsulesRequest":
        lat_span = self.ne_lat - self.sw_lat
        lng_span = self.ne_lng - self.sw_lng
        if lat_span > 0.1:
            raise ValueError("Bbox latitude span too large (max ~10km)")
        if lng_span > 0.1:
            raise ValueError("Bbox longitude span too large (max ~10km)")
        return self

    def get_tags_list(self) -> list[str] | None:
        if self.tags is None:
            return None
        return [t.strip() for t in self.tags.split(",") if t.strip()]


class MapCapsuleItem(BaseModel):
    id: int
    title: str
    latitude: float
    longitude: float
    tags: list[str] | None = None
    status: CapsuleStatus
    unlock_type: UnlockType
    visibility: str

    model_config = {"from_attributes": True}


class MapCapsulesResponse(BaseModel):
    capsules: list[MapCapsuleItem]
    total: int


class MapCapsuleSummary(BaseModel):
    id: int
    title: str
    tags: list[str] | None = None
    status: CapsuleStatus
    unlock_type: UnlockType
    visibility: str
    created_at: datetime
    latitude: float = 0
    longitude: float = 0
    distance_meters: float | None = None
    geofence_radius: float = 100
    unlock_at: datetime | None = None
    # Interaction data
    likes_count: int = 0
    comments_count: int = 0
    is_liked: bool = False
    is_bookmarked: bool = False

    model_config = {"from_attributes": True}
