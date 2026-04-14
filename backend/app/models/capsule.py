import enum
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UnlockType(str, enum.Enum):
    time = "time"
    location = "location"
    none = "none"


class Visibility(str, enum.Enum):
    private = "private"
    friends = "friends"
    public = "public"


class CapsuleStatus(str, enum.Enum):
    draft = "draft"
    pending = "pending"
    published = "published"
    unlocked = "unlocked"


class Capsule(Base):
    __tablename__ = "capsules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    # GCJ-02 coordinate system (Chinese map standard)
    location = mapped_column(Geometry("POINT", srid=4326), nullable=False)
    geofence_radius: Mapped[float] = mapped_column(
        Float, default=100.0, server_default="100.0"
    )
    unlock_type: Mapped[UnlockType] = mapped_column(
        Enum(UnlockType), default=UnlockType.none, server_default="none"
    )
    unlock_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    visibility: Mapped[Visibility] = mapped_column(
        Enum(Visibility), default=Visibility.private, server_default="private"
    )
    status: Mapped[CapsuleStatus] = mapped_column(
        Enum(CapsuleStatus), default=CapsuleStatus.draft, server_default="draft"
    )
    creator_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=func.now(), nullable=True
    )

    # Soft delete fields (D-23, D-24)
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Counter fields (D-20, D-21, D-22)
    views_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    likes_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    unlocks_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )

    # Additional fields (D-31, D-32)
    elevation: Mapped[float | None] = mapped_column(Float, nullable=True)
    tags: Mapped[list[str] | None] = mapped_column(
        String, nullable=True
    )  # PostgreSQL ARRAY stored as JSON string in SQLite dev

    # Relationships
    creator = relationship("User", back_populates="capsules")
    media_refs = relationship(
        "MediaRef",
        back_populates="capsule",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    comments = relationship(
        "Comment",
        back_populates="capsule",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    likes = relationship(
        "Like", back_populates="capsule", cascade="all, delete-orphan", lazy="selectin"
    )
    reports = relationship(
        "Report",
        back_populates="capsule",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    bookmarks = relationship(
        "Bookmark",
        back_populates="capsule",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_capsules_location", location, postgresql_using="gist"),
    )
