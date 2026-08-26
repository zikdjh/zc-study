"""Persistence contract for retryable resource index jobs."""

from __future__ import annotations

from typing import Protocol

from app.domain.entities.resource_index import ResourceIndexJob


class ResourceIndexJobPort(Protocol):
    def enqueue(self, resource_id: str, operation: str) -> ResourceIndexJob: ...

    def list_pending(self, limit: int) -> list[ResourceIndexJob]: ...

    def mark_processing(self, job_id: str) -> None: ...

    def mark_completed(self, job_id: str) -> None: ...

    def mark_failed(self, job_id: str, error: str) -> None: ...

    def status_counts(self) -> dict[str, int]: ...
