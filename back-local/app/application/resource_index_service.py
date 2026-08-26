"""Best-effort resource indexing and semantic search orchestration."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from app.application.system_settings_service import SystemSettingsService
from app.domain.ports.embedding import EmbeddingPort
from app.domain.ports.reranker import RerankerPort
from app.domain.ports.resource_index_jobs import ResourceIndexJobPort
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
        jobs: ResourceIndexJobPort,
    ) -> None:
        self.system_settings = system_settings
        self.embedding = embedding
        self.reranker = reranker
        self.vector_index = vector_index
        self.jobs = jobs

    def enqueue(self, resource_id: str, operation: str = "UPSERT") -> dict[str, Any]:
        job = self.jobs.enqueue(resource_id, operation)
        return {
            "id": job.id,
            "resourceId": job.resource_id,
            "operation": job.operation,
            "status": job.status,
            "attempts": job.attempts,
        }

    def process_pending(
        self,
        resource_loader: Callable[[str], dict[str, Any] | None],
        limit: int = 50,
    ) -> dict[str, Any]:
        completed = 0
        failed = 0
        for job in self.jobs.list_pending(limit):
            self.jobs.mark_processing(job.id)
            if job.operation == "DELETE":
                succeeded = self.remove(job.resource_id)
            else:
                resource = resource_loader(job.resource_id)
                succeeded = self.remove(job.resource_id) if resource is None else self.index(resource)
            if succeeded:
                self.jobs.mark_completed(job.id)
                completed += 1
            else:
                self.jobs.mark_failed(job.id, self._unavailable_reason())
                failed += 1
        return {"completed": completed, "failed": failed, "status": self.jobs.status_counts()}

    def status(self) -> dict[str, Any]:
        return {
            "zvecAvailable": self.vector_index.is_available(),
            "apiKeyConfigured": bool(self.system_settings.get_siliconflow_api_key()),
            "jobs": self.jobs.status_counts(),
        }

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

    def _unavailable_reason(self) -> str:
        if not self.vector_index.is_available():
            return "Zvec SDK 未安装或不可用"
        if not self.system_settings.get_siliconflow_api_key():
            return "硅基流动 API Key 未配置"
        return "向量索引或模型调用失败，请查看后端日志"
