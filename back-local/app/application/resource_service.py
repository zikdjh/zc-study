"""Resource indexing use cases for remote references and local files."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, BinaryIO
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

from app.application.resource_index_service import ResourceIndexService
from app.domain.ports.local_file_storage import LocalFileStoragePort
from app.domain.ports.remote_resource_fetcher import RemoteResourceFetcherPort
from app.infrastructure.persistence.repositories.resource_repository import ResourceRepository

RESOURCE_TYPES = {"DOCUMENT", "IMAGE", "VIDEO", "ARTICLE", "POST"}
RESOURCE_STATUSES = {"ACTIVE", "ARCHIVED"}
STORAGE_MODES = {"REMOTE_REFERENCE", "LOCAL_FILE"}
TEXT_MIME_TYPES = {
    "application/json",
    "application/sql",
    "application/toml",
    "application/x-yaml",
    "application/xml",
    "text/csv",
    "text/markdown",
    "text/plain",
    "text/x-python",
    "text/xml",
}
TEXT_SUFFIXES = {
    ".c", ".cc", ".cpp", ".css", ".go", ".h", ".html", ".java", ".js", ".json",
    ".jsx", ".kt", ".md", ".py", ".rs", ".sql", ".toml", ".ts", ".tsx", ".txt",
    ".vue", ".xml", ".yaml", ".yml",
}


class ResourceService:
    def __init__(
        self,
        repository: ResourceRepository,
        file_storage: LocalFileStoragePort,
        remote_fetcher: RemoteResourceFetcherPort,
        index_service: ResourceIndexService | None = None,
    ) -> None:
        self.repository = repository
        self.file_storage = file_storage
        self.remote_fetcher = remote_fetcher
        self.index_service = index_service

    def list_resources(self, **filters: str | None) -> list[dict[str, Any]]:
        return [self.to_dict(item) for item in self.repository.list(**filters)]

    def get_resource(self, resource_id: str) -> dict[str, Any] | None:
        resource = self.repository.get(resource_id)
        return self.to_dict(resource) if resource else None

    def create_resource(self, values: dict[str, Any]) -> dict[str, Any]:
        normalized = self._normalize_values(values)
        canonical_url = normalized.get("canonical_url")
        if canonical_url:
            existing = self.repository.get_by_canonical_url(str(canonical_url))
            if existing:
                return self.to_dict(existing)
        result = self.to_dict(self.repository.create(normalized))
        self._index_best_effort(result)
        return result

    def import_local_file(
        self,
        *,
        file_name: str,
        content_type: str | None,
        source: BinaryIO,
        title: str | None = None,
        folder: str | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        resource_id = str(uuid4())
        stored = self.file_storage.save(
            resource_id=resource_id,
            file_name=file_name,
            content_type=content_type,
            source=source,
        )
        values = {
            "id": resource_id,
            "title": title.strip() if title and title.strip() else stored.original_name,
            "resource_type": self._resource_type(stored.mime_type, stored.original_name),
            "origin": "IMPORTED",
            "storage_mode": "LOCAL_FILE",
            "relative_path": stored.relative_path,
            "folder": folder.strip() if folder and folder.strip() else None,
            "tags": tags or [],
            "sha256": stored.sha256,
            "mime_type": stored.mime_type,
            "size_bytes": stored.size_bytes,
            "resource_metadata": {"originalFileName": stored.original_name},
        }
        try:
            result = self.to_dict(self.repository.create(self._normalize_values(values)))
            self._index_best_effort(result)
            return result
        except Exception:
            self.file_storage.delete(stored.relative_path)
            raise

    def update_resource(self, resource_id: str, values: dict[str, Any]) -> dict[str, Any] | None:
        normalized = self._normalize_values(values, partial=True)
        resource = self.repository.update(resource_id, normalized)
        result = self.to_dict(resource) if resource else None
        if result:
            self._index_best_effort(result)
        return result

    def save_remote_locally(self, resource_id: str) -> dict[str, Any] | None:
        resource = self.repository.get(resource_id)
        if resource is None:
            return None
        if resource.storage_mode != "REMOTE_REFERENCE" or not resource.source_url:
            raise ValueError("该资源不是可下载的远程引用")
        metadata = dict(resource.resource_metadata or {})
        download_url = str(metadata.get("downloadUrl") or resource.source_url)
        with self.remote_fetcher.open(download_url, fallback_name=resource.title) as remote:
            stored = self.file_storage.save(
                resource_id=resource.id,
                file_name=remote.file_name,
                content_type=remote.content_type,
                source=remote.source,
            )
        metadata = {
            **metadata,
            "originalFileName": stored.original_name,
            "downloadedFrom": remote.final_url,
            "downloadedAt": datetime.now(UTC).isoformat(),
        }
        values = {
            "storage_mode": "LOCAL_FILE",
            "relative_path": stored.relative_path,
            "sha256": stored.sha256,
            "mime_type": stored.mime_type,
            "size_bytes": stored.size_bytes,
            "resource_type": self._downloaded_resource_type(
                resource.resource_type,
                stored.mime_type,
            ),
            "resource_metadata": metadata,
        }
        try:
            updated = self.repository.update(resource.id, self._normalize_values(values, partial=True))
        except Exception:
            self.file_storage.delete(stored.relative_path)
            raise
        if updated is None:
            self.file_storage.delete(stored.relative_path)
            return None
        result = self.to_dict(updated)
        self._index_best_effort(result)
        return result

    def remove_local_copy(self, resource_id: str) -> dict[str, Any] | None:
        resource = self.repository.get(resource_id)
        if resource is None:
            return None
        if resource.storage_mode != "LOCAL_FILE" or not resource.relative_path:
            raise ValueError("该资源没有本地副本")
        if not resource.source_url:
            raise ValueError("用户导入的本地文件不能转换为远程引用")
        metadata = dict(resource.resource_metadata or {})
        metadata.pop("originalFileName", None)
        metadata.pop("downloadedFrom", None)
        metadata.pop("downloadedAt", None)
        updated = self.repository.update(
            resource.id,
            {
                "storage_mode": "REMOTE_REFERENCE",
                "relative_path": None,
                "sha256": None,
                "mime_type": None,
                "size_bytes": None,
                "resource_metadata": metadata,
            },
        )
        if updated is None:
            return None
        self.file_storage.delete(resource.relative_path)
        result = self.to_dict(updated)
        self._index_best_effort(result)
        return result

    def delete_resource(self, resource_id: str) -> bool:
        resource = self.repository.get(resource_id)
        if resource is None:
            return False
        if resource.storage_mode == "LOCAL_FILE" and resource.relative_path:
            self.file_storage.delete(resource.relative_path)
        deleted = self.repository.delete(resource_id) is not None
        if deleted and self.index_service:
            self.index_service.enqueue(resource_id, "DELETE")
        return deleted

    def open_resource(self, resource_id: str) -> dict[str, Any] | None:
        resource = self.repository.get(resource_id)
        if resource is None:
            return None
        if not resource.source_url:
            raise ValueError("该资源没有远程来源")
        metadata = resource.resource_metadata or {}
        source_url = str(metadata.get("originPageUrl") or resource.source_url)
        return {
            "id": resource.id,
            "url": source_url,
            "canonicalUrl": resource.canonical_url or resource.source_url,
            "sourceSite": resource.source_site,
        }

    def get_local_file(self, resource_id: str) -> tuple[dict[str, Any], Path] | None:
        resource = self.repository.get(resource_id)
        if resource is None:
            return None
        if resource.storage_mode != "LOCAL_FILE" or not resource.relative_path:
            raise ValueError("该资源不是本地文件")
        path = self.file_storage.resolve(resource.relative_path)
        if not path.is_file():
            raise FileNotFoundError("本地文件不存在或已被移动")
        return self.to_dict(resource), path

    def read_local_text(self, resource_id: str, max_chars: int = 20000) -> dict[str, Any]:
        result = self.get_local_file(resource_id)
        if result is None:
            raise LookupError("资源不存在")
        resource, path = result
        mime_type = str(resource.get("mimeType") or "")
        if not (mime_type.startswith("text/") or mime_type in TEXT_MIME_TYPES or path.suffix.lower() in TEXT_SUFFIXES):
            raise ValueError("该本地资源不是可直接读取的文本文件，请使用 OCR 或预览")
        limit = max(1000, min(max_chars, 50000))
        raw = path.read_bytes()[: limit * 4 + 4]
        text = raw.decode("utf-8", errors="replace")
        return {
            "resource": {
                "id": resource["id"],
                "title": resource["title"],
                "resourceType": resource["resourceType"],
                "mimeType": resource.get("mimeType"),
            },
            "text": text[:limit],
            "truncated": len(text) > limit or path.stat().st_size > len(raw),
            "source": "local-file",
        }

    def cleanup_orphans(self) -> int:
        referenced_paths = {
            item.relative_path
            for item in self.repository.list(storage_mode="LOCAL_FILE")
            if item.relative_path
        }
        return self.file_storage.cleanup_orphans(referenced_paths)

    def queue_index_rebuild(self) -> dict[str, Any]:
        if not self.index_service:
            return {"queued": 0}
        resources = self.list_resources(resource_status="ACTIVE")
        for resource in resources:
            self.index_service.enqueue(str(resource["id"]), "UPSERT")
        return {"queued": len(resources), "status": self.index_service.status()}

    def process_index_jobs(self, limit: int = 50) -> dict[str, Any]:
        if not self.index_service:
            return {"completed": 0, "failed": 0, "status": {}}
        return self.index_service.process_pending(self.get_resource, limit)

    def index_status(self) -> dict[str, Any]:
        if not self.index_service:
            return {"zvecAvailable": False, "apiKeyConfigured": False, "jobs": {}}
        return self.index_service.status()

    def _index_best_effort(self, resource: dict[str, Any]) -> None:
        if self.index_service:
            self.index_service.enqueue(str(resource["id"]), "UPSERT")

    @staticmethod
    def _normalize_values(values: dict[str, Any], partial: bool = False) -> dict[str, Any]:
        result = dict(values)
        if result.get("resource_type"):
            result["resource_type"] = str(result["resource_type"]).upper()
            if result["resource_type"] not in RESOURCE_TYPES:
                raise ValueError("不支持的资源类型")
        if result.get("status"):
            result["status"] = str(result["status"]).upper()
            if result["status"] not in RESOURCE_STATUSES:
                raise ValueError("不支持的资源状态")
            result["archived_at"] = datetime.now(UTC) if result["status"] == "ARCHIVED" else None
        if result.get("origin"):
            result["origin"] = str(result["origin"]).upper()
        if result.get("storage_mode"):
            result["storage_mode"] = str(result["storage_mode"]).upper()
            if result["storage_mode"] not in STORAGE_MODES:
                raise ValueError("不支持的资源存储模式")
        if "title" in result and result["title"] is not None:
            result["title"] = str(result["title"]).strip()
            if not result["title"]:
                raise ValueError("资源标题不能为空")
        if "tags" in result and result["tags"] is not None:
            result["tags"] = [str(tag).strip() for tag in result["tags"] if str(tag).strip()]

        mode = result.get("storage_mode")
        source_url = result.get("source_url")
        relative_path = result.get("relative_path")
        if not partial or mode or source_url is not None or relative_path is not None:
            mode = mode or ("REMOTE_REFERENCE" if source_url else "LOCAL_FILE")
            result["storage_mode"] = mode
            if mode == "REMOTE_REFERENCE":
                if not source_url:
                    raise ValueError("远程资源必须提供 sourceUrl")
                canonical, site = ResourceService._canonical_url(str(source_url))
                result["source_url"] = str(source_url).strip()
                result["canonical_url"] = canonical
                if not result.get("source_site"):
                    result["source_site"] = site
                result["relative_path"] = None
            else:
                if not relative_path:
                    raise ValueError("本地资源必须提供 relativePath")
                result["relative_path"] = ResourceService._safe_relative_path(str(relative_path))
        return result

    @staticmethod
    def _canonical_url(value: str) -> tuple[str, str]:
        parsed = urlsplit(value.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("资源链接必须使用有效的 http 或 https 地址")
        canonical = urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path or "/", parsed.query, ""))
        return canonical, parsed.netloc.lower()

    @staticmethod
    def _safe_relative_path(value: str) -> str:
        normalized = value.replace("\\", "/").lstrip("/")
        path = PurePosixPath(normalized)
        if not normalized or path.is_absolute() or ".." in path.parts:
            raise ValueError("relativePath 必须位于 data/resources/ 目录内")
        return str(path)

    @staticmethod
    def _resource_type(mime_type: str, file_name: str) -> str:
        if mime_type.startswith("image/"):
            return "IMAGE"
        if mime_type.startswith("video/"):
            return "VIDEO"
        return "DOCUMENT"

    @staticmethod
    def _downloaded_resource_type(current_type: str, mime_type: str) -> str:
        if mime_type.startswith("image/"):
            return "IMAGE"
        if mime_type.startswith("video/"):
            return "VIDEO"
        if current_type in {"ARTICLE", "POST"}:
            return current_type
        return "DOCUMENT"

    @staticmethod
    def to_dict(resource: Any) -> dict[str, Any]:
        return {
            "id": resource.id,
            "resourceType": resource.resource_type,
            "origin": resource.origin,
            "storageMode": resource.storage_mode,
            "status": resource.status,
            "title": resource.title,
            "summary": resource.summary,
            "content": resource.content,
            "relativePath": resource.relative_path,
            "sourceUrl": resource.source_url,
            "canonicalUrl": resource.canonical_url,
            "sourceSite": resource.source_site,
            "author": resource.author,
            "publishedAt": resource.published_at,
            "previewUrl": resource.preview_url,
            "thumbnailPath": resource.thumbnail_path,
            "folder": resource.folder,
            "tags": resource.tags or [],
            "sha256": resource.sha256,
            "mimeType": resource.mime_type,
            "sizeBytes": resource.size_bytes,
            "pageCount": resource.page_count,
            "durationSeconds": resource.duration_seconds,
            "isFavorite": bool(resource.is_favorite),
            "sourceAgent": resource.source_agent,
            "metadata": resource.resource_metadata or {},
            "generatedAt": resource.generated_at,
            "archivedAt": resource.archived_at,
            "createdAt": resource.created_at,
            "updatedAt": resource.updated_at,
        }
