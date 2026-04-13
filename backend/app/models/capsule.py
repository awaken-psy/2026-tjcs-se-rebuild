import enum

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, Enum, Float, ForeignKey, Index, Integer, String, func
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
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    content: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    # GCJ-02 coordinate system (Chinese map standard)
    location = mapped_column(Geometry("POINT", srid=4326), nullable=False)
    geofence_radius: Mapped[float] = mapped_column(
        Float, default=100.0, server_default="100.0"
    )
    unlock_type: Mapped[UnlockType] = mapped_column(
        Enum(UnlockType), default=UnlockType.none, server_default="none"
    )
    unlock_at = mapped_column(DateTime, nullable=True)
    visibility: Mapped[Visibility] = mapped_column(
        Enum(Visibility), default=Visibility.private, server_default="private"
    )
    status: Mapped[CapsuleStatus] = mapped_column(
        Enum(CapsuleStatus), default=CapsuleStatus.draft, server_default="draft"
    )
    creator_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    created_at = mapped_column(DateTime, server_default=func.now())
    updated_at = mapped_column(DateTime, onupdate=func.now(), nullable=True)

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

    __table_args__ = (
        Index("idx_capsules_location", location, postgresql_using="gist"),
    )
