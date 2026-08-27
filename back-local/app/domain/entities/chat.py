"""Domain values for Local general chat."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

ChatRole = Literal["USER", "ASSISTANT", "SYSTEM"]
ChatContentPartType = Literal["text", "document", "code", "image", "video", "file", "search_result"]


@dataclass(slots=True, frozen=True)
class ChatContentPart:
    type: ChatContentPartType
    content: str | None = None
    format: str | None = None
    language: str | None = None
    title: str | None = None
    attachment_id: str | None = None
    resource_id: str | None = None
    url: str | None = None
    thumbnail_url: str | None = None
    mime_type: str | None = None
    size_bytes: int | None = None
    width: int | None = None
    height: int | None = None
    duration_seconds: float | None = None
    alt: str | None = None
    result_kind: str | None = None
    source_name: str | None = None
    source_url: str | None = None
    snippet: str | None = None
    published_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        values = {
            "type": self.type,
            "content": self.content,
            "format": self.format,
            "language": self.language,
            "title": self.title,
            "attachmentId": self.attachment_id,
            "resourceId": self.resource_id,
            "url": self.url,
            "thumbnailUrl": self.thumbnail_url,
            "mimeType": self.mime_type,
            "sizeBytes": self.size_bytes,
            "width": self.width,
            "height": self.height,
            "durationSeconds": self.duration_seconds,
            "alt": self.alt,
            "resultKind": self.result_kind,
            "sourceName": self.source_name,
            "sourceUrl": self.source_url,
            "snippet": self.snippet,
            "publishedAt": self.published_at,
            "metadata": self.metadata or None,
        }
        return {key: value for key, value in values.items() if value is not None}

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> ChatContentPart:
        return cls(
            type=value.get("type", "text"),
            content=value.get("content"),
            format=value.get("format"),
            language=value.get("language"),
            title=value.get("title"),
            attachment_id=value.get("attachmentId") or value.get("attachment_id"),
            resource_id=value.get("resourceId") or value.get("resource_id"),
            url=value.get("url"),
            thumbnail_url=value.get("thumbnailUrl") or value.get("thumbnail_url"),
            mime_type=value.get("mimeType") or value.get("mime_type"),
            size_bytes=value.get("sizeBytes") or value.get("size_bytes"),
            width=value.get("width"),
            height=value.get("height"),
            duration_seconds=value.get("durationSeconds") or value.get("duration_seconds"),
            alt=value.get("alt"),
            result_kind=value.get("resultKind") or value.get("result_kind"),
            source_name=value.get("sourceName") or value.get("source_name"),
            source_url=value.get("sourceUrl") or value.get("source_url"),
            snippet=value.get("snippet"),
            published_at=value.get("publishedAt") or value.get("published_at"),
            metadata=value.get("metadata") or {},
        )


@dataclass(slots=True, frozen=True)
class ChatConversation:
    id: str
    title: str
    summary: str | None
    status: str
    model_configuration_id: str | None
    message_count: int
    last_message_at: datetime | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class ChatMessage:
    id: str
    conversation_id: str
    sequence: int
    role: ChatRole
    content: str
    parts: tuple[ChatContentPart, ...]
    status: str
    token_count: int | None
    metadata: dict[str, Any]
    created_at: datetime


@dataclass(slots=True, frozen=True)
class ChatRun:
    id: str
    conversation_id: str
    model_configuration_id: str | None
    user_message_id: str | None
    assistant_message_id: str | None
    status: str
    web_search_enabled: bool
    prompt_tokens: int | None
    completion_tokens: int | None
    error_code: str | None
    error_message: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime
    skill_ids: tuple[str, ...] = ()


@dataclass(slots=True, frozen=True)
class ChatAgentEvent:
    type: str
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True, frozen=True)
class ChatModelRuntimeInfo:
    id: str
    name: str
    context_window: int
    compression_context_window: int
