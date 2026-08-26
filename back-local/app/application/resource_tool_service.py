"""Read-only resource capabilities exposed to AgentScope tools."""

from __future__ import annotations

from typing import Any

from app.application.ocr_tool_service import OcrToolService
from app.application.resource_index_service import ResourceIndexService
from app.application.resource_service import ResourceService


class ResourceToolService:
    def __init__(
        self,
        resources: ResourceService,
        ocr: OcrToolService,
        resource_index: ResourceIndexService | None = None,
    ) -> None:
        self.resources = resources
        self.ocr = ocr
        self.resource_index = resource_index

    def search(self, query: str, resource_type: str | None = None, limit: int = 8) -> dict[str, Any]:
        keyword = query.strip()
        if not keyword:
            raise ValueError("资源检索关键词不能为空")
        limit = max(1, min(limit, 20))
        candidates = self.resources.list_resources(
            resource_type=resource_type.upper() if resource_type else None,
            resource_status="ACTIVE",
        )
        items = self.resource_index.search(keyword, candidates, limit) if self.resource_index else None
        mode = "semantic"
        if items is None:
            items = self.resources.list_resources(
                query=keyword,
                resource_type=resource_type.upper() if resource_type else None,
                resource_status="ACTIVE",
            )[:limit]
            mode = "keyword"
        return {
            "query": keyword,
            "total": len(items),
            "mode": mode,
            "resources": [self._summary(item) for item in items],
        }

    def metadata(self, resource_id: str) -> dict[str, Any]:
        resource = self.resources.get_resource(resource_id.strip())
        if resource is None:
            raise LookupError("资源不存在")
        return resource

    def read(self, resource_id: str, max_chars: int = 20000) -> dict[str, Any]:
        resource = self.resources.get_resource(resource_id.strip())
        if resource is None:
            raise LookupError("资源不存在")
        limit = max(1000, min(max_chars, 50000))
        if resource["storageMode"] == "REMOTE_REFERENCE":
            text = resource.get("content") or resource.get("summary")
            if not text:
                raise ValueError("远程引用没有已保存正文，可打开 sourceUrl 或使用网络搜索")
            return {
                "resource": self._summary(resource),
                "text": str(text)[:limit],
                "truncated": len(str(text)) > limit,
                "source": "stored-index-text",
            }
        return self.resources.read_local_text(resource_id, max_chars=limit)

    def recognize(self, resource_id: str, mode: str = "TEXT") -> dict[str, Any]:
        resource = self.resources.get_resource(resource_id.strip())
        if resource is None:
            raise LookupError("资源不存在")
        if resource["storageMode"] == "REMOTE_REFERENCE":
            source = resource.get("sourceUrl")
            if resource.get("resourceType") != "IMAGE" or not source:
                raise ValueError("OCR 仅支持本地图片/PDF或远程图片引用")
        else:
            local = self.resources.get_local_file(resource_id)
            if local is None:
                raise LookupError("资源不存在")
            _, path = local
            mime_type = str(resource.get("mimeType") or "")
            if not (mime_type.startswith("image/") or mime_type == "application/pdf"):
                raise ValueError("OCR 仅支持图片或 PDF 资源")
            source = str(path)
        result = self.ocr.recognize([source], mode=mode.upper())
        return {"resource": self._summary(resource), **result}

    @staticmethod
    def _summary(resource: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": resource["id"],
            "title": resource["title"],
            "resourceType": resource["resourceType"],
            "storageMode": resource["storageMode"],
            "summary": resource.get("summary"),
            "sourceUrl": resource.get("sourceUrl"),
            "sourceSite": resource.get("sourceSite"),
            "mimeType": resource.get("mimeType"),
            "tags": resource.get("tags") or [],
            "updatedAt": resource.get("updatedAt"),
        }
