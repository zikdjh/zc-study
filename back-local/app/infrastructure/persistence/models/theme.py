"""SQLite ORM model for Local theme configurations."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base, JsonText
from .learning import utcnow


class ThemeConfigurationModel(Base):
    __tablename__ = "theme_configurations"

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    label: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    tokens: Mapped[dict[str, str]] = mapped_column(JsonText, nullable=False, default=dict)
    background: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
