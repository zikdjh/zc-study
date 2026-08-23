"""SQLite repository for Local model instances."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.persistence.models.model_configuration import ModelConfigurationModel


class ModelConfigurationRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_all(self, category: str | None = None) -> list[ModelConfigurationModel]:
        with self._session_factory() as session:
            statement = select(ModelConfigurationModel).order_by(
                ModelConfigurationModel.updated_at.desc()
            )
            if category:
                statement = statement.where(ModelConfigurationModel.category == category)
            return list(session.scalars(statement).all())

    def get(self, model_id: str) -> ModelConfigurationModel | None:
        with self._session_factory() as session:
            return session.get(ModelConfigurationModel, model_id)

    def save(self, values: dict[str, Any], model_id: str | None = None) -> ModelConfigurationModel:
        with self._session_factory.begin() as session:
            model = session.get(ModelConfigurationModel, model_id) if model_id else None
            if model is None:
                model = ModelConfigurationModel()
                session.add(model)
            for key, value in values.items():
                if value is not None:
                    setattr(model, key, value)
            session.flush()
            session.refresh(model)
            return model

    def delete(self, model_id: str) -> bool:
        with self._session_factory.begin() as session:
            model = session.get(ModelConfigurationModel, model_id)
            if model is None:
                return False
            session.delete(model)
            return True
