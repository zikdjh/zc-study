"""Domain values for OCR tool calls."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class OcrMode(StrEnum):
    TEXT = "TEXT"
    MARKDOWN = "MARKDOWN"


@dataclass(frozen=True, slots=True)
class OcrRecognitionRequest:
    sources: tuple[str, ...]
    mode: OcrMode = OcrMode.TEXT
    prompt: str | None = None


@dataclass(frozen=True, slots=True)
class OcrRecognitionResult:
    model_id: str
    text: str
    source_count: int
    metadata: dict[str, Any] = field(default_factory=dict)
