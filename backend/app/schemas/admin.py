"""Admin request/response schemas for dashboard endpoints."""

from datetime import datetime
from enum import Enum
from typing import Self

from pydantic import BaseModel, model_validator


class ProcessReportAction(str, Enum):
    """Actions for processing a report (D-18)."""

    dismiss = "dismiss"
    confirm = "confirm"


class ProcessReportRequest(BaseModel):
    """Schema for processing a report (D-18)."""

    action: ProcessReportAction
    delete_capsule: bool = False
    warn_creator: bool = False
    ban_creator: bool = False

    @model_validator(mode="after")
    def validate_confirm_action(self) -> Self:
        """At least one action must be true when action='confirm'."""
        if self.action == ProcessReportAction.confirm:
            if not any([self.delete_capsule, self.warn_creator, self.ban_creator]):
                raise ValueError(
                    "At least one action (delete_capsule, warn_creator, ban_creator) "
                    "must be true when action='confirm'"
                )
        return self


class ProcessReportResponse(BaseModel):
    """Schema for report processing response."""

    message: str
    report_id: int
    action_taken: str


class AdminLogResponse(BaseModel):
    """Schema for admin log response (D-19)."""

    id: int
    admin_id: int
    admin_name: str | None = None
    action_type: str
    target_type: str
    target_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class AdminLogListResponse(BaseModel):
    """Schema for paginated admin log list response."""

    items: list[AdminLogResponse]
    total: int
    page: int
    page_size: int


class UserSearchRequest(BaseModel):
    """Schema for searching users by ID, email, or phone."""

    query: str | None = None


class UserManageResponse(BaseModel):
    """Schema for user management response."""

    id: int
    display_name: str | None = None
    email: str
    phone: str | None = None
    created_at: datetime
    is_active: bool

    model_config = {"from_attributes": True}


class SystemStatsResponse(BaseModel):
    """Schema for system statistics response (D-20)."""

    total_users: int
    total_capsules: int
    daily_active_users: int
    daily_unlock_events: int
