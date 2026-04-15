"""Admin log model for audit trail of administrative actions."""

import enum

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AdminActionType(str, enum.Enum):
    """Types of administrative actions for audit trail (D-17, D-18, D-19)."""

    report_dismiss = "report_dismiss"
    report_confirm_capsule_delete = "report_confirm_capsule_delete"
    report_confirm_user_warn = "report_confirm_user_warn"
    report_confirm_user_ban = "report_confirm_user_ban"
    user_ban = "user_ban"
    user_unban = "user_unban"


class AdminLog(Base):
    """Audit log for administrative actions (D-17, D-18, D-19)."""

    __tablename__ = "admin_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    action_type: Mapped[AdminActionType] = mapped_column(
        Enum(AdminActionType), nullable=False
    )
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)  # "report", "user", "capsule"
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at = mapped_column(DateTime, server_default=func.now())

    # Relationships
    admin = relationship("User", backref="admin_logs")
