"""SQLite repository for retryable resource vector-index work."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.domain.entities.resource_index import ResourceIndexJob
from app.infrastructure.persistence.models.resource_index import ResourceIndexJobModel


class ResourceIndexJobRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def enqueue(self, resource_id: str, operation: str) -> ResourceIndexJob:
        normalized = operation.upper()
        if normalized not in {"UPSERT", "DELETE"}:
            raise ValueError("不支持的资源索引操作")
        with self._session_factory.begin() as session:
            statement = (
                select(ResourceIndexJobModel)
                .where(
                    ResourceIndexJobModel.resource_id == resource_id,
                    ResourceIndexJobModel.status.in_(["PENDING", "PROCESSING", "FAILED"]),
                )
                .order_by(ResourceIndexJobModel.updated_at.desc())
            )
            job = session.scalar(statement)
            if job is None:
                job = ResourceIndexJobModel(resource_id=resource_id, operation=normalized)
                session.add(job)
            else:
                job.operation = normalized
                job.status = "PENDING"
                job.last_error = None
                job.updated_at = datetime.now(UTC)
            session.flush()
            session.refresh(job)
            return self._domain(job)

    def list_pending(self, limit: int) -> list[ResourceIndexJob]:
        with self._session_factory() as session:
            statement = (
                select(ResourceIndexJobModel)
                .where(ResourceIndexJobModel.status.in_(["PENDING", "FAILED"]))
                .order_by(ResourceIndexJobModel.created_at)
                .limit(max(1, min(limit, 500)))
            )
            return [self._domain(job) for job in session.scalars(statement).all()]

    def mark_processing(self, job_id: str) -> None:
        self._update(job_id, status="PROCESSING", increment_attempts=True, last_error=None)

    def mark_completed(self, job_id: str) -> None:
        self._update(job_id, status="COMPLETED", last_error=None)

    def mark_failed(self, job_id: str, error: str) -> None:
        self._update(job_id, status="FAILED", last_error=error[:2000])

    def status_counts(self) -> dict[str, int]:
        with self._session_factory() as session:
            rows = session.execute(
                select(ResourceIndexJobModel.status, func.count(ResourceIndexJobModel.id)).group_by(
                    ResourceIndexJobModel.status
                )
            ).all()
            counts = {"PENDING": 0, "PROCESSING": 0, "COMPLETED": 0, "FAILED": 0}
            counts.update({str(status): int(count) for status, count in rows})
            return counts

    def _update(
        self,
        job_id: str,
        *,
        status: str,
        last_error: str | None,
        increment_attempts: bool = False,
    ) -> None:
        with self._session_factory.begin() as session:
            job = session.get(ResourceIndexJobModel, job_id)
            if job is None:
                return
            job.status = status
            job.last_error = last_error
            job.updated_at = datetime.now(UTC)
            if increment_attempts:
                job.attempts += 1

    @staticmethod
    def _domain(job: ResourceIndexJobModel) -> ResourceIndexJob:
        return ResourceIndexJob(
            id=job.id,
            resource_id=job.resource_id,
            operation=job.operation,
            status=job.status,
            attempts=job.attempts,
            last_error=job.last_error,
            created_at=job.created_at,
            updated_at=job.updated_at,
        )
