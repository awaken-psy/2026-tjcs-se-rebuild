"""Comment request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    """Schema for creating a comment on a capsule."""

    capsule_id: int
    content: str = Field(..., max_length=500, description="Comment content (max 500 chars)")
    parent_id: int | None = Field(None, description="Parent comment ID for nested replies")


class CommentResponse(BaseModel):
    """Schema for comment response."""

    id: int
    capsule_id: int
    user_id: int | None
    content: str
    parent_id: int | None
    created_at: datetime
    user_display_name: str | None
    user_avatar_url: str | None

    model_config = {"from_attributes": True}


class CommentReplyResponse(BaseModel):
    """Schema for nested reply within comment response."""

    id: int
    capsule_id: int
    user_id: int | None
    content: str
    parent_id: int | None
    created_at: datetime
    user_display_name: str | None
    user_avatar_url: str | None

    model_config = {"from_attributes": True}


class CommentWithRepliesResponse(BaseModel):
    """Schema for comment with nested replies."""

    id: int
    capsule_id: int
    user_id: int | None
    content: str
    parent_id: int | None
    created_at: datetime
    user_display_name: str | None
    user_avatar_url: str | None
    replies: list["CommentReplyResponse"] = []

    model_config = {"from_attributes": True}


class CommentListResponse(BaseModel):
    """Schema for paginated comment list response."""

    items: list[CommentWithRepliesResponse]
    total: int
    page: int
    page_size: int
