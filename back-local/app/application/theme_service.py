"""Application service for custom workspace themes."""

from __future__ import annotations

from app.domain.entities.theme import ThemeConfiguration
from app.domain.ports.theme_repository import ThemeRepository


class ThemeService:
    def __init__(self, repository: ThemeRepository) -> None:
        self._repository = repository

    def list_themes(self) -> list[ThemeConfiguration]:
        return self._repository.list_all()

    def save_theme(self, theme: ThemeConfiguration) -> ThemeConfiguration:
        return self._repository.save(theme)

    def delete_theme(self, theme_id: str) -> bool:
        return self._repository.delete(theme_id)
