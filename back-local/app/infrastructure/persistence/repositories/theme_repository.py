"""SQLite implementation of the theme repository port."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.domain.entities.theme import ThemeConfiguration
from app.infrastructure.persistence.models.theme import ThemeConfigurationModel


class SqliteThemeRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_all(self) -> list[ThemeConfiguration]:
        with self._session_factory() as session:
            models = session.scalars(
                select(ThemeConfigurationModel).order_by(ThemeConfigurationModel.updated_at.desc())
            ).all()
            return [self._to_entity(model) for model in models]

    def save(self, theme: ThemeConfiguration) -> ThemeConfiguration:
        with self._session_factory.begin() as session:
            model = session.get(ThemeConfigurationModel, theme.id)
            if model is None:
                model = ThemeConfigurationModel(id=theme.id)
                session.add(model)
            model.label = theme.label
            model.description = theme.description
            model.tokens = theme.tokens
            model.background = theme.background
            session.flush()
            session.refresh(model)
            return self._to_entity(model)

    def delete(self, theme_id: str) -> bool:
        with self._session_factory.begin() as session:
            model = session.get(ThemeConfigurationModel, theme_id)
            if model is None:
                return False
            session.delete(model)
            return True

    @staticmethod
    def _to_entity(model: ThemeConfigurationModel) -> ThemeConfiguration:
        return ThemeConfiguration(
            id=model.id,
            label=model.label,
            description=model.description,
            tokens=model.tokens,
            background=model.background,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
