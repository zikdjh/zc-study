"""Local file storage contract used by resource application workflows."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Protocol


@dataclass(frozen=True, slots=True)
class StoredLocalFile:
    relative_path: str
    original_name: str
    mime_type: str
    size_bytes: int
    sha256: str


class LocalFileStoragePort(Protocol):
    def save(
        self,
        *,
        resource_id: str,
        file_name: str,
        content_type: str | None,
        source: BinaryIO,
    ) -> StoredLocalFile: ...

    def resolve(self, relative_path: str) -> Path: ...

    def delete(self, relative_path: str) -> None: ...

    def cleanup_orphans(self, referenced_paths: set[str]) -> int: ...
