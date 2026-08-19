"""SQLAlchemy primitives shared by Local persistence models."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import Text
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator


class Base(DeclarativeBase):
    """Base class for all SQLite ORM models."""


class JsonText(TypeDecorator[Any]):
    """Persist JSON-compatible values as readable TEXT in SQLite."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Any) -> str | None:
        if value is None:
            return None
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    def process_result_value(self, value: str | None, dialect: Any) -> Any:
        if value is None or value == "":
            return None
        return json.loads(value)
