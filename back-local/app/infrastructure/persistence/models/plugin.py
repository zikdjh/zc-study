"""SQLite models for the Local plugin and Skill registry."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base, JsonText


def new_id() -> str:
    return str(uuid4())


def utcnow() -> datetime:
    return datetime.now(UTC)


class PluginPackageModel(Base):
    __tablename__ = "plugin_packages"

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    api_version: Mapped[str] = mapped_column(String(64), nullable=False)
    entrypoint: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="DISABLED")
    manifest: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)
    checksum: Mapped[str | None] = mapped_column(String(128))
    install_path: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PluginSkillModel(Base):
    __tablename__ = "plugin_skills"
    __table_args__ = (UniqueConstraint("plugin_id", "skill_id", name="uq_plugin_skill"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    plugin_id: Mapped[str] = mapped_column(ForeignKey("plugin_packages.id", ondelete="CASCADE"), nullable=False)
    skill_id: Mapped[str] = mapped_column(String(160), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    input_schema: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)
    output_schema: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)
    tools: Mapped[list[str]] = mapped_column(JsonText, nullable=False, default=list)
    confirmation: Mapped[str] = mapped_column(String(24), nullable=False, default="never")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class PluginPermissionModel(Base):
    __tablename__ = "plugin_permissions"
    __table_args__ = (UniqueConstraint("plugin_id", "permission", name="uq_plugin_permission"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    plugin_id: Mapped[str] = mapped_column(ForeignKey("plugin_packages.id", ondelete="CASCADE"), nullable=False)
    permission: Mapped[str] = mapped_column(String(64), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source: Mapped[str] = mapped_column(String(24), nullable=False, default="manifest")


class SkillRunModel(Base):
    __tablename__ = "skill_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    chat_run_id: Mapped[str | None] = mapped_column(ForeignKey("chat_runs.id", ondelete="CASCADE"))
    plugin_id: Mapped[str] = mapped_column(String(120), nullable=False)
    skill_id: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="QUEUED")
    requested_permissions: Mapped[list[str]] = mapped_column(JsonText, nullable=False, default=list)
    tool_calls: Mapped[list[dict[str, Any]]] = mapped_column(JsonText, nullable=False, default=list)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
