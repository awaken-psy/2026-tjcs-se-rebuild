import enum

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Platform(str, enum.Enum):
    ios = "ios"
    android = "android"


class DeviceToken(Base):
    __tablename__ = "device_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token: Mapped[str] = mapped_column(String(255), nullable=False)
    platform: Mapped[Platform | None] = mapped_column(Enum(Platform), nullable=True)
    created_at = mapped_column(DateTime, server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="device_tokens")

    __table_args__ = (UniqueConstraint("token", name="uq_device_tokens_token"),)
