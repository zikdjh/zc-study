"""Persistence contract for workspace theme configurations."""

from __future__ import annotations

from typing import Protocol

from app.domain.entities.theme import ThemeConfiguration


class ThemeRepository(Protocol):
    def list_all(self) -> list[ThemeConfiguration]: ...

    def save(self, theme: ThemeConfiguration) -> ThemeConfiguration: ...

    def delete(self, theme_id: str) -> bool: ...
