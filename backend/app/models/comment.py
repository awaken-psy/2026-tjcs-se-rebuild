from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    capsule_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("capsules.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    content: Mapped[str] = mapped_column(String(500), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("comments.id"), nullable=True
    )
    created_at = mapped_column(DateTime, server_default=func.now())

    # Relationships
    capsule = relationship("Capsule", back_populates="comments")
    user = relationship("User", back_populates="comments")
    # Self-referential: parent is the comment this replies to
    parent = relationship("Comment", remote_side=[id], backref="replies")
    # replies is created via backref from parent relationship
