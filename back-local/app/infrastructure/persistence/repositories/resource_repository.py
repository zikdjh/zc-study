"""SQLite repository for URL references and local resource indexes."""

from __future__ import annotations

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.persistence.models.learning import KnowledgeResourceModel


class ResourceRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list(
        self,
        query: str | None = None,
        resource_type: str | None = None,
        resource_status: str | None = None,
        folder: str | None = None,
        storage_mode: str | None = None,
    ) -> list[KnowledgeResourceModel]:
        with self._session_factory() as session:
            statement = select(KnowledgeResourceModel).order_by(KnowledgeResourceModel.updated_at.desc())
            if query:
                pattern = f"%{query.strip()}%"
                statement = statement.where(
                    or_(
                        KnowledgeResourceModel.title.like(pattern),
                        KnowledgeResourceModel.summary.like(pattern),
                        KnowledgeResourceModel.content.like(pattern),
                        KnowledgeResourceModel.source_site.like(pattern),
                        KnowledgeResourceModel.source_url.like(pattern),
                    )
                )
            if resource_type:
                statement = statement.where(KnowledgeResourceModel.resource_type == resource_type)
            if resource_status:
                statement = statement.where(KnowledgeResourceModel.status == resource_status)
            if folder:
                statement = statement.where(KnowledgeResourceModel.folder == folder)
            if storage_mode:
                statement = statement.where(KnowledgeResourceModel.storage_mode == storage_mode)
            return list(session.scalars(statement).all())

    def get(self, resource_id: str) -> KnowledgeResourceModel | None:
        with self._session_factory() as session:
            return session.get(KnowledgeResourceModel, resource_id)

    def get_by_canonical_url(self, canonical_url: str) -> KnowledgeResourceModel | None:
        with self._session_factory() as session:
            statement = select(KnowledgeResourceModel).where(
                KnowledgeResourceModel.canonical_url == canonical_url
            )
            return session.scalar(statement)

    def create(self, values: dict[str, Any]) -> KnowledgeResourceModel:
        with self._session_factory.begin() as session:
            resource = KnowledgeResourceModel(**values)
            session.add(resource)
            session.flush()
            session.refresh(resource)
            return resource

    def update(self, resource_id: str, values: dict[str, Any]) -> KnowledgeResourceModel | None:
        with self._session_factory.begin() as session:
            resource = session.get(KnowledgeResourceModel, resource_id)
            if resource is None:
                return None
            for key, value in values.items():
                setattr(resource, key, value)
            session.flush()
            session.refresh(resource)
            return resource

    def delete(self, resource_id: str) -> KnowledgeResourceModel | None:
        with self._session_factory.begin() as session:
            resource = session.get(KnowledgeResourceModel, resource_id)
            if resource is None:
                return None
            session.delete(resource)
            return resource
