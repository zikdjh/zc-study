"""Unified API response wrapper."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: str = "OK"
    message: str = "success"
    data: T
    timestamp: datetime

    @classmethod
    def success(cls, data: T, message: str = "success") -> "ApiResponse[T]":
        return cls(data=data, message=message, timestamp=datetime.now(timezone.utc))
