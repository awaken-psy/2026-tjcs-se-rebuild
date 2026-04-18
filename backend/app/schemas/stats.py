"""Statistics schemas for capsule access tracking."""

from datetime import datetime

from pydantic import BaseModel


class CapsuleStats(BaseModel):
    """Statistics for a single capsule."""

    capsule_id: int
    title: str
    content: str | None = None
    views_count: int = 0
    likes_count: int = 0
    unlocks_count: int = 0
    last_viewed_at: datetime | None = None


class CapsuleStatsResponse(BaseModel):
    """Statistics response for all of a user's capsules."""

    items: list[CapsuleStats]
    total_capsules: int
