"""Best-effort resource indexing and semantic search orchestration."""

from __future__ import annotations

import logging
from typing import Any

from app.application.system_settings_service import SystemSettingsService
from app.domain.ports.embedding import EmbeddingPort
from app.domain.ports.reranker import RerankerPort
from app.domain.ports.vector_index import VectorIndexPort

LOGGER = logging.getLogger(__name__)


class ResourceIndexService:
    EMBEDDING_MODEL = "BAAI/bge-m3"
    RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"
    BASE_URL = "https://api.siliconflow.cn/v1"

    def __init__(
        self,
        system_settings: SystemSettingsService,
        embedding: EmbeddingPort,
        reranker: RerankerPort,
        vector_index: VectorIndexPort,
    ) -> None:
        self.system_settings = system_settings
        self.embedding = embedding
        self.reranker = reranker
        self.vector_index = vector_index

    def index(self, resource: dict[str, Any]) -> bool:
        text = self._index_text(resource)
        api_key = self.system_settings.get_siliconflow_api_key()
        if not text or not api_key or not self.vector_index.is_available():
            return False
        try:
            vector = self.embedding.embed(
                base_url=self.BASE_URL,
                model_id=self.EMBEDDING_MODEL,
                api_key=api_key,
                texts=[text],
                dimensions=1024,
            )[0]
            self.vector_index.upsert(
                resource_id=str(resource["id"]),
                vector=vector,
                fields={
                    "title": resource.get("title"),
                    "summary": resource.get("summary"),
                    "resource_type": resource.get("resourceType"),
                    "storage_mode": resource.get("storageMode"),
                    "source_url": resource.get("sourceUrl"),
                },
            )
            return True
        except (OSError, RuntimeError, TypeError, ValueError) as error:
            LOGGER.warning("resource vector indexing skipped: %s", error)
            return False

    def remove(self, resource_id: str) -> bool:
        if not self.vector_index.is_available():
            return False
        try:
            self.vector_index.delete(resource_id)
            return True
        except (OSError, RuntimeError, TypeError, ValueError) as error:
            LOGGER.warning("resource vector deletion skipped: %s", error)
            return False

    def search(
        self,
        query: str,
        resources: list[dict[str, Any]],
        top_k: int = 8,
    ) -> list[dict[str, Any]] | None:
        keyword = query.strip()
        api_key = self.system_settings.get_siliconflow_api_key()
        if not keyword or not api_key or not self.vector_index.is_available():
            return None
        try:
            vector = self.embedding.embed(
                base_url=self.BASE_URL,
                model_id=self.EMBEDDING_MODEL,
                api_key=api_key,
                texts=[keyword],
                dimensions=1024,
            )[0]
            hits = self.vector_index.query(vector, top_k=max(top_k, 20))
            by_id = {str(item["id"]): item for item in resources}
            candidates = [
                by_id[str(hit.get("id"))]
                for hit in hits
                if str(hit.get("id")) in by_id
            ]
            if not candidates:
                return None
            reranked = self.reranker.rerank(
                base_url=self.BASE_URL,
                model_id=self.RERANKER_MODEL,
                api_key=api_key,
                query=keyword,
                documents=[self._index_text(item) for item in candidates],
                top_n=top_k,
            )
            return [
                candidates[item["index"]]
                for item in reranked
                if 0 <= item["index"] < len(candidates)
            ] or candidates[:top_k]
        except (OSError, RuntimeError, TypeError, ValueError) as error:
            LOGGER.warning("semantic resource search fallback to SQLite: %s", error)
            return None

    @staticmethod
    def _index_text(resource: dict[str, Any]) -> str:
        values = [resource.get("title"), resource.get("summary"), resource.get("content")]
        return "\n\n".join(
            str(value).strip() for value in values if value and str(value).strip()
        )[:12000]
