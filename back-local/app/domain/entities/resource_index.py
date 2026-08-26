"""Domain values for rebuildable resource index jobs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class ResourceIndexJob:
    id: str
    resource_id: str
    operation: str
    status: str
    attempts: int
    last_error: str | None
    created_at: datetime
    updated_at: datetime
