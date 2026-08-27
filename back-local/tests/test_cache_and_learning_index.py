from __future__ import annotations

import shutil
from pathlib import Path

from app.application.resource_index_service import ResourceIndexService
from app.infrastructure.cache import DiskCacheAdapter


class MemoryCache:
    def __init__(self) -> None:
        self.values: dict[str, object] = {}

    def get(self, key: str, default: object = None) -> object:
        return self.values.get(key, default)

    def set(self, key: str, value: object, *, expire: float | None = None) -> bool:
        self.values[key] = value
        return True

    def stats(self) -> dict[str, object]:
        return {"count": len(self.values)}


class Settings:
    def get_siliconflow_api_key(self) -> str:
        return "test-key"


class Embedding:
    def __init__(self) -> None:
        self.calls = 0

    def embed(self, **_: object) -> list[list[float]]:
        self.calls += 1
        return [[0.1] * 1024]


class Reranker:
    def __init__(self) -> None:
        self.calls = 0

    def rerank(self, **_: object) -> list[dict[str, object]]:
        self.calls += 1
        return [{"index": 0, "score": 1.0}]


class VectorIndex:
    def __init__(self) -> None:
        self.items: dict[str, dict[str, object]] = {}

    def is_available(self) -> bool:
        return True

    def upsert(self, *, resource_id: str, vector: list[float], fields: dict[str, object]) -> None:
        self.items[resource_id] = {"id": resource_id, **fields}

    def delete(self, resource_id: str) -> None:
        self.items.pop(resource_id, None)

    def query(self, _vector: list[float], *, top_k: int = 10) -> list[dict[str, object]]:
        return list(self.items.values())[:top_k]


def test_disk_cache_round_trip_and_clear() -> None:
    cache_path = Path("data/test-cache")
    cache = DiskCacheAdapter(cache_path, size_limit=1024 * 1024)

    assert cache.get("missing") is None
    assert cache.set("probe", {"value": 1}, expire=60)
    assert cache.get("probe") == {"value": 1}
    assert cache.stats()["count"] == 1
    assert cache.clear() >= 1
    assert cache.get("probe") is None
    cache.close()
    shutil.rmtree(cache_path, ignore_errors=True)


def test_learning_index_reuses_embedding_and_rerank_cache() -> None:
    embedding = Embedding()
    reranker = Reranker()
    index = VectorIndex()
    service = ResourceIndexService(
        Settings(), embedding, reranker, index, object(), MemoryCache()
    )
    resource = {
        "id": "resource-1",
        "title": "Hello",
        "summary": "A cached learning resource",
        "content": "hello world",
        "resourceType": "ARTICLE",
        "storageMode": "REMOTE_REFERENCE",
        "sourceUrl": "https://example.com/resource-1",
    }

    assert service.index(resource)
    assert service.index(resource)
    assert embedding.calls == 1

    assert service.search("hello", [resource], top_k=1) == [resource]
    assert service.search("hello", [resource], top_k=1) == [resource]
    assert embedding.calls == 2
    assert reranker.calls == 1
