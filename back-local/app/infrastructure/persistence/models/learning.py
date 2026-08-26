"""SQLite ORM models for profile-centered learning data."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base, JsonText


def new_id() -> str:
    return str(uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class ProfileCategoryModel(Base, TimestampMixin):
    __tablename__ = "profile_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    built_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    profiles: Mapped[list[LearningProfileModel]] = relationship(back_populates="category")


class LearningProfileModel(Base, TimestampMixin):
    __tablename__ = "learning_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    category_id: Mapped[str | None] = mapped_column(ForeignKey("profile_categories.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="ACTIVE")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    dimensions: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)
    stats: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)
    last_conversation_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    category: Mapped[ProfileCategoryModel | None] = relationship(back_populates="profiles")
    conversations: Mapped[list[LearningConversationModel]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    signals: Mapped[list[ProfileSignalModel]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    snapshots: Mapped[list[ProfileSnapshotModel]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    paths: Mapped[list[LearningPathModel]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    resources: Mapped[list[ProfileResourceLinkModel]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    tutor_sessions: Mapped[list[TutorSessionModel]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    assessments: Mapped[list[AssessmentReportModel]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )


class LearningConversationModel(Base, TimestampMixin):
    __tablename__ = "learning_conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    profile_id: Mapped[str] = mapped_column(ForeignKey("learning_profiles.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False, default="PROFILE_BUILDING")
    title: Mapped[str | None] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="ACTIVE")
    message_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    profile: Mapped[LearningProfileModel] = relationship(back_populates="conversations")
    messages: Mapped[list[ConversationMessageModel]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="ConversationMessageModel.sequence"
    )


class ConversationMessageModel(Base):
    __tablename__ = "conversation_messages"
    __table_args__ = (UniqueConstraint("conversation_id", "sequence", name="uq_message_sequence"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("learning_conversations.id", ondelete="CASCADE"), nullable=False
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    role: Mapped[str] = mapped_column(String(24), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    message_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JsonText, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    conversation: Mapped[LearningConversationModel] = relationship(back_populates="messages")


class ProfileSignalModel(Base):
    __tablename__ = "profile_signals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    profile_id: Mapped[str] = mapped_column(ForeignKey("learning_profiles.id", ondelete="CASCADE"), nullable=False)
    message_id: Mapped[str | None] = mapped_column(ForeignKey("conversation_messages.id", ondelete="SET NULL"))
    dimension: Mapped[str] = mapped_column(String(40), nullable=False)
    value: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    evidence: Mapped[str | None] = mapped_column(Text)
    operation: Mapped[str] = mapped_column(String(16), nullable=False, default="UPSERT")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    profile: Mapped[LearningProfileModel] = relationship(back_populates="signals")


class ProfileSnapshotModel(Base):
    __tablename__ = "profile_snapshots"
    __table_args__ = (UniqueConstraint("profile_id", "version", name="uq_profile_version"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    profile_id: Mapped[str] = mapped_column(ForeignKey("learning_profiles.id", ondelete="CASCADE"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    dimensions: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)
    change_reason: Mapped[str | None] = mapped_column(String(240))
    source_message_id: Mapped[str | None] = mapped_column(ForeignKey("conversation_messages.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    profile: Mapped[LearningProfileModel] = relationship(back_populates="snapshots")


class LearningPathModel(Base, TimestampMixin):
    __tablename__ = "learning_paths"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    profile_id: Mapped[str] = mapped_column(ForeignKey("learning_profiles.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="DRAFT")
    progress_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    path_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JsonText, nullable=False, default=dict)

    profile: Mapped[LearningProfileModel] = relationship(back_populates="paths")
    nodes: Mapped[list[LearningPathNodeModel]] = relationship(
        back_populates="path", cascade="all, delete-orphan", order_by="LearningPathNodeModel.position"
    )


class LearningPathNodeModel(Base, TimestampMixin):
    __tablename__ = "learning_path_nodes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    path_id: Mapped[str] = mapped_column(ForeignKey("learning_paths.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    knowledge_point: Mapped[str | None] = mapped_column(String(160))
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PENDING")
    progress_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    prerequisites: Mapped[list[str]] = mapped_column(JsonText, nullable=False, default=list)
    node_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JsonText, nullable=False, default=dict)

    path: Mapped[LearningPathModel] = relationship(back_populates="nodes")


class KnowledgeResourceModel(Base, TimestampMixin):
    __tablename__ = "knowledge_resources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    resource_type: Mapped[str] = mapped_column(String(32), nullable=False)
    origin: Mapped[str] = mapped_column(String(24), nullable=False, default="GENERATED")
    storage_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="REMOTE_REFERENCE")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="ACTIVE")
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    content: Mapped[str | None] = mapped_column(Text)
    relative_path: Mapped[str | None] = mapped_column(String(1024))
    source_url: Mapped[str | None] = mapped_column(String(2048))
    canonical_url: Mapped[str | None] = mapped_column(String(2048))
    source_site: Mapped[str | None] = mapped_column(String(240))
    author: Mapped[str | None] = mapped_column(String(240))
    published_at: Mapped[str | None] = mapped_column(String(64))
    preview_url: Mapped[str | None] = mapped_column(String(2048))
    thumbnail_path: Mapped[str | None] = mapped_column(String(1024))
    folder: Mapped[str | None] = mapped_column(String(160))
    tags: Mapped[list[str]] = mapped_column(JsonText, nullable=False, default=list)
    sha256: Mapped[str | None] = mapped_column(String(64))
    mime_type: Mapped[str | None] = mapped_column(String(120))
    size_bytes: Mapped[int | None] = mapped_column(Integer)
    page_count: Mapped[int | None] = mapped_column(Integer)
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    is_favorite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source_agent: Mapped[str | None] = mapped_column(String(80))
    resource_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JsonText, nullable=False, default=dict)
    generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    profiles: Mapped[list[ProfileResourceLinkModel]] = relationship(
        back_populates="resource", cascade="all, delete-orphan"
    )


class ProfileResourceLinkModel(Base):
    __tablename__ = "profile_resource_links"

    profile_id: Mapped[str] = mapped_column(ForeignKey("learning_profiles.id", ondelete="CASCADE"), primary_key=True)
    resource_id: Mapped[str] = mapped_column(ForeignKey("knowledge_resources.id", ondelete="CASCADE"), primary_key=True)
    relation: Mapped[str] = mapped_column(String(24), nullable=False, default="RELATED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    profile: Mapped[LearningProfileModel] = relationship(back_populates="resources")
    resource: Mapped[KnowledgeResourceModel] = relationship(back_populates="profiles")


class TutorSessionModel(Base, TimestampMixin):
    __tablename__ = "tutor_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    profile_id: Mapped[str] = mapped_column(ForeignKey("learning_profiles.id", ondelete="CASCADE"), nullable=False)
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("learning_conversations.id", ondelete="SET NULL"))
    topic: Mapped[str | None] = mapped_column(String(240))
    mode: Mapped[str] = mapped_column(String(24), nullable=False, default="SOCRATIC")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="ACTIVE")
    context: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)

    profile: Mapped[LearningProfileModel] = relationship(back_populates="tutor_sessions")


class AssessmentReportModel(Base):
    __tablename__ = "assessment_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    profile_id: Mapped[str] = mapped_column(ForeignKey("learning_profiles.id", ondelete="CASCADE"), nullable=False)
    assessment_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scores: Mapped[dict[str, Any]] = mapped_column(JsonText, nullable=False, default=dict)
    recommendations: Mapped[list[str]] = mapped_column(JsonText, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    profile: Mapped[LearningProfileModel] = relationship(back_populates="assessments")
