"""Friendship model for bidirectional friend relationships."""

import enum
from datetime import datetime, timedelta, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class FriendshipStatus(str, enum.Enum):
    """Friendship status enum per D-12."""

    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"


class Friendship(Base):
    """
    Friendship model for bidirectional friend relationships.

    Per D-12: Bidirectional confirmation - A sends, B accepts.
    Per D-13: User can send friend request to another user.
    Per D-16: Friend requests expire after 7 days.
    Per D-17: No cooldown after rejection - can resend.
    Per D-18: Silent deletion - no notification on remove.
    Per D-20: No friend count limit.
    """

    __tablename__ = "friendships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    requester_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    accepter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    status: Mapped[FriendshipStatus] = mapped_column(
        Enum(FriendshipStatus),
        default=FriendshipStatus.pending,
        server_default="pending",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    requester = relationship("User", foreign_keys=[requester_id], lazy="selectin")
    accepter = relationship("User", foreign_keys=[accepter_id], lazy="selectin")

    __table_args__ = (
        UniqueConstraint("requester_id", "accepter_id", name="uq_friendship_pair"),
    )

    def is_expired(self) -> bool:
        """
        Check if the friend request has expired (7 days per D-16).

        Only pending requests can expire.
        """
        if self.status != FriendshipStatus.pending:
            return False
        expiry_time = self.created_at + timedelta(days=7)
        return datetime.now(timezone.utc) > expiry_time
