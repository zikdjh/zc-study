"""Remote resource streaming contract for explicit user-approved downloads."""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import BinaryIO, Protocol


@dataclass(frozen=True, slots=True)
class RemoteResourceStream:
    source: BinaryIO
    file_name: str
    content_type: str | None
    final_url: str


class RemoteResourceFetcherPort(Protocol):
    def open(
        self,
        url: str,
        *,
        fallback_name: str,
    ) -> AbstractContextManager[RemoteResourceStream]: ...
