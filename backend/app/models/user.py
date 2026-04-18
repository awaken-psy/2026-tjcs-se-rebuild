import enum

from sqlalchemy import Boolean, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserRole(str, enum.Enum):
    user = "user"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True, index=True
    )
    phone: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole), default=UserRole.user, server_default="user"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
    # Account lockout fields per D-08
    failed_login_attempts: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    locked_until = mapped_column(DateTime, nullable=True)
    # Profile fields per D-12
    bio: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Stat cache fields for performance optimization
    capsules_created: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    capsules_unlocked: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    capsules_collected: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    # Timestamps
    created_at = mapped_column(DateTime, server_default=func.now())
    updated_at = mapped_column(DateTime, onupdate=func.now(), nullable=True)

    # Relationships
    capsules = relationship("Capsule", back_populates="creator", lazy="selectin")
    comments = relationship("Comment", back_populates="user", lazy="selectin")
    likes = relationship("Like", back_populates="user", lazy="selectin")
    reports = relationship("Report", back_populates="reporter", lazy="selectin")
    device_tokens = relationship("DeviceToken", back_populates="user", lazy="selectin")
    bookmarks = relationship(
        "Bookmark", back_populates="user", cascade="all, delete-orphan", lazy="selectin"
    )
    # Friendship relationships (bidirectional)
    friendships_requested = relationship(
        "Friendship",
        foreign_keys="Friendship.requester_id",
        back_populates="requester",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    friendships_received = relationship(
        "Friendship",
        foreign_keys="Friendship.accepter_id",
        back_populates="accepter",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
