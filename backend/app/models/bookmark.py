from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Bookmark(Base):
    __tablename__ = "bookmarks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    capsule_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("capsules.id", ondelete="CASCADE"), nullable=False
    )
    created_at = mapped_column(DateTime, server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="bookmarks")
    capsule = relationship("Capsule", back_populates="bookmarks")

    __table_args__ = (
        UniqueConstraint("user_id", "capsule_id", name="uq_bookmarks_user_capsule"),
    )
