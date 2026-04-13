"""CapsuleView model for view tracking with debounce support."""

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CapsuleView(Base):
    """Tracks when a user last viewed a capsule. Used for view count debounce."""

    __tablename__ = "capsule_views"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    capsule_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("capsules.id"), nullable=False
    )
    viewed_at = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Unique constraint: one record per user-capsule pair (updated on re-view)
    __table_args__ = (
        UniqueConstraint("user_id", "capsule_id", name="uq_capsule_view_user_capsule"),
    )
