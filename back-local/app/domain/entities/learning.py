"""Pure domain entities used by the Local learning workspace.

The entities intentionally keep flexible profile dimensions and agent output as
JSON-compatible dictionaries.  SQLite is the source of truth; Zvec and
DiskCache only hold derived data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class ProfileCategory:
    id: UUID = field(default_factory=uuid4)
    name: str = "未分类"
    description: str | None = None
    built_in: bool = False
    sort_order: int = 0
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class LearningProfile:
    id: UUID = field(default_factory=uuid4)
    name: str = "新学习画像"
    summary: str | None = None
    category_id: UUID | None = None
    status: str = "ACTIVE"
    version: int = 1
    dimensions: dict[str, Any] = field(default_factory=dict)
    stats: dict[str, Any] = field(default_factory=dict)
    last_conversation_at: datetime | None = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class LearningConversation:
    id: UUID = field(default_factory=uuid4)
    profile_id: UUID = field(default_factory=uuid4)
    kind: str = "PROFILE_BUILDING"
    title: str | None = None
    status: str = "ACTIVE"
    message_count: int = 0
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class ConversationMessage:
    id: UUID = field(default_factory=uuid4)
    conversation_id: UUID = field(default_factory=uuid4)
    sequence: int = 1
    role: str = "USER"
    content: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class ProfileSignal:
    id: UUID = field(default_factory=uuid4)
    profile_id: UUID = field(default_factory=uuid4)
    message_id: UUID | None = None
    dimension: str = ""
    value: dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    evidence: str | None = None
    operation: str = "UPSERT"
    created_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class ProfileSnapshot:
    id: UUID = field(default_factory=uuid4)
    profile_id: UUID = field(default_factory=uuid4)
    version: int = 1
    dimensions: dict[str, Any] = field(default_factory=dict)
    change_reason: str | None = None
    source_message_id: UUID | None = None
    created_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class LearningPath:
    id: UUID = field(default_factory=uuid4)
    profile_id: UUID = field(default_factory=uuid4)
    title: str = "新学习路径"
    description: str | None = None
    status: str = "DRAFT"
    progress_percent: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class LearningPathNode:
    id: UUID = field(default_factory=uuid4)
    path_id: UUID = field(default_factory=uuid4)
    title: str = ""
    knowledge_point: str | None = None
    position: int = 0
    status: str = "PENDING"
    progress_percent: float = 0.0
    prerequisites: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class KnowledgeResource:
    id: UUID = field(default_factory=uuid4)
    resource_type: str = "DOCUMENT"
    origin: str = "GENERATED"
    storage_mode: str = "REMOTE_REFERENCE"
    status: str = "ACTIVE"
    title: str = ""
    summary: str | None = None
    content: str | None = None
    relative_path: str | None = None
    source_url: str | None = None
    canonical_url: str | None = None
    source_site: str | None = None
    author: str | None = None
    published_at: str | None = None
    preview_url: str | None = None
    thumbnail_path: str | None = None
    folder: str | None = None
    tags: list[str] = field(default_factory=list)
    sha256: str | None = None
    mime_type: str | None = None
    size_bytes: int | None = None
    page_count: int | None = None
    duration_seconds: int | None = None
    is_favorite: bool = False
    source_agent: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    generated_at: datetime | None = None
    archived_at: datetime | None = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class ProfileResourceLink:
    profile_id: UUID = field(default_factory=uuid4)
    resource_id: UUID = field(default_factory=uuid4)
    relation: str = "RELATED"
    created_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class TutorSession:
    id: UUID = field(default_factory=uuid4)
    profile_id: UUID = field(default_factory=uuid4)
    conversation_id: UUID | None = None
    topic: str | None = None
    mode: str = "SOCRATIC"
    status: str = "ACTIVE"
    context: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


@dataclass(slots=True)
class AssessmentReport:
    id: UUID = field(default_factory=uuid4)
    profile_id: UUID = field(default_factory=uuid4)
    assessment_type: str = "PROGRESS"
    scores: dict[str, Any] = field(default_factory=dict)
    recommendations: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=utcnow)
