"""Vector index contract for rebuildable derived search data."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol


class VectorIndexPort(Protocol):
    def is_available(self) -> bool: ...

    def upsert(
        self,
        *,
        resource_id: str,
        vector: Sequence[float],
        fields: dict[str, Any],
    ) -> None: ...

    def delete(self, resource_id: str) -> None: ...

    def query(self, vector: Sequence[float], *, top_k: int = 10) -> list[dict[str, Any]]: ...

    def close(self) -> None: ...
