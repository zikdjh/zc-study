"""DiskCache adapter for disposable derived data."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from diskcache import Cache

LOGGER = logging.getLogger(__name__)


class DiskCacheAdapter:
    """Keep cache failures isolated from SQLite and provider workflows."""

    def __init__(self, directory: str | Path = "data/cache", *, size_limit: int = 512 * 1024 * 1024) -> None:
        self.directory = Path(directory)
        self.size_limit = size_limit
        self._cache: Cache | None = None
        self._hits = 0
        self._misses = 0
        self._errors = 0

    def _open(self) -> Cache:
        if self._cache is None:
            self.directory.mkdir(parents=True, exist_ok=True)
            self._cache = Cache(str(self.directory), size_limit=self.size_limit)
        return self._cache

    def get(self, key: str, default: Any = None) -> Any:
        try:
            value = self._open().get(key, default)
            if value is default:
                self._misses += 1
            else:
                self._hits += 1
            return value
        except Exception:  # cache is disposable and must never break a request
            self._errors += 1
            LOGGER.debug("DiskCache read failed", exc_info=True)
            return default

    def set(self, key: str, value: Any, *, expire: float | None = None) -> bool:
        try:
            return bool(self._open().set(key, value, expire=expire))
        except Exception:
            self._errors += 1
            LOGGER.debug("DiskCache write failed", exc_info=True)
            return False

    def delete(self, key: str) -> bool:
        try:
            return bool(self._open().delete(key))
        except Exception:
            self._errors += 1
            LOGGER.debug("DiskCache delete failed", exc_info=True)
            return False

    def clear(self) -> int:
        try:
            return int(self._open().clear(retry=True))
        except Exception:
            self._errors += 1
            LOGGER.debug("DiskCache clear failed", exc_info=True)
            return 0

    def stats(self) -> dict[str, Any]:
        try:
            cache = self._open()
            return {
                "directory": str(self.directory),
                "count": len(cache),
                "volume": int(cache.volume()),
                "sizeLimit": self.size_limit,
                "hits": self._hits,
                "misses": self._misses,
                "errors": self._errors,
            }
        except Exception:
            self._errors += 1
            LOGGER.debug("DiskCache stats failed", exc_info=True)
            return {
                "directory": str(self.directory),
                "count": 0,
                "volume": 0,
                "sizeLimit": self.size_limit,
                "hits": self._hits,
                "misses": self._misses,
                "errors": self._errors,
            }

    def close(self) -> None:
        if self._cache is None:
            return
        try:
            self._cache.close()
        except Exception:
            self._errors += 1
            LOGGER.debug("DiskCache close failed", exc_info=True)
        finally:
            self._cache = None
