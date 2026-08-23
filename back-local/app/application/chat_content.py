"""Structured content parsing and compatibility helpers for chat messages."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from app.domain.entities.chat import ChatContentPart

DOCUMENT_LANGUAGES = {"markdown", "md"}
FENCED_BLOCK = re.compile(r"```([^\r\n`]*)\r?\n([\s\S]*?)\r?\n```", re.MULTILINE)


def text_part(content: str) -> ChatContentPart:
    return ChatContentPart(type="text", content=content)


def split_assistant_content(content: str) -> tuple[ChatContentPart, ...]:
    """Split model Markdown into ordered text, document, and code blocks."""
    parts: list[ChatContentPart] = []
    cursor = 0
    for match in FENCED_BLOCK.finditer(content):
        _append_text(parts, content[cursor : match.start()])
        info = match.group(1).strip()
        language = info.split(maxsplit=1)[0].lower() if info else "text"
        block_content = match.group(2).strip("\r\n")
        if language in DOCUMENT_LANGUAGES:
            parts.append(
                ChatContentPart(
                    type="document",
                    content=block_content,
                    format="markdown",
                    title=_document_title(block_content),
                )
            )
        else:
            parts.append(
                ChatContentPart(
                    type="code",
                    content=block_content,
                    language=language,
                    title=info or language,
                )
            )
        cursor = match.end()
    _append_text(parts, content[cursor:])
    return tuple(parts or [text_part(content)])


def normalize_parts(
    raw_parts: Iterable[ChatContentPart | dict[str, Any]] | None,
    fallback_content: str,
    *,
    assistant: bool = False,
) -> tuple[ChatContentPart, ...]:
    parts = tuple(
        item if isinstance(item, ChatContentPart) else ChatContentPart.from_dict(item)
        for item in (raw_parts or [])
    )
    if parts:
        return parts
    if assistant:
        return split_assistant_content(fallback_content)
    return (text_part(fallback_content),)


def flatten_parts(parts: Iterable[ChatContentPart]) -> str:
    content: list[str] = []
    for part in parts:
        if part.type in {"text", "document"} and part.content:
            content.append(part.content)
        elif part.type == "code" and part.content:
            language = part.language or "text"
            content.append(f"```{language}\n{part.content}\n```")
        elif part.type in {"image", "video", "file", "search_result"}:
            label = part.title or part.alt or part.mime_type or part.type
            source = part.source_url or part.url
            content.append(f"[{part.type}: {label}] {source or ''}".strip())
    return "\n\n".join(item.strip() for item in content if item.strip())


def _append_text(parts: list[ChatContentPart], content: str) -> None:
    normalized = content.strip()
    if normalized:
        parts.append(text_part(normalized))


def _document_title(content: str) -> str | None:
    for line in content.splitlines():
        match = re.match(r"^\s*#{1,6}\s+(.+?)\s*$", line)
        if match:
            return match.group(1).strip()
    return None
