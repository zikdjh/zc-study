"""Embedding provider contract for derived resource indexes."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol


class EmbeddingPort(Protocol):
    def embed(
        self,
        *,
        base_url: str,
        model_id: str,
        api_key: str,
        texts: Sequence[str],
        dimensions: int = 1024,
    ) -> list[list[float]]: ...
