"""SQLite model for encrypted Local runtime settings."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SystemSettingModel(Base):
    __tablename__ = "system_settings"

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    value_cipher: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
