"""Reranking provider contract for derived resource search."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol


class RerankerPort(Protocol):
    def rerank(
        self,
        *,
        base_url: str,
        model_id: str,
        api_key: str,
        query: str,
        documents: Sequence[str],
        top_n: int | None = None,
    ) -> list[dict[str, Any]]: ...
