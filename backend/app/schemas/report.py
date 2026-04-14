"""Report request/response schemas."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, field_validator


class ReportReason(str, Enum):
    """Preset reasons for reporting a capsule (D-06)."""

    SPAM = "SPAM"  # 垃圾广告
    FALSE_INFO = "FALSE_INFO"  # 虚假信息
    INAPPROPRIATE = "INAPPROPRIATE"  # 不当内容
    COPYRIGHT = "COPYRIGHT"  # 侵权内容
    OTHER = "OTHER"  # 其他


class ReportCreate(BaseModel):
    """Schema for creating a report."""

    capsule_id: int
    reason: ReportReason
    details: str | None = None

    @field_validator("details")
    @classmethod
    def validate_details_for_other(cls, v, info):
        """Details is required when reason is OTHER."""
        if info.data.get("reason") == ReportReason.OTHER and not v:
            raise ValueError("details is required when reason is OTHER")
        return v


class ReportResponse(BaseModel):
    """Schema for report response."""

    id: int
    capsule_id: int
    capsule_title: str | None = None
    reporter_id: int
    reason: str
    details: str | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportListResponse(BaseModel):
    """Schema for paginated report list response."""

    items: list[ReportResponse]
    total: int
    page: int
    page_size: int
