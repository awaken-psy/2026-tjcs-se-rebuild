"""Like request/response schemas."""

from pydantic import BaseModel


class LikeToggleResponse(BaseModel):
    """Schema for like toggle response. Per D-04: only count returned, no user list."""

    liked: bool
    likes_count: int

    model_config = {"from_attributes": True}
