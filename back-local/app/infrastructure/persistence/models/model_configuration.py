"""SQLite model for one-key-per-model Local configurations."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ModelConfigurationModel(Base):
    __tablename__ = "model_configurations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(24), nullable=False)
    adapter_id: Mapped[str] = mapped_column(String(80), nullable=False)
    protocol: Mapped[str | None] = mapped_column(String(24))
    api_format: Mapped[str | None] = mapped_column(String(32))
    context_window: Mapped[int | None] = mapped_column(Integer)
    compression_context_window: Mapped[int | None] = mapped_column(Integer)
    max_dimension: Mapped[int | None] = mapped_column(Integer)
    supports_images: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    base_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    model_id: Mapped[str] = mapped_column(String(240), nullable=False)
    api_key_cipher: Mapped[str | None] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
