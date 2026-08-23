"""Application-facing port for read-only web search."""

from __future__ import annotations

from typing import Any, Protocol


class WebSearchPort(Protocol):
    def search(self, query: str, max_results: int = 8) -> dict[str, Any]: ...
