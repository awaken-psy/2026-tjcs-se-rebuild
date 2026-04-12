from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MediaRef(Base):
    __tablename__ = "media_refs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    capsule_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("capsules.id", ondelete="CASCADE"), nullable=False
    )
    object_key: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at = mapped_column(DateTime, server_default=func.now())

    # Relationships
    capsule = relationship("Capsule", back_populates="media_refs")
