"""Domain entity for Local workspace theme configurations."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .learning import utcnow


@dataclass(slots=True)
class ThemeConfiguration:
    id: str
    label: str
    description: str = ""
    tokens: dict[str, str] = field(default_factory=dict)
    background: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
