"""Friendship request/response schemas."""

from datetime import datetime

from pydantic import BaseModel


class FriendRequestCreate(BaseModel):
    """Schema for sending a friend request."""

    target_user_id: int


class UserInfo(BaseModel):
    """Basic user info for friendship responses."""

    id: int
    display_name: str | None
    avatar_url: str | None

    model_config = {"from_attributes": True}


class FriendshipResponse(BaseModel):
    """Schema for friendship response."""

    id: int
    requester_id: int
    accepter_id: int
    status: str
    created_at: datetime
    user_info: UserInfo | None = None  # The other user in the friendship

    model_config = {"from_attributes": True}


class FriendListResponse(BaseModel):
    """Schema for paginated friend list response."""

    items: list[FriendshipResponse]
    total: int
    page: int
    page_size: int
